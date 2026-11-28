"""M25-C: are two arm folders array-identical, seed by seed? (= tools/n25c/fc3_same.py generalised)
Compares every array of the recorder npz (traj/env01_epNNNN_traj.npz) and of steps/s_seedNNN.npz, exactly (NaN-aware).
usage: envs/libero/bin/python -I tools/m25c/same.py DIR_A DIR_B SEEDS(0,1,..) OUT_CSV ; exit 0 iff all present and identical"""
import csv, sys
from pathlib import Path
import numpy as np
A, B, seeds, out = Path(sys.argv[1]), Path(sys.argv[2]), [int(x) for x in sys.argv[3].split(',')], Path(sys.argv[4])
rows = []
for s in seeds:
    fa, fb = A / 'traj' / f'env01_ep{s:04d}_traj.npz', B / 'traj' / f'env01_ep{s:04d}_traj.npz'
    if not fa.exists() or not fb.exists():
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
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
n = sum(r['same'] == 1 for r in rows); m = sum(r['same'] == 'missing' for r in rows)
print(f'{A} vs {B}: identical {n}, different {len(rows) - n - m}, missing {m}')
for r in rows:
    if r['same'] != 1: print(r)
sys.exit(0 if n == len(rows) else 1)
