"""N26-F Part 4: read-only probe of the pad-object contact settings per object (explicit pairs, geom friction,
priority, condim), and whether the wrist has a force sensor (Part 1b). usage: envs/libero/bin/python tools/n26f/probe_friction.py OBJ.."""
import sys, tempfile
sys.path.insert(0, '/ssd_4TB/devashri/mpb/src')
import pocg2_run as p2
tools = p2._setup(); np = tools[0]
import mujoco
for obj in sys.argv[1:]:
    env = tools[3](obj, log_dir=tempfile.mkdtemp(dir='/ssd_4TB/devashri/mpb/results/n26f/probe'), camera_size=256)
    env.seed(0); env.reset()
    task = env.env; m = task.sim.model._model
    nm = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g)
    pads = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')]
    og = list(task._mp_obj_geoms)
    print(f'== {obj} body {task._mp_body_id} {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, task._mp_body_id)} npair {m.npair} opt.cone {m.opt.cone} impratio {m.opt.impratio}')
    for g in pads + og:
        print(' geom', g, nm(g), 'body', m.geom_bodyid[g], 'friction', m.geom_friction[g], 'priority', m.geom_priority[g], 'condim', m.geom_condim[g],
              'contype', m.geom_contype[g], 'conaff', m.geom_conaffinity[g])
    for i in range(m.npair):
        a, b = m.pair_geom1[i], m.pair_geom2[i]
        if a in pads or b in pads:
            print(' pair', i, nm(a), nm(b), 'friction', m.pair_friction[i], 'condim', m.pair_dim[i], 'obj' if (a in og or b in og) else '')
    print(' sensors', m.nsensor, [(mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_SENSOR, s), int(m.sensor_type[s])) for s in range(m.nsensor)])
    env.close()
