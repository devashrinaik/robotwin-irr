"""N26-F Part 1: post-hoc reproduction check for every replay: finger qpos after each replayed step vs the saved recorder row
(traj grip_qpos, row 25 t + 24), and the executed-action check from the replay's json. usage: python -B tools/n26f/part1_qcheck.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from part1_analyze import SETS  # noqa: E402
P1 = Path('/ssd_4TB/devashri/mpb/results/n26f/part1')
out = {}
for setname, arm, task, K, jd in SETS + [('t_Egg', 'OFF3', 'Egg', 1, Path('/ssd_4TB/devashri/mpb/results/t25d/p1_Egg'))]:
    d = P1 / 'rep' / f'{setname}_{arm}'
    n = bad = err = 0; qmax = exmax = 0.0
    for j in sorted(d.glob('r_seed*.json')):
        r = json.loads(j.read_text()); s = r['seed']; n += 1
        if r['error']:
            err += 1; continue
        A = np.load(d / f'r_seed{s:03d}.npz')
        Z = np.load(jd / arm / 'traj' / f'env01_ep{s:04d}_traj.npz')
        rows = 25 * A['t'] + 24; ok = rows < len(Z['grip_qpos'])
        q = float(np.abs(A['fq'][ok] - Z['grip_qpos'][rows[ok]]).max())
        qmax = max(qmax, q); exmax = max(exmax, r['max_abs_exe_diff']); bad += (q > 0 or r['max_abs_exe_diff'] > 0)
    out[f'{setname}_{arm}'] = dict(replays=n, errors=err, not_identical=bad, max_fingerqpos_diff=qmax, max_exe_diff=exmax)
    print(setname, arm, out[f'{setname}_{arm}'], flush=True)
json.dump(out, open(P1 / 'qcheck.json', 'w'), indent=1)
