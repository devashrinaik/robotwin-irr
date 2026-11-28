"""M25-E CPU check (no policy server): restore a real M25-C Part 1 REC fork point, run the CEN wrapper (centre + close),
then stop a few steps after the policy would be re-queried (stub client returns a constant 'hold, closed' chunk).
Reports per episode the centring info, the measured hand speed during centring (recorder tcp_v, every substep), and
the error per step. Test only: output results/m25e/cpucheck.
usage: envs/libero/bin/python tools/m25e/cpu_check.py TASK SEED ARM"""
import json, pickle, sys
from pathlib import Path
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25e')
import m25e_runner as R
task, seed, arm = sys.argv[1], int(sys.argv[2]), sys.argv[3]; R.TASK = task
tools = R.p2._setup(); np = tools[0]
out = Path('/ssd_4TB/devashri/mpb/results/m25e/cpucheck') / f'{task}_{seed}_{arm}'; out.mkdir(parents=True, exist_ok=True)
env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
fork = pickle.load(open(f'/ssd_4TB/devashri/mpb/results/m25c/p1_{task}/forkpoints/fp_seed{seed:03d}.pkl', 'rb'))
class Stub:
    def infer(self, el):
        return dict(actions=np.tile(np.r_[np.zeros(6), 1.0], (10, 1)), noise_sha='stub')
R.MAX_STEPS = fork['t'] + R.CEN_MAX + R.WAIT_MAX + 8
ep = R.Episode(env, Stub(), tools, seed, arm, out / arm, snap=fork)
r = ep.run()
z = np.load(r['trajectory']); s = np.load(out / arm / 'steps' / f's_seed{seed:03d}.npz')
cs = z['control_step']; cen = s['cen']; n_pre = len(s['t']) - len(cen)
cen_t = s['t'][n_pre:][cen == 1]
m = np.isin(cs - 1, cen_t)
sp = np.linalg.norm(z['tcp_v'][m], axis=1)
I = r['cen']
print(task, seed, arm, 'fork_t', r['fork_t'], 'err0_mm', I['err0_mm'], 'corr mm (across, along, vert)', I['corr_across_mm'], I['corr_along_mm'],
      I['corr_vertical_mm'], 'resid', I['resid_mm'], 'converged', I['converged'], 'centre steps', I['steps'], 'close steps', I['close_steps'],
      'pad gap mm', round(I['pad_gap_mm'], 1), '| measured hand speed during centring: max %.4f m/s, median %.4f' % (sp.max(), np.median(sp)) if len(sp) else 'no centring rows',
      '| cen phases', {k: int((cen == k).sum()) for k in (0, 1, 2)}, '| queries after', int(s['query'][n_pre:][cen == 0].sum()), '| pads both >0 at end', bool(z['contact_f_L'][-1] > 0 and z['contact_f_R'][-1] > 0),
      '| cap', env.env.sim.model.actuator_forcerange[ep.ids].tolist())
ps = [round(float(np.linalg.norm(z['tcp_v'][np.isin(cs - 1, [tt])], axis=1).max()), 4) for tt in cen_t[:12]]
print('   per-step max hand speed, first 12 centring steps:', ps, '| centring steps with any substep > 0.02 m/s:', int(sum(np.linalg.norm(z['tcp_v'][np.isin(cs - 1, [tt])], axis=1).max() > 0.02 for tt in cen_t)))
exe = s['exe'][-len(cen):]; mv_t = s['t'][n_pre:][(cen == 1) & (np.abs(exe[:, :3]).sum(axis=1) > 0)]
ho_t = s['t'][n_pre:][(cen == 1) & (np.abs(exe[:, :3]).sum(axis=1) == 0)]
spd = lambda T: [float(np.linalg.norm(z['tcp_v'][np.isin(cs - 1, [tt])], axis=1).max()) for tt in T]
print('   MOVING steps', len(mv_t), 'max speed %.4f' % max(spd(mv_t), default=0), 'steps > 0.02:', sum(x > 0.02 for x in spd(mv_t)), '| HOLD steps', len(ho_t), 'max %.4f' % max(spd(ho_t), default=0))
env.close()
