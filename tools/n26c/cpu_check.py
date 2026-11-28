"""N26-C CPU check (= tools/t25d/cpu_check.py adapted) with a stub policy (no server). Test only:
results/n26c/cpucheck (not used in any table). Stub: a[:3] = (0.3, 0, 0) for the first 3 queries (hand moving), then 0;
gripper +1 on even queries, -1 on odd ones from the 6th query on (later closing commands).
usage: tools/n26c/cpurun.sh tools/n26c/cpu_check.py TASK SEED MODE(parent|fp:DIR) ARM[,ARM]"""
import json, pickle, sys
from pathlib import Path
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n26c')
import n26c_runner as N
task, seed, mode, arms = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4].split(',')
N.set_task(task)
tools = N.E.p2._setup(); np = tools[0]
out = N.OUT / 'cpucheck' / f'{task}_{seed}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)


class Stub:
    n = 0

    def infer(self, el):
        self.n += 1
        a = np.zeros(7); a[0] = 0.3 if self.n <= 3 else 0.0
        a[6] = 1.0 if (self.n < 6 or self.n % 2 == 0) else -1.0
        return dict(actions=np.tile(a, (10, 1)), noise_sha='stub')


if mode == 'parent':
    par = N.M.Episode(env, Stub(), tools, seed, 'REC', out / 'REC', snap=None)
    r = par.run(); fork = par.fork
    print('RESULT REC success', r['success'], 'steps', r['steps'], 'fork_t', r['fork_t'])
else:
    fork = pickle.load(open(f'{mode[3:]}/fp_seed{seed:03d}.pkl', 'rb'))
for arm in arms:
    if arm == 'REC':
        continue
    r = N.make(arm, env, Stub(), tools, seed, out / arm, fork).run()
    print('RESULT', task, seed, arm, 'success', r['success'], 'steps', r['steps'], 'queries', r['queries'], 'fork_t', r['fork_t'])
    for e in r['events']:
        print('  EV', json.dumps(e)[:400])
    if 'ladder' in r:
        print('  LADDER', json.dumps(r['ladder'])[:1500]); print('  TESTS', json.dumps(r['tests'])[:800])
    S = np.load(out / arm / 'steps' / f's_seed{seed:03d}.npz', allow_pickle=True)
    T = json.load(open(out / arm / 'traj' / f'env01_ep{seed:04d}_traj.json'))
    print('  steps lens', sorted({S[k].shape[0] for k in S.files}), 'flim', T.get('gripper_force_limit'))
env.close()
