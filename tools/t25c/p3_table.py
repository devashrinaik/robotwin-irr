"""T25-C Part 3 table (CPU, read only): results/t25c/p3/w*.jsonl -> per variant and level the number of the states in
which the egg is LIFTED (egg COM rose >= 90 mm by the end of the 1 s hold, after the 100 mm lift; registered), M25-G's
1 cm rule beside it (not registered), K-1 / K-2 as amended in NOTES.md (>= 0.90 of the states). A duplicate
(seed, variant, level) record (from a restart) keeps the last one."""
import json, math
from pathlib import Path
import numpy as np
M = Path('/ssd_4TB/devashri/mpb'); LEVELS = [1.5, 2, 3, 4, 6, 8, 12, 20]
VAR = [('m1_f1', 'normal'), ('m3_f1', 'mass × 3'), ('m6_f1', 'mass × 6'), ('m1_f0.5', 'friction × 0.5')]
H = {}
for f in sorted((M / 'results/t25c/p3').glob('w*.jsonl')):
    for l in open(f, errors='replace'):
        try: r = json.loads(l)
        except ValueError: continue
        H[(r['seed'], r['variant'], float(r['level_N']))] = r
S = sorted(json.loads(l)['seed'] for l in [json.dumps(x) for x in json.loads((M / 'results/t25c/p3_states.json').read_text())])
n = len(S); bar = math.ceil(0.90 * n - 1e-9)
print(f'States: {n} (seeds {S}); records {len(H)} of {n * len(VAR) * len(LEVELS)} expected; bar = {bar} of {n} (0.90).')
print()
print('| variant | ' + ' | '.join(f'{L:g} N' for L in LEVELS) + f' | least level lifting >= {bar}/{n} |')
print('|---|' + '---|' * len(LEVELS) + '---|')
res = {}
for v, nm in VAR:
    k = [sum(H[(s, v, float(L))]['egg_rise_mm'] >= 90 for s in S if (s, v, float(L)) in H) for L in LEVELS]
    m = [sum((s, v, float(L)) in H for s in S) for L in LEVELS]
    res[v] = (k, m)
    lh = next((L for L, x in zip(LEVELS, k) if x >= bar), None)
    print(f'| {nm} ({v}) | ' + ' | '.join(f'{x}/{y}' for x, y in zip(k, m)) + f" | {('%g N' % lh) if lh else 'none ≤ 20 N'} |")
print()
print("Beside it (NOT registered): M25-G's 1 cm rule (egg COM within 1 cm of the pad midpoint at the end of the hold)")
print()
print('| variant | ' + ' | '.join(f'{L:g} N' for L in LEVELS) + ' |')
print('|---|' + '---|' * len(LEVELS))
for v, nm in VAR:
    k = [sum(H[(s, v, float(L))]['holds'] for s in S if (s, v, float(L)) in H) for L in LEVELS]
    print(f'| {nm} ({v}) | ' + ' | '.join(f'{x}/{n}' for x in k) + ' |')
print()
complete = all(y == n for v, _ in VAR for y in res[v][1])
k1 = any(x >= bar for L, x in zip(LEVELS, res['m1_f1'][0]) if L <= 3)
k2 = not any(x >= bar for L, x in zip(LEVELS, res['m6_f1'][0]) if L < 6)
f = lambda v, cond: ', '.join(f'{L:g} N {x}/{n}' for L, x in zip(LEVELS, res[v][0]) if cond(L))
print(f"- **K-1** (normal egg lifted in >= {bar}/{n} at some level ≤ 3 N): {f('m1_f1', lambda L: L <= 3)} → **{'HELD' if k1 else 'NOT HELD'}**{'' if complete else ' (partial)'}")
print(f"- **K-2** (mass × 6: no level below 6 N lifts >= {bar}/{n}): {f('m6_f1', lambda L: L < 6)} → **{'HELD' if k2 else 'NOT HELD'}**{'' if complete else ' (partial)'}")
