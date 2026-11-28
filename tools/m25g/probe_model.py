"""M25-G: print the Egg scene's egg and pad parameters (mass, inertia, geoms, friction, priority, condim, solref) and
contact-combination settings. Read-only. usage: envs/libero/bin/python tools/m25g/probe_model.py"""
import sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/src')
import pocg2_run as p2
tools = p2._setup(); np = tools[0]
import mujoco, tempfile
env = tools[3]('Egg', log_dir=tempfile.mkdtemp(dir='/ssd_4TB/devashri/mpb/results/m25g'), camera_size=256)
env.seed(0); env.reset()
task = env.env; m = task.sim.model._model
print('mujoco', mujoco.__version__, 'opt.cone', m.opt.cone, 'impratio', m.opt.impratio, 'noslip', m.opt.noslip_iterations, 'timestep', m.opt.timestep)
print('obj geoms', task._mp_obj_geoms, 'pad geoms', task._mp_pad_geoms)
bodies = sorted({int(m.geom_bodyid[g]) for g in task._mp_obj_geoms})
for b in bodies:
    print('obj body', b, mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b), 'mass', m.body_mass[b], 'subtreemass', m.body_subtreemass[b], 'inertia', m.body_inertia[b])
for g in list(task._mp_obj_geoms) + list(task._mp_pad_geoms):
    print('geom', g, mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g), 'type', m.geom_type[g], 'size', m.geom_size[g], 'friction', m.geom_friction[g],
          'priority', m.geom_priority[g], 'condim', m.geom_condim[g], 'solmix', m.geom_solmix[g], 'solref', m.geom_solref[g], 'solimp', m.geom_solimp[g], 'margin', m.geom_margin[g])
print('npair', m.npair, 'nexclude', m.nexclude)
for name in ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision'):
    g = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, name); print(name, g)
print('MOVE', getattr(env.env, 'control_freq', None))
env.close()
# (appended) explicit contact pairs and collision masks
env = tools[3]('Egg', log_dir=tempfile.mkdtemp(dir='/ssd_4TB/devashri/mpb/results/m25g'), camera_size=256); env.seed(0); env.reset(); m = env.env.sim.model._model
nm = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g)
for i in range(m.npair):
    print('pair', i, nm(m.pair_geom1[i]), nm(m.pair_geom2[i]), 'friction', m.pair_friction[i], 'condim', m.pair_dim[i], 'solref', m.pair_solref[i], 'solreffriction', m.pair_solreffriction[i], 'solimp', m.pair_solimp[i], 'margin', m.pair_margin[i], 'gap', m.pair_gap[i])
for g in (68, 69, 71, 72, 73, 74):
    print('mask', nm(g), 'contype', m.geom_contype[g], 'conaffinity', m.geom_conaffinity[g])
env.close()
