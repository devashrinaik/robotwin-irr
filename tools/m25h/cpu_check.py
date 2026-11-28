"""M25-H CPU check of SEARCH (no policy server; stub chunk 'hold still, closed'). Test only: results/m25h/cpucheck.
usage: envs/libero/bin/python tools/m25h/cpu_check.py FOOD SEED"""
import json, pickle, sys
from pathlib import Path
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25h')
import m25h_runner as R
food, seed = sys.argv[1], int(sys.argv[2]); R.E.TASK = food
tools = R.E.p2._setup(); np = tools[0]
out = Path('/ssd_4TB/devashri/mpb/results/m25h/cpucheck') / f'{food}_{seed}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](food, log_dir=str(out / '_scratch'), camera_size=256)
fork = pickle.load(open(f'/ssd_4TB/devashri/mpb/results/m25c/p1_{food}/forkpoints/fp_seed{seed:03d}.pkl', 'rb'))
class Stub:
    def infer(self, el):
        return dict(actions=np.tile(np.r_[np.zeros(6), 1.0], (10, 1)), noise_sha='stub')
pass   # MAX_STEPS 600 as the real run
ep = R.Search(env, Stub(), tools, seed, 'SEARCH', out / 'SEARCH', snap=fork)
r = ep.run(); S = r['search']
print('RESULT', food, seed, 'tries', len(S['tries']), 'accepted', S['accepted'], 'failed', S['failed'], 'takeover', S['t_start'], 'end', S['t_end'],
      'push_mm', S['push_mm'], 'closed_gap_mm', S['closed_gap_mm'])
for T in S['tries']:
    print('   ', T['offset'], 'good', T['good'], T['why'], 'gap', round(T['gap_mm'], 1), 'pads', [round(x, 2) for x in T['pads']], 'move', T['move_steps'], round(T['move_err_mm'], 2), 'close', T['close_steps'], 'lift dgap', T.get('lift_gap_change_mm'), 'hand0', np.round(np.array(T['hand_start'])*1e3,1), 'goal', np.round(np.array(T['goal'])*1e3,1), 'hand', np.round(np.array(T['hand'])*1e3,1), 'obj', np.round(np.array(T['obj'])*1e3,1))
env.close()
