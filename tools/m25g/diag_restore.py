"""M25-G Part 1 diagnosis (test only): restore one start state; print egg, pad midpoint, gap and egg velocity at the
restore and per step while opening. usage: envs/libero/bin/python tools/m25g/diag_restore.py IDX"""
import json, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/src')
import pocg2_run as p2
np, gf, _, make_env, *_r = p2._setup()
import mujoco
st = json.load(open('/ssd_4TB/devashri/mpb/results/m25g/p1_states.json'))[int(sys.argv[1])]
env = make_env('Egg', log_dir='/ssd_4TB/devashri/mpb/results/m25g/p1test/_diag', camera_size=256)
env.seed(st['seed']); env.reset(); task = env.env; m, d = task.sim.model._model, task.sim.data._data
b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, 'chicken-egg_1_main')
pg = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')]
qidx = list(task.robots[0]._ref_gripper_joint_pos_indexes)
def show(tag):
    mid = 0.5 * (d.geom_xpos[pg[0]] + d.geom_xpos[pg[1]])
    print(tag, 'egg', np.round(d.xipos[b] * 1e3, 1), 'mid', np.round(mid * 1e3, 1), 'dist mm', round(float(np.linalg.norm(d.xipos[b] - mid) * 1e3), 1),
          'gap mm', round(float((d.qpos[qidx[0]] - d.qpos[qidx[1]]) * 1e3), 1), 'ncon', d.ncon, 'time', round(d.time, 3))
show('after reset')
mj = np.load(st['qfile'])['mj'][st['qi']]
mujoco.mj_setState(m, d, mj, gf.SPEC); mujoco.mj_forward(m, d); show("after restore")
if len(sys.argv) > 2:
    c = task.robots[0].controller; c.update(force=True); c.reset_goal(); print("controller refreshed", c.ee_pos, c.goal_pos)
z = np.load(f"/ssd_4TB/devashri/mpb/results/f2/full/REC/traj/env01_ep{st['seed']:04d}_traj.npz")
cs = z['control_step']; r = np.flatnonzero(cs - 1 == st['q_t'])
print('recorder at q_t: obj_p', np.round(z['obj_p'][r[0]] * 1e3, 1) if len(r) else None, 'tcp_p', np.round(z['tcp_p'][r[0]] * 1e3, 1) if len(r) else None)
for k in range(12):
    env.step([0, 0, 0, 0, 0, 0, -1.0]); show(f'open step {k}')
env.close()
