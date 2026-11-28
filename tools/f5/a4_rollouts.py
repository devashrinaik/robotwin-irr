"""JOB F5 AMENDMENT 4 item 2: from the rollouts alone (CPU, <= 3 processes, nice 19; waits while load1 > 36).
Reads results/f5/full (w*.jsonl, w*p.jsonl, <arm>/{steps,tp,traj}), results/f2/full (FC3), results/f4/full (TP46). Writes
results/f5/a4/{A4_ROLLOUTS.md, episodes.csv, switches.csv}.

Operational forms (recorded in results/f5/NOTES.md):
  closing commands   = steps with closing == 1 in steps/s_seedXXX.npz (whole episode; after the fork beside).
  holds / latches    = entries of tp_seedXXX.json 'handshakes' (count, sum of 'steps'); RCM+PAUSE: its one pause of P steps.
  limit              = episode steps >= 600 (every failed episode in every arm reaches it).
  failed episode -> ran out of time if, at the last row, the egg is held (contact_f_L > 0 and contact_f_R > 0) AND the
                    egg moved >= 2 cm net over the last 2 s (40 control steps = 1000 rows); otherwise derailed
                    (sub-split: held but not moving / not held).
  derail-only success = success OR ran out of time (only derailments count as failures).
  c. switch gap used = G of the episode (tp json); true contact gap = gap (q1 - q2) at the first row with two-sided
     contact at or after the closing command that opened the window of the episode's FIRST switch, up to the next
     opening command; switch after contact = switch row > that row. Closings begun inside G (latched at once) listed.
Bootstrap: 10000 resamples of the 100 seeds (numpy seed 20261123), percentile 95% interval of the paired difference.
"""
import csv, json, os, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
F5, OUT = MPB / 'results/f5/full', MPB / 'results/f5/a4'
SRC = {'FC3': MPB / 'results/f2/full', 'TP46': MPB / 'results/f4/full'}
ARMS = ['RC1', 'RCM', 'RC5X', 'RCM+LATCH', 'RCM+PAUSE', 'RCM+HS', 'RCM+HS2', 'FC2+LATCH']
LIMIT, LAST, MOVE = 600, 1000, 0.02


def recs(root, pat):
    R = {}
    for f in sorted(root.glob(pat)):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
    return R


def wait_ok():
    while os.getloadavg()[0] > 36:
        time.sleep(30)


def one(job):
    arm, seed, r, root = job
    wait_ok()
    root = Path(root)
    s = np.load(root / arm / 'steps' / f's_seed{seed:03d}.npz')
    z = np.load(r['trajectory'])
    fL, fR, op = z['contact_f_L'], z['contact_f_R'], z['obj_p']
    held = bool(fL[-1] > 0 and fR[-1] > 0)
    mv = float(np.linalg.norm(op[-1] - op[max(0, len(op) - 1 - LAST)]))
    cl = s['closing'].astype(bool)
    after = s['t'] >= r['fork_t']
    o = dict(arm=arm, seed=seed, success=int(bool(r['success'])), steps=int(r['steps']),
             at_limit=int(r['steps'] >= LIMIT), closings=int(cl.sum()), closings_after_fork=int((cl & after).sum()),
             held_at_end=int(held), egg_moved_last2s_cm=round(100 * mv, 2), egg_z_end=round(float(op[-1, 2]), 4),
             n_holds=0, hold_steps=0, hold_kind='', outcome='success')
    if not o['success']:
        o['outcome'] = 'ran_out_of_time' if held and mv >= MOVE else ('derailed_held_still' if held else 'derailed_not_held')
    o['ss_derail'] = int(o['outcome'] in ('success', 'ran_out_of_time'))
    tp = root / arm / 'tp' / f'tp_seed{seed:03d}.json'
    sw = None
    if tp.exists():
        J = json.loads(tp.read_text())
        if isinstance(J, list):                                    # F4 TP format: the switch list only
            J = dict(G=None, switches=J, handshakes=[])
        H = J.get('handshakes', [])
        o.update(n_holds=len(H), hold_steps=int(sum(h['steps'] for h in H)),
                 hold_kind=','.join(sorted({h.get('kind', 'hs') for h in H})))
        if J.get('pause'):
            o.update(n_holds=1, hold_steps=int(J['pause']['P']), hold_kind='pause')
        if arm in ('RC1', 'RC5X') and J['switches']:
            e = J['switches'][0]
            cs = z['control_step'] - 1
            gap = z['grip_qpos'][:, 0] - z['grip_qpos'][:, 1]
            ct = [int(t) for t, c in zip(s['t'], s['closing']) if c and int(t) <= e['t']]
            ot = [int(t) for t, c in zip(s['t'], s['opening']) if c and ct and int(t) > ct[-1]]
            row0 = lambda t: int(np.flatnonzero(cs >= t)[0]) if (cs >= t).any() else len(cs)
            a = row0(ct[-1]) if ct else 0
            b = row0(ot[0]) if ot else len(cs)
            m = np.flatnonzero((fL[a:b] > 0) & (fR[a:b] > 0))
            ts = None if not m.size else a + int(m[0])
            sw = dict(arm=arm, seed=seed, success=o['success'], G_mm=round(1e3 * J['G'], 2), inside=int(e['inside']),
                      switch_gap_mm=round(1e3 * e['gap'], 2), switch_row=e['row'],
                      two_sided_row=ts, true_gap_mm=None if ts is None else round(1e3 * float(gap[ts]), 2),
                      G_minus_true_mm=None if ts is None else round(1e3 * (J['G'] - float(gap[ts])), 2),
                      switch_after_contact=None if ts is None else int(e['row'] > ts))
    return o, sw


def boot(x, y, idx):
    d = x - y
    lo, hi = np.percentile(d[idx].mean(1), [2.5, 97.5])
    return d.mean(), lo, hi, int(((x == 1) & (y == 0)).sum()), int(((x == 0) & (y == 1)).sum())


def q(v):
    v = np.asarray([x for x in v if x is not None], float)
    if not v.size:
        return 'n 0'
    p = np.percentile(v, [0, 25, 50, 75, 100])
    return f'n {v.size}; median {p[2]:.2f} [{p[1]:.2f}, {p[3]:.2f}]; range [{p[0]:.2f}, {p[4]:.2f}]'


def main():
    R = {**recs(F5, 'w*.jsonl'), **recs(F5, 'w*p.jsonl')}
    jobs = [(a, s, R[(a, s)], str(F5)) for a in ARMS for s in range(100)]
    for a, root in SRC.items():
        RR = recs(root, 'w*.jsonl')
        jobs += [(a, s, RR[(a, s)], str(root)) for s in range(100)]
    with Pool(3) as p:
        res = p.map(one, jobs, chunksize=4)
    E = {(o['arm'], o['seed']): o for o, _ in res}
    SW = [w for _, w in res if w]
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (('episodes.csv', [o for o, _ in res]), ('switches.csv', SW)):
        with open(OUT / name, 'w', newline='') as fh:
            w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    rng = np.random.default_rng(20261123)
    idx = rng.integers(0, 100, size=(10000, 100))
    pairs = [(a, b) for a in ('RC1', 'RCM', 'RC5X') for b in ('TP46', 'FC3')] + \
            [(a, 'RCM') for a in ('RCM+LATCH', 'RCM+PAUSE', 'RCM+HS', 'RCM+HS2')]
    L = ['# F5 Amendment 4 item 2 - from the rollouts alone', '',
         'Generated by tools/f5/a4_rollouts.py (operational forms in its docstring and in results/f5/NOTES.md). '
         'Per episode: results/f5/a4/episodes.csv; switches: results/f5/a4/switches.csv.', '']
    for title, key in (('a. Paired success on the same 100 seeds', 'success'),
                       ('b2. The same pairs counting only derailments as failures (success OR ran out of time)', 'ss_derail')):
        L += [f'## {title}', '', '95% paired bootstrap; A only = A succeeds and B does not; B only = the reverse.', '',
              '| A | B | A | B | difference | 95% bootstrap | A only | B only |', '|---|---|---|---|---|---|---|---|']
        for a, b in pairs:
            x = np.array([E[(a, s)][key] for s in range(100)]); y = np.array([E[(b, s)][key] for s in range(100)])
            d, lo, hi, ao, bo = boot(x, y, idx)
            L.append(f'| {a} | {b} | {x.sum()} | {y.sum()} | {d:+.2f} | [{lo:+.2f}, {hi:+.2f}] | {ao} | {bo} |')
        L.append('')
    L += ['## b. Per arm (100 episodes each)', '',
          '| arm | success | closing commands / episode, median [IQR] (mean) | after fork, median (mean) | '
          'holds or latches / episode, mean (episodes with >= 1) | steps in them / episode, mean (total) | '
          'reach 600-step limit | failed: ran out of time / derailed (held, still / not held) |',
          '|---|---|---|---|---|---|---|---|']
    for a in ARMS + ['FC3', 'TP46']:
        X = [E[(a, s)] for s in range(100)]
        c = np.array([x['closings'] for x in X]); ca = np.array([x['closings_after_fork'] for x in X])
        h = np.array([x['n_holds'] for x in X]); hs = np.array([x['hold_steps'] for x in X])
        oc = Counter(x['outcome'] for x in X)
        L.append(f"| {a} | {sum(x['success'] for x in X)} | {np.median(c):.0f} [{np.percentile(c, 25):.0f}, "
                 f"{np.percentile(c, 75):.0f}] ({c.mean():.2f}) | {np.median(ca):.0f} ({ca.mean():.2f}) | "
                 f"{h.mean():.2f} ({(h > 0).sum()}) | {hs.mean():.1f} ({hs.sum()}) | "
                 f"{sum(x['at_limit'] for x in X)}/100 | {oc['ran_out_of_time']} / "
                 f"{oc['derailed_held_still'] + oc['derailed_not_held']} ({oc['derailed_held_still']} / {oc['derailed_not_held']}) |")
    L += ['', 'Egg net movement over the last 2 s of failed episodes that were held at the limit (cm): ' +
          '; '.join(f"{a} {q([E[(a, s)]['egg_moved_last2s_cm'] for s in range(100) if E[(a, s)]['outcome'] != 'success' and E[(a, s)]['held_at_end']])}"
                    for a in ARMS + ['FC3', 'TP46']), '']
    L += ['## c. RC1 and RC5X - switch gap used vs the true two-sided contact gap (first switch of each episode)', '',
          '| arm | episodes with a switch | closing begun inside G | with two-sided contact in that window | '
          'G used (mm) | true contact gap (mm) | G - true (mm) | abs(G - true) median | switch after contact |',
          '|---|---|---|---|---|---|---|---|---|']
    for a in ('RC1', 'RC5X'):
        W = [w for w in SW if w['arm'] == a]
        T = [w for w in W if w['true_gap_mm'] is not None]
        aft = sum(w['switch_after_contact'] for w in T)
        L.append(f"| {a} | {len(W)} | {sum(w['inside'] for w in W)} | {len(T)} | {q([w['G_mm'] for w in W])} | "
                 f"{q([w['true_gap_mm'] for w in T])} | {q([w['G_minus_true_mm'] for w in T])} | "
                 f"{np.median([abs(w['G_minus_true_mm']) for w in T]):.2f} | {aft}/{len(T)} |")
        for w in T:
            if w['switch_after_contact']:
                L.append(f"|  | seed {w['seed']} (switch after contact) | inside {w['inside']} | success {w['success']} | "
                         f"G {w['G_mm']} | true {w['true_gap_mm']} | {w['G_minus_true_mm']:+.2f} | | |")
    L.append('')
    (OUT / 'A4_ROLLOUTS.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
