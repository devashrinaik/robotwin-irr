"""JOB F4 Step 3 runner: five arms forked from F2's on-disk FORK POINT snapshots (results/f4/NOTES.md).

Reuses tools/f2/f2_runner.py unchanged (imported): bind, caps, noise seeds, the per-substep egg-force hook and every
output file. Episode4.run is F2's Episode.run copied; the only additions are marked "F4:".
  W34 / W46 : a[6] = min(a[6], 1 - L/40 mm) from the FORK POINT (as F2 W40).
  TP36/42/48: per-substep wrapper on task._pre_action: while the policy's raw command is close and the measured joint
              gap <= G, the closing force cap is latched to 3 N; the next OPENING COMMAND restores 20 N.
  REC       : (smoke only) F2's REC re-run from the on-disk snapshot, for the reproduction print.
Outputs under results/f4/<stage>/<ARM>/ as F2, plus tp/ (per-substep gap and cap, TP arms) and records w<k>.jsonl.
usage: envs/libero/bin/python tools/f4/f4_runner.py --child K --nw N --stage smoke|full --seeds 0,1,2 --port P
"""
import argparse, collections, copy, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/f2'))
import f2_runner as f2  # noqa: E402  (unchanged)

FP = MPB / 'results/f2/full/forkpoints'
WLIM = {'W34': 1 - 34 / 40, 'W46': 1 - 46 / 40}            # a <= 0.15 / a <= -0.15
TPG = {'TP34': 0.036, 'TP40': 0.042, 'TP46': 0.048}        # switch gap (m)
FCAPS = {'FC2': 2.0, 'FC4': 4.0, 'FC6': 6.0}               # Amendment 1: constant cap from the FORK POINT (as F2 FC3)
ARMS = {'smoke': ['W34', 'W46', 'TP34', 'TP40', 'TP46', 'REC'], 'smoke2': ['TP34', 'TP40', 'TP46', 'FC2', 'FC4', 'FC6'],
        'full': ['W34', 'W46', 'TP34', 'TP40', 'TP46', 'FC2', 'FC4', 'FC6']}


class Episode4(f2.Episode):

    def caps(self):
        fr = self.task.sim.model.actuator_forcerange
        c = []
        for k, i in enumerate(self.ids):           # closing-direction limit of finger k
            c.append(-fr[i][0] if self.close_sign[k] < 0 else fr[i][1])
        return c

    def install_tp(self, G):                        # F4
        np, task = self.tools[0], self.task
        TP = self.TP

        def pre(action, policy_step=False, _o=type(task)._pre_action):
            q = self.fq()
            gap = float(q[0] - q[1])
            prev = TP.get('prev_gap', gap)
            if TP['closing'] and not TP.get('was_closing'):                    # D1: gap when this closing began
                TP['start_gap'] = gap
            TP['was_closing'] = TP['closing']
            # D1: latch where the gap crosses G mid-substep (previous substep's gap rate), not at the first row <= G
            if G is not None and TP['closing'] and not TP['latched'] and gap + 0.5 * min(gap - prev, 0.0) <= G:
                TP['latched'] = True
                self.set_cap(f2.FCAP)
                TP['events'].append(dict(t=self.t, row=len(task._mp_buf), gap=gap, prev_gap=prev,
                                         start_gap=TP['start_gap'], inside=bool(TP['start_gap'] <= G)))
            TP['prev_gap'] = gap
            c = self.caps()
            TP['rows'].append((len(task._mp_buf), self.t, gap, c[0], c[1], int(TP['latched']), int(TP['closing'])))
            _o(task, action, policy_step)
        task._pre_action = pre

    def run(self):
        np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = self.tools
        env, task = self.env, self.task
        t0 = time.time()
        task._mp_buf = None
        env.seed(self.seed)
        obs = env.reset()
        self.bind()
        self.reset_cap()
        assert self.snap is not None, 'F4 runs forks only'
        plan, self.t, obs = gf.restore(env, self.snap['gf'])
        S = copy.deepcopy(self.snap['loop'])
        self.L, self.E = S['L'], S['E']
        self.E['n'] = len(task._mp_buf)
        self.q, self.prev_raw, self.C = S['q'], S['prev_raw'], None
        self.first_close_t, self.fork = S['first_close_t'], None
        if self.arm in FCAPS:                                                  # Amendment 1: as F2 FC3
            self.set_cap(FCAPS[self.arm])
        self.install_hook()
        tp = self.arm in TPG or self.arm in FCAPS                                                  # F4
        self.TP = dict(closing=False, latched=False, events=[], rows=[])
        if tp:
            self.install_tp(TPG.get(self.arm))                                 # FC arms: G None, log only
        lang = env.language_instruction
        success = False
        wrap = True
        try:
            while self.t < f2.MAX_STEPS:
                t = self.t
                if t < f2.WAIT:
                    pol = np.asarray(DUMMY, dtype=np.float64); raw, qflag = -1.0, 0
                else:
                    qflag = 0
                    if not plan:
                        el, _ = build_element(obs, lang, 224, image_tools)
                        self.nq = getattr(self, 'nq', 0) + 1                   # V-D2: forced connection drop, first attempt
                        if getattr(self, 'drop_at', None) == self.nq:
                            self.L['vd2_drop'] = dict(t=t, q=self.q)
                            self.client._ws.close()
                        ns = self.noise_seed(self.q)
                        res = self.client.infer(dict(el, noise_seed=ns))
                        chunk = np.asarray(res['actions'])
                        Q = self.L['queries']
                        for k, v in (('img', el['observation/image']), ('wrist', el['observation/wrist_image']),
                                     ('state', el['observation/state']), ('chunk', chunk), ('noise_seed', ns),
                                     ('t', t), ('q', self.q), ('mj', gf.mj_state(task)), ('arm', self.arm)):
                            Q[k].append(v)
                        Q['noise_sha'].append(res.get('noise_sha', ''))
                        Q['prompt'].append(el['prompt'])
                        plan.extend(chunk[:f2.REPLAN]); self.q += 1; qflag = 1
                    pol = np.array(plan.popleft(), dtype=np.float64); raw = float(pol[6])
                closing = t >= f2.WAIT and raw > 0 and self.prev_raw <= 0
                opening = t >= f2.WAIT and raw <= 0 and self.prev_raw > 0
                if closing:
                    self.C = dict(t0=t, q0=self.fq(), moved=np.zeros(2, bool), stopped=False, prevq=self.fq(),
                                  wait=False)
                if opening:
                    self.C = None
                    if self.arm in TPG and self.TP['latched']:                              # F4: un-latch, stock cap
                        self.TP['latched'] = False
                        self.reset_cap()
                if tp:                                                         # F4
                    self.TP['closing'] = t >= f2.WAIT and raw > 0
                a = pol.copy()
                if self.arm in WLIM:                                           # F4
                    a[6] = min(a[6], WLIM[self.arm])
                waiting = False
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                stop_now = False
                if self.C is not None and not self.C['stopped']:
                    self.C['moved'] |= np.abs(qn - self.C['q0']) >= f2.MOVE_MIN
                    if self.C['moved'].all() and (np.abs(qn - self.C['prevq']) < f2.STOP_TOL).all():
                        self.C['stopped'] = stop_now = True
                    self.C['prevq'] = qn
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', int(stop_now)),
                             ('stopped', int(bool(self.C and self.C['stopped']))),
                             ('hold', int('format_action' in self.gripper.__dict__)), ('wait', int(waiting))):
                    St[k].append(v)
                self.prev_raw = raw
                self.t += 1
                if done:
                    success = True
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            task.__dict__.pop('_pre_action', None)                             # F4
            self.hold_off()
            self.reset_cap()
        task._mp_flim = FCAPS.get(self.arm, f2.FCAP if self.arm in TPG else f2.F_DEFAULT)   # F4: TP as FC3; FC: F
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, f2.TASK, None)
        task._mp_flim = f2.F_DEFAULT
        for sub, data in (('steps', self.L['steps']), ('queries', self.L['queries'])):
            (self.out / sub).mkdir(parents=True, exist_ok=True)
            d = {k: np.asarray(v) for k, v in data.items() if k not in ('prompt', 'arm', 'noise_sha')}
            np.savez_compressed(self.out / sub / f'{sub[0]}_seed{self.seed:03d}.npz', **d)
        (self.out / 'queries' / f'q_seed{self.seed:03d}.json').write_text(json.dumps(dict(
            prompt=sorted(set(self.L['queries']['prompt'])), noise_sha=self.L['queries']['noise_sha'],
            arm=self.L['queries']['arm'], hold_events=self.L['hold_events'])))
        (self.out / 'egg').mkdir(parents=True, exist_ok=True)
        e = np.asarray(self.E['rows'], dtype=float).reshape(-1, 8)
        np.savez_compressed(self.out / 'egg' / f'e_seed{self.seed:03d}.npz', row=e[:, 0].astype(int),
                            floor_N=e[:, 1], carton_N=e[:, 2], basket_N=e[:, 3], support_N=e[:, 1:4].sum(axis=1),
                            other_N=e[:, 4], fingers_N=e[:, 5], finger1_any_N=e[:, 6], finger2_any_N=e[:, 7],
                            class_bodies=np.array(json.dumps(self.class_bodies)),
                            finger1_bodies=np.array(self.finger_bodies[0]), finger2_bodies=np.array(self.finger_bodies[1]))
        if tp:                                                                 # F4
            (self.out / 'tp').mkdir(parents=True, exist_ok=True)
            r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 7)
            np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int),
                                t=r[:, 1].astype(int), gap=r[:, 2], cap1=r[:, 3], cap2=r[:, 4], latched=r[:, 5],
                                closing=r[:, 6])
            (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(self.TP['events']))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    first_close_t=self.first_close_t, fork_q=self.snap['q'], fork_t=self.snap['t'],
                    trajectory=str(path), n_rows=len(e), wall_s=round(time.time() - t0, 1),
                    tp_switches=len(self.TP['events']))


def child(worker, nw, stage, seeds, port):
    tools = f2.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/f4' / stage
    root.mkdir(parents=True, exist_ok=True)
    env = make_env(f2.TASK, log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / f'w{worker}.jsonl').open('a')

    def rec(r):
        log.write(json.dumps(r) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r), flush=True)

    done = set()                                          # D2: episodes already recorded are not re-run
    for f in root.glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                done.add((r['arm'], r['seed']))
    from websockets.exceptions import ConnectionClosed
    if stage == 'vd2':                                    # V-D2: explicit (arm, seed) list, one forced drop each
        pairs = [tuple(x) for x in json.loads((root / 'pairs.json').read_text())][worker::nw]
        plan_ = [(s_, [a_]) for a_, s_ in pairs]
    else:
        plan_ = [(s_, [a for a in ARMS[stage] if (a, s_) not in done]) for s_ in seeds[worker::nw]]
    for seed, todo in plan_:
        if not todo:
            continue
        with (FP / f'fp_seed{seed:03d}.pkl').open('rb') as f:
            fork = pickle.load(f)
        for arm in todo:
            for attempt in range(4):
                try:
                    ep = Episode4(env, client, tools, seed, arm, root / arm, snap=fork)
                    if stage == 'vd2' and attempt == 0:
                        ep.drop_at = 3
                    rec(ep.run())
                    break
                except ConnectionClosed as ex:            # D2: reconnect, re-run this episode from its fork snapshot
                    rec(dict(kind='reconnect', arm=arm, seed=seed, attempt=attempt, error=repr(ex)))
                    if attempt == 3:
                        rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex)))
                        break
                    time.sleep(5)
                    client = make_client('127.0.0.1', port)
                except Exception as ex:                   # recorded, the next arm runs
                    import traceback
                    rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex), tb=traceback.format_exc()[-1500:]))
                    break
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True)
    ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', choices=['smoke', 'smoke2', 'full', 'vd2'], required=True)
    ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    sys.exit(child(a.child, a.nw, a.stage, [int(x) for x in a.seeds.split(',')], a.port))
