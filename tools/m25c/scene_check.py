"""M25-C CPU pre-check (no policy): each food scene builds, the runner's bind / set_cap / force hook install, 20 steps run.
usage: envs/libero/bin/python tools/m25c/scene_check.py TASK  (MPB_RUNTIME_ROOT = results/m25c/scenecheck/generated/TASK)"""
import sys
from pathlib import Path
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25c')
import m25c_runner as R
task = sys.argv[1]; R.TASK = task
tools = R.p2._setup(); np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
out = Path('/ssd_4TB/devashri/mpb/results/m25c/scenecheck'); out.mkdir(parents=True, exist_ok=True)
env = make_env(task, log_dir=str(out / '_scratch'), camera_size=256)
ep = R.Episode(env, None, tools, 0, 'FC3S', out)
env.seed(0); obs = env.reset(); ep.bind(); ep.E = dict(n=0, rows=[]); ep.L = dict(hold_events=[])
env.env._mp_buf = env.env._mp_buf if hasattr(env.env, '_mp_buf') else None
ep.set_cap(2.0); ep.install_hook()
for _ in range(20): obs, _, d, _ = env.step(list(DUMMY))
print(task, 'ok', 'hook rows', len(ep.E['rows']), 'obj geoms', len(env.env._mp_obj_geoms), 'pads', len(env.env._mp_pad_geoms),
      'img', obs['agentview_image'].shape if 'agentview_image' in obs else list(obs)[:3])
env.env.__dict__.pop('_update_observables', None); ep.reset_cap(); env.close()
