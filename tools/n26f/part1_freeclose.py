"""N26-F Part 1d: free-closing finger speed at a 1.5 N (and 3 N) closing-force cap, nothing between the pads.
Egg scene, env.seed(0); env.reset(); hand at its start pose (above the table, egg not between the pads). Gripper opened
(-1, 20 steps), then cap set as the wrappers' set_cap (actuator_forcerange closing side = F), gripper +1 with the arm still
for 40 steps; per-step finger speed = |dq| / 0.05 s per finger. usage: cpurun.sh part1_freeclose.py"""
import json, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/src')
import pocg2_run as p2
tools = p2._setup(); np = tools[0]
env = tools[3]('Egg', log_dir='/ssd_4TB/devashri/mpb/results/n26f/part1/scratch/_fc', camera_size=256)
out = {}
for F in (1.5, 3.0):
    env.seed(0); env.reset()
    task = env.env; m, d = task.sim.model._model, task.sim.data._data
    r = task.robots[0]; ids = list(r._ref_joint_gripper_actuator_indexes); qi = list(r._ref_gripper_joint_pos_indexes)
    cr = m.actuator_ctrlrange[ids]; cs = np.where(cr[:, 1] > 0, -1.0, 1.0)
    def step(g):
        a = np.zeros(7); a[6] = g; task.timestep = 0; task.done = False; env.step(a.tolist())
    for _ in range(20):
        step(-1.0)
    for k, i in enumerate(ids):
        m.actuator_forcerange[i] = [-F, 20.0] if cs[k] < 0 else [-20.0, F]
    Q = [np.array(d.qpos[qi])]
    for _ in range(40):
        step(1.0); Q.append(np.array(d.qpos[qi]))
    Q = np.array(Q); v = np.abs(np.diff(Q, axis=0)) / 0.05
    gap = (Q[:, 0] - Q[:, 1]) * 1e3
    out[F] = dict(max_speed_mm_s=float(v.max() * 1e3), median_speed_first10_mm_s=float(np.median(v[:10]) * 1e3),
                  per_step_mean_speed_mm_s=[round(float(x) * 1e3, 2) for x in v.mean(1)], gap_mm=[round(float(x), 2) for x in gap])
    print(F, out[F]['max_speed_mm_s'], out[F]['per_step_mean_speed_mm_s'][:15], out[F]['gap_mm'][:3], out[F]['gap_mm'][-3:], flush=True)
open('/ssd_4TB/devashri/mpb/results/n26f/part1/freeclose.json', 'w').write(json.dumps(out, indent=1))
env.close()
