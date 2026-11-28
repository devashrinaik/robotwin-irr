"""M25-S pilot: score ONE REC grasp event of an N25-C Part 4 run with the benchmark's scorer (pipeline.assess, as
maniphysics.evaluation.batch does per grasp; coupled verdict as batch's default, raw verdict beside).
Event choice (fixed before any solve): the lowest seed of results/n25c/p4_<TASK>/REC whose trajectory has >= 1 grasp
in the benchmark's own extraction (maniphysics.assessment.grasp.extract), and that episode's first grasp.
Runtime = ManiPhysicsBench/runtime/fem.json unchanged except timeout_s = 3600 (in memory; the file is not edited).
The whole solve is also limited to 3600 s by tools/m25s/run_pilot.sh.
usage: PYTHONPATH=ManiPhysicsBench/src envs/fem/bin/python tools/m25s/pilot.py TASK  -> results/m25s/pilot/<TASK>/"""
import json, sys, time
from pathlib import Path
from maniphysics.assessment.grasp import extract
from maniphysics.assessment.pipeline import assess
from maniphysics.assessment.runtime import Runtime
MPB = Path('/ssd_4TB/devashri/mpb')
task = sys.argv[1]
out = MPB / 'results/m25s/pilot' / task; out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((MPB / 'ManiPhysicsBench/runtime/fem.json').read_text()); cfg['timeout_s'] = 3600
rt = {k: (tuple(v) if isinstance(v, list) else v) for k, v in cfg.items()}
traj = MPB / f'results/n25c/p4_{task}/REC/traj'
pick = None
for seed in range(50):
    p = traj / f'env01_ep{seed:04d}_traj.npz'
    meta = json.loads(p.with_suffix('.json').read_text())
    d = extract(p, meta['model_id'])
    if d['grasps']:
        pick = dict(seed=seed, trajectory=str(p), n_grasps=len(d['grasps']), task_success=meta['success'], grasp=d['grasps'][0]); break
if pick is None:
    raise SystemExit(f'{task}: no REC episode with a grasp')
(out / 'selection.json').write_text(json.dumps(pick, indent=1, default=str))
print(time.strftime('%H:%M:%S'), task, 'seed', pick['seed'], 'grasps in episode', pick['n_grasps'],
      'observed_force_N', pick['grasp'].get('observed_force_N'), 'object', pick['grasp'].get('object_id'), flush=True)
t0 = time.time()
res = assess(pick['grasp'], out / 'cache', Runtime(**rt), coupled=True)
res['pilot_wall_s'] = round(time.time() - t0, 1)
(out / 'result.json').write_text(json.dumps(res, indent=1, default=str))
print(time.strftime('%H:%M:%S'), task, 'done wall_s', res['pilot_wall_s'], 'verdict', res['verdict'], 'raw', res['raw_verdict'], flush=True)
