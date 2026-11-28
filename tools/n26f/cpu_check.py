"""N26-F CPU check (= tools/n26d/cpu_check.py adapted), stub policy, test only: results/n26f/cpucheck.
usage: tools/n26f/cpurun.sh tools/n26f/cpu_check.py TASK SEED FPDIR|parent FRICTION ARM[,ARM] [OFFSET_JSON]"""
import json, pickle, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n26f')
import n26f_runner as D
task, seed, fpd, fr, arms = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), sys.argv[5].split(',')
D.FR = fr; D.N.set_task(task)
if len(sys.argv) > 6:
    D.OFFP = tuple(json.load(open(sys.argv[6]))['offset_mm'])
tools = D.E.p2._setup(); np = tools[0]
out = D.OUT / 'cpucheck' / f'{task}_{seed}_f{fr:g}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
class Stub:
    n = 0
    def infer(self, el):
        self.n += 1
        a = np.zeros(7); a[0] = 0.3 if self.n <= 3 else 0.0
        a[6] = 1.0 if (self.n < 6 or self.n % 2 == 0) else -1.0
        return dict(actions=np.tile(a, (50, 1)), noise_sha='stub')
for arm in arms:
    if arm == 'REC':
        ep = D.REC(env, Stub(), tools, seed, 'REC', out / arm, snap=None)
    else:
        fork = pickle.load(open(f'{fpd}/fp_seed{seed:03d}.pkl', 'rb'))
        ep = D.make(arm, env, Stub(), tools, seed, out / arm, fork)
    r = ep.run()
    m = env.env.sim.model._model
    print('RESULT', task, seed, arm, 'success', r['success'], 'steps', r['steps'], 'friction', r.get('friction_scale'), r.get('friction_pairs'),
          'pair_friction after', [m.pair_friction[i].tolist() for i in range(m.npair)], 'R.OFFSET after', D.R.OFFSET, 'offset used', r.get('offset_mm'),
          'wrist rows', r['wrist_rows'], 'fork', getattr(ep, 'fork', None) is not None)
    w = np.load(out / arm / 'wrist' / f'w_seed{seed:03d}.npz')
    print('  wrist', w['t'][:3], w['t'][-3:], w['force'][-1], w['sensor_site'])
env.close()
