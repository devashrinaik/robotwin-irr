"""N25-C Part 1: is this launch's FC3 the same as F2's FC3, seed by seed? Compares every array in the recorder npz
(results/n25c/p1/FC3/traj vs results/f2/full/FC3/traj) and the steps npz, exactly (np.array_equal, NaN-aware).
usage: envs/libero/bin/python -I tools/n25c/fc3_same.py -> prints per-seed result + summary; writes results/n25c/p1/fc3_same.csv"""
import csv, sys
from pathlib import Path
import numpy as np
A, B = Path('/ssd_4TB/devashri/mpb/results/n25c/p1/FC3'), Path('/ssd_4TB/devashri/mpb/results/f2/full/FC3')
rows = []
for s in range(100):
    fa, fb = A / 'traj' / f'env01_ep{s:04d}_traj.npz', B / 'traj' / f'env01_ep{s:04d}_traj.npz'
    if not fa.exists():
        rows.append(dict(seed=s, same='missing', diff_keys='')); continue
    za, zb = np.load(fa), np.load(fb)
    bad = sorted(set(za.files) ^ set(zb.files))
    for k in set(za.files) & set(zb.files):
        a, b = za[k], zb[k]
        if a.shape != b.shape or not np.array_equal(a, b, equal_nan=a.dtype.kind == 'f'):
            bad.append(k)
    sa, sb = np.load(A / 'steps' / f's_seed{s:03d}.npz'), np.load(B / 'steps' / f's_seed{s:03d}.npz')
    for k in set(sa.files) & set(sb.files):
        if sa[k].shape != sb[k].shape or not np.array_equal(sa[k], sb[k]):
            bad.append('steps:' + k)
    rows.append(dict(seed=s, same=int(not bad), diff_keys=';'.join(sorted(bad))))
with open(A.parent / 'fc3_same.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
n = sum(r['same'] == 1 for r in rows); m = sum(r['same'] == 'missing' for r in rows)
print(f'identical {n}, different {100 - n - m}, missing {m}')
for r in rows:
    if r['same'] == 0: print(r)
