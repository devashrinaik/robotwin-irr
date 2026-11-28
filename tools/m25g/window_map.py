"""M25-G Part 1: window map (simulator only, no policy server). Forms: results/m25g/NOTES.md.

Start state = F2 REC seed s: the first saved query snapshot ('mj', MuJoCo integration state) at or after the start of
the first stable two-sided grasp (first run of 100 recorder rows with both pad forces > 0; tools/m25c/stage.py's rule).
Per (state, variant): env.seed(s); env.reset(); mj_setState(snapshot); mj_forward; OSC controller update(force) + reset_goal (the query snapshot has no controller state); apply the variant (egg mass x k with
inertia x k; pad-to-egg sliding friction x f on the two pad-egg contact pairs); OPEN (a = arm 0, gripper -1) until both
fingers have moved >= 1 mm and stopped (< 0.1 mm per step), at most 100 steps, then 10 more still steps (egg settles).
That state is snapshotted (grasp_fork.snapshot). Per level L: restore it; set the closing-force limit L (F2 set_cap);
CLOSE (arm 0, gripper +1) until both fingers moved >= 1 mm and stopped, at most 100 steps (FC3W's rule); LIFT 10 cm at
5 cm/s (grip site target z0 + 0.0025 m per step, x/y held at their start; OSC delta = (target - pos) / 0.05,
clipped to [-1, 1], orientation 0) for 40 steps, then up to 10 more steps until within 1 mm; HOLD 1 s (20 steps, target
fixed). Holds = at the end, |egg COM - midpoint of the two pad geoms| <= 1 cm.
usage: envs/libero/bin/python tools/m25g/window_map.py --child K --nw N --states S0,S1,.. --out DIR [--variants ...]"""
import argparse, json, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import pocg2_run as p2  # noqa: E402

LEVELS = [1.5, 2, 3, 4, 6, 8, 12, 20]
VARIANTS = [('m1_f1', 1, 1.0), ('m3_f1', 3, 1.0), ('m6_f1', 6, 1.0), ('m10_f1', 10, 1.0), ('m20_f1', 20, 1.0),
            ('m1_f0.5', 1, 0.5), ('m1_f0.25', 1, 0.25), ('m6_f0.5', 6, 0.5), ('m6_f0.25', 6, 0.25)]
F_DEFAULT, MOVE_MIN, STOP_TOL, WAIT_MAX = 20.0, 0.001, 0.0001, 100
OSC = 0.05
EGG_BODY, PAD_GEOMS, PAD_PAIRS = 'chicken-egg_1_main', ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision'), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True); ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--states', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--variants', default=','.join(v[0] for v in VARIANTS)); ap.add_argument('--levels', default=None)
    A = ap.parse_args()
    np, gf, image_tools, make_env, *_ = p2._setup()
    import mujoco
    out = Path(A.out); out.mkdir(parents=True, exist_ok=True)
    states = json.loads(Path(A.states).read_text())
    mine = [s for i, s in enumerate(states) if i % A.nw == A.child]
    vsel = [v for v in VARIANTS if v[0] in A.variants.split(',')]
    levels = [float(x) for x in A.levels.split(',')] if A.levels else LEVELS
    env = make_env('Egg', log_dir=str(out / f'_scratch_w{A.child}'), camera_size=256)
    fo = (out / f'w{A.child}.jsonl').open('a')
    for st in mine:
        seed = st['seed']
        mjs = np.load(st['qfile'])['mj'][st['qi']]
        for vname, km, kf in vsel:
            t0 = time.time()
            env.seed(seed); env.reset()
            task = env.env; m, d = task.sim.model._model, task.sim.data._data
            r = task.robots[0]
            ids = list(r._ref_joint_gripper_actuator_indexes); qidx = list(r._ref_gripper_joint_pos_indexes)
            cr = m.actuator_ctrlrange[ids]; close_sign = np.where(cr[:, 1] > 0, -1.0, 1.0)
            fq = lambda: np.array([d.qpos[i] for i in qidx])
            def set_cap(F):
                for k, i in enumerate(ids):
                    m.actuator_forcerange[i] = [-F, F_DEFAULT] if close_sign[k] < 0 else [-F_DEFAULT, F]
            set_cap(F_DEFAULT)
            b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, EGG_BODY)
            pg = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PAD_GEOMS]
            eg = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b and m.geom_contype[g]]
            pairs = [i for i in range(m.npair) if m.pair_geom1[i] in pg and m.pair_geom2[i] in eg or m.pair_geom2[i] in pg and m.pair_geom1[i] in eg]
            nom = dict(mass=float(m.body_mass[b]), inertia=m.body_inertia[b].tolist(), pair_friction=[m.pair_friction[i].tolist() for i in pairs])
            mujoco.mj_setState(m, d, mjs, gf.SPEC); mujoco.mj_forward(m, d)
            r.controller.update(force=True); r.controller.reset_goal()   # the saved 'mj' has no controller state: goal = restored pose
            m.body_mass[b] *= km; m.body_inertia[b] *= km
            for i in pairs:
                m.pair_friction[i][0:2] *= kf
            task.timestep = 0; task.done = False
            site = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, 'gripper0_grip_site')
            egg = lambda: d.xipos[b].copy()
            mid = lambda: 0.5 * (d.geom_xpos[pg[0]] + d.geom_xpos[pg[1]])
            def step(arm, g):
                a = np.zeros(7); a[:3] = arm; a[6] = g
                task.timestep = 0; task.done = False
                env.step(a.tolist())
            def until_rest(g, nmax=WAIT_MAX):
                q0 = fq(); prev = q0.copy(); moved = np.zeros(2, bool)
                for k in range(nmax):
                    step(np.zeros(3), g); q = fq()
                    moved |= np.abs(q - q0) >= MOVE_MIN
                    if moved.all() and (np.abs(q - prev) < STOP_TOL).all():
                        return k + 1, True
                    prev = q
                return nmax, False
            egg_start = egg()
            n_open, ok_open = until_rest(-1.0)
            for _ in range(10):
                step(np.zeros(3), -1.0)
            egg_open = egg()
            snap = gf.snapshot(env, plan=[], t=0, obs=None, n_grips=0)
            for L in levels:
                gf.restore(env, snap); mujoco.mj_forward(m, d)
                set_cap(L)
                n_close, ok_close = until_rest(+1.0)
                gap_closed = float(fq()[0] - fq()[1])
                p0 = d.site_xpos[site].copy(); e0 = egg()
                for k in range(60):
                    tgt = p0 + np.array([0, 0, min(0.0025 * (k + 1), 0.10)])
                    step(np.clip((tgt - d.site_xpos[site]) / OSC, -1, 1), +1.0)
                    if k >= 39 and abs(d.site_xpos[site][2] - tgt[2]) < 0.001:
                        break
                n_lift = k + 1; lift_z = float(d.site_xpos[site][2] - p0[2])
                for _ in range(20):
                    step(np.clip((tgt - d.site_xpos[site]) / OSC, -1, 1), +1.0)
                dist = float(np.linalg.norm(egg() - mid()))
                rec = dict(seed=seed, qi=st['qi'], q_t=st['q_t'], variant=vname, mass_x=km, friction_x=kf, level_N=L,
                           holds=bool(dist <= 0.01), egg_mid_dist_mm=dist * 1e3, egg_rise_mm=float((egg()[2] - e0[2]) * 1e3),
                           hand_rise_mm=float((d.site_xpos[site][2] - p0[2]) * 1e3), lift_steps=n_lift, close_steps=n_close,
                           close_rested=ok_close, gap_closed_mm=gap_closed * 1e3, open_steps=n_open, open_rested=ok_open,
                           egg_moved_by_open_mm=float(np.linalg.norm(egg_open - egg_start) * 1e3),
                           egg_height_at_snapshot_mm=float(egg_start[2] * 1e3), nominal=nom)
                fo.write(json.dumps(rec) + '\n'); fo.flush()
            print(time.strftime('%H:%M:%S'), 'seed', seed, vname, 'wall_s', round(time.time() - t0, 1), flush=True)
    env.close()


if __name__ == '__main__':
    main()
