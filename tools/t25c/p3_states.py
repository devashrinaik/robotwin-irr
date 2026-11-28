"""T25-C Part 3 start states = tools/m25g/states.py with one change: the NEXT 20 (21st-40th) of the F2 REC seeds with a stable two-sided grasp (first run of 100 recorder rows
with contact_f_L > 0 and contact_f_R > 0; tools/m25c/stage.py's rule) and, per seed, the first saved query snapshot with
control step t >= the grasp's start step (row's control_step - 1). Queries read from the verified move location.
usage: python3 tools/m25g/states.py -> results/t25c/p3_states.json"""
import json
import numpy as np
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); Q = Path('/hdd_10tb/devashri/mpb_moved_2026-11-25/results/f2/full/REC/queries')
out = []
for s in range(100):
    z = np.load(MPB / f'results/f2/full/REC/traj/env01_ep{s:04d}_traj.npz')
    both = (z['contact_f_L'] > 0) & (z['contact_f_R'] > 0)
    run, start = 0, None
    for i, v in enumerate(both):
        run = run + 1 if v else 0
        if run == 100:
            start = i - 99; break
    if start is None:
        continue
    tg = int(z['control_step'][start]) - 1
    q = np.load(Q / f'q_seed{s:03d}.npz')
    k = [i for i, t in enumerate(q['t']) if t >= tg]
    if not k:
        print('seed', s, 'stable at step', tg, 'but no query at or after it: skipped'); continue
    meta = json.loads((MPB / f'results/f2/full/REC/traj/env01_ep{s:04d}_traj.json').read_text())
    out.append(dict(seed=s, grasp_row=start, grasp_t=tg, qi=k[0], q_t=int(q['t'][k[0]]), qfile=str(Q / f'q_seed{s:03d}.npz'),
                    rec_success=bool(meta['success']), egg_z_at_grasp_mm=float(z['obj_p'][start, 2] * 1e3)))
    if len(out) == 40:
        break
out = out[20:]                                                              # T25-C
(MPB / 'results/t25c/p3_states.json').write_text(json.dumps(out, indent=1))
for x in out: print(x['seed'], x['grasp_t'], x['q_t'], x['rec_success'], round(x['egg_z_at_grasp_mm'], 1))
