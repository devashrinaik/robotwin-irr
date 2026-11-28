"""JOB F2 REPORT item 4, paired columns against REC (same noise seeds) and REC-b (fresh seeds), from the saved rows
results/f2/full/tables/per_episode.csv (rollout_tables.py output). No new runs. Unit = PARENT; Wilson 95 %.
usage: python3 tools/f2/item4_pairs.py   -> writes results/f2/full/tables/item4_pairs.md
"""
import csv, math
from pathlib import Path
T = Path('/ssd_4TB/devashri/mpb/results/f2/full/tables')
Z = 1.959964
def fr(k, n):
    if not n: return '0/0'
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return f'{k}/{n} = {p:.3f} [{max(0, c - h):.3f}, {min(1, c + h):.3f}]'
S = {(r['arm'], int(r['seed'])): int(r['success']) for r in csv.DictReader(open(T / 'per_episode.csv'))}
seeds = sorted({s for _, s in S})
L = ['# Item 4, paired columns (unit = PARENT, n = %d)' % len(seeds), '',
     '| arm | SR | fails where REC succeeds | succeeds where REC fails | fails where REC-b succeeds | succeeds where REC-b fails |',
     '|---|---|---|---|---|---|']
for a in ['PARENT', 'REC', 'REC-b', 'W40', 'HOLD', 'FC3', 'FC3W']:
    cols = [fr(sum(S[(a, s)] for s in seeds), len(seeds))]
    for ref in ('REC', 'REC-b'):
        ok = [s for s in seeds if S[(ref, s)]]; bad = [s for s in seeds if not S[(ref, s)]]
        cols += [fr(sum(not S[(a, s)] for s in ok), len(ok)), fr(sum(S[(a, s)] for s in bad), len(bad))]
    L.append(f'| {a} | ' + ' | '.join(cols) + ' |')
(T / 'item4_pairs.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
