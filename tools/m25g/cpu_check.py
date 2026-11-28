"""M25-G CPU check of LADDER (no policy server; a stub returns a constant 'hold still, closed' chunk). Test only:
output results/m25g/cpucheck. usage: envs/libero/bin/python tools/m25g/cpu_check.py SEED"""
import json, pickle, sys
from pathlib import Path
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25g')
import m25g_runner as R
seed = int(sys.argv[1])
tools = R.f2.p2._setup(); np = tools[0]
out = Path('/ssd_4TB/devashri/mpb/results/m25g/cpucheck') / f's{seed}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3]('Egg', log_dir=str(out / '_scratch'), camera_size=256)
fork = pickle.load(open(R.FP / f'fp_seed{seed:03d}.pkl', 'rb'))
class Stub:
    def infer(self, el):
        return dict(actions=np.tile(np.r_[np.zeros(6), 1.0], (10, 1)), noise_sha='stub')
R.f2.MAX_STEPS = fork['t'] + 260
ep = R.Ladder(env, Stub(), tools, seed, 'LADDER', out / 'LADDER', snap=fork)
r = ep.run()
print('RESULT', json.dumps({k: r[k] for k in ('success', 'refused', 'steps', 'G', 'reopens', 'ladder', 'tests', 'fork_t')}))
env.close()
