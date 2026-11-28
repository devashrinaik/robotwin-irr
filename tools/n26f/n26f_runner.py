"""N26-F runner (GPU parts 2, 3, 4). Imports tools/n26c/n26c_runner.py UNCHANGED (and through it t25d, t25c, m25e, m25g,
m25c, f2, f4, f5). New code only here. Forms: results/n26f/NOTES.md.
  Every arm additionally logs, per control step from the fork (or from the start for REC), the wrist force sensor
     'gripper0_force_ee' and 'gripper0_torque_ee' (sensor site frame) with the site's rotation matrix, the step index and
     the finger qpos -> <arm>/wrist/w_seedNNN.npz. (Pad forces per substep and the executed action per step are already in
     traj/ and steps/.)
  REC    M25-C's Episode unchanged (stock; --mode parent saves the fork point = the query snapshot before the first closing
         command, as N26-C Part 1).
  OFF3   T25-D's Offset unchanged (stored offset (-20, 0) mm from results/m25h/p1/memory.json, 3 N from the fork).
  OFF20  N26-C's Offset20 (the same with the stock 20 N).
  OFF3P  T25-D's Offset with its module constant OFFSET swapped for this episode for the offset in --offset-json
         (Part 3: pi0's own stored offset; restored afterwards).
  Friction look-alike (--friction F, Part 4): at the first install_hook of the episode (after the fork-point restore, before
     the policy is queried again) the sliding friction (pair_friction[0:2]) of every explicit contact pair between a pad
     geom and an object geom is multiplied by F, as M25-G's window map did; the values are read back from the loaded model
     and recorded per episode; the stock values are put back after the episode.
usage: envs/libero/bin/python tools/n26f/n26f_runner.py --child K --nw N --stage S --task T --mode parent|fp:DIR
       --arms A,B --seeds .. --port P [--friction F] [--offset-json FILE]
"""
import argparse, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26c'))
import n26c_runner as N  # noqa: E402  (unchanged)
R, C, E, G, M = N.R, N.C, N.E, N.G, N.M
OUT = MPB / 'results/n26f'
ARMS = ('REC', 'OFF3', 'OFF20', 'OFF3P')
FR = 1.0                                                           # set by child (--friction)
OFFP = None                                                        # set by child (--offset-json): (along, across) mm
PADS = ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')


class Wrist:
    """Per-step wrist force/torque log; env.step wrapped on the instance for this episode only."""

    def run(self):
        import mujoco
        np = self.tools[0]
        env = self.env
        task = env.env
        m, d = task.sim.model._model, task.sim.data._data
        sf = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, 'gripper0_force_ee')
        st = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, 'gripper0_torque_ee')
        site = int(m.sensor_objid[sf])
        af, at = int(m.sensor_adr[sf]), int(m.sensor_adr[st])
        W = dict(t=[], f=[], tq=[], R=[], fq=[], pc=[], prev=-1.0)
        PG = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PADS]
        orig = env.step

        def priv():                                                # = T25-C's Sensing.priv (PRIVILEGED, logged only)
            d = task.sim.data._data                                # FIX 19:25: the live sim (robosuite rebuilds it on reset)
            p1, p2 = np.array(d.geom_xpos[PG[0]]), np.array(d.geom_xpos[PG[1]])
            mid = 0.5 * (p1 + p2); u = p2 - p1; u[2] = 0.0; u /= np.linalg.norm(u); v = np.cross([0.0, 0.0, 1.0], u)
            c = np.array(d.xipos[task._mp_body_id], dtype=float) - mid
            return dict(across_mm=round(float(c @ u) * 1e3, 2), along_mm=round(float(c @ v) * 1e3, 2),
                        vertical_mm=round(float(c[2]) * 1e3, 2), dist_mm=round(float(np.linalg.norm(c)) * 1e3, 2))

        def step(a, *x, **k):
            t = int(getattr(self, 't', -1))
            a6 = float(np.asarray(a, dtype=float)[6])
            if a6 > 0 and W['prev'] <= 0:                          # sent gripper command crosses to close (before the step)
                W['pc'].append(dict(t=t, **priv()))
            W['prev'] = a6
            out = orig(a, *x, **k)
            d = task.sim.data._data                                # FIX 19:25: the live sim, read after every step
            W['t'].append(t); W['f'].append(np.array(d.sensordata[af:af + 3])); W['tq'].append(np.array(d.sensordata[at:at + 3]))
            W['R'].append(np.array(d.site_xmat[site])); W['fq'].append(np.array(d.qpos[list(task.robots[0]._ref_gripper_joint_pos_indexes)]))
            return out
        env.step = step
        try:
            r = super().run()
        finally:
            env.__dict__.pop('step', None)
        (self.out / 'wrist').mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.out / 'wrist' / f'w_seed{self.seed:03d}.npz', t=np.array(W['t'], int),
                            force=np.array(W['f']).reshape(-1, 3), torque=np.array(W['tq']).reshape(-1, 3),
                            site_xmat=np.array(W['R']).reshape(-1, 9), fq=np.array(W['fq']).reshape(-1, 2),
                            sensor_site=mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_SITE, site))
        r.update(wrist_rows=len(W['t']), priv_sent_close=W['pc'][:8])   # PRIVILEGED, logged only
        return r


class Friction:
    """Pad-object sliding friction x FR at the first install_hook (after the restore); undone after run()."""

    def install_hook(self):
        if FR != 1.0 and not getattr(self, '_fr_done', False):
            import mujoco
            m = self.task.sim.model._model
            pg = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PADS]
            og = set(int(g) for g in self.task._mp_obj_geoms)
            pairs = [i for i in range(m.npair) if (m.pair_geom1[i] in pg and m.pair_geom2[i] in og) or (m.pair_geom2[i] in pg and m.pair_geom1[i] in og)]
            assert len(pairs) == 2, pairs
            self._fr0 = {i: m.pair_friction[i].copy() for i in pairs}
            for i in pairs:
                m.pair_friction[i][0:2] *= FR
            nm = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, int(g))
            self._fr_rec = [dict(pair=int(i), geoms=[nm(m.pair_geom1[i]), nm(m.pair_geom2[i])], old=self._fr0[i].tolist(),
                                 new_in_model=m.pair_friction[i].tolist()) for i in pairs]
            self._fr_done = True
        return super().install_hook()

    def run(self):
        try:
            r = super().run()
        finally:
            if getattr(self, '_fr0', None):
                m = self.task.sim.model._model
                for i, v in self._fr0.items():
                    m.pair_friction[i][:] = v
        r.update(friction_scale=FR, friction_pairs=getattr(self, '_fr_rec', None))
        return r


class OffsetP(R.Offset):
    """OFF3P: T25-D's Offset with OFFSET = pi0's stored offset for this episode (restored afterwards)."""

    def run(self):
        old = R.OFFSET
        R.OFFSET = OFFP
        try:
            return super().run()
        finally:
            R.OFFSET = old


class REC(Wrist, M.Episode):
    pass


class OFF3(Wrist, Friction, R.Offset):
    pass


class OFF20(Wrist, Friction, N.Offset20):
    pass


class OFF3P(Wrist, Friction, OffsetP):
    pass


def make(arm, env, client, tools, seed, out, fork):
    return {'OFF3': OFF3, 'OFF20': OFF20, 'OFF3P': OFF3P}[arm](env, client, tools, seed, arm, out, snap=fork)


def child(worker, nw, stage, task_name, mode, arms, seeds, port):              # = N26-C's child, OUT results/n26f, REC with Wrist
    N.set_task(task_name)
    tools = E.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    root = OUT / stage
    root.mkdir(parents=True, exist_ok=True)
    env = make_env(task_name, log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / f'w{worker}.jsonl').open('a')

    def rec(r):
        log.write(json.dumps(r) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r)[:500], flush=True)
    done = set()
    for f in root.glob('w*.jsonl'):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') in ('episode', 'no_closing_command'):
                done.add((r.get('arm', 'REC'), r['seed']))

    def run(seed, arm, out, fork):
        nonlocal client
        for attempt in range(4):
            try:
                ep = REC(env, client, tools, seed, 'REC', out, snap=None) if arm == 'REC' else make(arm, env, client, tools, seed, out, fork)
                rec(ep.run()); return ep
            except ConnectionClosed as ex:
                rec(dict(kind='reconnect', arm=arm, seed=seed, attempt=attempt, error=repr(ex)))
                if attempt == 3:
                    rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex))); return None
                time.sleep(5); client = make_client('127.0.0.1', port)
            except Exception as ex:
                import traceback
                rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex), tb=traceback.format_exc()[-1500:])); return None

    for seed in seeds[worker::nw]:
        todo = [a for a in arms if (a, seed) not in done]
        if not todo:
            continue
        if mode.startswith('fp:'):
            fpp = Path(mode[3:]) / f'fp_seed{seed:03d}.pkl'
            if not fpp.exists():
                rec(dict(kind='no_fork_point', seed=seed, path=str(fpp))); continue
            with fpp.open('rb') as f:
                fork = pickle.load(f)
        else:
            fpp = root / 'forkpoints' / f'fp_seed{seed:03d}.pkl'
            if ('REC', seed) in done:
                if not fpp.exists():
                    continue
                with fpp.open('rb') as f:
                    fork = pickle.load(f)
            else:
                par = run(seed, 'REC', root / 'REC', None)
                if par is None:
                    continue
                fork = par.fork
                if fork is None:
                    rec(dict(kind='no_closing_command', arm='REC', seed=seed)); continue
                fpp.parent.mkdir(exist_ok=True)
                with fpp.open('wb') as f:
                    pickle.dump(fork, f, protocol=4)
            todo = [a for a in todo if a != 'REC']
        for arm in todo:
            run(seed, arm, root / arm, fork)
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True); ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', required=True); ap.add_argument('--task', required=True); ap.add_argument('--mode', required=True)
    ap.add_argument('--arms', required=True); ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True); ap.add_argument('--friction', type=float, default=1.0)
    ap.add_argument('--offset-json', default=None)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in ARMS for x in arms), arms
    assert ('REC' in arms) == (a.mode == 'parent'), (arms, a.mode)
    FR = a.friction
    if a.offset_json:
        OFFP = tuple(float(x) for x in json.loads(Path(a.offset_json).read_text())['offset_mm'])
    assert ('OFF3P' in arms) == (OFFP is not None)
    sys.exit(child(a.child, a.nw, a.stage, a.task, a.mode, arms, [int(x) for x in a.seeds.split(',')], a.port))
