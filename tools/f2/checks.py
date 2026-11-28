"""JOB F2 checks P-1, P-2, K-1, K-2 (definitions and operational forms: results/f2/NOTES.md items 8, 12) and the
per-control-step print around each grasp (Stage 2).
usage: envs/libero/bin/python tools/f2/checks.py smoke|full [--grasp-print]
Writes results/f2/<stage>/checks/{checks.json, checks.md, per_episode.csv, grasp_print.txt}.
K-2a free closing (deviation D2, NOTES.md): finger k counts only at substeps where finger k's bodies touch no body
(egg/f2 finger1_any_N / finger2_any_N == 0); the first, pads-vs-egg-only reading is printed beside it.
Substep rows of launcher step t are the recorder rows with control_step == t + 1 (robosuite increments
task.timestep before the substep loop); asserted per episode.
"""
import csv, json, sys
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
from pocg2_proxy_table import per_episode as proxy  # noqa: E402

ARMS = ['REC', 'REC-b', 'W40', 'HOLD', 'FC3', 'FC3W']
TOL, SUB, W = 1e-6, 25, 100


def records(root):
    R = {}
    for f in sorted(root.glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r     # last record wins (none expected twice)
    return R


def load(root, arm, seed, rec):
    z = dict(np.load(rec['trajectory']))
    s = dict(np.load(root / arm / 'steps' / f's_seed{seed:03d}.npz'))
    t = s['t']
    cs = z['control_step']
    assert cs[0] >= 1 and set(np.unique(cs)) <= set((t + 1).tolist()), f'{arm} {seed}: control_step mapping'
    return z, s


def pose_diff(a, b):
    n = min(len(a['obj_p']), len(b['obj_p']))
    dp = np.abs(a['obj_p'][:n] - b['obj_p'][:n]).max(axis=1)
    dq = np.abs(a['obj_q'][:n] - b['obj_q'][:n]).max(axis=1)
    bad = np.flatnonzero((dp >= TOL) | (dq >= TOL))
    return n, len(a['obj_p']), len(b['obj_p']), float(dp.max(initial=0)), float(dq.max(initial=0)), \
        (int(bad[0]) if bad.size else None)


def first_divergence(za, sa, zb, sb):
    """First control step where the policy action (chunk row) differs vs first substep where the egg differs."""
    n = min(len(sa['t']), len(sb['t']))
    dpol = np.flatnonzero(np.abs(sa['pol'][:n] - sb['pol'][:n]).max(axis=1) > 0)
    m = min(len(za['obj_p']), len(zb['obj_p']))
    keys = ['obj_p', 'obj_q', 'grip_qpos', 'tcp_p']
    dsim = np.flatnonzero(np.any([np.abs(za[k][:m] - zb[k][:m]).reshape(m, -1).max(axis=1) > 0 for k in keys], axis=0))
    t_pol = int(sa['t'][dpol[0]]) if dpol.size else None
    t_sim = int(za['control_step'][dsim[0]] - 1) if dsim.size else None
    return t_pol, t_sim, (int(dsim[0]) if dsim.size else None)


def pair_check(root, R, a, b, seed):
    ra, rb = R.get((a, seed)), R.get((b, seed))
    if ra is None or rb is None:
        return dict(seed=seed, pair=f'{a}~{b}', evaluable=False)
    za, sa = load(root, a, seed, ra)
    zb, sb = load(root, b, seed, rb)
    n, la, lb, dp, dq, bad = pose_diff(za, zb)
    ga, gb = proxy(ra['trajectory'])['grasp'], proxy(rb['trajectory'])['grasp']
    ok = la == lb and bad is None and ra['success'] == rb['success'] and ga == gb \
        and np.array_equal(za['grasped'], zb['grasped'])
    t_pol, t_sim, sub = first_divergence(za, sa, zb, sb)
    return dict(seed=seed, pair=f'{a}~{b}', evaluable=True, pass_=bool(ok), rows=(la, lb), max_dpos_m=dp, max_dquat=dq,
                first_bad_row=bad, success=(ra['success'], rb['success']), grasp=(ga, gb),
                first_policy_action_diff_t=t_pol, first_sim_diff_t=t_sim, first_sim_diff_row=sub)


def windows(z, s):
    """[(close_t, stop_t or None, open_t or None)] from the step log (stopped_now marks FINGERS STOPPED)."""
    out, cur = [], None
    for i, t in enumerate(s['t']):
        if s['closing'][i]:
            cur = [int(t), None, None]; out.append(cur)
        if cur is not None and s['stopped_now'][i] and cur[1] is None:
            cur[1] = int(t)
        if s['opening'][i] and cur is not None:
            cur[2] = int(t); cur = None
    return out


def row_of(z, t, end=False):
    idx = np.flatnonzero(z['control_step'] == t + 1)
    return None if not idx.size else int(idx[-1] + 1 if end else idx[0])


def k1(root, R, seeds):
    vals = []
    for seed in seeds:
        r = R.get(('HOLD', seed))
        if r is None or not proxy(r['trajectory'])['grasp']:
            continue
        z, s = load(root, 'HOLD', seed, r)
        fm = np.minimum(z['contact_f_L'], z['contact_f_R'])
        per = []
        for c, st, op in windows(z, s):
            if st is None or c < r['fork_t']:
                continue
            a = row_of(z, st, end=True) + 250
            b = row_of(z, op) if op is not None else len(fm)
            if b is not None and b > a:
                per.append(float(np.median(fm[a:b])))
        if per:
            vals.append(dict(seed=seed, median_squeeze_N=float(np.median(per)), windows=len(per)))
    med = float(np.median([v['median_squeeze_N'] for v in vals])) if vals else None
    return dict(episodes=vals, median_N=med, evaluable=bool(vals), pass_=(med is not None and med <= 4.0))


def k2(root, R, seeds, arm):
    sp, sp_pad, held = [], [], []
    for seed in seeds:
        r = R.get((arm, seed))
        if r is None:
            continue
        z, s = load(root, arm, seed, r)
        q, v, cmd = z['grip_qpos'], z['grip_qvel'], z['grip_cmd']
        free_pad = (z['contact_f_L'] == 0) & (z['contact_f_R'] == 0)      # first reading (D2): pads vs egg only
        e = np.load(root / arm / 'egg' / f'e_seed{seed:03d}.npz')
        assert np.array_equal(e['row'], np.arange(len(q))), f'{arm} {seed}: egg rows'
        free_k = [e['finger1_any_N'] == 0, e['finger2_any_N'] == 0]       # D2: finger k touches no body at all
        for c, st, op in windows(z, s):
            if c < r['fork_t']:
                continue
            a = row_of(z, c)
            b = row_of(z, op) if op is not None else len(q)
            if a is None or b is None:
                continue
            for k, sign in ((0, -1.0), (1, 1.0)):       # finger 1 closes toward -, finger 2 toward +
                gap = sign * (cmd[a:b, k] - q[a:b, k])  # how far the target lies past the finger, closing direction
                m = free_k[k][a:b] & (gap > 0.005)
                sp += np.abs(v[a:b, k][m]).tolist()
                m0 = free_pad[a:b] & (gap > 0.005)
                sp_pad += np.abs(v[a:b, k][m0]).tolist()
        p = proxy(r['trajectory'])
        if p['grasp']:
            held.append(dict(seed=seed, held_squeeze_N=p['windowed_max_N']))
    med = float(np.median(sp)) if sp else None
    ok_a = med is not None and abs(med - 0.020) <= 0.15 * 0.020
    ok_b = (all(h['held_squeeze_N'] <= 3.5 for h in held)) if held else None
    return dict(arm=arm, free_closing_substeps=len(sp), median_speed_mps=med,
                pad_only_reading=dict(substeps=len(sp_pad), median_speed_mps=float(np.median(sp_pad)) if sp_pad else None), pass_speed=ok_a, grasps=held,
                pass_squeeze=ok_b, pass_=bool(ok_a and (ok_b is not False)), squeeze_evaluable=bool(held))


def grasp_print(root, R, seeds, out):
    L = []
    for seed in seeds:
        for arm in ['PARENT'] + ARMS:
            r = R.get((arm, seed))
            if r is None:
                continue
            z, s = load(root, arm, seed, r)
            fm = np.minimum(z['contact_f_L'], z['contact_f_R'])
            on = np.flatnonzero(np.convolve(fm > 0, np.ones(W, int), 'valid') == W)
            if not on.size:
                L.append(f'## seed {seed} {arm}: no GRASP (success={r["success"]}, steps={r["steps"]})'); continue
            g0 = int(z['control_step'][on[0]] - 1)
            cl = [c for c, _, _ in windows(z, s) if c <= g0]
            t_a = (cl[-1] if cl else g0) - 3
            L.append(f'## seed {seed} {arm}: first GRASP onset step {g0} (success={r["success"]}, steps={r["steps"]})')
            L.append('t | raw a | sent a | target1 target2 (mm) | q1 q2 (mm) | fL max fR max (N) | squeeze max (N) | '
                     'pd_force1 pd_force2 (N) | stopped | hold | wait')
            idx = {int(t): i for i, t in enumerate(s['t'])}
            for t in range(max(t_a, 0), min(g0 + 25, int(s['t'][-1]) + 1)):
                i = idx[t]
                rows = np.flatnonzero(z['control_step'] == t + 1)
                fl, fr = z['contact_f_L'][rows].max(), z['contact_f_R'][rows].max()
                pdf = z['pd_force'][rows[-1]]
                L.append(f"{t} | {s['raw'][i]:+.3f} | {s['sent'][i]:+.3f} | {1e3 * s['ctrl'][i][0]:6.2f} "
                         f"{1e3 * s['ctrl'][i][1]:6.2f} | {1e3 * s['fq'][i][0]:6.2f} {1e3 * s['fq'][i][1]:6.2f} | "
                         f"{fl:6.2f} {fr:6.2f} | {fm[rows].max():6.2f} | {pdf[0]:+6.2f} {pdf[1]:+6.2f} | "
                         f"{int(s['stopped'][i])}{'*' if s['stopped_now'][i] else ''} | {int(s['hold'][i])} | "
                         f"{int(s['wait'][i])}")
            L.append('')
    out.write_text('\n'.join(L) + '\n')
    return L


def main(stage, gp):
    root = MPB / 'results/f2' / stage
    R = records(root)
    seeds = sorted({s for (_, s) in R})
    out = root / 'checks'
    out.mkdir(exist_ok=True)
    res = dict(P1=[pair_check(root, R, 'PARENT', 'PARENT2', s) for s in seeds],
               P2=[pair_check(root, R, 'PARENT', 'REC', s) for s in seeds if ('REC', s) in R],
               K1=k1(root, R, seeds), K2=[k2(root, R, seeds, a) for a in ('FC3', 'FC3W')])
    (out / 'checks.json').write_text(json.dumps(res, indent=1, default=str))
    with open(out / 'per_episode.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['arm', 'seed', 'success', 'steps', 'queries', 'fork_t', 'fork_q', 'first_close_t', 'grasp',
                    'windowed_max_N', 'peak_one_sided_N', 'wall_s', 'trajectory'])
        for (arm, seed), r in sorted(R.items(), key=lambda x: (x[0][1], x[0][0])):
            p = proxy(r['trajectory'])
            w.writerow([arm, seed, int(r['success']), r['steps'], r['queries'], r['fork_t'], r['fork_q'],
                        r['first_close_t'], p['grasp'], f"{p['windowed_max_N']:.3f}", f"{p['peak_one_sided_N']:.3f}",
                        r['wall_s'], r['trajectory']])
    print(json.dumps(res, indent=1, default=str))
    if gp:
        print('\n'.join(grasp_print(root, R, seeds, out / 'grasp_print.txt')))


if __name__ == '__main__':
    main(sys.argv[1], '--grasp-print' in sys.argv)
