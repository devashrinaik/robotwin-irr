"""JOB F6 - command audit from F2 and F4 rollout logs (CPU only, no rollouts). Definitions: results/f6/NOTES.md.
Reads results/f2/full and results/f4/full (traj, steps, queries, egg; w*.jsonl records), the F3 per-episode tables
(results/f3/per_episode.csv, results/f4/tables/per_episode_f3.csv: stable-grasp rows, press peaks and durations) and
the F5 smoke-1 holds (settling time). Pool(4), nice 19; waits while load1 > 36 or the F4 scorer is throttled.
usage: OMP_NUM_THREADS=1 nice -n 19 envs/libero/bin/python -B tools/f6/f6_audit.py  -> results/f6/*.csv, REPORT.md
"""
import csv, json, os, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
OUT = MPB / 'results/f6'
SRC = {**{a: 'f2' for a in ['REC', 'REC-b', 'W40', 'HOLD', 'FC3', 'FC3W']},
       **{a: 'f4' for a in ['W34', 'W46', 'TP34', 'TP40', 'TP46', 'FC2', 'FC4', 'FC6']}}
ROOT = {'f2': MPB / 'results/f2/full', 'f4': MPB / 'results/f4/full'}
F3CSV = {'f2': MPB / 'results/f3/per_episode.csv', 'f4': MPB / 'results/f4/tables/per_episode_f3.csv'}
DT, CT, OSC = 0.002, 0.05, 0.05          # substep s, control step s, OSC position output_max (m per unit action)
LOG = MPB / 'results/f4/score_events.log'


def wait_ok():
    """Item 6: pause F6 before the scorer's watchdog would act (load1 > 36) or while it is throttled."""
    while True:
        thr = False
        try:
            for l in LOG.read_text().splitlines()[-400:]:
                if ' THROTTLE ' in l:
                    thr = True
                elif ' UNTHROTTLE ' in l:
                    thr = False
        except OSError:
            pass
        if os.getloadavg()[0] <= 36 and not thr:
            return
        time.sleep(15)


def settle_model():
    """F5 smoke-1 holds (plan not consumed): settle time = time after the closing command from which the end-effector
    speed STAYS < 1 cm/s until the release; binned by the speed at the closing command."""
    root = MPB / 'results/f5/smoke'
    R = {}
    for f in root.glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
    pts = []
    for (a, s), r in R.items():
        J = json.loads((root / a / 'tp' / f'tp_seed{s:03d}.json').read_text())
        if not J['handshakes']:
            continue
        sp = np.linalg.norm(np.load(r['trajectory'])['tcp_v'][:, :3], axis=1)
        for h in J['handshakes']:
            w = sp[h['row0']:h['row_release'] or len(sp)]
            j = next((k for k in range(len(w)) if (w[k:] < 0.01).all()), None)
            if j is not None:
                pts.append((float(w[0]), j * DT))
    return pts


BINS = [0, 0.01, 0.05, 0.10, 1e9]


def settle_of(v, M):
    b = np.digitize([v], BINS)[0]
    xs = [s for u, s in M if np.digitize([u], BINS)[0] == b]
    return float(np.median(xs)) if xs else float(np.median([s for _, s in M]))


def one(args):
    arm, seed, rec, f3, M = args
    wait_ok()
    root = ROOT[SRC[arm]]
    z = np.load(rec['trajectory'])
    S = np.load(root / arm / 'steps' / f's_seed{seed:03d}.npz')
    Q = np.load(root / arm / 'queries' / f'q_seed{seed:03d}.npz')
    cs = z['control_step'] - 1
    n = len(cs)
    first_row = {}
    for i, t in enumerate(cs):
        first_row.setdefault(int(t), i)
    row0 = lambda t: first_row.get(int(t))
    fL, fR = z['contact_f_L'], z['contact_f_R']
    sp = np.linalg.norm(z['tcp_v'][:, :3], axis=1)
    vz = z['tcp_v'][:, 2]
    zz = z['tcp_p'][:, 2]
    gap = z['grip_qpos'][:, 0] - z['grip_qpos'][:, 1]
    st_t = S['t'].astype(int)
    tix = {int(t): i for i, t in enumerate(st_t)}
    cl = [int(t) for t, c in zip(st_t, S['closing']) if c]
    op = [int(t) for t, o in zip(st_t, S['opening']) if o]
    qt, G = Q['t'].astype(int), Q['chunk'][:, :, 6]
    sg = f3.get('stable_grasp_row')
    sg = int(float(sg)) if sg not in (None, '', 'None') else None
    E = dict(arm=arm, seed=seed, success=int(rec['success']), stable_row=sg, n_close=len(cl), n_open=len(op))
    pads = (fL > 0) | (fR > 0)
    two = (fL > 0) & (fR > 0)
    fp = int(np.argmax(pads)) if pads.any() else None
    ft = int(np.argmax(two)) if two.any() else None
    E.update(first_pad_row=fp, first_two_row=ft)
    P, RO = [], []
    if cl:
        c0 = cl[0]
        vis = [j for j in range(len(qt)) if qt[j] <= c0 and (G[j] > 0).any()]
        j = vis[0] if vis else None
        E.update(first_close_t=c0, first_close_s=c0 * CT)
        if j is not None:
            k = int(np.argmax(G[j] > 0))
            E.update(pred_query_t=int(qt[j]), pred_query_s=qt[j] * CT, pred_chunk_index=k,
                     pred_exec_step_of_that_index=int(qt[j]) + k, lead_visible_steps=c0 - int(qt[j]),
                     executed_from_query_t=int(qt[S['qidx'][tix[c0]]]) if c0 in tix else None)
            r0 = row0(qt[j])
            E['lead_pred_to_pad_s'] = None if fp is None or r0 is None else (fp - r0) * DT
            E['pad_before_first_close'] = int(fp is not None and fp < row0(c0))
        rc = row0(c0)
        E['v_at_close_cm_s'] = 100 * float(sp[rc])
        E['settle_pred_s'] = settle_of(float(sp[rc]), M)
        E['v_at_first_pad_cm_s'] = None if fp is None else 100 * float(sp[fp])
        pa = np.flatnonzero(pads[rc:])                                      # beside: first pad contact after the first close
        E['v_at_first_pad_after_close_cm_s'] = None if not pa.size else 100 * float(sp[rc + pa[0]])
        E['first_pad_after_close_minus_close_s'] = None if not pa.size else pa[0] * DT
        if 'lead_visible_steps' in E:
            E['lead_ge_settle'] = int(E['lead_visible_steps'] * CT >= E['settle_pred_s'])
        if sg is not None:
            E['stable_s'] = sg * DT
        # item 3/4: reopens before the stable grasp (all reopens after the first close if there is none)
        end_t = int(cs[sg]) if sg is not None else 10 ** 9
        for to in op:
            if not (c0 < to <= end_t):
                continue
            tc = max(t for t in cl if t < to)
            qi = int(S['qidx'][tix[to]])
            tq = int(qt[qi])
            rq = row0(tq)
            gs = None if rq is None or row0(tq - 1) is None else 1e3 * (gap[rq] - gap[row0(tq - 1)]) / CT
            pre = [jj for jj in range(len(qt)) if qt[jj] < tc]
            pat = [jj for jj in pre if (G[jj] > 0).any() and (G[jj][int(np.argmax(G[jj] > 0)):] <= 0).any()]
            exact = []
            for jj in pre:
                g = G[jj]
                for kk in range(1, len(g)):
                    if g[kk] <= 0 < g[kk - 1] and int(qt[jj]) + kk == to:
                        exact.append(jj)
            w0, w1 = row0(tc), row0(to)
            cont = 'two-sided' if two[w0:w1].any() else ('one-finger' if pads[w0:w1].any() else 'no contact')
            RO.append(dict(arm=arm, seed=seed, grasped=int(sg is not None), reopen_t=to, window_close_t=tc,
                           query_t=tq, query_index=qi, chunk_index=to - tq, query_issued_before_window_close=int(tq < tc),
                           gap_at_query_mm=None if rq is None else 1e3 * float(gap[rq]),
                           gap_speed_at_query_mm_s=gs, steps_since_first_close=to - c0,
                           steps_since_window_close=to - tc, close_then_open_in_pre_close_chunk=int(bool(pat)),
                           exact_reopen_step_in_pre_close_chunk=int(bool(exact)), contact_before_reopen=cont))
    # item 2: the press (episode peak > 100 N, as F3)
    pk = float(f3['peak_N'])
    if pk > 100:
        e = np.load(root / arm / 'egg' / f'e_seed{seed:03d}.npz')
        carton = e['carton_N']
        p = int(f3['peak_row'])
        a = p
        while a > 0 and carton[a - 1] > 50:
            a -= 1
        tp_ = int(cs[p])
        rp = row0(tp_)
        ex = S['exe'][tix[tp_]] if tp_ in tix else None
        zc = None if ex is None or rp is None else float(zz[rp] + OSC * ex[2])
        err = None if zc is None else 1e3 * (zc - float(zz[p]))
        r50, r100 = float(f3['run_s_above_50']), float(f3['run_s_above_100'])
        v = 100 * float(vz[p])
        if abs(v) >= 1 and r100 < 0.05:
            kind = 'impact'
        elif abs(v) < 1 and err is not None and abs(err) >= 5 and r50 >= 0.1:
            kind = 'static push'
        else:
            kind = 'other'
        vis = [jj for jj in range(len(qt)) if row0(qt[jj]) is not None and row0(qt[jj]) < a and (G[jj] > 0).any()]
        pq = [jj for jj in range(len(qt)) if row0(qt[jj]) is not None and row0(qt[jj]) < a]
        last_has = bool(pq) and bool((G[pq[-1]] > 0).any())
        run0 = None
        if last_has:                                   # start of the uninterrupted run of close-predicting queries
            jj = pq[-1]
            while jj - 1 >= 0 and (G[jj - 1] > 0).any():
                jj -= 1
            run0 = jj
        P.append(dict(arm=arm, seed=seed, peak_N=pk, phase=f3['phase'], peak_row=p, onset_row_50N=a,
                      vz_cm_s=v, z_cmd_minus_actual_mm=err, run_above_50_s=r50, run_above_100_s=r100,
                      total_above_50_s=float(f3['total_s_above_50']), total_above_100_s=float(f3['total_s_above_100']),
                      kind=kind, close_visible_before_onset=int(bool(vis)),
                      close_visible_lead_s=None if not vis else (a - row0(qt[vis[0]])) * DT,
                      last_query_before_onset_predicts_close=int(last_has),
                      close_predicted_run_lead_s=None if run0 is None else (a - row0(qt[run0])) * DT,
                      close_executed_before_onset=int(bool(cl) and row0(cl[0]) is not None and row0(cl[0]) < a)))
    return E, P, RO


def recs(src):
    R = {}
    for f in sorted(ROOT[src].glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
    return R


def q(v, f='.2f'):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not v.size:
        return '-'
    a, b, c = np.percentile(v, [25, 50, 75])
    return f'{b:{f}} [{a:{f}}, {c:{f}}] (n {v.size})'


def write(name, rows):
    if not rows:
        return
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(OUT / name, 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)


def main():
    t0 = time.time()
    M = settle_model()
    F3 = {}
    for src, p in F3CSV.items():
        for r in csv.DictReader(open(p)):
            F3[(r['arm'], int(r['seed']))] = r
    jobs = []
    for src in ('f2', 'f4'):
        R = recs(src)
        jobs += [(a, s, R[(a, s)], F3[(a, s)], M) for (a, s) in sorted(R) if a in SRC and SRC[a] == src]
    with Pool(4) as pool:
        res = pool.map(one, jobs, chunksize=8)
    E = [r[0] for r in res]
    P = [x for r in res for x in r[1]]
    RO = [x for r in res for x in r[2]]
    OUT.mkdir(parents=True, exist_ok=True)
    write('timeline.csv', E); write('presses.csv', P); write('reopens.csv', RO)
    A = list(SRC)
    L = ['# JOB F6 - command audit (F2 + F4 logs; descriptive, no readings)', '',
         f'Episodes: {len(E)} (F2 600, F4 800). Definitions and FLAGS: results/f6/NOTES.md. Per-episode: '
         'results/f6/timeline.csv, presses.csv, reopens.csv. Times in s unless marked; control step = 0.05 s. '
         'Median [quartiles] (n).', '',
         '## 1. Timeline, episodes with a stable grasp', '',
         '| arm | n | first predicted (query t, s) | chunk index of the close | first close executed (s) | '
         'lead predicted -> executed (steps) | first pad contact (s) | first two-sided (s) | stable grasp (s) | '
         '**lead first predicted -> first pad contact (s)** | pad touched before the first close |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for a in A:
        X = [e for e in E if e['arm'] == a and e['stable_row'] is not None]
        L.append(f"| {a} | {len(X)} | {q([e.get('pred_query_s') for e in X])} | {q([e.get('pred_chunk_index') for e in X], '.0f')} | "
                 f"{q([e.get('first_close_s') for e in X])} | {q([e.get('lead_visible_steps') for e in X], '.0f')} | "
                 f"{q([None if e['first_pad_row'] is None else e['first_pad_row'] * DT for e in X])} | "
                 f"{q([None if e['first_two_row'] is None else e['first_two_row'] * DT for e in X])} | "
                 f"{q([e.get('stable_s') for e in X])} | **{q([e.get('lead_pred_to_pad_s') for e in X])}** | "
                 f"{sum(e.get('pad_before_first_close', 0) for e in X)} |")
    L += ['', '## 2. Presses above 100 N (episode peak, as F3)', '',
          'Classes (FLAG): **impact** = |vz| >= 1 cm/s at the peak and the run above 100 N < 0.05 s; **static push** = '
          '|vz| < 1 cm/s, |commanded - actual height| >= 5 mm and the run above 50 N >= 0.1 s; otherwise **other**. '
          'Commanded height = grip-site z at the start of the peak\'s control step + 0.05 m x executed z action.', '',
          '| arm | presses | impact / static push / other | vz at peak (cm/s) | commanded - actual z (mm) | run > 50 N | '
          'run > 100 N | close visible in a chunk before onset | lead of that first visible close (s) | '
          'close already executed before onset | last query before onset predicts a close | lead of that uninterrupted '
          'run of close-predicting queries (s) |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for a in A + ['ALL']:
        X = [p for p in P if a == 'ALL' or p['arm'] == a]
        c = Counter(p['kind'] for p in X)
        L.append(f"| {a} | {len(X)} | {c['impact']} / {c['static push']} / {c['other']} | {q([p['vz_cm_s'] for p in X])} | "
                 f"{q([p['z_cmd_minus_actual_mm'] for p in X])} | {q([p['run_above_50_s'] for p in X], '.3f')} | "
                 f"{q([p['run_above_100_s'] for p in X], '.3f')} | {sum(p['close_visible_before_onset'] for p in X)} | "
                 f"{q([p['close_visible_lead_s'] for p in X])} | {sum(p['close_executed_before_onset'] for p in X)} | "
                 f"{sum(p['last_query_before_onset_predicts_close'] for p in X)} | {q([p['close_predicted_run_lead_s'] for p in X], '.3f')} |")
    L += ['', 'By class (all arms):', '', '| class | n | phase counts | vz (cm/s) | z error (mm) | run > 50 N | '
          'close visible before onset |', '|---|---|---|---|---|---|---|']
    for k in ('impact', 'static push', 'other'):
        X = [p for p in P if p['kind'] == k]
        L.append(f"| {k} | {len(X)} | {dict(Counter(p['phase'] for p in X).most_common())} | {q([p['vz_cm_s'] for p in X])} | "
                 f"{q([p['z_cmd_minus_actual_mm'] for p in X])} | {q([p['run_above_50_s'] for p in X], '.3f')} | "
                 f"{sum(p['close_visible_before_onset'] for p in X)} |")
    L += ['', '## 3. Reopens before a stable grasp', '',
          'All OPENING COMMANDs after the first CLOSING COMMAND and at or before the stable-grasp step (all after the '
          'first close if the episode has no stable grasp).', '',
          '| arm | reopens (grasped eps / not) | chunk index | query issued before the window\'s close | gap at query (mm) | '
          'gap speed at query (mm/s) | steps since first close | steps since window close | close-then-open in a '
          'pre-close chunk | exact reopen step in a pre-close chunk |', '|---|---|---|---|---|---|---|---|---|---|']
    for a in A:
        X = [r for r in RO if r['arm'] == a]
        g = sum(r['grasped'] for r in X)
        L.append(f"| {a} | {len(X)} ({g} / {len(X) - g}) | {q([r['chunk_index'] for r in X], '.0f')} | "
                 f"{sum(r['query_issued_before_window_close'] for r in X)} | {q([r['gap_at_query_mm'] for r in X], '.1f')} | "
                 f"{q([r['gap_speed_at_query_mm_s'] for r in X], '.0f')} | {q([r['steps_since_first_close'] for r in X], '.0f')} | "
                 f"{q([r['steps_since_window_close'] for r in X], '.0f')} | {sum(r['close_then_open_in_pre_close_chunk'] for r in X)} | "
                 f"{sum(r['exact_reopen_step_in_pre_close_chunk'] for r in X)} |")
    L += ['', '## 4. What the fingers had touched before each reopen (pads, within the closing window)', '',
          '| arm | reopens | no contact | one finger only | two-sided |', '|---|---|---|---|---|']
    for a in ['REC', 'FC3', 'FC2', 'TP46']:
        X = [r for r in RO if r['arm'] == a]
        c = Counter(r['contact_before_reopen'] for r in X)
        n = len(X) or 1
        L.append(f"| {a} | {len(X)} | {c['no contact']} ({c['no contact'] / n:.2f}) | {c['one-finger']} ({c['one-finger'] / n:.2f}) | "
                 f"{c['two-sided']} ({c['two-sided'] / n:.2f}) |")
    L += ['', '## 5. Could the arm be stopped before the fingers start?', '',
          f'Settling model: F5 smoke-1 holds ({len(M)}; arm action zeroed, plan not consumed). Settle = time from the '
          'closing command until the end-effector speed STAYS < 1 cm/s. Median per bin of the speed at the command: ' +
          '; '.join(f"{100 * BINS[i]:.0f}-{100 * BINS[i + 1]:.0f} cm/s: "
                    f"{np.median([s for u, s in M if BINS[i] <= u < BINS[i + 1]]):.3f} s (n {sum(BINS[i] <= u < BINS[i + 1] for u, _ in M)})"
                    if any(BINS[i] <= u < BINS[i + 1] for u, _ in M) else f'{100 * BINS[i]:.0f}+ cm/s: none'
                    for i in range(len(BINS) - 1)) + '.', '',
          '| arm | episodes with a close | speed at first close (cm/s) | predicted settle (s) | speed at first pad contact '
          '(cm/s) | speed at first pad contact AFTER the first close (cm/s) | first close -> that contact (s) | '
          'close first visible, steps before execution | lead >= settle |', '|---|---|---|---|---|---|---|---|---|']
    for a in A + ['ALL']:
        X = [e for e in E if (a == 'ALL' or e['arm'] == a) and e.get('first_close_t') is not None]
        Y = [e for e in X if 'lead_ge_settle' in e]
        L.append(f"| {a} | {len(X)} | {q([e['v_at_close_cm_s'] for e in X])} | {q([e['settle_pred_s'] for e in X], '.3f')} | "
                 f"{q([e['v_at_first_pad_cm_s'] for e in X])} | {q([e.get('v_at_first_pad_after_close_cm_s') for e in X])} | "
                 f"{q([e.get('first_pad_after_close_minus_close_s') for e in X], '.3f')} | {q([e.get('lead_visible_steps') for e in X], '.0f')} | "
                 f"{sum(e['lead_ge_settle'] for e in Y)}/{len(Y)} |")
    L += ['', f'Wall {time.time() - t0:.0f} s, Pool(4), nice 19.']
    L = [x.replace('10-100000000000 cm/s', '10+ cm/s') for x in L]
    (OUT / 'REPORT.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
