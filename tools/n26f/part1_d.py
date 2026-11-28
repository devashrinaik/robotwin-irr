"""N26-F Part 1d (read only; saved episode records + replays): gentle closes that ended without two-pad contact.
LAD2 (N26-C p2_Egg, 100 seeds): every ladder attempt with width_how 'rest_without_two_pad_contact' (step a, 3 N, arm still).
OFF3 (T25-D p1_Egg, same 100 F2 fork points): the first close after the offset move (3 N, arm still).
At the last step of the close (state after it, replay): finger gap; finger speed (mean of the two fingers, |dq| over that step /
0.05 s); which pads sense contact (any contact on the pad geom except the other pad = the wrapper's pad_any); privileged signed
distance pad geom - egg geom (mj_geomDistance; < 0 = penetration, capped at 50 mm); how far the egg COM moved from the state
before the close's first step. Classes, in this order: FINGERS STILL CLOSING (speed > 10 % of the free-closing speed at 1.5 N,
results/n26f/part1/freeclose.json); PUSHED (egg moved > 3 mm); EGG NOT BETWEEN THE PADS (egg COM's projection on the pad1->pad2
line outside the segment, or its distance from that line > the egg's half-width 22.8 mm = half the median two-pad width at
step a, 45.5 mm); OTHER. usage: envs/libero/bin/python -B tools/n26f/part1_d.py"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from part1_analyze import eps, mq  # noqa: E402
R = Path('/ssd_4TB/devashri/mpb/results'); P1 = R / 'n26f/part1'
FC = json.load(open(P1 / 'freeclose.json'))
V15 = FC['1.5']['max_speed_mm_s']; THR = 0.1 * V15
EGG_R = 22.8


def feat(A, t_first, t_last):
    ti = {int(t): i for i, t in enumerate(A['t'])}
    if t_last not in ti or (t_first - 1) not in ti or (t_last - 1) not in ti:
        return None
    i, j, k = ti[t_last], ti[t_last - 1], ti[t_first - 1]
    gap = float(A['fq'][i][0] - A['fq'][i][1]) * 1e3
    sp = float(np.abs(A['fq'][i] - A['fq'][j]).mean()) / 0.05 * 1e3
    mv = float(np.linalg.norm(A['com'][i] - A['com'][k])) * 1e3
    pL, pR, c = A['gpL'][i], A['gpR'][i], A['com'][i]
    L = np.linalg.norm(pR - pL); u = (pR - pL) / L; s = float((c - pL) @ u); h = float(np.linalg.norm(c - pL - s * u)) * 1e3
    between = 0 < s < L and h <= EGG_R
    off = c - pL - s * u; dz = float(off[2]) * 1e3; dh = float(np.linalg.norm(off[:2])) * 1e3   # vertical / horizontal parts of the off-line vector
    cls = ('FINGERS STILL CLOSING' if sp > THR else 'PUSHED' if mv > 3 else 'EGG NOT BETWEEN THE PADS' if not between else 'OTHER')
    return dict(gap_mm=gap, speed_mm_s=sp, sensed=('both' if A['aL'][i] > 0 and A['aR'][i] > 0 else 'pad 1 only' if A['aL'][i] > 0
                                               else 'pad 2 only' if A['aR'][i] > 0 else 'none'),
                dL_mm=float(A['dL'][i]) * 1e3, dR_mm=float(A['dR'][i]) * 1e3, moved_mm=mv, off_axis_mm=h, along_frac=s / L, between=bool(between), off_z_mm=dz, off_h_mm=dh, cls=cls)


def rep(name, seed):
    f = P1 / 'rep' / name / f'r_seed{seed:03d}.npz'
    return np.load(f) if f.exists() else None


def table(title, F, extra=''):
    print(f'**{title}** — {len(F)} closes{extra}\n')
    print('| class | n | gap mm | finger speed mm/s | sensed contact (both / pad 1 only / pad 2 only / none) | pad 1 – egg distance mm | pad 2 – egg distance mm | egg moved mm | egg COM off the pad-to-pad line mm |')
    print('|---|---|---|---|---|---|---|---|---|')
    for c in ('FINGERS STILL CLOSING', 'PUSHED', 'EGG NOT BETWEEN THE PADS', 'OTHER'):
        g = [f for f in F if f['cls'] == c]
        sc = Counter(f['sensed'] for f in g)
        print(f"| {c} | {len(g)} | {mq([f['gap_mm'] for f in g])} | {mq([f['speed_mm_s'] for f in g])} | {sc['both']} / {sc['pad 1 only']} / {sc['pad 2 only']} / {sc['none']} | "
              f"{mq([f['dL_mm'] for f in g])} | {mq([f['dR_mm'] for f in g])} | {mq([f['moved_mm'] for f in g])} | {mq([f['off_axis_mm'] for f in g])} |")
    nb = [f for f in F if not f['between']]
    print(f"Regardless of the order: egg NOT between the pads (COM rule) in {len(nb)} of {len(F)}; finger gap < 10 mm (closed on nothing) in "
          f"{sum(f['gap_mm'] < 10 for f in F)} (of which egg not between: {sum(f['gap_mm'] < 10 and not f['between'] for f in F)}); egg moved > 3 mm in "
          f"{sum(f['moved_mm'] > 3 for f in F)}; speed > {THR:.2f} mm/s in {sum(f['speed_mm_s'] > THR for f in F)}, of which with gap ≥ 10 mm: "
          f"{sum(f['speed_mm_s'] > THR and f['gap_mm'] >= 10 for f in F)}. Egg COM off the pad-to-pad line, split: vertical (COM minus line, + = above) "
          f"{mq([f['off_z_mm'] for f in F])}, horizontal {mq([f['off_h_mm'] for f in F])}; gap < 10 mm: vertical {mq([f['off_z_mm'] for f in F if f['gap_mm'] < 10])}, "
          f"horizontal {mq([f['off_h_mm'] for f in F if f['gap_mm'] < 10])}; gap ≥ 10 mm: vertical {mq([f['off_z_mm'] for f in F if f['gap_mm'] >= 10])}, "
          f"horizontal {mq([f['off_h_mm'] for f in F if f['gap_mm'] >= 10])}.\n")
    print()


def main():
    print('### 1d. Gentle closes that ended without two-pad contact (Egg)\n')
    print(f'Free-closing finger speed (Egg scene, nothing between the pads, arm still, gripper +1): **{V15:.2f} mm/s per finger at a 1.5 N cap** '
          f'({FC["3.0"]["max_speed_mm_s"]:.2f} mm/s at 3 N, the cap of the gentle close itself). Threshold for FINGERS STILL CLOSING: 10 % of the 1.5 N '
          f'value = {THR:.2f} mm/s (mean of the two fingers over the last step). For reference, the wrappers\' rest rule stops a close when both fingers moved '
          '< 0.1 mm in a step (2 mm/s). Classes applied in the order of the table.\n')
    F, miss = [], 0
    for seed, r in sorted(eps(R / 'n26c/p2_Egg', 'LAD2').items()):
        A = rep('c_Egg_LAD2', seed)
        for a in r['ladder']['attempts']:
            if a.get('width_how') != 'rest_without_two_pad_contact':
                continue
            f = feat(A, a['t_close3_end'] - a['close3_steps'], a['t_close3_end'] - 1) if A is not None else None
            if f is None:
                miss += 1; continue
            f.update(seed=seed, n=a['n'], close_steps=a['close3_steps']); F.append(f)
    table('LAD2, step a (3 N) closes without two-pad contact', F, f' (of 141 in the records; without replay data: {miss})')
    per = Counter(f['seed'] for f in F)
    print(f'Episodes: {len(per)}; closes per episode {dict(Counter(per.values()))}. Close length (steps): {mq([f["close_steps"] for f in F])}. '
          f'First attempt of the episode (n = 0): {sum(f["n"] == 0 for f in F)}; later attempts: {sum(f["n"] > 0 for f in F)}.\n')
    G, two, miss2 = [], 0, 0
    for seed, r in sorted(eps(R / 't25d/p1_Egg', 'OFF3').items()):
        ev = [e for e in r.get('events', []) if e.get('close_steps') is not None]
        if not ev:
            continue
        e = ev[0]
        A = rep('t_Egg_OFF3', seed)
        f = feat(A, e['t_close'], e['t_close'] + e['close_steps'] - 1) if A is not None else None
        if f is None:
            miss2 += 1; continue
        both = e['pads'][0] > 0 and e['pads'][1] > 0
        two += both
        f.update(seed=seed, two_pad=both, close_steps=e['close_steps'], rested=e.get('close_rested')); G.append(f)
    print(f'OFF3 first close (3 N, after the offset move), same 100 seeds: {len(G)} closes with replay data (missing {miss2}); ended with two-pad contact '
          f'(wrapper\'s sensed pads at the end) in {two}; without in {len(G) - two}.\n')
    table('OFF3 first close, those WITHOUT two-pad contact', [g for g in G if not g['two_pad']])
    table('OFF3 first close, all (same classes, for comparison)', G)
    json.dump(dict(lad2=F, off3=G), open(P1 / 'closes.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
