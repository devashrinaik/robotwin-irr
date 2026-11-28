"""N26-F Part 2b: do two server launches give identical actions? Compares, for the given seeds, every queried action chunk
(queries/q_seedNNN.npz 'chunk', and 'noise_seed', 'noise_sha') of two REC folders, exactly; also the executed actions
(steps 'exe'). exit 0 iff identical. usage: envs/libero/bin/python -B tools/n26f/same_chunks.py DIR_A DIR_B SEEDS"""
import sys
from pathlib import Path
import numpy as np
A, B, seeds = Path(sys.argv[1]), Path(sys.argv[2]), [int(x) for x in sys.argv[3].split(',')]
ok = True
for s in seeds:
    qa, qb = np.load(A / 'queries' / f'q_seed{s:03d}.npz', allow_pickle=True), np.load(B / 'queries' / f'q_seed{s:03d}.npz', allow_pickle=True)
    ca, cb = qa['chunk'], qb['chunk']
    n = min(len(ca), len(cb))
    same_q = [bool(np.array_equal(ca[i], cb[i])) for i in range(n)]
    first = same_q.index(False) if False in same_q else None
    md = max((float(np.abs(np.asarray(ca[i]) - np.asarray(cb[i])).max()) for i in range(n)), default=0.0)
    sa, sb = np.load(A / 'steps' / f's_seed{s:03d}.npz'), np.load(B / 'steps' / f's_seed{s:03d}.npz')
    ex = sa['exe'].shape == sb['exe'].shape and np.array_equal(sa['exe'], sb['exe'])
    good = len(ca) == len(cb) and all(same_q) and ex
    ok &= good
    print(f'seed {s}: queries {len(ca)} vs {len(cb)}; identical chunks {sum(same_q)}/{n}; first differing query {first}; '
          f'max |diff| {md:.3g}; noise seeds equal {bool(np.array_equal(qa["noise_seed"], qb["noise_seed"]))}; executed actions identical {ex}')
sys.exit(0 if ok else 1)
