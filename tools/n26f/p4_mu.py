"""N26-F Amendment 1 B: effective pad-object friction coefficient IN CONTACT, read from MuJoCo's contact array during a
grasp (CPU, stub policy that keeps the gripper closed; test only, results/n26f/p4_mu): Egg fork point (F2), OFF3 wrapper
(T25-D Offset through tools/n26f/n26f_runner.py) at friction x FR. After every step: every active contact between a pad
collision geom and the object geom -> contact.friction[0] (the sliding coefficient the solver uses for that contact) and,
from mj_contactForce, the tangential / normal force ratio. Output results/n26f/p4_mu/mu_f<FR>_s<seed>.json.
usage: tools/n26f/cpurun.sh tools/n26f/p4_mu.py FR SEED [ARMDIR]  (ARMDIR: replay that arm's saved chunks, q >= fork q,
  in order, as tools/n26f/part1_replay.py does; without it a stub keeps the gripper closed)"""
import json, pickle, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n26f')
import n26f_runner as NF
FR, seed = float(sys.argv[1]), int(sys.argv[2])   # every finger geom (pads and others) in contact with the object
NF.FR = FR; NF.N.set_task('Egg')
tools = NF.E.p2._setup(); np = tools[0]
import mujoco
out = NF.OUT / 'p4_mu'; out.mkdir(parents=True, exist_ok=True)
env = tools[3]('Egg', log_dir=str(out / f'_scratch_{FR:g}_{seed}'), camera_size=256)
class Stub:
    def infer(self, el):
        a = np.zeros(7); a[6] = 1.0
        return dict(actions=np.tile(a, (10, 1)), noise_sha='stub')
fork = pickle.load(open(f'/ssd_4TB/devashri/mpb/results/f2/full/forkpoints/fp_seed{seed:03d}.pkl', 'rb'))
client = Stub()
if len(sys.argv) > 3:
    q = np.load(f'{sys.argv[3]}/queries/q_seed{seed:03d}.npz')
    ch = [q['chunk'][i] for i in range(len(q['q'])) if int(q['q'][i]) >= fork['q']]
    class Replay:
        i = 0
        def infer(self, el):
            c = ch[min(self.i, len(ch) - 1)]; self.i += 1
            return dict(actions=c, noise_sha='replay')
    client = Replay()
tag = 'replay' if len(sys.argv) > 3 else 'stub'
ep = NF.make('OFF3', env, client, tools, seed, out / f'OFF3_f{FR:g}_{tag}', fork)
task = env.env; orig = env.step; rows = []
def step(a, *x, **k):
    o = orig(a, *x, **k)
    m, d = task.sim.model._model, task.sim.data._data
    pg = {int(g) for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or '').startswith('gripper0_finger')}
    og = {int(g) for g in task._mp_obj_geoms}
    f6 = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]
        g1, g2 = int(c.geom1), int(c.geom2)
        if (g1 in pg and g2 in og) or (g2 in pg and g1 in og):
            mujoco.mj_contactForce(m, d, i, f6)
            fn = abs(f6[0]); ft = float(np.hypot(f6[1], f6[2]))
            rows.append(dict(t=int(getattr(ep, 't', -1)), mu=float(c.friction[0]), mu_all=[float(v) for v in c.friction], fn=fn, ft=ft,
                             ratio=ft / fn if fn > 1e-6 else None, geom=mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g1 if g1 in pg else g2)))
    return o
env.step = step
r = ep.run()
env.__dict__.pop('step', None)
mu = np.array([x['mu'] for x in rows]); rat = np.array([x['ratio'] for x in rows if x['ratio'] is not None and x['fn'] > 0.5])
from collections import Counter
byg = {g: dict(n=c, mu=sorted(set(round(x['mu'], 6) for x in rows if x['geom'] == g))) for g, c in Counter(x['geom'] for x in rows).items()}
res = dict(friction_scale=FR, seed=seed, source=sys.argv[3] if len(sys.argv) > 3 else 'stub (gripper closed)', n_contact_rows=len(rows), by_finger_geom=byg, mu_in_contact=sorted(set(np.round(mu, 6).tolist())),
           ratio_ft_fn_fn_gt_0p5N=dict(n=len(rat), median=float(np.median(rat)) if len(rat) else None, max=float(rat.max()) if len(rat) else None),
           friction_pairs=r.get('friction_pairs'), success=r['success'], steps=r['steps'])
(out / f'mu_f{FR:g}_s{seed}_{tag}.json').write_text(json.dumps(res))
print('RESULT', json.dumps(res)[:900])
env.close()
