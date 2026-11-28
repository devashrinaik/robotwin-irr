"""LM-1 sharper frames, in a separate process per object (no rollout is touched): build the object's env as the runners
do (n26c set_task, pocg2_run._setup make_maniphys_env, camera_size 256), env.reset(), restore each fork point
(grasp_fork.restore = the same moment as the last policy query before the first closing command), mj_forward (positions
for rendering only; this process steps nothing), then render agentview and robot0_eye_in_hand at 256 (check against the
fork point's saved 256 observation) and at 448; images flipped [::-1, ::-1] as build_element does.
Check: 448 render -> resize_with_pad 224 (openpi image_tools, as the policy input) vs the saved 224 query image: mean |diff|.
Output PNGs -> /hdd_10tb/devashri/lm1_cache/frames/448/; checks -> results/lm1/render448_<obj>.json.
usage: GPU=1 RTROOT=/hdd_10tb/devashri/lm1_cache/runtime/<obj> tools/n26f/cpurun.sh /ssd_4TB/devashri/mpb/tools/lm1/render448.py OBJ"""
import json, pickle, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26c'))
import n26c_runner as N  # noqa: E402 (unchanged; set_task only)
import mujoco  # noqa: E402
from PIL import Image  # noqa: E402
o = sys.argv[1]
N.set_task(o)
np, gf, image_tools, make_env, *_ = N.E.p2._setup()
OUT = Path('/hdd_10tb/devashri/lm1_cache/frames/448'); OUT.mkdir(parents=True, exist_ok=True)
man = [m for m in json.loads((MPB / 'results/lm1/frames.json').read_text()) if m['object'] == o]
env = make_env(o, log_dir=f'/hdd_10tb/devashri/lm1_cache/runtime/{o}_traj', camera_size=256)
env.reset()
task = env.env
CAM = {'agent': 'agentview', 'wrist': 'robot0_eye_in_hand'}
OBSK = {'agent': 'agentview_image', 'wrist': 'robot0_eye_in_hand_image'}
rows = []
for m in man:
    fp = pickle.load(open(m['forkpoint'], 'rb'))
    _, t, obs = gf.restore(env, fp['gf'])
    mujoco.mj_forward(task.sim.model._model, task.sim.data._data)
    q = np.load(m['query_file']); i = int(np.flatnonzero(np.asarray(q['q']) == m['q'])[0])
    r = dict(object=o, seed=m['seed'], t=int(t))
    for nm in ('agent', 'wrist'):
        r256 = np.asarray(task.sim.render(camera_name=CAM[nm], width=256, height=256))
        r448 = np.asarray(task.sim.render(camera_name=CAM[nm], width=448, height=448))
        r[f'{nm}_256_vs_saved_obs_mad'] = float(np.abs(r256.astype(float) - np.asarray(obs[OBSK[nm]], float)).mean())
        img = np.ascontiguousarray(r448[::-1, ::-1])
        down = image_tools.convert_to_uint8(image_tools.resize_with_pad(img, 224, 224))
        sav = np.asarray(q['img' if nm == 'agent' else 'wrist'][i])
        r[f'{nm}_448to224_vs_saved224_mad'] = float(np.abs(down.astype(float) - sav.astype(float)).mean())
        p = OUT / f'{o}_s{m["seed"]}_{nm}.png'; Image.fromarray(img.astype(np.uint8)).save(p); r[f'{nm}_448'] = str(p)
    rows.append(r)
env.close()
(MPB / f'results/lm1/render448_{o}.json').write_text(json.dumps(rows, indent=1))
print('RESULT', o, json.dumps({k: round(float(np.max([x[k] for x in rows])), 3) for k in rows[0] if k.endswith('_mad')}))
