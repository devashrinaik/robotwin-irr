"""N26-D CPU check (= tools/n26c/cpu_check.py adapted), stub policy, test only: results/n26d/cpucheck.
usage: tools/n26d/cpurun.sh tools/n26d/cpu_check.py TASK SEED FPDIR MASS ARM[,ARM]"""
import json, pickle, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n26d')
import n26d_runner as D
task, seed, fpd, mass, arms = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), sys.argv[5].split(',')
D.K = mass; D.N.set_task(task)
tools = D.E.p2._setup(); np = tools[0]
out = D.OUT / 'cpucheck' / f'{task}_{seed}_m{mass:g}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
class Stub:
    n = 0
    def infer(self, el):
        self.n += 1
        a = np.zeros(7); a[0] = 0.3 if self.n <= 3 else 0.0
        a[6] = 1.0 if (self.n < 6 or self.n % 2 == 0) else -1.0
        return dict(actions=np.tile(a, (10, 1)), noise_sha='stub')
fork = pickle.load(open(f'{fpd}/fp_seed{seed:03d}.pkl', 'rb'))
for arm in arms:
    ep = D.make(arm, env, Stub(), tools, seed, out / arm, fork)
    r = ep.run()
    m = env.env.sim.model._model; b = int(env.env._mp_body_id)
    print('RESULT', task, seed, arm, 'success', r['success'], 'steps', r['steps'], 'mass run', r['mass_kg_run'], 'stock', r['mass_kg_stock'],
          'model after', float(m.body_mass[b]), 'levels', r['levels'], 'G.LEVELS after', D.G.LEVELS)
    if 'ladder' in r:
        print('  LADDER margin', r['ladder']['margin'], 'attempts', [a.get('result') for a in r['ladder']['attempts']], 'tests', [(t['level'], t['holds']) for t in r['tests']])
    T = json.load(open(out / arm / 'traj' / f'env01_ep{seed:04d}_traj.json'))
    print('  traj obj_mass', T.get('obj_mass'), 'flim', T.get('gripper_force_limit'))
env.close()
