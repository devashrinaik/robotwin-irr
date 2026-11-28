"""N26-F Part 3 CPU check, stub policy, test only (results/n26f/cpucheck3): SEARCH and OFF3P through tools/n26f/p3_runner.py.
usage: tools/n26f/cpurun.sh tools/n26f/cpu_check3.py TASK SEED FPDIR OFFSET_JSON"""
import json, pickle, sys
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n26f')
import p3_runner as P
task, seed, fpd, offj = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
NF = P.NF; NF.N.set_task(task); P.H.E.TASK = task; NF.make = P.make
NF.OFFP = tuple(json.load(open(offj))['offset_mm'])
tools = NF.E.p2._setup(); np = tools[0]
out = NF.OUT / 'cpucheck3' / f'{task}_{seed}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
class Stub:
    n = 0
    def infer(self, el):
        self.n += 1
        a = np.zeros(7); a[6] = 1.0 if self.n % 3 else -1.0
        return dict(actions=np.tile(a, (50, 1)), noise_sha='stub')
fork = pickle.load(open(f'{fpd}/fp_seed{seed:03d}.pkl', 'rb'))
for arm in ('SEARCH', 'OFF3P'):
    r = NF.make(arm, env, Stub(), tools, seed, out / arm, fork).run()
    print('RESULT', arm, 'success', r['success'], 'steps', r['steps'], 'offset', r.get('offset_mm'), 'search accepted', (r.get('search') or {}).get('accepted'),
          'tries', len((r.get('search') or {}).get('tries', [])), 'wrist', r['wrist_rows'], 'R.OFFSET after', NF.R.OFFSET)
env.close()
