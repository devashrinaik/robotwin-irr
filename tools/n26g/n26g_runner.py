"""N26-G runner. Imports tools/n26d/n26d_runner.py (Mass mixin; through it N26-C, T25-D, T25-C, M25-E, M25-G, F2/F4/F5) and
tools/n26f/p5_runner.py (Offset2) UNCHANGED; new code only here. Run data -> /hdd_10tb/devashri/mpb_n26g/<stage>/<arm>/.
  LAD4  = N26-C's Lad2.run copied, with exactly the brief's five changes (marked "N26-G:"); the old (LAD2) behaviour is
        logged beside each change and never used:
        1. HOLD TEST: holds iff at the end of the 26-step test lift both pads sense contact (pad_any > 0, as LAD2's
           two-pad contact) AND the force-weighted contact point of the pad-object contacts, in the pad geom's frame,
           moved by <= 3.1 mm since the start of the lift (state after the last settle step), mean over the pads that
           have a contact point at both ends (N26-F Part 1 table 1b, tools/n26f/part1_analyze.py pad_shift magnitude;
           no contact point at either end on both pads -> NaN -> not held). LAD2's rule is logged (holds_lad2).
        2. LIMIT: from the first closing command to the end of the episode the closing-force limit is set at EVERY
           substep (task._pre_action hook) from the ladder's state: before any hold 1.5 N outside closes (a close runs as
           change 4), after a hold the carrying cap; never above the 4 N ceiling; opening changes nothing; LAD2's latch
           (G = width + 4 mm; un-latch on opening = stock 20 N) is removed. The cap LAD2 would have had is logged per
           substep (shadow, 'old_cap').
        3. OPEN BEFORE LOWERING: after a test lift that does not hold (and a next level exists): open (gripper -1, arm
           still) until neither pad senses contact, then until the gap is 2 mm wider than at that moment; lower the hand
           to its height before the lift (LAD2's lowering profile) with the gripper still commanded open; then close at
           the next level (close3 rules, no new offset move).
        4. FIRST CONTACT AT THE LEVEL UNDER TEST: a close runs at 3 N only until either pad senses contact (checked at
           every substep); from that substep the cap is the level under test; for a level above 3 N it rises to that
           level only once both pads sense contact. After a hold, closes run at the carrying cap (FLAG).
        5. COMMIT OR DECLINE: levels 1.5, 2, 3, 4 N; carrying caps 1.5->2, 2->3, 3->4, 4->6; ceiling 4 N. Commit at the
           first level that holds if its carrying cap <= ceiling; decline (open, retreat 5 cm as LAD2, episode ends) if
           every level was tested in two-pad contact and none holds, or the holding level's carrying cap > ceiling.
           A close that ends without two-pad contact: open and resume (LAD2's open1), the routine restarts at 1.5 N.
  OFF3 / OFF2 / OFF20 / LAD2: T25-D Offset / p5_runner Offset2 / N26-C Offset20 / N26-C Lad2, unchanged.
  All arms: hidden mass x K (N26-D's Mass, --mass), and read-only logs: per substep the closing-force limit in force on
  each finger (+ recorder row) -> sub/; per control step executed action, finger qpos/gap, pad_any per pad, pad-object
  normal sums, force-weighted contact points (world) and pad geom pose, wrist force/torque (gripper0_force_ee, site
  frame) + site rotation, object COM (privileged, logged only) -> sense/. All read from the live simulator after the step.
usage: envs/libero/bin/python tools/n26g/n26g_runner.py --child 0 --nw 1 --stage S --task T --mode fp:DIR --arms A,B
       --seeds .. --port P [--mass K]
"""
import argparse, copy, json, math, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26d')); sys.path.insert(0, str(MPB / 'tools/n26f'))
import n26d_runner as D  # noqa: E402  (unchanged)
import p5_runner as P5R  # noqa: E402  (unchanged; Offset2)
N = D.N
R, C, E, G = N.R, N.C, N.E, N.G
OUT = Path('/hdd_10tb/devashri/mpb_n26g')
ARMS = ('LAD4', 'OFF3', 'OFF2', 'OFF20', 'LAD2')
PADS = ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')
LEVELS4 = [1.5, 2.0, 3.0, 4.0]
MARGIN4 = {1.5: 2.0, 2.0: 3.0, 3.0: 4.0, 4.0: 6.0}
CEILING = 4.0
FREE_CAP = 3.0
SHIFT_MAX_MM = 3.1
OPEN_EXTRA = 0.002


def cap_now(task, ids, close_sign):
    fr = task.sim.model.actuator_forcerange
    return [float(-fr[i][0] if close_sign[k] < 0 else fr[i][1]) for k, i in enumerate(ids)]


def pad_read(task, PG, OG):
    """Live read (no mj_forward): per pad k: any-contact normal sum (every contact on pad k except the other pad = LAD2's
    sensed pad_any), pad-object normal sum, force-weighted pad-object contact point (world; NaN if none), pad geom pose."""
    import mujoco, numpy as np
    m, d = task.sim.model._model, task.sim.data._data
    A, Nn, P = [0.0, 0.0], [0.0, 0.0], [np.zeros(3), np.zeros(3)]
    buf = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
        for k in (0, 1):
            p, o = PG[k], PG[1 - k]
            if (g1 == p and g2 != o) or (g2 == p and g1 != o):
                mujoco.mj_contactForce(m, d, i, buf); f = abs(buf[0])
                A[k] += f
                other = g2 if g1 == p else g1
                if other in OG:
                    Nn[k] += f; P[k] = P[k] + f * np.array(c.pos)
    cp = [P[k] / Nn[k] if Nn[k] > 0 else np.full(3, np.nan) for k in (0, 1)]
    gp = [np.array(d.geom_xpos[PG[k]]) for k in (0, 1)]
    gR = [np.array(d.geom_xmat[PG[k]]).reshape(3, 3) for k in (0, 1)]
    return dict(any=A, obj=Nn, cp=cp, gp=gp, gR=gR)


def local_cp(r):
    import numpy as np
    return [r['gR'][k].T @ (r['cp'][k] - r['gp'][k]) for k in (0, 1)]


def shift_mm(r0, r1):
    """N26-F Part 1 pad_shift magnitude, mean over pads with a contact point at both ends (NaN if none)."""
    import numpy as np
    l0, l1 = local_cp(r0), local_cp(r1)
    v = [float(np.linalg.norm((l1[k] - l0[k]) * 1e3)) for k in (0, 1) if np.all(np.isfinite(l0[k])) and np.all(np.isfinite(l1[k]))]
    return (float(np.mean(v)) if v else float('nan')), v


class Sense:
    """Read-only per-substep cap log and per-step sensor log (all arms)."""

    def install_hook(self):
        r = super().install_hook()
        task = self.task
        cur = task.__dict__.get('_update_observables')
        if cur is not None and not getattr(cur, '_n26g', False):
            SS = self._SS

            def hook(*a, _o=cur, **k):
                out = _o(*a, **k)
                c = cap_now(task, self.ids, self.close_sign)
                b = task._mp_buf
                SS.append((len(b) if b is not None else -1, int(getattr(self, 't', -1)), c[0], c[1]))
                return out
            hook._n26g = True
            task._update_observables = hook
        return r

    def run(self):
        import mujoco
        np = self.tools[0]
        env = self.env
        task = env.env
        self._SS = []
        W = {k: [] for k in ('t', 'exe', 'fq', 'aL', 'aR', 'nL', 'nR', 'cpL', 'cpR', 'gpL', 'gpR', 'gRL', 'gRR', 'wf', 'wt', 'wR',
                             'com', 'cap')}
        st = {}
        orig = env.step

        def step(a, *x, **k):
            t = int(getattr(self, 't', -1))
            out = orig(a, *x, **k)
            m, d = task.sim.model._model, task.sim.data._data                  # the live sim
            if not st:
                st['pg'] = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PADS]
                st['og'] = set(int(g) for g in task._mp_obj_geoms)
                sf = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, 'gripper0_force_ee')
                stq = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, 'gripper0_torque_ee')
                st['af'], st['at'], st['site'] = int(m.sensor_adr[sf]), int(m.sensor_adr[stq]), int(m.sensor_objid[sf])
                st['qi'] = list(task.robots[0]._ref_gripper_joint_pos_indexes)
            r = pad_read(task, st['pg'], st['og'])
            W['t'].append(t); W['exe'].append(np.asarray(a, dtype=float)); W['fq'].append(np.array(d.qpos[st['qi']]))
            for kk, s in ((0, 'L'), (1, 'R')):
                W['a' + s].append(r['any'][kk]); W['n' + s].append(r['obj'][kk]); W['cp' + s].append(r['cp'][kk])
                W['gp' + s].append(r['gp'][kk]); W['gR' + s].append(r['gR'][kk].reshape(9))
            W['wf'].append(np.array(d.sensordata[st['af']:st['af'] + 3])); W['wt'].append(np.array(d.sensordata[st['at']:st['at'] + 3]))
            W['wR'].append(np.array(d.site_xmat[st['site']])); W['com'].append(np.array(d.xipos[task._mp_body_id]))
            W['cap'].append(cap_now(task, self.ids, self.close_sign))
            return out
        env.step = step
        try:
            res = super().run()
        finally:
            env.__dict__.pop('step', None)
        (self.out / 'sense').mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.out / 'sense' / f'x_seed{self.seed:03d}.npz', **{k: np.asarray(v) for k, v in W.items()})
        (self.out / 'sub').mkdir(parents=True, exist_ok=True)
        S = np.asarray(self._SS, dtype=float).reshape(-1, 4)
        np.savez_compressed(self.out / 'sub' / f'c_seed{self.seed:03d}.npz', row_after=S[:, 0].astype(int), t=S[:, 1].astype(int),
                            cap1=S[:, 2], cap2=S[:, 3])
        res.update(sense_rows=len(W['t']), sub_rows=len(S))
        return res


class Lad4(R.Mover, C.Sensing, G.Ladder):

    # ---------------------------------------------------------------- N26-G change 2/4: the per-substep limit
    def cap_target(self):
        CM = self.CM
        if CM['mode'] == 'stock':
            return None
        if CM['mode'] == 'auth':
            return min(CM['auth'], CEILING)
        lv = CM['level']                                                 # 'close': change 4
        if CM['carry'] is not None:                                      # after a hold: the carrying cap (FLAG)
            return min(CM['carry'], CEILING)
        if not CM['first']:
            sL, sR = self.pad_any()
            if sL > 0 or sR > 0:
                CM['first'] = True
                CM['first_row'] = len(self.task._mp_buf); CM['first_t'] = self.t
                CM['events'].append(dict(kind='first_contact', t=self.t, row=len(self.task._mp_buf), level=lv, pads=[sL, sR]))
        if not CM['first']:
            return FREE_CAP
        if lv <= FREE_CAP:
            return lv
        if not CM['both']:
            sL, sR = self.pad_any()
            if sL > 0 and sR > 0:
                CM['both'] = True
                CM['events'].append(dict(kind='both_contact', t=self.t, row=len(self.task._mp_buf), level=lv, pads=[sL, sR]))
        return min(lv, CEILING) if CM['both'] else FREE_CAP

    def old_cap(self, gap):
        """Shadow: the cap LAD2's code would have in force at this substep (logged only)."""
        O = self.OLD
        if O['mode'] == 'stock':
            return 20.0
        if O['mode'] == 'done':
            if self.TP['closing'] and not O['latched'] and O['G'] is not None and gap <= O['G']:
                O['latched'] = True
            return O['margin'] if O['latched'] else 20.0
        return O['cap']

    def install_cap4(self):
        task, TP = self.task, self.TP

        def pre(action, policy_step=False, _o=type(task)._pre_action):
            q = self.fq(); gap = float(q[0] - q[1])
            F = self.cap_target()
            if F is not None:
                self.set_cap(F)
            c = self.caps()
            TP['rows'].append((len(task._mp_buf), self.t, gap, c[0], c[1], self.old_cap(gap),
                               {'stock': 0, 'auth': 1, 'close': 2}[self.CM['mode']], -1.0 if F is None else F))
            _o(task, action, policy_step)
        task._pre_action = pre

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
        PGc = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in PADS]
        OGc = set(int(g) for g in task._mp_obj_geoms)
        St = self.L['steps']
        if 'ladder' not in St:
            St['ladder'] = ['pre'] * len(St['t'])
        self.TP = dict(closing=False, latched=False, events=[], rows=[])
        self.G, self.latch_cap = None, None                              # N26-G change 2: no latch
        self.CM = dict(mode='stock', auth=LEVELS4[0], level=None, carry=None, first=False, both=False, events=[])
        self.OLD = dict(mode='stock', cap=20.0, G=None, margin=None, latched=False)
        self.install_cap4()
        LD = dict(state='pending', t_start=None, t_end=None, width=None, width_how=None, tests=[], level=None,
                  margin=None, refused=False, close3_steps=None, move=None, attempts=[], reopen_no_contact=0,
                  reopen_contact_lost=0, wrapper_steps=0, declined_why=None, closes=0, opens4=[], first_close_cmd_t=None)
        X = {}
        LADDER = ('close3', 'settle', 'lift', 'lower', 'open', 'retreat', 'open1', 'open4', 'lower4')
        lang = env.language_instruction
        success, refused, reopens = False, False, 0
        self.prev_sent = float(self.prev_raw)
        pos = self.pos
        ar, cur, M_, Cl, EV = 'policy', None, None, None, []
        AT = None
        CM, OLD = self.CM, self.OLD

        def move_to(tgt):
            a = np.zeros(7); a[:3] = np.clip((tgt - pos()) / G.OSC, -1, 1); return a

        def start_close(level_i, qn):
            """close3 at ladder level level_i (change 4 runs in the substep hook)."""
            LD['level'] = level_i; LD['closes'] += 1
            CM.update(mode='close', level=LEVELS4[level_i], first=False, both=False)
            OLD.update(mode='ladder', cap=3.0)                           # LAD2: 3 N for the whole close
            return dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0, level_i=level_i)
        try:
            while self.t < f2.MAX_STEPS:
                t = self.t
                st0, ar0 = LD['state'], ar
                active = st0 in LADDER or st0 == 'move' or ar0 in ('move', 'close')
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
                if closing and LD['first_close_cmd_t'] is None:          # N26-G change 2: the limit from here on
                    LD['first_close_cmd_t'] = t
                    CM.update(mode='auth', auth=LEVELS4[0])
                if closing and st0 == 'pending':
                    LD['state'] = 'move'
                    M_, cur = self.mv_start(t); cur['first'] = True
                    AT = dict(t_cmd=t, n=len(LD['attempts']))
                    if CM['carry'] is None:
                        CM.update(mode='auth', auth=LEVELS4[0])
                elif closing and st0 == 'done':
                    ar = 'move'
                    M_, cur = self.mv_start(t); cur['first'] = False
                if opening and st0 == 'done':
                    reopens += 1
                a = pol.copy()
                ph = LD['state']
                if ph == 'move' or ar == 'move':
                    a = self.mv_cmd(M_)
                elif ar == 'close':
                    a = np.zeros(7); a[6] = 1.0
                elif ph in ('close3', 'settle'):
                    a = np.zeros(7); a[6] = 1.0
                elif ph in ('lift', 'lower'):
                    k = X['n']
                    dz = min(0.0005 * (k + 1), 0.010) if ph == 'lift' else max(0.010 - 0.0005 * (k + 1), 0.0)
                    tgt = X['p0'] + np.array([0, 0, dz]); a = move_to(tgt); a[6] = 1.0
                elif ph == 'lower4':                                     # N26-G change 3: lower with the gripper open
                    k = X['n']
                    dz = max(0.010 - 0.0005 * (k + 1), 0.0)
                    tgt = X['p0'] + np.array([0, 0, dz]); a = move_to(tgt); a[6] = -1.0
                elif ph in ('open', 'open1', 'open4'):
                    a = np.zeros(7); a[6] = -1.0
                elif ph == 'retreat':
                    tgt = X['p0'] + np.array([0, 0, min(0.001 * (X['n'] + 1), 0.05)]); a = move_to(tgt); a[6] = -1.0
                if ph == 'done' and self.prev_sent > 0 >= a[6] and OLD['latched']:   # LAD2's un-latch: SHADOW only (change 2)
                    OLD['latched'] = False
                    LD.setdefault('lad2_unlatch_t', []).append(t)
                self.TP['closing'] = t >= f2.WAIT and a[6] > 0 and LD['state'] == 'done'
                if active or ph == 'move' or ar == 'move':
                    LD['wrapper_steps'] += 1
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                if ph == 'move' or ar == 'move':
                    if self.mv_after(M_):
                        cur.update(move_steps=M_['n'], move_err_mm=float(np.linalg.norm(pos() - M_['goal']) * 1e3),
                                   t_close=t + 1, priv_after=self.priv())
                        if ph == 'move':
                            EV.append(cur); LD['move'] = cur; cur = None
                            LD.update(state='close3', t_start=t + 1 if LD['t_start'] is None else LD['t_start'])
                            X = start_close(0, qn)
                        else:
                            ar = 'close'; Cl = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                            if CM['carry'] is not None:
                                CM.update(mode='auth', auth=CM['carry'])  # after a hold: carrying cap (FLAG)
                elif ar == 'close':
                    Cl['n'] += 1
                    Cl['moved'] |= np.abs(qn - Cl['q0']) >= f2.MOVE_MIN
                    rest = Cl['moved'].all() and (np.abs(qn - Cl['prevq']) < f2.STOP_TOL).all()
                    Cl['prevq'] = qn
                    if rest or Cl['n'] >= R.CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=Cl['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR],
                                   cap=self.caps(), lad2_latched_shadow=bool(OLD['latched']))
                        EV.append(cur); cur = None
                        ar = 'policy'; plan.clear(); self.prev_raw = 1.0; raw = 1.0
                elif ph == 'close3':
                    X['n'] += 1
                    sL, sR = self.pad_any()
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if (sL > 0 and sR > 0) or rest or X['n'] >= G.CLOSE_MAX:
                        eL, eR = self.pads()
                        two = sL > 0 and sR > 0
                        how = 'two_pad_contact' if two else ('rest_without_two_pad_contact' if rest else 'close_max_without_two_pad_contact')
                        lv = LEVELS4[X['level_i']]
                        rec = dict(level=lv, t_end=t + 1, steps=X['n'], pads=[sL, sR], pads_obj_priv=[eL, eR], how=how,
                                   gap_mm=float(qn[0] - qn[1]) * 1e3, cap_end=self.caps(), first_contact_t=CM.get('first_t') if CM['first'] else None)
                        AT.setdefault('closes', []).append(rec)
                        if X['level_i'] == 0:
                            AT.update(t_close3_end=t + 1, close3_steps=X['n'], close3_pads=[sL, sR], close3_pads_obj_priv=[eL, eR],
                                      width_how=how, gap_mm=float(qn[0] - qn[1]) * 1e3)
                            LD.update(width_how=how, close3_steps=X['n'], close3_pads=[sL, sR], close3_pads_obj_priv=[eL, eR])
                        if two:
                            if X['level_i'] == 0:
                                LD.update(width=float(qn[0] - qn[1]))
                            CM.update(mode='auth', auth=lv)              # settle / lift at the level under test
                            OLD.update(cap=lv)
                            X = dict(prevq=qn, n=0, rest=0)
                            LD['state'] = 'settle'
                        else:                                            # change 5 (= LAD2): open and resume, not a decline
                            AT['result'] = 'reopen_no_two_pad_contact' + ('' if X['level_i'] == 0 else f'_at_level_{lv:g}')
                            LD['reopen_no_contact'] += 1
                            CM.update(mode='auth', auth=LEVELS4[0])
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open1'
                elif ph == 'settle':
                    X['n'] += 1
                    X['rest'] = X['rest'] + 1 if (np.abs(qn - X['prevq']) < f2.STOP_TOL).all() else 0
                    X['prevq'] = qn
                    if (X['n'] >= G.SETTLE_MIN and X['rest'] >= 2) or X['n'] >= G.SETTLE_MAX:
                        X = dict(n=0, p0=pos(), e0=float(d.xipos[egg_b][2]), settle_steps=X['n'], sense=[],
                                 r0=pad_read(task, PGc, OGc))            # N26-G change 1: contact point at lift start
                        LD['state'] = 'lift'
                elif ph == 'lift':
                    X['n'] += 1
                    fL, fR = self.pad_any()
                    X['sense'].append((round(float(qn[0] - qn[1]) * 1e3, 3), round(fL, 3), round(fR, 3)))
                    if X['n'] >= 26:
                        gap = float(qn[0] - qn[1])
                        r1 = pad_read(task, PGc, OGc)
                        sh, shp = shift_mm(X['r0'], r1)
                        holds = bool(fL > 0 and fR > 0 and math.isfinite(sh) and sh <= SHIFT_MAX_MM)   # N26-G change 1
                        holds2 = bool(fL > C.HOLD_F and fR > C.HOLD_F and gap > C.HOLD_GAP)            # LAD2 (logged only)
                        rise = float(d.xipos[egg_b][2]) - X['e0']
                        eL, eR = self.pads()
                        li = LD['level']; lv = LEVELS4[li]
                        tr = dict(attempt=AT['n'], level=lv, t=t + 1 - 26 - X['settle_steps'], settle_steps=X['settle_steps'],
                                  egg_rise_mm_priv=rise * 1e3, hand_rise_mm=float(pos()[2] - X['p0'][2]) * 1e3,
                                  pads_end=[fL, fR], pads_egg_end=[eL, eR], gap_end_mm=gap * 1e3, holds=holds, holds_lad2=holds2,
                                  shift_mm=sh, shift_per_pad_mm=shp, m25g_rule_priv=bool(rise >= G.RISE_MIN and eL > 0 and eR > 0),
                                  sensed=X['sense'])
                        LD['tests'].append(tr)
                        if holds2 and not holds:
                            tr['lad2_would'] = 'commit'
                        elif not holds2:
                            tr['lad2_would'] = ('lower squeezing, next level' if li + 1 < len(LEVELS4) else
                                                ('refuse' if fL > 0 and fR > 0 else 'open and resume'))
                        if holds and MARGIN4[lv] <= CEILING:             # change 5: commit
                            LD['margin'] = MARGIN4[lv]
                            CM.update(mode='auth', auth=LD['margin'], carry=LD['margin'])
                            OLD.update(cap=LD['margin'])
                            AT.update(result='held', level=lv)
                            X = dict(n=0, p0=X['p0'], after='done'); LD['state'] = 'lower'
                        elif holds:                                      # change 5: carrying cap above the ceiling
                            AT.update(result='declined_cap_above_ceiling', level=lv, pads_at_decline=[fL, fR])
                            LD['declined_why'] = f'level {lv:g} N holds, carrying cap {MARGIN4[lv]:g} N > ceiling {CEILING:g} N'
                            CM.update(mode='auth', auth=LEVELS4[0])
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open'
                        elif li + 1 < len(LEVELS4):                      # change 3: open before lowering
                            CM.update(mode='auth', auth=LEVELS4[0])
                            OLD.update(cap=LEVELS4[li + 1])              # LAD2 lowered squeezing at the next level
                            X = dict(n=0, p0=X['p0'], q0=qn, prevq=qn, moved=np.zeros(2, bool), free_gap=None, next_i=li + 1,
                                     t0=t + 1)
                            LD['state'] = 'open4'
                        else:                                            # change 5: no level holds -> decline
                            AT.update(result='declined_no_level_holds', pads_at_decline=[fL, fR], gap_at_decline_mm=gap * 1e3)
                            LD['declined_why'] = 'no level up to 4 N holds (every level closed in two-pad contact)'
                            CM.update(mode='auth', auth=LEVELS4[0])
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open'
                elif ph == 'open4':
                    X['n'] += 1
                    sL, sR = self.pad_any()
                    gap = float(qn[0] - qn[1])
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if X['free_gap'] is None and sL == 0 and sR == 0:
                        X['free_gap'] = gap; X['t_free'] = t + 1
                    ok = X['free_gap'] is not None and gap >= X['free_gap'] + OPEN_EXTRA
                    if ok or rest or X['n'] >= G.CLOSE_MAX:
                        LD['opens4'].append(dict(t0=X['t0'], t_end=t + 1, steps=X['n'], free_gap_mm=None if X['free_gap'] is None else X['free_gap'] * 1e3,
                                                 gap_end_mm=gap * 1e3, pads_end=[sL, sR],
                                                 how='free_plus_2mm' if ok else ('rest_contact_persisted' if rest else 'max_steps_contact_persisted')))
                        X = dict(n=0, p0=X['p0'], next_i=X['next_i']); LD['state'] = 'lower4'
                elif ph == 'lower4':
                    X['n'] += 1
                    if (X['n'] >= 20 and abs(pos()[2] - X['p0'][2]) < 0.001) or X['n'] >= 30:
                        X = start_close(X['next_i'], qn); LD['state'] = 'close3'
                elif ph == 'lower':                                      # after a hold only (LAD2's lowering with the grip)
                    X['n'] += 1
                    if (X['n'] >= 20 and abs(pos()[2] - X['p0'][2]) < 0.001) or X['n'] >= 30:
                        LD.update(state='done', t_end=t + 1)
                        OLD.update(mode='done', G=None if LD['width'] is None else LD['width'] + 0.004, margin=LD['margin'], latched=True)
                        plan.clear()
                        self.prev_raw = 1.0
                        raw = 1.0
                        LD['attempts'].append(AT); AT = None
                elif ph in ('open', 'open1'):
                    X['n'] += 1
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if rest or X['n'] >= G.CLOSE_MAX:
                        if ph == 'open':
                            X = dict(n=0, p0=pos()); LD['state'] = 'retreat'
                        else:
                            AT['t_resume'] = t + 1
                            LD['attempts'].append(AT); AT = None
                            LD.update(state='pending', level=None)
                            CM.update(mode='auth', auth=LEVELS4[0])      # change 2: no reset to stock
                            OLD.update(mode='stock')                     # LAD2: reset_cap() = 20 N
                            plan.clear()
                            self.prev_raw = -1.0
                            raw = -1.0
                elif ph == 'retreat':
                    X['n'] += 1
                    if X['n'] >= N.RETREAT_STEPS:
                        LD.update(state='refused', t_end=t + 1, refused=True); refused = True
                        LD['attempts'].append(AT); AT = None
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
        in_wrapper = (not success and not refused and self.t >= f2.MAX_STEPS and
                      (LD['state'] in LADDER or LD['state'] == 'move' or ar in ('move', 'close')))
        if AT is not None:
            LD['attempts'].append(dict(AT, unfinished=LD['state']))
        if cur is not None:
            n_so_far = M_['n'] if (LD['state'] == 'move' or ar == 'move') else (Cl['n'] if Cl else None)
            EV.append(dict(cur, unfinished=LD['state'] + '/' + ar, n_so_far=n_so_far))
        task._mp_flim = LD['margin'] or CEILING
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, f2.TASK, None)
        task._mp_flim = f2.F_DEFAULT
        C.Arrive.save(self, np, EV, extra=dict(offset_mm=list(R.OFFSET)))
        (self.out / 'tp').mkdir(parents=True, exist_ok=True)
        r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 8)
        np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int), t=r[:, 1].astype(int), gap=r[:, 2],
                            cap1=r[:, 3], cap2=r[:, 4], old_cap=r[:, 5], mode=r[:, 6].astype(int), target=r[:, 7])
        (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(dict(cap_events=CM['events'], ladder=LD), default=float))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, refused=refused, steps=self.t,
                    queries=self.q, fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), reopens=reopens, cut_by_600_in_wrapper=bool(in_wrapper),
                    offset_mm=list(R.OFFSET), ladder={k: v for k, v in LD.items() if k != 'tests'},
                    tests=[{k: v for k, v in x.items() if k != 'sensed'} for x in LD['tests']], cap_events=CM['events'][:40], events=EV)


class LAD4(Sense, D.Mass, Lad4):
    pass


class LAD2(Sense, D.Mass, N.Lad2):
    pass


class OFF3(Sense, D.Mass, R.Offset):
    pass


class OFF2(Sense, D.Mass, P5R.Offset2):
    pass


class OFF20(Sense, D.Mass, N.Offset20):
    pass


def make(arm, env, client, tools, seed, out, fork):
    return {'LAD4': LAD4, 'LAD2': LAD2, 'OFF3': OFF3, 'OFF2': OFF2, 'OFF20': OFF20}[arm](env, client, tools, seed, arm, out, snap=fork)


def child(worker, nw, stage, task_name, mode, arms, seeds, port):   # = N26-F's child (fp mode only), OUT on /hdd_10tb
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
        log.write(json.dumps(r, default=float) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r, default=float)[:500], flush=True)
    done = set()
    for f in root.glob('w*.jsonl'):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode':
                done.add((r.get('arm'), r['seed']))

    def run(seed, arm, out, fork):
        nonlocal client
        for attempt in range(4):
            try:
                ep = make(arm, env, client, tools, seed, out, fork)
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
        fpp = Path(mode[3:]) / f'fp_seed{seed:03d}.pkl'
        if not fpp.exists():
            rec(dict(kind='no_fork_point', seed=seed, path=str(fpp))); continue
        with fpp.open('rb') as f:
            fork = pickle.load(f)
        for arm in todo:                                                 # arms interleaved per seed
            run(seed, arm, root / arm, fork)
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
    assert all(x in ARMS for x in arms) and a.mode.startswith('fp:'), (arms, a.mode)
    assert R.CAP3 == 3.0 and G.LEVELS == LEVELS4 and G.MARGIN == MARGIN4, (R.CAP3, G.LEVELS, G.MARGIN)
    D.K = a.mass
    sys.exit(child(a.child, a.nw, a.stage, a.task, a.mode, arms, [int(x) for x in a.seeds.split(',')], a.port))
