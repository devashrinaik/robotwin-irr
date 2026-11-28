"""N26-F block C CPU check, stub policy, test only (results/n26f/cpucheck5): OFF2 / OFF3 / OFF20 with mass x K via p5_runner.
usage: tools/n26f/cpurun.sh tools/n26f/cpu_check5.py TASK SEED FPDIR K"""
import pickle, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n26f')
import p5_runner as P
task, seed, fpd, K = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4])
NF = P.NF; NF.N.set_task(task); P.D.K = K
tools = NF.E.p2._setup(); np = tools[0]
out = NF.OUT / 'cpucheck5' / f'{task}_{seed}_m{K:g}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
class Stub:
    n = 0
    def infer(self, el):
        self.n += 1
        a = np.zeros(7); a[6] = 1.0 if self.n % 3 else -1.0
        return dict(actions=np.tile(a, (10, 1)), noise_sha='stub')
fork = pickle.load(open(f'{fpd}/fp_seed{seed:03d}.pkl', 'rb'))
m = env.env.sim.model._model
for arm in ('OFF2', 'OFF3', 'OFF20'):
    r = P.make(arm, env, Stub(), tools, seed, out / arm, fork).run()
    tr = np.load(r['trajectory']); import json
    meta = json.load(open(r['trajectory'].replace('.npz', '.json')))
    b = int(env.env._mp_body_id)
    print('RESULT', arm, 'success', r['success'], 'steps', r['steps'], 'mass run', r['mass_kg_run'], 'stock', r['mass_kg_stock'],
          'model mass after', float(env.env.sim.model._model.body_mass[b]), 'recorder flim', meta.get('gripper_force_limit'),
          'max pd_force', float(np.abs(tr['pd_force']).max()), 'CAP3 after', P.R.CAP3, 'wrist', r['wrist_rows'])
env.close()
