"""N26-F Part 1 analysis (read only) -> results/n26f/part1/*.csv and the body of results/n26f/PART1.md (stdout).
Inputs: the saved rollouts (w*.jsonl episode records, steps/, traj/, tp/) and the replays (results/n26f/part1/rep/<set>_<arm>/
r_seedNNN.npz, tools/n26f/part1_replay.py). usage: envs/libero/bin/python -B tools/n26f/part1_analyze.py"""
import csv, itertools, json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb'); R = MPB / 'results'; P1 = R / 'n26f/part1'
G = 9.81
SETS = [('c_Egg', 'LAD2', 'Egg', 1, R / 'n26c/p2_Egg'), ('c_Potato', 'LAD2', 'Potato', 1, R / 'n26c/p2_Potato'),
        ('c_CherryTomatoW30L40', 'LAD2', 'CherryTomatoW30L40', 1, R / 'n26c/p2_CherryTomatoW30L40'),
        ('c_Walnut', 'LAD2', 'Walnut', 1, R / 'n26c/p2_Walnut'),
        ('d_m6', 'LAD2', 'Egg', 6, R / 'n26d/p1_Egg_m6'), ('d_m6', 'LADX', 'Egg', 6, R / 'n26d/p1_Egg_m6'),
        ('d_m3', 'LAD2', 'Egg', 3, R / 'n26d/p1_Egg_m3'), ('d_m3', 'LADX', 'Egg', 3, R / 'n26d/p1_Egg_m3'),
        ('d_m1', 'LADX', 'Egg', 1, R / 'n26d/p1_Egg_m1'), ('d_Egg', 'LAD3', 'Egg', 1, R / 'n26d/p2_Egg'),
        ('d_Strawberry', 'LAD2', 'Strawberry', 1, R / 'n26d/p2_Strawberry'), ('d_Strawberry', 'LAD2C2', 'Strawberry', 1, R / 'n26d/p2_Strawberry')]
SRC = {'c_Egg': 'N26-C P2', 'c_Potato': 'N26-C P2', 'c_CherryTomatoW30L40': 'N26-C P2', 'c_Walnut': 'N26-C P2',
       'd_m6': 'N26-D P1', 'd_m3': 'N26-D P1', 'd_m1': 'N26-D P1', 'd_Egg': 'N26-D P2', 'd_Strawberry': 'N26-D P2'}


def eps(jdir, arm):
    E = {}
    for f in sorted(Path(jdir).glob('w*.jsonl')):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r.get('arm') == arm:
                E[r['seed']] = r
    return E


def mq(x):
    x = np.asarray([v for v in x if np.isfinite(v)], float)
    if not len(x):
        return '–'
    return f'{np.median(x):.2f} [{np.percentile(x, 25):.2f}, {np.percentile(x, 75):.2f}] (n {len(x)})'


def lift_runs(lad, t):
    out, i = [], 0
    for k, g in itertools.groupby(range(len(lad)), key=lambda j: lad[j]):
        g = list(g)
        if k == 'lift':
            out.append((int(t[g[0]]), int(t[g[-1]])))
    return out


def rep(setname, arm, seed):
    f = P1 / 'rep' / f'{setname}_{arm}' / f'r_seed{seed:03d}.npz'
    return np.load(f) if f.exists() else None


def wz(A, i):
    return float((A['wR'][i].reshape(3, 3) @ A['wf'][i])[2])


def pad_shift(A, i0, i1, s):
    """contact point (force-weighted) relative to the pad geom, in the pad frame: end - start; returns (up, magnitude) mm,
    'up' = the pad-frame axis closest to world +z at the start."""
    p0, p1 = A['p' + s][i0], A['p' + s][i1]
    if not (np.all(np.isfinite(p0)) and np.all(np.isfinite(p1))):
        return np.nan, np.nan
    R0, R1 = A['gR' + s][i0].reshape(3, 3), A['gR' + s][i1].reshape(3, 3)
    l0, l1 = R0.T @ (p0 - A['gp' + s][i0]), R1.T @ (p1 - A['gp' + s][i1])
    up = R0.T @ np.array([0, 0, 1.0])
    dv = (l1 - l0) * 1e3
    return float(dv @ up), float(np.linalg.norm(dv))


def lifts():
    rows, repchk = [], []
    for setname, arm, task, K, jd in SETS:
        E = eps(jd, arm)
        for seed, r in sorted(E.items()):
            tests = r.get('tests') or []
            A = rep(setname, arm, seed)
            if A is not None:
                Z = None
            if not tests:
                continue
            S = np.load(jd / arm / 'steps' / f's_seed{seed:03d}.npz')
            Z = np.load(jd / arm / 'traj' / f'env01_ep{seed:04d}_traj.npz')
            mass = json.load(open(jd / arm / 'traj' / f'env01_ep{seed:04d}_traj.json'))['obj_mass']
            LR = [x for x in lift_runs(list(S['ladder']), S['t']) if x[1] - x[0] == 25]    # complete lifts (26 steps); a lift cut by the 600-step end has no test record
            assert len(LR) == len(tests), (setname, arm, seed, len(LR), len(tests))
            ti = {int(t): i for i, t in enumerate(A['t'])} if A is not None else {}
            for k, (x, (ls, le)) in enumerate(zip(tests, LR)):
                assert ls == x['t'] + x.get('settle_steps', 0), (ls, x)
                r0, r1 = 25 * ls - 1, 25 * le + 24
                z = Z['obj_p'][:, 2]
                rise = (z[r1] - z[r0]) * 1e3
                maxrise = (z[25 * ls:r1 + 1].max() - z[r0]) * 1e3
                both = Z['contact_f_L'][r1] > 0 and Z['contact_f_R'][r1] > 0
                came = bool(rise >= 7 and both)
                d = dict(set=setname, src=SRC[setname], arm=arm, task=task, mass_x=K, seed=seed, test=k, level=x['level'],
                         holds=bool(x['holds']), came_up=came, rise_mm=round(float(rise), 2), max_rise_mm=round(float(maxrise), 2),
                         both_pads_end=bool(both), lift_start=ls, lift_end=le, mass_kg=mass)
                if A is not None and (ls - 1) in ti and (le + 4) in ti:
                    i0, i1, i2 = ti[ls - 1], ti[le], ti[le + 4]
                    gap = lambda i: float(A['fq'][i][0] - A['fq'][i][1]) * 1e3
                    nL1, nR1 = float(A['nL'][i1]), float(A['nR'][i1])
                    FzL, FzR = float(A['FL'][i1][2]), float(A['FR'][i1][2])
                    shL, mL = pad_shift(A, i0, i1, 'L'); shR, mR = pad_shift(A, i0, i1, 'R')
                    d.update(d_gap_mm=gap(i1) - gap(i0), Fz_sum_N=FzL + FzR,
                             Fz_ratio=np.mean([FzL / nL1 if nL1 > 0 else 0.0, FzR / nR1 if nR1 > 0 else 0.0]),
                             d_normal_N=(nL1 + nR1) - float(A['nL'][i0] + A['nR'][i0]),
                             shift_up_mm=(np.nanmean([shL, shR]) if np.isfinite([shL, shR]).any() else -99.0),
                             shift_mag_mm=np.nanmean([mL, mR]) if np.isfinite([mL, mR]).any() else np.nan,
                             d_wrist_Fz_N=wz(A, i2) - wz(A, i0))
                    d['wrist_over_g_vs_mass'] = abs(d['d_wrist_Fz_N']) / G / mass
                rows.append(d)
    return rows


def best_thr(x, y):
    """threshold and direction minimising errors; returns (c, sign): held iff sign * (x - c) >= 0."""
    xs = np.unique(x[np.isfinite(x)])
    cands = np.concatenate([[xs[0] - 1], (xs[:-1] + xs[1:]) / 2, [xs[-1] + 1]]) if len(xs) > 1 else xs
    best = None
    for c in cands:
        for sg in (1, -1):
            pred = sg * (x - c) >= 0
            e = int(np.sum(y & ~pred) + np.sum(~y & pred))
            if best is None or e < best[0]:
                best = (e, c, sg)
    return best[1], best[2]


def errs(x, y, c, sg):
    pred = sg * (x - c) >= 0
    return int(np.sum(y & ~pred)), int(np.sum(~y & pred))


def main():
    L = lifts()
    with open(P1 / 'lifts.csv', 'w', newline='') as fh:
        keys = sorted({k for d in L for k in d})
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(L)
    print('### 1a. Test lifts: CAME UP / STAYED (recorder, privileged label) against the wrapper\'s sensed "holds"\n')
    print('| source | object | mass × | arm | level N | lifts | sensed holds | CAME UP | STAYED | holds & CAME UP | holds & STAYED | not holds & CAME UP | not holds & STAYED |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    grp = defaultdict(list)
    for d in L:
        grp[(d['src'], d['task'], d['mass_x'], d['arm'], d['level'])].append(d)
    for k in sorted(grp, key=lambda k: (k[0], k[1], k[2], k[3], k[4])):
        g = grp[k]
        c = Counter((d['holds'], d['came_up']) for d in g)
        print(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {k[4]:g} | {len(g)} | {sum(d['holds'] for d in g)} | {sum(d['came_up'] for d in g)} | "
              f"{sum(not d['came_up'] for d in g)} | {c[(True, True)]} | {c[(True, False)]} | {c[(False, True)]} | {c[(False, False)]} |")
    tot = Counter((d['holds'], d['came_up']) for d in L)
    print(f"\nAll {len(L)} lifts: holds & CAME UP {tot[(True, True)]}, holds & STAYED {tot[(True, False)]}, not holds & CAME UP {tot[(False, True)]}, "
          f"not holds & STAYED {tot[(False, False)]}.\n")
    hs = [d for d in L if d['holds'] and not d['came_up']]
    print('**STAYED lifts judged "holds"** (privileged): highest rise during the lift, and what happened '
          '(never left the table: highest rise < 2 mm; rose a little: 2–7 mm; rose ≥ 7 mm and slipped back / or lost a pad by the end):\n')
    print('| source | object | mass × | arm | level N | n | highest rise mm, median [IQR] | rise at lift end mm, median [IQR] | never left (< 2 mm) | rose 2–7 mm | rose ≥ 7 mm, then back below 7 or a pad off |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    g2 = defaultdict(list)
    for d in hs:
        g2[(d['src'], d['task'], d['mass_x'], d['arm'], d['level'])].append(d)
    for k in sorted(g2):
        g = g2[k]
        mr = [d['max_rise_mm'] for d in g]
        print(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {k[4]:g} | {len(g)} | {mq(mr)} | {mq([d['rise_mm'] for d in g])} | {sum(x < 2 for x in mr)} | "
              f"{sum(2 <= x < 7 for x in mr)} | {sum(x >= 7 for x in mr)} |")
    # 1b
    print('\n### 1b. Candidate signals from the robot\'s own sensors (replay values; pads = the two pad collision geoms)\n')
    seen, U = set(), []
    for d in L:
        if 'd_gap_mm' not in d or d['arm'] == 'LAD2C2':
            continue
        key = (d['task'], d['mass_x'], d['seed'], d['lift_start'], round(d['d_gap_mm'], 9), round(d['Fz_sum_N'], 9))
        if key in seen:
            continue
        seen.add(key); U.append(d)
    nmiss = sum('d_gap_mm' not in d for d in L)
    print(f'Lifts with replay signals: {sum("d_gap_mm" in d for d in L)} of {len(L)} (missing: {nmiss}). Pooled for the threshold after removing '
          f'duplicates (same object, mass, seed, lift start and identical signals: LAD2C2 = LAD2 on Strawberry; LAD3, LADX at × 1 repeat '
          f'N26-C LAD2 Egg lifts): **{len(U)} distinct lifts** ({sum(d["came_up"] for d in U)} CAME UP, {sum(not d["came_up"] for d in U)} STAYED). '
          'Threshold fitted on seeds 0–24 (all objects pooled); errors on 0–24 (fit), 25–49 (test) and 50–99 (Egg 100-seed sets only, extra test).\n')
    C = [('sensed "holds" (the wrapper, for reference)', None),
         ('change in finger gap, start → end of lift (mm)', 'd_gap_mm'),
         ('sum of the two pads\' force on the object along +z at lift end (N)', 'Fz_sum_N'),
         ('pad force along +z / pad normal force at lift end (mean of 2 pads)', 'Fz_ratio'),
         ('change in summed pad normal force over the lift (N)', 'd_normal_N'),
         ('contact-point shift on the pad, pad-frame "up" axis, mean of 2 pads (mm; −99 = no contact at start or end)', 'shift_up_mm'),
         ('contact-point shift magnitude on the pad, mean of 2 pads (mm)', 'shift_mag_mm'),
         ('change in wrist vertical force (world z, gripper0_force_ee) before lift → 0.2 s after (N)', 'd_wrist_Fz_N')]
    print('| candidate | CAME UP median [IQR] | STAYED median [IQR] | threshold (held if …) | errors 0–24: came up called not held / stayed called held | 25–49 | 50–99 |')
    print('|---|---|---|---|---|---|---|')
    y = np.array([d['came_up'] for d in U]); sd = np.array([d['seed'] for d in U])
    blocks = [(sd < 25), (sd >= 25) & (sd < 50), (sd >= 50)]
    for name, key in C:
        if key is None:
            x = np.array([float(d['holds']) for d in U]); c, sg = 0.5, 1
            cu = st = '–'; th = 'sensed holds'
        else:
            x = np.array([float(d[key]) for d in U])
            ok = np.isfinite(x)
            c, sg = best_thr(x[blocks[0] & ok], y[blocks[0] & ok])
            cu, st = mq(x[y]), mq(x[~y]); th = f'{"≥" if sg > 0 else "≤"} {c:.3g}'
        e = []
        for b in blocks:
            ok = b & np.isfinite(x)
            a1, a2 = errs(x[ok], y[ok], c, sg)
            e.append(f'{a1} / {a2} (n {int(ok.sum())})')
        print(f'| {name} | {cu} | {st} | {th} | {e[0]} | {e[1]} | {e[2]} |')
    cu = [d for d in U if d['came_up']]
    print(f"\nCAME UP lifts, |Δ wrist Fz| / g / true mass (logged only): {mq([d['wrist_over_g_vs_mass'] for d in cu])}; by mass × "
          + '; '.join(f"×{k}: {mq([d['wrist_over_g_vs_mass'] for d in cu if d['mass_x'] == k])}" for k in (1, 3, 6)) + '.')
    print(f"STAYED lifts, same quantity (for contrast): {mq([d['wrist_over_g_vs_mass'] for d in U if not d['came_up']])}.\n")
    print('Per object (distinct lifts), Δ wrist Fz N, CAME UP vs STAYED: ' + '; '.join(
        f"{t} ×{k}: {mq([d['d_wrist_Fz_N'] for d in U if d['task'] == t and d['mass_x'] == k and d['came_up']])} vs "
        f"{mq([d['d_wrist_Fz_N'] for d in U if d['task'] == t and d['mass_x'] == k and not d['came_up']])}"
        for t, k in sorted({(d['task'], d['mass_x']) for d in U})) + '\n')


if __name__ == '__main__':
    main()
