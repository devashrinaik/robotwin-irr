"""M25-G Part 2 table (CPU, read-only). Arms on F2's 100 seeds: REC, FC3 (results/f2/full), TP46 (results/f4/full),
RCM (results/f5/full; the 5-seed rerun was identical), LADDER (results/m25g/p2). Per arm: success, stable grasps
(tools/m25c/stage.py: a 100-row two-pad run), reopen commands (policy opening commands at or after the fork step, from
steps/s_seedNNN.npz). LADDER: holding level, margin, test lifts, time in the ladder, refusals, width found, and what a
real gripper sensed in the test lifts (gap and pad forces at the end of each lift). Paired success LADDER - RCM with a
paired bootstrap 95 % interval (10,000, default_rng(0)); L-1 and L-3. -> stdout, results/m25g/p2_episodes.csv"""
import csv, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/m25c'))
import stage
ARMS = [('REC', MPB / 'results/f2/full/REC'), ('FC3', MPB / 'results/f2/full/FC3'), ('TP46', MPB / 'results/f4/full/TP46'),
        ('RCM', MPB / 'results/f5/full/RCM'), ('LADDER', MPB / 'results/m25g/p2/LADDER')]
LAD = {}
for f in (MPB / 'results/m25g/p2').glob('w*.jsonl'):
    for l in open(f):
        r = json.loads(l)
        if r.get('kind') == 'episode':
            LAD[r['seed']] = r
FORK = {s: LAD[s]['fork_t'] for s in LAD}
rows = []
for a, d in ARMS:
    for s in range(100):
        z = d / 'traj' / f'env01_ep{s:04d}_traj.npz'
        st = stage.analyze(z)
        S = np.load(d / 'steps' / f's_seed{s:03d}.npz')
        ft = FORK[s]
        reo = int(S['opening'][S['t'] >= ft].sum())
        row = dict(arm=a, seed=s, success=st['success'], stable=st['stable'], reopens=reo)
        if a == 'LADDER':
            r = LAD[s]; L = r['ladder']; T = r['tests']
            hl = next((x['level'] for x in T if x['holds']), None)
            row.update(refused=int(r['refused']), hold_level=hl, margin=L['margin'], tests=len(T),
                       ladder_steps=(L['t_end'] - L['t_start']) if L['t_end'] else '', width_mm=(L['width'] * 1e3 if L['width'] else ''),
                       width_how=L['width_how'], G_mm=(r['G'] * 1e3 if r['G'] else ''))
        rows.append(row)
with open(MPB / 'results/m25g/p2_episodes.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for r in rows for k in r}, key=lambda k: list(rows[-1]).index(k) if k in rows[-1] else 99)); w.writeheader(); w.writerows(rows)
by = {a: {r['seed']: r for r in rows if r['arm'] == a} for a, _ in ARMS}
print('| arm | episodes | success | stable grasps | reopen commands (total; episodes with >= 1) | refused |')
print('|---|---|---|---|---|---|')
for a, _ in ARMS:
    R = list(by[a].values())
    print(f"| {a} | {len(R)} | {sum(r['success'] for r in R)} | {sum(r['stable'] for r in R)} | {sum(r['reopens'] for r in R)}; {sum(r['reopens'] > 0 for r in R)} | "
          f"{sum(r.get('refused', 0) for r in R) if a == 'LADDER' else ''} |")
L = list(by['LADDER'].values())
print()
print('LADDER (privileged test-lift check):')
print('- width at step a:', dict(Counter(r['width_how'] for r in L)))
print('- holding level:', dict(sorted(Counter(str(r['hold_level']) for r in L).items())), '| margin cap:', dict(sorted(Counter(str(r['margin']) for r in L).items())))
print('- test lifts per episode:', dict(sorted(Counter(r['tests'] for r in L).items())))
ls = [r['ladder_steps'] for r in L if r['ladder_steps'] != '']
print(f'- extra time (steps in the ladder x 0.05 s): median {np.median(ls) * .05:.2f} s, IQR [{np.percentile(ls, 25) * .05:.2f}, {np.percentile(ls, 75) * .05:.2f}], max {max(ls) * .05:.2f} s (n {len(ls)}); '
      f'held: median {np.median([r["ladder_steps"] for r in L if r["margin"]]) * .05:.2f} s; refused: median {np.median([r["ladder_steps"] for r in L if r["refused"]]) * .05:.2f} s')
held = [r for r in L if r['margin']]
print(f'- held episodes: {len(held)}; success among them {sum(r["success"] for r in held)}; refused {sum(r["refused"] for r in L)}; success among refused {sum(r["success"] for r in L if r["refused"])}')
print(f'- width (two-pad contact) median {np.median([r["width_mm"] for r in L if r["width_mm"] != ""]):.1f} mm (n {sum(r["width_mm"] != "" for r in L)})')
sens = []
for s, r in LAD.items():
    J = json.loads((MPB / f'results/m25g/p2/LADDER/tp/tp_seed{s:03d}.json').read_text())
    for x in J['ladder']['tests']:
        g, fl, fr = x['sensed'][-1]; g0 = x['sensed'][0][0]
        sens.append((x['holds'], g, fl, fr, g - g0))
for h in (True, False):
    S = [x for x in sens if x[0] == h]
    if S:
        A = np.array([x[1:] for x in S])
        print(f'- sensed at the end of {"holding" if h else "failed"} test lifts (n {len(S)}): gap median {np.median(A[:, 0]):.1f} mm; '
              f'pad forces median {np.median(A[:, 1]):.2f} / {np.median(A[:, 2]):.2f} N; both pads > 0 in {int(((A[:, 1] > 0) & (A[:, 2] > 0)).sum())}; gap change in the lift median {np.median(A[:, 3]):+.2f} mm')
d = np.array([by['LADDER'][s]['success'] - by['RCM'][s]['success'] for s in range(100)])
bs = np.random.default_rng(0).choice(d, (10000, 100)).mean(axis=1)
sl, sr = sum(by['LADDER'][s]['success'] for s in range(100)), sum(by['RCM'][s]['success'] for s in range(100))
print()
print(f'| LADDER - RCM, success | {sl} vs {sr} | {d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] | LADDER only {int((d > 0).sum())}, RCM only {int((d < 0).sum())} |')
print(f'- **L-1** (LADDER success >= RCM - 5 = {sr - 5}): {sl} -> **{"HELD" if sl >= sr - 5 else "NOT HELD"}**')
nref = sum(r['refused'] for r in L)
print(f'- **L-3** (REFUSED <= 5 of 100): {nref} -> **{"HELD" if nref <= 5 else "NOT HELD"}**')
print('- **L-2**: pending the scorer (LADDER is scored after M25-E scoring ends).')
