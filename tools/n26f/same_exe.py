"""N26-F Part 0: are Strawberry LAD2C2's saved executed actions identical to Strawberry LAD2's in every episode?
Compares results/n26d/p2_Strawberry/{LAD2C2,LAD2}/steps/s_seedNNN.npz 'exe' (executed 7-D action per step) and 't',
seeds 0-49, exact equality. usage: envs/libero/bin/python -I tools/n26f/same_exe.py"""
import numpy as np
from pathlib import Path
D = Path('/ssd_4TB/devashri/mpb/results/n26d/p2_Strawberry')
same, diff, miss = [], [], []
for s in range(50):
    a, b = D / f'LAD2C2/steps/s_seed{s:03d}.npz', D / f'LAD2/steps/s_seed{s:03d}.npz'
    if not (a.exists() and b.exists()):
        miss.append(s); continue
    A, B = np.load(a), np.load(b)
    ok = A['exe'].shape == B['exe'].shape and np.array_equal(A['exe'], B['exe']) and np.array_equal(A['t'], B['t'])
    (same if ok else diff).append(s)
print(f'identical {len(same)}/50; differ {diff}; missing {miss}')
