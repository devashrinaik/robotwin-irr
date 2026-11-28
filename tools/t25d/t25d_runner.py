"""T25-D runner. Imports tools/t25c/t25c_runner.py unchanged (and through it tools/m25e, tools/m25g, f2, f4, f5).
Forms: results/t25d/NOTES.md.
  OFF3 (class Offset = T25-C's Arrive.run copied, ARRIVE replaced by the OFFSET move): forked from the given fork points;
     at EVERY closing command from the fork on: the arm stops; frame fixed at that command (P0 = grip site; u = horizontal
     pad L -> pad R, M25-E's pad geoms, mj_forward first as M25-H's takeover; v = z x u); MOVE exactly as M25-H's MEMORY
     arm (tools/m25h/m25h_runner.py, code copied): gripper -1, waypoints up 10 mm, P0 + offset + 10 mm, P0 + offset, target
     stepped <= 1 mm per step, OSC delta = (target - pos) / 0.05 clipped, each waypoint until within 1 mm or 60 steps; the
     policy is not queried during the move; then CLOSE (a[:6] = 0, gripper +1) until both fingers moved >= 1 mm and
     stopped, or 100 steps; then the policy resumes with a fresh query, the closing command counted as in force.
     Offset = results/m25h/p1/memory.json['Walnut']['offset_mm'] = (along, across) mm. No test, no search, no fallback.
     3 N closing limit from the fork to the end (recorder _mp_flim 3). Every step counts in the 600 (FLAG).
  OFF-LADDER (class OffsetLadder = T25-C's ArriveLadder.run copied, ARRIVE replaced by the OFFSET move): first closing
     command: move, then M25-G's ladder steps a-d with T25-C's sensed 'holds'; later closing commands: move, then the
     wrapper's close with the arm still under step d's cap rule, then a fresh query.
  ARR3 (T25-C's Arrive, unchanged): the rerun check.
  The object's position is never used to act; PRIVILEGED COM - pad midpoint is logged before and after each move.
usage: envs/libero/bin/python tools/t25d/t25d_runner.py --child K --nw N --stage S --task T --fp DIR --arms A,B --seeds .. --port P
"""
import argparse, copy, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/t25c'))
import t25c_runner as C  # noqa: E402  (unchanged)
E, G = C.E, C.G

MEMF = MPB / 'results/m25h/p1/memory.json'
OFFSET = tuple(float(x) for x in json.loads(MEMF.read_text())['Walnut']['offset_mm'])   # (along, across) mm
assert OFFSET == (-20.0, 0.0), OFFSET                                                    # the brief's stored value
OSC, VSTEP, MOVE_MAX, CLEAR = 0.05, 0.001, 60, 0.010                                   # M25-H
CLOSE_MAX = 100
CAP3 = 3.0


class Mover:
    """M25-H's move (copied), started at a closing command; frame fixed at that command."""

    def mv_init(self):
        import mujoco
        m = self.task.sim.model._model
        self.SITE = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, 'gripper0_grip_site')
        E.Episode.cen_geom(self)                                                         # PL / PR pad geoms (hand geometry)

    def pos(self):
        return self.task.sim.data._data.site_xpos[self.SITE].copy()

    def mv_start(self, t):
        import mujoco
        np = self.tools[0]
        m, d = self.task.sim.model._model, self.task.sim.data._data
        mujoco.mj_forward(m, d)                                                          # as M25-H's takeover
        pL = d.geom_xpos[self.PL].mean(axis=0); pR = d.geom_xpos[self.PR].mean(axis=0)
        u = (pR - pL).copy(); u[2] = 0.0; u /= np.linalg.norm(u)
        v = np.cross([0.0, 0.0, 1.0], u)
        P0 = self.pos()
        g = P0 + OFFSET[0] * 1e-3 * v + OFFSET[1] * 1e-3 * u
        up = np.array([0, 0, CLEAR])
        wps = [g] if np.linalg.norm(P0 - g) < 0.001 else [P0 + up, g + up, g]
        M = dict(tgt=P0.copy(), wps=wps, goal=g, m=0, n=0)
        cur = dict(t_cmd=t, v_cmd=self.speed(), P0=[float(x) for x in P0], u=[float(x) for x in u],
                   priv_before=self.priv())                                              # PRIVILEGED, logged only
        return M, cur

    def mv_cmd(self, M):
        np = self.tools[0]
        goal = M['wps'][0]
        c = M['tgt']; dv = goal - c; n = float(np.linalg.norm(dv))
        M['tgt'] = goal.copy() if n <= VSTEP else c + dv * (VSTEP / n)
        a = np.zeros(7); a[:3] = np.clip((M['tgt'] - self.pos()) / OSC, -1, 1); a[6] = -1.0
        return a

    def mv_after(self, M):
        """After env.step: advance the waypoint; True when the move is finished."""
        np = self.tools[0]
        M['n'] += 1; M['m'] += 1
        w = M['wps'][0]
        if (np.linalg.norm(M['tgt'] - w) < 1e-9 and np.linalg.norm(self.pos() - w) < 0.001) or M['m'] >= MOVE_MAX:
            M['wps'].pop(0); M['m'] = 0
        return not M['wps']


class Offset(Mover, C.Sensing, E.Episode):

    def run(self):
        np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = self.tools
        env, task = self.env, self.task
        t0 = time.time()
        task._mp_buf = None
        env.seed(self.seed)
        obs = env.reset()
        self.bind()
        self.reset_cap()
        assert self.snap is not None
        plan, self.t, obs = gf.restore(env, self.snap['gf'])
        S = copy.deepcopy(self.snap['loop'])
        self.L, self.E = S['L'], S['E']
        self.E['n'] = len(task._mp_buf)
        self.q, self.prev_raw, self.C = S['q'], S['prev_raw'], None
        self.first_close_t, self.fork = S['first_close_t'], None
        self.set_cap(CAP3)
        self.install_hook()
        self.sense_init()
        self.mv_init()
        St = self.L['steps']
        if 'off' not in St:
            St['off'] = [-1] * len(St['t'])                              # pre-fork steps (REC)
        lang = env.language_instruction
        success = False
        ph, cur, M, Cl, EV, reopens = 'policy', None, None, None, [], 0
        try:
            while self.t < E.MAX_STEPS:                                   # FLAG: every step counts
                t = self.t
                ph0 = ph
                qflag = 0
                if ph in ('move', 'close'):                               # policy not queried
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
                closing = ph == 'policy' and t >= E.WAIT and raw > 0 and self.prev_raw <= 0
                opening = ph == 'policy' and t >= E.WAIT and raw <= 0 and self.prev_raw > 0
                if opening:
                    reopens += 1
                if closing:                                              # T25-D: arm stops, OFFSET move
                    M, cur = self.mv_start(t)
                    ph = 'move'
                a = pol.copy()
                if ph == 'move':
                    a = self.mv_cmd(M)
                elif ph == 'close':
                    a = np.zeros(7); a[6] = 1.0
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                if ph == 'move':
                    if self.mv_after(M):
                        cur.update(move_steps=M['n'], move_err_mm=float(np.linalg.norm(self.pos() - M['goal']) * 1e3),
                                   t_close=t + 1, priv_after=self.priv())          # PRIVILEGED, logged only
                        ph = 'close'
                        Cl = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                elif ph == 'close':
                    Cl['n'] += 1
                    Cl['moved'] |= np.abs(qn - Cl['q0']) >= E.MOVE_MIN
                    rest = Cl['moved'].all() and (np.abs(qn - Cl['prevq']) < E.STOP_TOL).all()
                    Cl['prevq'] = qn
                    if rest or Cl['n'] >= CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=Cl['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR])
                        EV.append(cur)
                        ph, cur = 'policy', None
                        plan.clear(); self.prev_raw = 1.0; raw = 1.0          # fresh query; closing command in force
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(ph0 != 'policy' or ph != 'policy')),
                             ('off', {'policy': 0, 'move': 1, 'close': 2}[ph0 if ph0 != 'policy' else ph])):
                    St[k].append(v)
                if ph0 == 'policy' and ph == 'policy':
                    self.prev_raw = raw
                self.t += 1
                if done:
                    success = True
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            self.hold_off()
            self.reset_cap()
        if cur is not None:                                              # episode ended inside a move / close
            EV.append(dict(cur, unfinished=ph, n_so_far=(M['n'] if ph == 'move' else Cl['n'])))
        task._mp_flim = CAP3
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, E.TASK, None)
        task._mp_flim = E.F_DEFAULT
        C.Arrive.save(self, np, EV, extra=dict(offset_mm=list(OFFSET)))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), reopens=reopens, offset_mm=list(OFFSET), events=EV)


class OffsetLadder(Mover, C.Sensing, G.Ladder):

    def run(self):
        import mujoco
        f2 = G.f2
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
        m, d = task.sim.model._model, task.sim.data._data
        self.PG = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in C.PAD_NAMES]
        self.EG = set(task._mp_obj_geoms)
        egg_b = int(m.geom_bodyid[sorted(self.EG)[0]])
        self.install_hook()
        self.sense_init()
        self.mv_init()
        St = self.L['steps']
        if 'ladder' not in St:
            St['ladder'] = ['pre'] * len(St['t'])                        # pre-fork steps (REC)
        self.TP = dict(closing=False, latched=False, events=[], rows=[])
        self.G, self.latch_cap = None, f2.FCAP
        self.install_tp_cap()
        LD = dict(state='pending', t_start=None, t_end=None, width=None, width_how=None, tests=[], level=None,
                  margin=None, refused=False, close3_steps=None, move=None)
        X = {}
        LADDER = ('close3', 'settle', 'lift', 'lower', 'open', 'retreat')
        lang = env.language_instruction
        success, refused, reopens = False, False, 0
        self.prev_sent = float(self.prev_raw)
        pos = self.pos
        ar, cur, M, Cl, EV = 'policy', None, None, None, []      # ar: later closing commands (state 'done')

        def move_to(tgt):
            a = np.zeros(7); a[:3] = np.clip((tgt - pos()) / G.OSC, -1, 1); return a
        try:
            while self.t < f2.MAX_STEPS:
                t = self.t
                st0, ar0 = LD['state'], ar
                active = st0 in LADDER or st0 == 'move' or ar0 in ('move', 'close')   # policy not queried
                qflag = 0
                if active:
                    pol = np.zeros(7); raw = float(self.prev_raw)
                elif t < f2.WAIT:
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
                        plan.extend(chunk[:f2.REPLAN]); self.q += 1; qflag = 1
                    pol = np.array(plan.popleft(), dtype=np.float64); raw = float(pol[6])
                free = st0 in ('pending', 'done') and ar0 == 'policy'
                closing = free and t >= f2.WAIT and raw > 0 and self.prev_raw <= 0
                opening = free and t >= f2.WAIT and raw <= 0 and self.prev_raw > 0
                if closing and st0 == 'pending':                         # T25-D: OFFSET move first, then the ladder
                    LD['state'] = 'move'
                    M, cur = self.mv_start(t); cur['first'] = True
                elif closing and st0 == 'done':
                    ar = 'move'
                    M, cur = self.mv_start(t); cur['first'] = False
                if opening and st0 == 'done':
                    reopens += 1
                a = pol.copy()
                ph = LD['state']
                if ph == 'move' or ar == 'move':
                    a = self.mv_cmd(M)
                elif ar == 'close':
                    a = np.zeros(7); a[6] = 1.0
                elif ph == 'close3':
                    a = np.zeros(7); a[6] = 1.0
                elif ph == 'settle':
                    a = np.zeros(7); a[6] = 1.0
                elif ph in ('lift', 'lower'):
                    k = X['n']
                    dz = min(0.0005 * (k + 1), 0.010) if ph == 'lift' else max(0.010 - 0.0005 * (k + 1), 0.0)
                    tgt = X['p0'] + np.array([0, 0, dz]); a = move_to(tgt); a[6] = 1.0
                elif ph == 'open':
                    a = np.zeros(7); a[6] = -1.0
                elif ph == 'retreat':
                    tgt = X['p0'] + np.array([0, 0, min(0.001 * (X['n'] + 1), 0.05)]); a = move_to(tgt); a[6] = -1.0
                if ph == 'done' and self.prev_sent > 0 >= a[6] and self.TP['latched']:   # RCM's un-latch on opening
                    self.TP['latched'] = False
                    self.reset_cap()
                self.TP['closing'] = t >= f2.WAIT and a[6] > 0 and LD['state'] == 'done'
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                # ---- OFFSET move transitions
                if ph == 'move' or ar == 'move':
                    if self.mv_after(M):
                        cur.update(move_steps=M['n'], move_err_mm=float(np.linalg.norm(pos() - M['goal']) * 1e3),
                                   t_close=t + 1, priv_after=self.priv())          # PRIVILEGED, logged only
                        if ph == 'move':                                 # ladder step a starts next step
                            EV.append(cur); LD['move'] = cur; cur = None
                            LD.update(state='close3', t_start=t + 1)
                            self.set_cap(3.0)
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                        else:
                            ar = 'close'; Cl = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                elif ar == 'close':
                    Cl['n'] += 1
                    Cl['moved'] |= np.abs(qn - Cl['q0']) >= f2.MOVE_MIN
                    rest = Cl['moved'].all() and (np.abs(qn - Cl['prevq']) < f2.STOP_TOL).all()
                    Cl['prevq'] = qn
                    if rest or Cl['n'] >= CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=Cl['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR],
                                   latched=bool(self.TP['latched']))
                        EV.append(cur); cur = None
                        ar = 'policy'; plan.clear(); self.prev_raw = 1.0; raw = 1.0
                # ---- ladder transitions (M25-G / T25-C, unchanged)
                elif ph == 'close3':
                    X['n'] += 1
                    fL, fR = self.pads()
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if (fL > 0 and fR > 0) or rest or X['n'] >= G.CLOSE_MAX:
                        if fL > 0 and fR > 0:
                            LD.update(width=float(qn[0] - qn[1]), width_how='two_pad_contact')
                        else:
                            LD.update(width_how='rest_without_two_pad_contact' if rest else 'close_max_without_two_pad_contact')
                        LD['close3_steps'] = X['n']; LD['level'] = 0
                        sL, sR = self.pad_any()                          # T25-D: sensed pads at the end of step a (logged)
                        LD['close3_pads'] = [sL, sR]
                        self.set_cap(G.LEVELS[0])
                        X = dict(prevq=qn, n=0, rest=0)
                        LD['state'] = 'settle'
                elif ph == 'settle':
                    X['n'] += 1
                    X['rest'] = X['rest'] + 1 if (np.abs(qn - X['prevq']) < f2.STOP_TOL).all() else 0
                    X['prevq'] = qn
                    if (X['n'] >= G.SETTLE_MIN and X['rest'] >= 2) or X['n'] >= G.SETTLE_MAX:
                        X = dict(n=0, p0=pos(), e0=float(d.xipos[egg_b][2]), settle_steps=X['n'], sense=[])
                        LD['state'] = 'lift'
                elif ph == 'lift':
                    X['n'] += 1
                    fL, fR = self.pad_any()
                    X['sense'].append((round(float(qn[0] - qn[1]) * 1e3, 3), round(fL, 3), round(fR, 3)))
                    if X['n'] >= 26:
                        gap = float(qn[0] - qn[1])
                        holds = bool(fL > C.HOLD_F and fR > C.HOLD_F and gap > C.HOLD_GAP)    # T25-C: sensed only
                        rise = float(d.xipos[egg_b][2]) - X['e0']                             # privileged, logged only
                        eL, eR = self.pads()
                        lv = G.LEVELS[LD['level']]
                        LD['tests'].append(dict(level=lv, t=t + 1 - 26 - X['settle_steps'], settle_steps=X['settle_steps'],
                                                egg_rise_mm_priv=rise * 1e3, hand_rise_mm=float(pos()[2] - X['p0'][2]) * 1e3,
                                                pads_end=[fL, fR], pads_egg_end=[eL, eR], gap_end_mm=gap * 1e3, holds=holds,
                                                m25g_rule_priv=bool(rise >= G.RISE_MIN and eL > 0 and eR > 0), sensed=X['sense']))
                        if holds:
                            LD['margin'] = G.MARGIN[lv]; self.set_cap(LD['margin'])
                            X = dict(n=0, p0=X['p0'], after='done'); LD['state'] = 'lower'
                        elif LD['level'] + 1 < len(G.LEVELS):
                            X = dict(n=0, p0=X['p0'], after='next'); LD['state'] = 'lower'
                        else:
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open'
                elif ph == 'lower':
                    X['n'] += 1
                    if (X['n'] >= 20 and abs(pos()[2] - X['p0'][2]) < 0.001) or X['n'] >= 30:
                        if X['after'] == 'done':
                            LD.update(state='done', t_end=t + 1)
                            self.G = None if LD['width'] is None else LD['width'] + 0.004
                            self.latch_cap = LD['margin']
                            self.TP['latched'] = True                    # the held grip keeps the margin cap
                            plan.clear()                                 # fresh query
                            self.prev_raw = 1.0                          # the gripper is closed (closing command in force)
                            raw = 1.0
                        else:
                            LD['level'] += 1; self.set_cap(G.LEVELS[LD['level']])
                            X = dict(prevq=qn, n=0, rest=0); LD['state'] = 'settle'
                elif ph == 'open':
                    X['n'] += 1
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if rest or X['n'] >= G.CLOSE_MAX:
                        X = dict(n=0, p0=pos()); LD['state'] = 'retreat'
                elif ph == 'retreat':
                    X['n'] += 1
                    if X['n'] >= 25:
                        LD.update(state='refused', t_end=t + 1, refused=True); refused = True
                St = self.L['steps']
                code = ph if ph != 'done' else ('done:' + ar0 if ar0 != 'policy' else ('done:' + ar if ar != 'policy' else 'done'))
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(not free or ph == 'move' or ar == 'move')), ('ladder', code)):
                    St[k].append(v)
                if free and LD['state'] in ('pending', 'done') and ar == 'policy':
                    self.prev_raw = raw
                self.prev_sent = float(a[6])
                self.t += 1
                if done and st0 not in LADDER:
                    success = True
                    break
                if refused:
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            task.__dict__.pop('_pre_action', None)
            self.hold_off()
            self.reset_cap()
        if cur is not None:
            n_so_far = M['n'] if (LD['state'] == 'move' or ar == 'move') else (Cl['n'] if Cl else None)
            EV.append(dict(cur, unfinished=LD['state'] + '/' + ar, n_so_far=n_so_far))
        task._mp_flim = LD['margin'] or G.LEVELS[-1]                   # as M25-G: recorder limit = the margin cap
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, f2.TASK, None)
        task._mp_flim = f2.F_DEFAULT
        C.Arrive.save(self, np, EV, extra=dict(offset_mm=list(OFFSET)))
        (self.out / 'tp').mkdir(parents=True, exist_ok=True)
        r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 7)
        np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int),
                            t=r[:, 1].astype(int), gap=r[:, 2], cap1=r[:, 3], cap2=r[:, 4], latched=r[:, 5], closing=r[:, 6])
        (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(dict(G=self.G, switches=self.TP['events'], ladder=LD)))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, refused=refused, steps=self.t,
                    queries=self.q, fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), G=self.G, tp_switches=len(self.TP['events']), reopens=reopens,
                    offset_mm=list(OFFSET), ladder={k: v for k, v in LD.items() if k != 'tests'},
                    tests=[{k: v for k, v in x.items() if k != 'sensed'} for x in LD['tests']], events=EV)


def make(arm, env, client, tools, seed, out, fork):
    if arm == 'OFF3':
        return Offset(env, client, tools, seed, arm, out, snap=fork)
    if arm == 'OFF-LADDER':
        return OffsetLadder(env, client, tools, seed, arm, out, snap=fork)
    if arm == 'ARR3':
        return C.make(arm, env, client, tools, seed, out, fork)          # T25-C's Arrive, unchanged (rerun check)
    raise ValueError(arm)


def child(worker, nw, stage, task_name, fpdir, arms, seeds, port):
    E.TASK = task_name
    assert task_name == 'Egg' or 'OFF-LADDER' not in arms
    tools = E.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/t25d' / stage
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
                continue                                                 # a line cut by a crash: that episode reruns
            if r.get('kind') == 'episode':
                done.add((r['arm'], r['seed']))
    for seed in seeds[worker::nw]:
        todo = [a for a in arms if (a, seed) not in done]
        if not todo:
            continue
        fpp = Path(fpdir) / f'fp_seed{seed:03d}.pkl'
        if not fpp.exists():
            rec(dict(kind='no_fork_point', seed=seed, path=str(fpp))); continue
        with fpp.open('rb') as f:
            fork = pickle.load(f)
        for arm in todo:
            for attempt in range(4):
                try:
                    ep = make(arm, env, client, tools, seed, root / arm, fork)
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
    ap.add_argument('--stage', required=True); ap.add_argument('--task', required=True); ap.add_argument('--fp', required=True)
    ap.add_argument('--arms', required=True); ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    sys.exit(child(a.child, a.nw, a.stage, a.task, a.fp, a.arms.split(','), [int(x) for x in a.seeds.split(',')], a.port))
