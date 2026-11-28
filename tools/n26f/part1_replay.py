"""N26-F Part 1: replay saved episodes from their saved fork point, with the saved policy outputs, through the SAME
wrapper class (tools/n26d/n26d_runner.py make(): N26-C Lad2 / LAD2 variants / T25-D Offset, mass x K re-applied by its
Mass mixin at the first install_hook, exactly as in the rollout). A stub client returns the saved action chunks
(queries/q_seedNNN.npz 'chunk', q >= fork_q, in order) instead of the policy server, so the wrapper takes the same
decisions and the executed actions, per-step and per-substep force caps (the wrapper's own set_cap / latch hook) and
recorder forces are those of the rollout; the replay checks this per step (executed action, and the recorder's pad
forces = the last-substep pad-object normal sums) against the saved steps/ and traj/.
Logged per control step (state after the step; read only, no mj_forward): executed action, finger qpos, per pad (finger1,
finger2): pad-object normal sum, force ON THE OBJECT from that pad in world coordinates (mj_contactForce rotated by the
contact frame, sign by geom order), force-weighted contact point (world), pad geom position + rotation, any-contact normal
sum (every contact on the pad except the other pad = the wrapper's sensed pad_any), signed distance pad geom - object geom
(mj_geomDistance, distmax 5 cm; privileged), object COM; wrist sensor 'gripper0_force_ee' (site frame) + site rotation.
The replay stops (exception after the step) at T_STOP = last needed step + 6; nothing is written by the wrapper
(C.Arrive.save and finalize are replaced in this process only; the wrapper's tp/ file goes to the scratch folder).
usage (via tools/n26f/cpurun.sh): part1_replay.py SET ARM TASK FORKDIR MASS SRC_ARM_DIR JSONL_DIR SEEDS OUTDIR
  SEEDS = comma list; OUTDIR gets r_seedNNN.npz + r_seedNNN.json (check results)."""
import json, pickle, sys, time
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26d'))
import n26d_runner as D  # noqa: E402  (unchanged)
C = D.C
PADS = ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')


class Stop(Exception):
    pass


class Stub:
    def __init__(self, chunks):
        self.chunks, self.i = list(chunks), 0

    def infer(self, el):
        c = self.chunks[self.i]; self.i += 1
        return dict(actions=np.asarray(c), noise_sha='replay')


def episodes(jdir, arm):
    E = {}
    for f in sorted(Path(jdir).glob('w*.jsonl')):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r.get('arm') == arm:
                E[r['seed']] = r
    return E


def t_stop(r):
    ts = [0]
    for x in r.get('tests', []):
        ts.append(x['t'] + x.get('settle_steps', 0) + 26 + 4)          # lift end + 0.2 s
    for a in (r.get('ladder') or {}).get('attempts', []):
        if a.get('t_close3_end') is not None:
            ts.append(a['t_close3_end'] + 1)
    for e in r.get('events', []) or []:                                 # OFF3: first close end
        if e.get('t_close') is not None and e.get('close_steps') is not None:
            ts.append(e['t_close'] + e['close_steps'] + 1); break
    return max(ts) + 6


def main(setname, arm, task, fpd, mass, src, jdir, seeds, out):
    import mujoco
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    D.K = mass; D.N.set_task(task)
    C.Arrive.save = lambda *a, **k: None                                 # this process only: write nothing
    tools = D.E.p2._setup()

    def fin(env, success, ep, tk, err):
        env.env._mp_buf = None; return Path('/dev/null')
    tools = tuple(tools[:7]) + (fin,)
    env = tools[3](task, log_dir=str(MPB / 'results/n26f/part1/scratch/_log'), camera_size=256)
    EP = episodes(jdir, arm)
    for seed in seeds:
        if (out / f'r_seed{seed:03d}.json').exists() or seed not in EP:
            continue
        r = EP[seed]
        T_STOP = t_stop(r)
        qp = Path(src) / 'queries' / f'q_seed{seed:03d}.npz'
        if not qp.exists():                                              # moved by N26-D's disk guard (MOVED.md)
            qp = Path('/hdd_10tb/devashri/mpb_moved_2026-11-25') / qp.relative_to(MPB)
        q = np.load(qp, allow_pickle=True)
        fork = pickle.load(open(Path(fpd) / f'fp_seed{seed:03d}.pkl', 'rb'))
        fq = int(fork['q'])
        chunks = [q['chunk'][i] for i in range(len(q['q'])) if int(q['q'][i]) >= fq]
        ep = D.make(arm, env, Stub(chunks), tools, seed, MPB / 'results/n26f/part1/scratch' / setname / arm, fork)
        task = env.env
        W = {k: [] for k in ('t', 'exe', 'fq', 'nL', 'nR', 'FL', 'FR', 'pL', 'pR', 'gpL', 'gpR', 'gRL', 'gRR', 'aL', 'aR', 'dL', 'dR',
                             'com', 'wf', 'wR', 'rL', 'rR')}
        orig = env.step
        st = {}

        def step(a, *x, **k):
            t = int(getattr(ep, 't', -1))
            o = orig(a, *x, **k)
            m, d = task.sim.model._model, task.sim.data._data
            if not st:
                st['pg'] = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PADS]
                st['og'] = [int(g) for g in task._mp_obj_geoms if m.geom_contype[g] or m.geom_conaffinity[g]]
                sf = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, 'gripper0_force_ee')
                st['af'], st['site'] = int(m.sensor_adr[sf]), int(m.sensor_objid[sf])
                st['qi'] = list(task.robots[0]._ref_gripper_joint_pos_indexes)
            pg, og = st['pg'], st['og']
            buf = np.zeros(6); n = [0.0, 0.0]; F = [np.zeros(3), np.zeros(3)]; P = [np.zeros(3), np.zeros(3)]; A = [0.0, 0.0]
            for i in range(d.ncon):
                c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
                for kk in (0, 1):
                    p, oth = pg[kk], pg[1 - kk]
                    if (g1 == p and g2 != oth) or (g2 == p and g1 != oth):
                        mujoco.mj_contactForce(m, d, i, buf)
                        A[kk] += abs(buf[0])
                        other = g2 if g1 == p else g1
                        if other in og:
                            fr = np.array(c.frame).reshape(3, 3)
                            fw = fr.T @ buf[:3]                          # force on geom2, world
                            fo = fw if g2 == other else -fw              # force ON THE OBJECT from the pad
                            n[kk] += abs(buf[0]); F[kk] += fo; P[kk] += abs(buf[0]) * np.array(c.pos)
            for kk, s in ((0, 'L'), (1, 'R')):
                W['n' + s].append(n[kk]); W['F' + s].append(F[kk]); W['p' + s].append(P[kk] / n[kk] if n[kk] > 0 else np.full(3, np.nan))
                W['gp' + s].append(np.array(d.geom_xpos[pg[kk]])); W['gR' + s].append(np.array(d.geom_xmat[pg[kk]]))
                W['a' + s].append(A[kk])
                ft = np.zeros(6)
                W['d' + s].append(min(mujoco.mj_geomDistance(m, d, pg[kk], g, 0.05, ft) for g in og))
            rf = {'L': 0.0, 'R': 0.0}                                     # recorder's definition (logger._mp_update_contact)
            for i in range(d.ncon):
                c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
                if (g1 in task._mp_pad_geoms and g2 in task._mp_obj_geoms) or (g2 in task._mp_pad_geoms and g1 in task._mp_obj_geoms):
                    mujoco.mj_contactForce(m, d, i, buf); f = abs(buf[0])
                    if f > 0:
                        if g1 in task._mp_pad_L or g2 in task._mp_pad_L: rf['L'] += f
                        elif g1 in task._mp_pad_R or g2 in task._mp_pad_R: rf['R'] += f
            W['rL'].append(rf['L']); W['rR'].append(rf['R'])
            W['t'].append(t); W['exe'].append(np.asarray(a, dtype=float)); W['fq'].append(np.array(d.qpos[st['qi']]))
            W['com'].append(np.array(d.xipos[task._mp_body_id])); W['wf'].append(np.array(d.sensordata[st['af']:st['af'] + 3]))
            W['wR'].append(np.array(d.site_xmat[st['site']]))
            if t >= T_STOP:
                raise Stop()
            return o
        env.step = step
        t0 = time.time(); err = None
        try:
            ep.run()
        except Stop:
            pass
        except Exception as ex:
            import traceback
            err = traceback.format_exc()[-1500:]
        finally:
            env.__dict__.pop('step', None)
        A = {k: np.asarray(v) for k, v in W.items()}
        # checks vs the saved rollout
        S = np.load(Path(src) / 'steps' / f's_seed{seed:03d}.npz')
        Z = np.load(Path(src) / 'traj' / f'env01_ep{seed:04d}_traj.npz')
        tt = A['t']
        sidx = {int(t): i for i, t in enumerate(S['t'])}
        ex_d = max((float(np.abs(A['exe'][i] - S['exe'][sidx[int(t)]]).max()) for i, t in enumerate(tt) if int(t) in sidx), default=np.nan)
        rows = 25 * tt + 24
        okr = rows < len(Z['contact_f_L'])
        fd = float(max(np.abs(A['rL'][okr] - Z['contact_f_L'][rows[okr]]).max(), np.abs(A['rR'][okr] - Z['contact_f_R'][rows[okr]]).max())) if okr.any() else np.nan
        qd = float(np.abs(A['fq'][okr] - Z['grip_qpos'][rows[okr]]).max()) if okr.any() else np.nan
        np.savez_compressed(out / f'r_seed{seed:03d}.npz', **A)
        (out / f'r_seed{seed:03d}.json').write_text(json.dumps(dict(set=setname, arm=arm, seed=seed, t_first=int(tt[0]) if len(tt) else None,
                                                                    t_last=int(tt[-1]) if len(tt) else None, t_stop=T_STOP, steps=len(tt),
                                                                    max_abs_exe_diff=ex_d, max_abs_padforce_diff_N=fd, max_abs_fingerqpos_diff=qd, padforce_def='recorder (task._mp_pad_L/_R x _mp_obj_geoms)', error=err,
                                                                    wall_s=round(time.time() - t0, 1))))
        print(setname, arm, seed, 'steps', len(tt), 'exe diff', ex_d, 'pad force diff', fd, 'err', bool(err), flush=True)
    env.close()


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], float(a[4]), a[5], a[6], [int(x) for x in a[7].split(',')], a[8])
