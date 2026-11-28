"""T25-D CPU check of OFFSET (= tools/t25c/cpu_check.py adapted) (no policy server; stub chunks). Test only: results/t25d/cpucheck (not used in any table).
Stub: arm command a[:3] = (0.3, 0, 0) for the first 3 queries after the fork (hand moving), then 0; gripper +1 on even
queries, -1 on odd ones from the 6th query on (so there are later closing commands).
usage: envs/libero/bin/python tools/t25d/cpu_check.py TASK SEED ARM"""
import json, pickle, sys
from pathlib import Path
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/t25d')
import t25d_runner as R
task, seed, arm = sys.argv[1], int(sys.argv[2]), sys.argv[3]; R.E.TASK = task; R.C.E.TASK = task
tools = R.E.p2._setup(); np = tools[0]
out = Path('/ssd_4TB/devashri/mpb/results/t25d/cpucheck') / f'{task}_{seed}_{arm}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
fp = '/ssd_4TB/devashri/mpb/results/f2/full/forkpoints' if task == 'Egg' else f'/ssd_4TB/devashri/mpb/results/m25c/p1_{task}/forkpoints'
fork = pickle.load(open(f'{fp}/fp_seed{seed:03d}.pkl', 'rb'))
class Stub:
    n = 0
    def infer(self, el):
        self.n += 1
        a = np.zeros(7); a[0] = 0.3 if self.n <= 3 else 0.0
        a[6] = 1.0 if (self.n < 6 or self.n % 2 == 0) else -1.0
        return dict(actions=np.tile(a, (10, 1)), noise_sha='stub')
ep = R.make(arm, env, Stub(), tools, seed, out / arm, fork)
r = ep.run()
print('RESULT', task, seed, arm, 'success', r['success'], 'steps', r['steps'], 'queries', r['queries'], 'fork_t', r['fork_t'])
for e in r['events']:
    print('  EV', json.dumps(e))
if 'ladder' in r:
    print('  LADDER', json.dumps(r['ladder'])[:600]); print('  TESTS', json.dumps(r['tests'])[:1200])
S = np.load(out / arm / 'steps' / f's_seed{seed:03d}.npz', allow_pickle=True)
print('  steps lens', {k: S[k].shape[0] for k in S.files})
env.close()
