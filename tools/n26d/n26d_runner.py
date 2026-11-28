"""N26-D runner. Imports tools/n26c/n26c_runner.py UNCHANGED (and through it t25d, t25c, m25e, m25g, m25c, f2, f4, f5).
Forms: results/n26d/NOTES.md.
  Hidden mass (--mass K): after the fork-point restore (inside run(), at the first install_hook call, before the policy
     is queried again) the object body's mass and principal inertia (task._mp_body_id) are multiplied by K; the stock
     values are put back after the episode. Nothing tells the policy or the wrapper.
  Arms: OFF20 (N26-C), OFF3 (T25-D), LAD2 (N26-C), and LAD2 variants run with M25-G's module constants LEVELS / MARGIN
     swapped for that episode only (restored afterwards):
     LADX   levels 1.5, 2, 3, 4, 6, 8, 12, 20 N; carrying cap one level above (.., 4 -> 6, 6 -> 8, 8 -> 12, 12 -> 20, 20 -> 20)
     LAD2C2 levels 1.5, 2 N; carrying caps as M25-G (1.5 -> 2, 2 -> 3)
     LAD3   levels 1.5, 2, 3, 4 N; carrying cap two levels above, never above 4 N (1.5 -> 3, 2 -> 4, 3 -> 4, 4 -> 4)
usage: envs/libero/bin/python tools/n26d/n26d_runner.py --child K --nw N --stage S --task T --mode fp:DIR --arms A,B
       --seeds .. --port P [--mass K]
"""
import argparse, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26c'))
import n26c_runner as N  # noqa: E402  (unchanged)
R, C, E, G = N.R, N.C, N.E, N.G
OUT = MPB / 'results/n26d'
VAR = {'LADX': ([1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 20.0], {1.5: 2.0, 2.0: 3.0, 3.0: 4.0, 4.0: 6.0, 6.0: 8.0, 8.0: 12.0, 12.0: 20.0, 20.0: 20.0}),
       'LAD2C2': ([1.5, 2.0], {1.5: 2.0, 2.0: 3.0}),
       'LAD3': ([1.5, 2.0, 3.0, 4.0], {1.5: 3.0, 2.0: 4.0, 3.0: 4.0, 4.0: 4.0})}
ARMS = ('OFF20', 'OFF3', 'LAD2') + tuple(VAR)
K = 1.0                                                            # set by child (--mass)


class Mass:
    """Hidden mass x K, applied at the first install_hook of the episode (after the restore), undone after run()."""

    def install_hook(self):
        if not getattr(self, '_mass_done', False):
            np = self.tools[0]
            m = self.task.sim.model._model
            b = int(self.task._mp_body_id)
            self._mass0 = (float(m.body_mass[b]), np.array(m.body_inertia[b]).copy(), b)
            m.body_mass[b] = self._mass0[0] * K
            m.body_inertia[b] = self._mass0[1] * K
            self._mass_done = True
        return super().install_hook()

    def run(self):
        old = (G.LEVELS, G.MARGIN)
        if self.arm in VAR:
            G.LEVELS, G.MARGIN = VAR[self.arm]
        try:
            r = super().run()
        finally:
            G.LEVELS, G.MARGIN = old
            if getattr(self, '_mass0', None):
                m = self.task.sim.model._model
                b = self._mass0[2]
                m.body_mass[b] = self._mass0[0]; m.body_inertia[b] = self._mass0[1]
        r.update(mass_scale=K, mass_kg_stock=self._mass0[0], mass_kg_run=self._mass0[0] * K,
                 levels=(VAR[self.arm][0] if self.arm in VAR else (G.LEVELS if self.arm == 'LAD2' else None)))
        return r


class OFF3(Mass, R.Offset):
    pass


class OFF20(Mass, N.Offset20):
    pass


class LAD(Mass, N.Lad2):
    pass


def make(arm, env, client, tools, seed, out, fork):
    cls = {'OFF3': OFF3, 'OFF20': OFF20}.get(arm, LAD)
    return cls(env, client, tools, seed, arm, out, snap=fork)


def child(worker, nw, stage, task_name, mode, arms, seeds, port):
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
            if r.get('kind') == 'episode':
                done.add((r['arm'], r['seed']))
    assert mode.startswith('fp:')
    for seed in seeds[worker::nw]:
        todo = [a for a in arms if (a, seed) not in done]
        if not todo:
            continue
        fpp = Path(mode[3:]) / f'fp_seed{seed:03d}.pkl'
        if not fpp.exists():
            rec(dict(kind='no_fork_point', seed=seed, path=str(fpp))); continue
        with fpp.open('rb') as f:
            fork = pickle.load(f)
        for arm in todo:
            for attempt in range(4):
                try:
                    rec(make(arm, env, client, tools, seed, root / arm, fork).run()); break
                except ConnectionClosed as ex:
                    rec(dict(kind='reconnect', arm=arm, seed=seed, attempt=attempt, error=repr(ex)))
                    if attempt == 3:
                        rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex))); break
                    time.sleep(5); client = make_client('127.0.0.1', port)
                except Exception as ex:
                    import traceback
                    rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex), tb=traceback.format_exc()[-1500:])); break
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True); ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', required=True); ap.add_argument('--task', required=True); ap.add_argument('--mode', required=True)
    ap.add_argument('--arms', required=True); ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True); ap.add_argument('--mass', type=float, default=1.0)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in ARMS for x in arms), arms
    K = a.mass
    sys.exit(child(a.child, a.nw, a.stage, a.task, a.mode, arms, [int(x) for x in a.seeds.split(',')], a.port))
