"""M25-G Part 1 table (CPU, read-only): results/m25g/p1/w*.jsonl -> per variant the share of the 20 states that hold at
each level, the least holding force (least level with >= 18 of 20), and beside it the egg's damage force from the scorer
(F2 REC grasps with a bracketed threshold: raw_threshold and threshold (coupled), median [min, max] of lower and upper).
Window: open = least holding force < raw lower 10th percentile; closed = no level holds 18/20, or least holding force >=
raw upper median; narrow = otherwise."""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb')
sys_path = str(MPB / 'tools/m25g'); import sys; sys.path.insert(0, sys_path)
from window_map import VARIANTS, LEVELS
R = [json.loads(l) for f in sorted((MPB / 'results/m25g/p1').glob('w*.jsonl')) for l in open(f)]
H = defaultdict(dict)
for r in R:
    H[(r['variant'])][(r['seed'], r['level_N'])] = r
S = sorted({r['seed'] for r in R})
G = [g for e in json.load(open(MPB / 'results/f2/assessment/REC/summary.json'))['episodes'] for g in e.get('grasp_results', [])]
def br(key):
    T = [g[key] for g in G if g.get(key) and g[key].get('kind') == 'bracketed']
    lo, up = np.array([t['lower'] for t in T]), np.array([t['upper'] for t in T])
    return lo, up, len(T)
rl, ru, rn = br('raw_threshold'); cl, cu, cn = br('threshold')
dmg = (f"raw {np.median(rl):.2f}–{np.median(ru):.2f} N (lower min {rl.min():.2f}, 10th pct {np.percentile(rl, 10):.2f}; upper max {ru.max():.2f}; n {rn}); "
       f"coupled {np.median(cl):.2f}–{np.median(cu):.2f} N (lower min {cl.min():.2f}; n {cn})")
print('Nominal (from the scene):', json.dumps(R[0]['nominal']))
print(f'States: {len(S)} (seeds {S}); records {len(R)} (expected {len(S) * len(VARIANTS) * len(LEVELS)})')
print('Egg damage force from the scorer (F2 REC grasps, bracketed, per finger):', dmg)
print()
print('| variant | mass × | pad friction × | ' + ' | '.join(f'{L:g} N' for L in LEVELS) + ' | least holding force (>= 18/20) | damage force, raw bracket (median) | damage force, coupled bracket (median) | window |')
print('|---|---|---|' + '---|' * len(LEVELS) + '---|---|---|---|')
for v, km, kf in VARIANTS:
    n = [sum(H[v][(s, L)]['holds'] for s in S if (s, L) in H[v]) for L in LEVELS]
    m = [sum((s, L) in H[v] for s in S) for L in LEVELS]
    lh = next((L for L, k in zip(LEVELS, n) if k >= 18), None)
    later_drop = lh is not None and any(k < 18 for L, k in zip(LEVELS, n) if L > lh)
    win = 'closed' if lh is None or lh >= np.median(ru) else ('open' if lh < np.percentile(rl, 10) else 'narrow')
    print(f"| {v} | {km} | {kf} | " + ' | '.join(f'{k}/{mm}' for k, mm in zip(n, m)) +
          f" | {('%g N' % lh) if lh else 'none ≤ 20 N'}{' (a higher level holds < 18)' if later_drop else ''} | {np.median(rl):.2f}–{np.median(ru):.2f} N | {np.median(cl):.2f}–{np.median(cu):.2f} N | {win} |")
print()
dist = defaultdict(list)
for r in R:
    dist[r['variant']].append(r['egg_moved_by_open_mm'])
print('Egg moved by the opening (per state, mm), median [max]:', {v: (round(float(np.median(x)), 1), round(float(np.max(x)), 1)) for v, x in dist.items()})
nh = [r for r in R if r['variant'] == 'm1_f1' and not r['holds']]
print('Normal egg, failed trials:', [(r['seed'], r['level_N'], round(r['egg_mid_dist_mm'], 1), round(r['egg_rise_mm'], 1), round(r['gap_closed_mm'], 1)) for r in nh][:40])
# Diagnostic beside the registered reading (NOT the brief's criterion): lifted = the egg rose >= 90 mm (hand rises 100 mm)
print()
print('DIAGNOSTIC (not the registered criterion): lifted = egg rose >= 90 mm with the 100 mm hand lift, at the end of the 1 s hold')
print('| variant | ' + ' | '.join(f'{L:g} N' for L in LEVELS) + ' | least level lifting >= 18/20 | egg–pad-midpoint distance of lifted eggs, mm: median [max] |')
print('|---|' + '---|' * len(LEVELS) + '---|---|')
for v, km, kf in VARIANTS:
    n = [sum(H[v][(s, L)]['egg_rise_mm'] >= 90 for s in S if (s, L) in H[v]) for L in LEVELS]
    lh = next((L for L, k in zip(LEVELS, n) if k >= 18), None)
    dd = [H[v][(s, L)]['egg_mid_dist_mm'] for s in S for L in LEVELS if (s, L) in H[v] and H[v][(s, L)]['egg_rise_mm'] >= 90]
    print(f"| {v} | " + ' | '.join(f'{k}/20' for k in n) + f" | {('%g N' % lh) if lh else 'none ≤ 20 N'} | {np.median(dd):.1f} [{np.max(dd):.1f}] |" if dd else f"| {v} | " + ' | '.join(f'{k}/20' for k in n) + " | none ≤ 20 N | – |")
