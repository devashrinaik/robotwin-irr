"""T25-C Part 1 runner. Imports tools/m25e/m25e_runner.py, tools/m25g/m25g_runner.py (and through it tools/f5, f4, f2)
unchanged. Forms: results/t25c/NOTES.md (Part 1).
  ARR20 / ARR3 (class Arrive, = m25e Episode.run copied, CEN code removed, ARRIVE added): forked from the given fork
     points; at EVERY closing command from the fork on: ARRIVE (gripper -1, arm = the policy's own arm command, policy
     queried as usual, its gripper output ignored) until the hand speed (max |tcp_v| over the step's 25 substeps) has
     been < 1 cm/s on 5 consecutive steps, or 60 steps from the closing command; then CLOSE (a[:6] = 0, gripper +1)
     until both fingers moved >= 1 mm and stopped, or 100 steps; then the policy resumes with a fresh query, the closing
     command counted as in force. ARR3: 3 N closing limit from the fork to the end (recorder _mp_flim 3).
  ARR-LADDER (class ArriveLadder, = m25g Ladder.run copied, ARRIVE added): ARRIVE at the first closing command, then the
     ladder's steps a-d unchanged except HOLDS = both pad forces > 0.5 N (any contact on the pad geom except the other
     pad) and gap > 5 mm at the end of the test lift. Later closing commands: ARRIVE, then the wrapper's close with the
     arm still under step d's cap rule (RCM latch at G), then a fresh query.
  CEN3 / FC3 (m25e Episode unchanged) and RCM (f5 Episode5 unchanged): rerun checks.
  The object's position is never used to act; at each wrapper close start the true COM - pad midpoint offset is LOGGED
  (privileged), read without mj_forward.
usage: envs/libero/bin/python tools/t25c/t25c_runner.py --child K --nw N --stage S --task T --fp DIR --arms A,B --seeds .. --port P
"""
import argparse, collections, copy, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/m25e')); sys.path.insert(0, str(MPB / 'tools/m25g'))
import m25e_runner as E  # noqa: E402  (unchanged)
import m25g_runner as G  # noqa: E402  (unchanged; imports f2, f4, f5)

ARR_CAP = {'ARR20': None, 'ARR3': 3.0}
V_ARR, N_STILL, ARR_MAX, CLOSE_MAX = 0.01, 5, 60, 100
PAD_NAMES = ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')
HOLD_F, HOLD_GAP = 0.5, 0.005


class Sensing:
    """Hand speed, pad forces (any contact on the pad geom except the other pad) and the privileged COM offset."""

    def sense_init(self):
        import mujoco
        m = self.task.sim.model._model
        self.PADS = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PAD_NAMES]
        assert min(self.PADS) >= 0, self.PADS

    def speed(self):
        np = self.tools[0]
        b = self.task._mp_buf
        rows = b.rows[-25:] if (b is not None and len(b.rows)) else []
        if rows:
            return max(float(np.linalg.norm(r['tcp_v'])) for r in rows)
        return float(np.linalg.norm(self.task._mp_site_vel()))

    def pad_any(self):
        import mujoco
        np = self.tools[0]
        m, d = self.task.sim.model._model, self.task.sim.data._data
        f = [0.0, 0.0]; fb = np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
            for k in (0, 1):
                p, o = self.PADS[k], self.PADS[1 - k]
                if (g1 == p and g2 != o) or (g2 == p and g1 != o):
                    mujoco.mj_contactForce(m, d, i, fb); f[k] += abs(fb[0])
        return f

    def priv(self):
        """PRIVILEGED (logging only): object COM - pad-geom midpoint, on u (pad 1 -> pad 2, horizontal), v = z x u, z (mm).
        Reads the current simulator arrays without mj_forward (no effect on the run)."""
        np = self.tools[0]
        d = self.task.sim.data
        p1, p2 = np.array(d.geom_xpos[self.PADS[0]]), np.array(d.geom_xpos[self.PADS[1]])
        mid = 0.5 * (p1 + p2); u = p2 - p1; u[2] = 0.0; u /= np.linalg.norm(u); v = np.cross([0.0, 0.0, 1.0], u)
        c = np.array(d.xipos[self.task._mp_body_id], dtype=float) - mid
        return dict(across_mm=round(float(c @ u) * 1e3, 2), along_mm=round(float(c @ v) * 1e3, 2),
                    vertical_mm=round(float(c[2]) * 1e3, 2), dist_mm=round(float(np.linalg.norm(c)) * 1e3, 2))


class Arrive(Sensing, E.Episode):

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
        cap = ARR_CAP[self.arm]
        if cap is not None:
            self.set_cap(cap)
        self.install_hook()
        self.sense_init()
        St = self.L['steps']
        if 'arr' not in St:
            St['arr'] = [-1] * len(St['t'])                              # pre-fork steps (REC)
        lang = env.language_instruction
        success = False
        ph, cur, C, EV, reopens = 'policy', None, None, [], 0
        try:
            while self.t < E.MAX_STEPS:
                t = self.t
                ph0 = ph
                qflag = 0
                if ph == 'close':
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
                if closing:                                              # T25-C: withhold the close, ARRIVE
                    ph = 'arrive'
                    cur = dict(t_cmd=t, v_cmd=self.speed(), n=0, still=0, fq_cmd=self.fq().tolist())
                a = pol.copy()
                if ph == 'arrive':
                    a[6] = -1.0                                          # gripper output ignored: stays open
                elif ph == 'close':
                    a[:6] = 0.0; a[6] = 1.0
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                if ph == 'arrive':
                    cur['n'] += 1
                    sp = self.speed()
                    cur['still'] = cur['still'] + 1 if sp < V_ARR else 0
                    if cur['still'] >= N_STILL or cur['n'] >= ARR_MAX:
                        cur.update(waited=cur['n'], how='still' if cur['still'] >= N_STILL else 'limit60', v_arrive=sp,
                                   t_close=t + 1, priv=self.priv())
                        ph = 'close'
                        C = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                elif ph == 'close':
                    C['n'] += 1
                    C['moved'] |= np.abs(qn - C['q0']) >= E.MOVE_MIN
                    rest = C['moved'].all() and (np.abs(qn - C['prevq']) < E.STOP_TOL).all()
                    C['prevq'] = qn
                    if rest or C['n'] >= CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=C['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR])
                        EV.append({k: v for k, v in cur.items() if k not in ('n', 'still')})
                        ph, cur = 'policy', None
                        plan.clear(); self.prev_raw = 1.0; raw = 1.0          # fresh query; closing command in force
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(ph0 != 'policy')), ('arr', {'policy': 0, 'arrive': 1, 'close': 2}[ph0])):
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
        if cur is not None:                                              # episode ended inside an ARRIVE / close
            EV.append(dict({k: v for k, v in cur.items() if k not in ('n', 'still')}, unfinished=ph, n_so_far=cur['n']))
        task._mp_flim = cap if cap is not None else E.F_DEFAULT
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, E.TASK, None)
        task._mp_flim = E.F_DEFAULT
        self.save(np, EV)
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), reopens=reopens, events=EV)

    def save(self, np, EV, extra=None):
        for sub, data in (('steps', self.L['steps']), ('queries', self.L['queries'])):
            (self.out / sub).mkdir(parents=True, exist_ok=True)
            dd = {k: np.asarray(v) for k, v in data.items() if k not in ('prompt', 'arm', 'noise_sha')}
            np.savez_compressed(self.out / sub / f'{sub[0]}_seed{self.seed:03d}.npz', **dd)
        (self.out / 'queries' / f'q_seed{self.seed:03d}.json').write_text(json.dumps(dict(
            prompt=sorted(set(self.L['queries']['prompt'])), noise_sha=self.L['queries']['noise_sha'],
            arm=self.L['queries']['arm'], hold_events=self.L['hold_events'], arrive_events=EV, **(extra or {}))))
        (self.out / 'egg').mkdir(parents=True, exist_ok=True)
        e = np.asarray(self.E['rows'], dtype=float).reshape(-1, 8)
        np.savez_compressed(self.out / 'egg' / f'e_seed{self.seed:03d}.npz', row=e[:, 0].astype(int),
                            floor_N=e[:, 1], carton_N=e[:, 2], basket_N=e[:, 3], support_N=e[:, 1:4].sum(axis=1),
                            other_N=e[:, 4], fingers_N=e[:, 5], finger1_any_N=e[:, 6], finger2_any_N=e[:, 7],
                            class_bodies=np.array(json.dumps(self.class_bodies)),
                            finger1_bodies=np.array(self.finger_bodies[0]), finger2_bodies=np.array(self.finger_bodies[1]))


class ArriveLadder(Sensing, G.Ladder):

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
        self.PG = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PAD_NAMES]
        self.EG = set(task._mp_obj_geoms)
        egg_b = int(m.geom_bodyid[sorted(self.EG)[0]])
        site = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, 'gripper0_grip_site')
        self.install_hook()
        self.sense_init()
        St = self.L['steps']
        if 'ladder' not in St:
            St['ladder'] = ['pre'] * len(St['t'])                        # pre-fork steps (REC)
        self.TP = dict(closing=False, latched=False, events=[], rows=[])
        self.G, self.latch_cap = None, f2.FCAP
        self.install_tp_cap()
        LD = dict(state='pending', t_start=None, t_end=None, width=None, width_how=None, tests=[], level=None,
                  margin=None, refused=False, close3_steps=None, arrive=None)
        X = {}
        LADDER = ('close3', 'settle', 'lift', 'lower', 'open', 'retreat')
        lang = env.language_instruction
        success, refused, reopens = False, False, 0
        self.prev_sent = float(self.prev_raw)
        pos = lambda: d.site_xpos[site].copy()
        ar, cur, C, EV = 'policy', None, None, []               # T25-C: ARRIVE at later closing commands (state 'done')

        def move_to(tgt):
            a = np.zeros(7); a[:3] = np.clip((tgt - pos()) / G.OSC, -1, 1); return a
        try:
            while self.t < f2.MAX_STEPS:
                t = self.t
                st0, ar0 = LD['state'], ar
                active = st0 in LADDER or ar0 == 'close'          # policy not queried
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
                if closing and st0 == 'pending':                         # T25-C: ARRIVE first, then the ladder
                    LD['state'] = 'arrive'
                    cur = dict(t_cmd=t, v_cmd=self.speed(), n=0, still=0, first=True)
                elif closing and st0 == 'done':
                    ar = 'arrive'
                    cur = dict(t_cmd=t, v_cmd=self.speed(), n=0, still=0, first=False)
                if opening and st0 == 'done':
                    reopens += 1
                a = pol.copy()
                ph = LD['state']
                if ph == 'arrive' or ar == 'arrive':
                    a[6] = -1.0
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
                # ---- ARRIVE transitions
                if ph == 'arrive' or ar == 'arrive':
                    cur['n'] += 1
                    sp = self.speed()
                    cur['still'] = cur['still'] + 1 if sp < V_ARR else 0
                    if cur['still'] >= N_STILL or cur['n'] >= ARR_MAX:
                        cur.update(waited=cur['n'], how='still' if cur['still'] >= N_STILL else 'limit60', v_arrive=sp,
                                   t_close=t + 1, priv=self.priv())
                        if ph == 'arrive':                               # ladder step a starts next step (M25-G's takeover)
                            EV.append({k: v for k, v in cur.items() if k not in ('n', 'still')}); LD['arrive'] = EV[-1]; cur = None
                            LD.update(state='close3', t_start=t + 1)
                            self.set_cap(3.0)
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                        else:
                            ar = 'close'; C = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                elif ar == 'close':
                    C['n'] += 1
                    C['moved'] |= np.abs(qn - C['q0']) >= f2.MOVE_MIN
                    rest = C['moved'].all() and (np.abs(qn - C['prevq']) < f2.STOP_TOL).all()
                    C['prevq'] = qn
                    if rest or C['n'] >= CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=C['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR],
                                   latched=bool(self.TP['latched']))
                        EV.append({k: v for k, v in cur.items() if k not in ('n', 'still')}); cur = None
                        ar = 'policy'; plan.clear(); self.prev_raw = 1.0; raw = 1.0
                # ---- ladder transitions (M25-G, unchanged except 'holds')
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
                        holds = bool(fL > HOLD_F and fR > HOLD_F and gap > HOLD_GAP)        # T25-C: sensed only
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
                code = ph if ph != 'done' else ('done:' + ar0 if ar0 != 'policy' else 'done')
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(not free)), ('ladder', code)):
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
            EV.append(dict({k: v for k, v in cur.items() if k not in ('n', 'still')}, unfinished=LD['state'] + '/' + ar, n_so_far=cur['n']))
        task._mp_flim = LD['margin'] or G.LEVELS[-1]                   # as M25-G: recorder limit = the margin cap
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, f2.TASK, None)
        task._mp_flim = f2.F_DEFAULT
        Arrive.save(self, np, EV)
        (self.out / 'tp').mkdir(parents=True, exist_ok=True)
        r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 7)
        np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int),
                            t=r[:, 1].astype(int), gap=r[:, 2], cap1=r[:, 3], cap2=r[:, 4], latched=r[:, 5], closing=r[:, 6])
        (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(dict(G=self.G, switches=self.TP['events'], ladder=LD)))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, refused=refused, steps=self.t,
                    queries=self.q, fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), G=self.G, tp_switches=len(self.TP['events']), reopens=reopens,
                    ladder={k: v for k, v in LD.items() if k != 'tests'},
                    tests=[{k: v for k, v in x.items() if k != 'sensed'} for x in LD['tests']], events=EV)


def make(arm, env, client, tools, seed, out, fork):
    if arm in ARR_CAP:
        return Arrive(env, client, tools, seed, arm, out, snap=fork)
    if arm == 'ARR-LADDER':
        return ArriveLadder(env, client, tools, seed, arm, out, snap=fork)
    if arm in ('CEN3', 'FC3'):
        return E.Episode(env, client, tools, seed, arm, out, snap=fork)
    if arm == 'RCM':
        ep = G.f5.Episode5(env, client, tools, seed, arm, out, snap=fork); ep.pause_P = None; return ep
    raise ValueError(arm)


def child(worker, nw, stage, task_name, fpdir, arms, seeds, port):
    E.TASK = task_name
    assert task_name == 'Egg' or not any(a in ('ARR-LADDER', 'RCM') for a in arms)
    tools = E.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/t25c' / stage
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
