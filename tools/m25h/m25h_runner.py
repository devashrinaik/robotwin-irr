"""M25-H runner. Imports tools/m25e/m25e_runner.py unchanged (its Episode runs CEN3 for the rerun check).
Arms SEARCH / MEMORY, forked from M25-C Part 1's REC fork points (results/m25c/p1_<food>/forkpoints: the query snapshot
before the first closing command); the restored plan runs as in REC up to the first CLOSING COMMAND, where the wrapper
takes over (policy not queried, plan not consumed). Forms: results/m25h/NOTES.md.
The wrapper reads ONLY: the finger joint gap, the contact normal force on each pad geom (any contact on that pad), and the
hand's own pose (grip site, pad geom positions = the hand's own geometry). The object's position is never read by it
(it is logged for the table only: 'push').
  cap 3 N from the takeover to the end of the episode (recorder _mp_flim 3).
  try at offset (along, across) mm from the fork pose P0 (grip-site position at the takeover; axes fixed at the takeover:
  across u = horizontal unit vector pad L -> pad R, along v = z x u):
    move  : gripper open (-1); waypoints: up 10 mm, to P0 + offset + 10 mm, down to P0 + offset (FLAG: the hand is on the
            table at the fork; sliding the fingertips drags). Target stepped toward each waypoint by <= 1 mm per step
            (<= 2 cm/s), OSC delta = (target - pos) / 0.05 clipped; each waypoint until within 1 mm, at most 60 steps.
            (0, 0) at the fork pose: no move.
    close : gripper +1, arm still, until both fingers moved >= 1 mm and stopped (< 0.1 mm per step), <= 100 steps.
    test  : both pads report contact AND gap >= fully-closed gap + 5 mm; then lift 10 mm at 1 cm/s (20 steps) and hold
            0.3 s (6 steps): both pads still report contact AND |gap change| < 1 mm  ->  good.
    good  : lower 10 mm at 1 cm/s (20 steps + up to 10), clear the plan (fresh query), cap stays 3 N.
    not   : open (gripper -1, arm still, until both fingers moved >= 1 mm and stopped, <= 100 steps; if the close never
            moved them 1 mm, until stopped), next offset.
  all fail: open, return to P0 (move), clear the plan (fresh query), episode marked 'search failed'.
  MEMORY: first try at the food's memory offset (results/m25h/p1/memory.json: per-axis median of the offsets SEARCH
  accepted on seeds 0-9), then the SEARCH order (skipping an identical entry).
Step budget (FLAG): the 600-step limit counts policy steps only; wrapper steps are added (reported as time added).
usage: envs/libero/bin/python tools/m25h/m25h_runner.py --child K --nw N --stage S --task FOOD --arms A,B --seeds .. --port P
"""
import argparse, collections, copy, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/m25e'))
import m25e_runner as E  # noqa: E402  (unchanged)

ORDER = [(0, 0), (10, 0), (-10, 0), (0, 5), (0, -5), (20, 0), (-20, 0), (10, 5), (-10, -5), (10, -5), (-10, 5),
         (30, 0), (-30, 0), (20, 5), (-20, -5), (20, -5), (-20, 5)]
OSC, VSTEP, MOVE_MAX, CLOSE_MAX, CAP, CLEAR = 0.05, 0.001, 60, 100, 3.0, 0.010
GAP_MIN, GAP_TOL = 0.005, 0.001
MEMF = MPB / 'results/m25h/p1/memory.json'


class Search(E.Episode):

    def sense(self):
        """(pad L force, pad R force): sum of contact normal forces on each pad geom, any other geom except the other pad."""
        import mujoco
        np = self.tools[0]
        m, d = self.task.sim.model._model, self.task.sim.data._data
        f = [0.0, 0.0]; fb = np.zeros(6)
        PL, PR = set(self.PL), set(self.PR)
        for i in range(d.ncon):
            c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
            for k, P, Q in ((0, PL, PR), (1, PR, PL)):
                if (g1 in P and g2 not in Q) or (g2 in P and g1 not in Q):
                    mujoco.mj_contactForce(m, d, i, fb); f[k] += abs(fb[0])
        return f

    def run(self):
        import mujoco
        np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = self.tools
        env, task = self.env, self.task
        t0 = time.time()
        task._mp_buf = None
        env.seed(self.seed)
        obs = env.reset()
        self.bind()
        self.reset_cap()
        plan, self.t, obs = gf.restore(env, self.snap['gf'])
        S = copy.deepcopy(self.snap['loop'])
        self.L, self.E = S['L'], S['E']
        self.E['n'] = len(task._mp_buf)
        self.q, self.prev_raw, self.C = S['q'], S['prev_raw'], None
        self.first_close_t, self.fork = S['first_close_t'], None
        self.install_hook()
        self.cen_geom()                                                    # pad geom lists (hand geometry only)
        m, d = task.sim.model._model, task.sim.data._data
        site = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, 'gripper0_grip_site')
        jids = [int(np.flatnonzero(m.jnt_qposadr == qi)[0]) for qi in self.qidx]
        rng = m.jnt_range[jids]                                            # finger 1 closes toward its low end, finger 2 its high end
        closed_gap = float(rng[0][0] - rng[1][1])                          # fully closed gap (q1 - q2 at the closing limits)
        pos = lambda: d.site_xpos[site].copy()
        obj = lambda: np.array(d.xipos[task._mp_body_id], dtype=float)    # logging only (push), never used to act
        order = list(ORDER)
        mem = None
        if self.arm == 'MEMORY':
            mem = tuple(json.loads(MEMF.read_text())[E.TASK]['offset_mm'])
            order = [mem] + [o for o in ORDER if tuple(map(float, o)) != tuple(map(float, mem))]
        SR = dict(state='pending', t_start=None, t_end=None, tries=[], accepted=None, failed=False, memory=mem,
                  closed_gap_mm=closed_gap * 1e3, push_mm=None, obj0=None)
        X = {}
        lang = env.language_instruction
        success, reopens, W = False, 0, 0
        self.prev_sent = float(self.prev_raw)
        task.horizon = max(int(task.horizon), E.MAX_STEPS + 4000)          # the loop stops itself (policy steps <= 600)

        def move_cmd(goal, g):
            cur = X['tgt']; dv = goal - cur; n = float(np.linalg.norm(dv))
            X['tgt'] = goal.copy() if n <= VSTEP else cur + dv * (VSTEP / n)
            a = np.zeros(7); a[:3] = np.clip((X['tgt'] - pos()) / OSC, -1, 1); a[6] = g; return a

        def goal_of(off):
            return SR['P0'] + off[0] * 1e-3 * SR['v'] + off[1] * 1e-3 * SR['u']

        def start_try(k):
            g = goal_of(order[k]); up = np.array([0, 0, CLEAR])
            wps = [g] if np.linalg.norm(pos() - g) < 0.001 else [pos() + up, g + up, g]
            X.clear(); X.update(k=k, ph='move', n=0, m=0, tgt=pos(), wps=wps, goal=g, hand_start=pos().tolist())
            SR['state'] = 'try'
        try:
            while self.t - W < E.MAX_STEPS:                                 # FLAG: wrapper steps W are added to the 600
                t = self.t
                active = SR['state'] not in ('pending', 'done')
                qflag = 0
                if active:
                    pol = np.zeros(7); raw = float(self.prev_raw)
                elif t < E.WAIT:
                    pol = np.asarray(DUMMY, dtype=np.float64); raw = -1.0
                else:
                    if not plan:
                        el, _ = build_element(obs, lang, 224, image_tools)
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
                        plan.extend(chunk[:E.REPLAN]); self.q += 1; qflag = 1
                    pol = np.array(plan.popleft(), dtype=np.float64); raw = float(pol[6])
                closing = (not active) and t >= E.WAIT and raw > 0 and self.prev_raw <= 0
                opening = (not active) and t >= E.WAIT and raw <= 0 and self.prev_raw > 0
                if closing and SR['state'] == 'pending':                   # takeover at the first closing command
                    mujoco.mj_forward(m, d)
                    pL = d.geom_xpos[self.PL].mean(axis=0); pR = d.geom_xpos[self.PR].mean(axis=0)
                    u = (pR - pL).copy(); u[2] = 0.0; u /= np.linalg.norm(u)
                    v = np.cross([0.0, 0.0, 1.0], u)
                    SR.update(t_start=t, P0=pos(), u=u, v=v, obj0=obj().tolist())
                    self.set_cap(CAP)
                    start_try(0); active = True
                if opening and SR['state'] == 'done':
                    reopens += 1
                a = pol.copy()
                ph = X.get('ph') if active else None
                if active:
                    if ph in ('move', 'home'):
                        a = move_cmd(X['wps'][0], -1.0)
                    elif ph == 'close':
                        a = np.zeros(7); a[6] = 1.0
                    elif ph in ('lift', 'lower'):
                        k = X['n']
                        dz = min(0.0005 * (k + 1), 0.010) if ph == 'lift' else max(0.010 - 0.0005 * (k + 1), 0.0)
                        a = np.zeros(7); a[:3] = np.clip((X['z0'] + np.array([0, 0, dz]) - pos()) / OSC, -1, 1); a[6] = 1.0
                    elif ph == 'open':
                        a = np.zeros(7); a[6] = -1.0
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq(); gap = float(qn[0] - qn[1])
                if active:
                    X['n'] += 1
                    if ph in ('move', 'home'):
                        X['m'] += 1
                        w = X['wps'][0]
                        if (np.linalg.norm(X['tgt'] - w) < 1e-9 and np.linalg.norm(pos() - w) < 0.001) or X['m'] >= MOVE_MAX:
                            X['wps'].pop(0); X['m'] = 0
                        if not X['wps']:
                            if ph == 'move':
                                X.update(ph='close', n=0, q0=qn, prevq=qn, moved=np.zeros(2, bool), move_steps=X['n'],
                                         move_err_mm=float(np.linalg.norm(pos() - X['goal']) * 1e3))
                            else:
                                SR.update(state='done', t_end=t + 1, obj_end=obj().tolist()); plan.clear(); self.prev_raw = -1.0; raw = -1.0
                    elif ph == 'close':
                        X['moved'] |= np.abs(qn - X['q0']) >= E.MOVE_MIN
                        rest = X['moved'].all() and (np.abs(qn - X['prevq']) < E.STOP_TOL).all()
                        X['prevq'] = qn
                        if rest or X['n'] >= CLOSE_MAX:
                            fL, fR = self.sense()
                            T = dict(offset=list(order[X['k']]), t=t + 1, move_steps=X['move_steps'], move_err_mm=X['move_err_mm'],
                                     close_steps=X['n'], gap_mm=gap * 1e3, pads=[fL, fR], obj=obj().tolist(), hand=pos().tolist(),
                                     goal=X['goal'].tolist(), hand_start=X['hand_start'])
                            X['T'] = T
                            if fL > 0 and fR > 0 and gap >= closed_gap + GAP_MIN:
                                X.update(ph='lift', n=0, z0=pos(), gap0=gap)
                            else:
                                T.update(good=False, why='no two-pad contact' if not (fL > 0 and fR > 0) else 'gap < closed + 5 mm')
                                SR['tries'].append(T)
                                X.update(ph='open', n=0, q0=qn, prevq=qn, moved=np.zeros(2, bool))
                    elif ph == 'lift':
                        if X['n'] >= 26:
                            fL, fR = self.sense(); T = X['T']
                            good = bool(fL > 0 and fR > 0 and abs(gap - X['gap0']) < GAP_TOL)
                            T.update(good=good, lift_pads=[fL, fR], lift_gap_change_mm=(gap - X['gap0']) * 1e3,
                                     why='' if good else ('pad contact lost in the lift' if not (fL > 0 and fR > 0) else 'gap changed >= 1 mm'))
                            SR['tries'].append(T)
                            if good:
                                SR['accepted'] = T['offset']; X.update(ph='lower', n=0)
                            else:
                                X.update(ph='open', n=0, q0=qn, prevq=qn, moved=np.zeros(2, bool))
                    elif ph == 'lower':
                        if (X['n'] >= 20 and abs(pos()[2] - X['z0'][2]) < 0.001) or X['n'] >= 30:
                            SR.update(state='done', t_end=t + 1, obj_end=obj().tolist()); plan.clear(); self.prev_raw = 1.0; raw = 1.0
                    elif ph == 'open':
                        X['moved'] |= np.abs(qn - X['q0']) >= E.MOVE_MIN
                        still = (np.abs(qn - X['prevq']) < E.STOP_TOL).all()
                        X['prevq'] = qn
                        if (still and (X['moved'].all() or X['n'] >= 3)) or X['n'] >= CLOSE_MAX:
                            k = X['k'] + 1
                            if k < len(order):
                                start_try(k)
                            else:
                                SR['failed'] = True
                                up = np.array([0, 0, CLEAR])
                                X.clear(); X.update(ph='home', n=0, m=0, tgt=pos(), wps=[pos() + up, SR['P0'] + up, SR['P0']], goal=SR['P0'])
                W += int(active)
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(active)), ('search', ph or '')):
                    St[k].append(v)
                if not active:
                    self.prev_raw = raw
                self.t += 1
                if done and not active:
                    success = True
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            self.hold_off()
            self.reset_cap()
        if SR.get('obj_end') is not None:                                  # logging only: object displacement over the search
            SR['push_mm'] = float(np.linalg.norm(np.array(SR['obj_end']) - np.array(SR['obj0'])) * 1e3)
        task._mp_flim = CAP
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, E.TASK, None)
        task._mp_flim = E.F_DEFAULT
        for sub, data in (('steps', self.L['steps']), ('queries', self.L['queries'])):
            (self.out / sub).mkdir(parents=True, exist_ok=True)
            dd = {k: np.asarray(v) for k, v in data.items() if k not in ('prompt', 'arm', 'noise_sha')}
            np.savez_compressed(self.out / sub / f'{sub[0]}_seed{self.seed:03d}.npz', **dd)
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
        for k in ('P0', 'u', 'v'):
            if k in SR:
                SR[k] = [float(x) for x in SR[k]]
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(e),
                    wall_s=round(time.time() - t0, 1), reopens=reopens, wrapper_steps=W, search=SR)


def child(worker, nw, stage, seeds, port, task_name, arms):
    E.TASK = task_name
    tools = E.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/m25h' / stage
    root.mkdir(parents=True, exist_ok=True)
    env = make_env(task_name, log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / f'w{worker}.jsonl').open('a')

    def rec(r):
        log.write(json.dumps(r) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r)[:500], flush=True)
    done = set()
    for f in root.glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                done.add((r['arm'], r['seed']))
    fpdir = MPB / f'results/m25c/p1_{task_name}/forkpoints'
    for seed in seeds[worker::nw]:
        fpp = fpdir / f'fp_seed{seed:03d}.pkl'
        if not fpp.exists():
            rec(dict(kind='no_fork_point', seed=seed, path=str(fpp))); continue
        with fpp.open('rb') as f:
            fork = pickle.load(f)
        for arm in arms:
            if (arm, seed) in done:
                continue
            for attempt in range(4):
                try:
                    cls = Search if arm in ('SEARCH', 'MEMORY') else E.Episode
                    ep = cls(env, client, tools, seed, arm, root / arm, snap=fork)
                    rec(ep.run()); break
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
    ap.add_argument('--stage', required=True); ap.add_argument('--task', required=True)
    ap.add_argument('--arms', required=True); ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in ('SEARCH', 'MEMORY', 'CEN3') for x in arms), arms
    sys.exit(child(a.child, a.nw, a.stage, [int(x) for x in a.seeds.split(',')], a.port, a.task, arms))
