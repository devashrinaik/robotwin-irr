"""N27-A Part 2 runner: what should follow a failed first lift? New code only here; imports UNCHANGED:
tools/n26g/n26g_runner.py (Sense logger, pad_read, shift_mm; through it N26-D Mass, N26-C, T25-D Mover/Offset, T25-C, ...).
Run data -> /hdd_10tb/devashri/mpb_n27a/<block>/x<K>/<arm>/ (traj, steps, queries incl. MuJoCo snapshot, sense, sub, egg, fl).

Arms (they differ only after the first failed lift):
  W  = T25-D Offset.run copied (stored offset (-20, 0) mm, fixed cap CAP for the whole episode from the fork), plus an
       OBSERVE-ONLY substep check (task._pre_action hook; reads only, no mj_forward, nothing written to the sim):
       FIRST LIFT = the first substep, after a closing command, at which the hand (grip site z) is >= 10 mm above the
       lowest height it reached since that command. FLAG: tracking starts when the wrapper's close after that command
       ends (the policy resumes with the closing command in force), because the offset move itself rises 10 mm
       (CLEAR) right after every closing command; an opening command stops tracking; a new closing command restarts
       it after its close. Only the first lift of the episode is judged. "Rise began" = the substep at which the
       lowest height was reached. At the first-lift substep LAD4's hold test is applied: holds iff both pads sense
       contact (pad_any > 0, LAD4/LAD2's sensed contact) AND the force-weighted pad-object contact point, in each
       pad's frame, moved <= 3.1 mm since the rise began (N26-G shift_mm, mean over pads with a point at both ends;
       none -> NaN -> not held). Not held -> FAILED FIRST LIFT at t* (control step, substep row). W does nothing.
       Logged at t* (wrapper's own senses only):
         c1 both pads sense contact when the rise began; c2 fingers at rest when the rise began (both finger joints
         moved < f2.STOP_TOL over the control step (n_sub substeps) before that substep, FLAG); c3 sustained two-pad
         squeeze over the 100 ms before the rise = MEDIAN over those substeps of min(pad_any L, R), divided by the cap
         (FLAG: the minimum is 0 in every check episode because pad contact chatters per substep; min and mean logged);
         c4 both pads sense contact at t*; c5 contact-point shift during the rise (mm); c6 change in wrist vertical
         force (gripper0_force_ee rotated to world, z) from the rise start to t* (N).
  S  = W up to t*; at the next control step, once: OPEN (gripper -1, arm still) until neither pad senses contact, then
       until the gap is 2 mm wider than at that moment (LAD4 open4; or rest / 100 steps); LOWER the hand to its height
       when the rise began (gripper open, x/y held, 0.5 mm per step, until within 1 mm, at most 60 steps); CLOSE at the
       same cap with the arm still until the fingers are at rest (LAD4/f2 rest rule: both moved >= MOVE_MIN and both
       < STOP_TOL per step; or 100 steps; FLAG: the brief says "at rest", so two-pad contact alone does not end it);
       LIFT 10 mm (LAD4's 26-step profile) and apply the hold test (logged); hand back to the policy (fresh query,
       closing command in force), whatever the result. The cap never changes.
  R  = S, but from the start of the re-close to the end of the episode the cap is NEXT (later wrapper closes too).
  All arms: hidden mass x K (N26-D Mass via D.K, set per episode), N26-G's Sense logs (per substep cap; per step
  executed action, finger qpos/gap, pad_any, pad-object normals, contact points, wrist force/torque).
usage: envs/libero/bin/python tools/n27a/n27a_runner.py --block I|II|CHK --port P
"""
import argparse, collections, copy, json, math, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26g'))
import n26g_runner as NG  # noqa: E402  (unchanged)
D, N = NG.D, NG.N
R, C, E, G = NG.R, NG.C, NG.E, NG.G
OUT = Path('/hdd_10tb/devashri/mpb_n27a')
FP = MPB / 'results/f2/full/forkpoints'
RISE = 0.010
SHIFT_MAX_MM = NG.SHIFT_MAX_MM
OPEN_EXTRA = NG.OPEN_EXTRA
assert SHIFT_MAX_MM == 3.1 and OPEN_EXTRA == 0.002 and R.OFFSET == (-20.0, 0.0)

# blocks: list of items (mass, seed) in run order, cap, next level
def items_I():
    out = []
    for s in range(100):
        out.append((1.0, s))
        if s < 50:
            out.append((4.0, s))                                  # alternate x1 / x4 while both have seeds
    return out


BLOCKS = {
    'I': dict(cap=2.0, nxt=3.0, items=items_I()),
    'II': dict(cap=3.0, nxt=4.0, items=[(1.0, s) for s in range(100)]),
    # checks: W at cap 2 vs saved OFF2 (N26-F C3) and W at cap 3 vs saved OFF3 (T25-D), Egg x1 seeds 0-4; S/R vs W to t*
    'CHK2': dict(cap=2.0, nxt=3.0, items=[(1.0, s) for s in range(5)]),
    'CHK3': dict(cap=3.0, nxt=4.0, items=[(1.0, s) for s in range(5)]),
}


def wrist_z(d, st):
    import numpy as np
    f = np.array(d.sensordata[st['af']:st['af'] + 3]); Rm = np.array(d.site_xmat[st['site']]).reshape(3, 3)
    return float((Rm @ f)[2])


class WSR(R.Mover, C.Sensing, E.Episode):
    CAP = 2.0
    NEXT = 3.0

    def install_fl(self, SITE):
        """Observe-only per-substep hook for the first-lift check (and the history it needs)."""
        import mujoco
        import numpy as np
        task = self.task
        m, d = task.sim.model._model, task.sim.data._data
        st = dict(pg=[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in NG.PADS],
                  og=set(int(g) for g in task._mp_obj_geoms))
        sf = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, 'gripper0_force_ee')
        st['af'], st['site'] = int(m.sensor_adr[sf]), int(m.sensor_objid[sf])
        n_sub = int(round((1.0 / 20.0) / m.opt.timestep))                 # control 20 Hz
        n100 = int(round(0.1 / m.opt.timestep))
        FL = self.FL
        FL.update(n_sub=n_sub, n100=n100, dt=float(m.opt.timestep))
        hq = collections.deque(maxlen=n_sub + 1)                           # finger qpos history
        hs = collections.deque(maxlen=n100)                                # min(pad_any L, R) history

        def pre(action, policy_step=False, _o=type(task)._pre_action):
            if FL['state'] != 'judged' and self.t >= FL.get('t_hook0', 10 ** 9):
                r = NG.pad_read(task, st['pg'], st['og'])
                q = self.fq()
                hq.append(q); hs.append(min(r['any']))
                if FL['state'] == 'armed':
                    z = float(d.site_xpos[SITE][2])
                    if FL['zmin'] is None or z < FL['zmin']:
                        prev = hq[0]
                        FL.update(zmin=z, r0=r, row0=len(task._mp_buf), t0=self.t, xyz0=[float(x) for x in d.site_xpos[SITE]],
                                  c1=bool(r['any'][0] > 0 and r['any'][1] > 0), pads0=[float(x) for x in r['any']],
                                  c2=bool(len(hq) > n_sub and (np.abs(q - prev) < E.STOP_TOL).all()),
                                  c3=float(np.median(hs)) / self.cap_cur, c3_min=float(min(hs)) / self.cap_cur,
                                  c3_mean=float(np.mean(hs)) / self.cap_cur, c3_n=len(hs), wz0=wrist_z(d, st))
                    elif z >= FL['zmin'] + RISE:
                        sh, shp = NG.shift_mm(FL['r0'], r)
                        c4 = bool(r['any'][0] > 0 and r['any'][1] > 0)
                        holds = bool(c4 and math.isfinite(sh) and sh <= SHIFT_MAX_MM)
                        FL.update(state='judged', holds=holds, failed=not holds, t_star=self.t, row_star=len(task._mp_buf),
                                  c4=c4, c5=sh, c5_per_pad=shp, c6=wrist_z(d, st) - FL['wz0'], pads_star=list(r['any']),
                                  rise_mm=(z - FL['zmin']) * 1e3, cap_at_star=self.cap_cur)
                        FL['r0'] = None
            _o(task, action, policy_step)
        task._pre_action = pre
        self._fl_st = st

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
        self.cap_cur = self.CAP
        self.set_cap(self.CAP)
        self.install_hook()
        self.sense_init()
        self.mv_init()
        egg_b = int(task.sim.model._model.geom_bodyid[sorted(task._mp_obj_geoms)[0]])
        d = task.sim.data._data
        self.FL = dict(state='off', zmin=None, failed=False, holds=None, t_hook0=self.t)
        FL = self.FL
        self.install_fl(self.SITE)
        St = self.L['steps']
        if 'off' not in St:
            St['off'] = [-1] * len(St['t'])                              # pre-fork steps (REC)
        lang = env.language_instruction
        success = False
        ph, cur, M, Cl, EV, reopens = 'policy', None, None, None, [], 0
        DEC = []                                                          # every wrapper decision with its step
        X, RC = {}, None                                                  # RC: the S/R response record
        pos = self.pos

        def move_to(tgt):
            a = np.zeros(7); a[:3] = np.clip((tgt - pos()) / G.OSC, -1, 1); return a
        try:
            while self.t < E.MAX_STEPS:                                   # every step counts
                t = self.t
                ph0 = ph
                qflag = 0
                if ph != 'policy':                                        # policy not queried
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
                    if FL['state'] == 'armed':
                        FL.update(state='off', zmin=None); DEC.append(dict(t=t, what='first-lift tracking off (opening command)'))
                if closing:                                              # T25-D: arm stops, OFFSET move
                    M, cur = self.mv_start(t)
                    ph = 'move'
                    if FL['state'] == 'armed':
                        FL.update(state='off', zmin=None)
                    DEC.append(dict(t=t, what='closing command: offset move'))
                a = pol.copy()
                if ph == 'move':
                    a = self.mv_cmd(M)
                elif ph == 'close':
                    a = np.zeros(7); a[6] = 1.0
                elif ph == 'r_open':
                    a = np.zeros(7); a[6] = -1.0
                elif ph == 'r_lower':
                    k = X['n']
                    zt = max(X['z_start'] - 0.0005 * (k + 1), X['z_low'])
                    a = move_to(np.array([X['x0'], X['y0'], zt])); a[6] = -1.0
                elif ph == 'r_close':
                    a = np.zeros(7); a[6] = 1.0
                elif ph == 'r_lift':
                    k = X['n']
                    dz = min(0.0005 * (k + 1), 0.010)
                    a = move_to(X['p0'] + np.array([0, 0, dz])); a[6] = 1.0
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
                    if rest or Cl['n'] >= R.CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=Cl['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR])
                        EV.append(cur)
                        ph, cur = 'policy', None
                        plan.clear(); self.prev_raw = 1.0; raw = 1.0          # fresh query; closing command in force
                        if FL['state'] == 'off':
                            FL.update(state='armed', zmin=None, t_arm=t + 1)
                            DEC.append(dict(t=t + 1, what='first-lift tracking on (wrapper close ended)'))
                elif ph == 'r_open':
                    X['n'] += 1
                    sL, sR = self.pad_any(); gap = float(qn[0] - qn[1])
                    X['moved'] |= np.abs(qn - X['q0']) >= E.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < E.STOP_TOL).all()
                    X['prevq'] = qn
                    if X['free_gap'] is None and sL == 0 and sR == 0:
                        X['free_gap'] = gap; X['t_free'] = t + 1
                    ok = X['free_gap'] is not None and gap >= X['free_gap'] + OPEN_EXTRA
                    if ok or rest or X['n'] >= G.CLOSE_MAX:
                        RC.update(open_steps=X['n'], open_how='free_plus_2mm' if ok else ('rest' if rest else 'max_steps'),
                                  open_gap_mm=gap * 1e3, open_pads=[sL, sR])
                        p = pos()
                        X = dict(n=0, x0=float(p[0]), y0=float(p[1]), z_start=float(p[2]), z_low=FL['xyz0'][2])
                        ph = 'r_lower'; DEC.append(dict(t=t + 1, what='lower to the height when the rise began'))
                elif ph == 'r_lower':
                    X['n'] += 1
                    if (abs(pos()[2] - X['z_low']) < 0.001 and X['z_start'] - 0.0005 * X['n'] <= X['z_low']) or X['n'] >= 60:
                        RC.update(lower_steps=X['n'], lower_err_mm=float(pos()[2] - X['z_low']) * 1e3)
                        if self.arm == 'R':
                            self.cap_cur = self.NEXT; self.set_cap(self.NEXT)
                        X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                        ph = 'r_close'; DEC.append(dict(t=t + 1, what=f're-close at {self.cap_cur:g} N, arm still'))
                elif ph == 'r_close':
                    X['n'] += 1
                    X['moved'] |= np.abs(qn - X['q0']) >= E.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < E.STOP_TOL).all()
                    X['prevq'] = qn
                    if rest or X['n'] >= G.CLOSE_MAX:
                        sL, sR = self.pad_any()
                        RC.update(close_steps=X['n'], close_rested=bool(rest), close_pads=[sL, sR], close_gap_mm=float(qn[0] - qn[1]) * 1e3)
                        X = dict(n=0, p0=pos(), r0=NG.pad_read(task, self._fl_st['pg'], self._fl_st['og']), e0=float(d.xipos[egg_b][2]))
                        ph = 'r_lift'; DEC.append(dict(t=t + 1, what='test lift 10 mm'))
                elif ph == 'r_lift':
                    X['n'] += 1
                    if X['n'] >= 26:
                        r1 = NG.pad_read(task, self._fl_st['pg'], self._fl_st['og'])
                        sL, sR = self.pad_any()
                        sh, shp = NG.shift_mm(X['r0'], r1)
                        held = bool(sL > 0 and sR > 0 and math.isfinite(sh) and sh <= SHIFT_MAX_MM)
                        RC.update(test_held=held, test_shift_mm=sh, test_pads_end=[sL, sR], t_test_end=t + 1,
                                  egg_rise_mm_priv=(float(d.xipos[egg_b][2]) - X['e0']) * 1e3, cap_after=self.cap_cur)
                        ph = 'policy'; plan.clear(); self.prev_raw = 1.0; raw = 1.0
                        DEC.append(dict(t=t + 1, what=f'hand back to the policy (test held={held})'))
                # S / R: take over at the control step after a failed first lift (W: nothing)
                if ph == 'policy' and FL.get('failed') and RC is None and self.arm in ('S', 'R'):
                    RC = dict(t_take=t + 1, cap_before=self.cap_cur)
                    X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0, free_gap=None)
                    ph = 'r_open'; DEC.append(dict(t=t + 1, what='failed first lift: open'))
                St = self.L['steps']
                code = {'policy': 0, 'move': 1, 'close': 2, 'r_open': 3, 'r_lower': 4, 'r_close': 5, 'r_lift': 6}
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(ph0 != 'policy' or ph != 'policy')),
                             ('off', code[ph0 if ph0 != 'policy' else ph])):
                    St[k].append(v)
                if ph0 == 'policy' and ph == 'policy':
                    self.prev_raw = raw
                self.t += 1
                if done:
                    success = True
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            task.__dict__.pop('_pre_action', None)
            self.hold_off()
            self.reset_cap()
        in_resp = ph in ('r_open', 'r_lower', 'r_close', 'r_lift')
        if cur is not None:
            EV.append(dict(cur, unfinished=ph, n_so_far=(M['n'] if ph == 'move' else Cl['n'] if Cl else None)))
        task._mp_flim = self.cap_cur
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, E.TASK, None)
        task._mp_flim = E.F_DEFAULT
        C.Arrive.save(self, np, EV, extra=dict(offset_mm=list(R.OFFSET)))
        fl = {k: v for k, v in FL.items() if k not in ('r0',)}
        (self.out / 'fl').mkdir(parents=True, exist_ok=True)
        (self.out / 'fl' / f'fl_seed{self.seed:03d}.json').write_text(json.dumps(dict(fl=fl, response=RC, decisions=DEC), default=float))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), reopens=reopens, offset_mm=list(R.OFFSET), events=EV,
                    cap=self.CAP, next=self.NEXT, fl=fl, response=RC, ended_in_response=bool(in_resp), decisions=DEC)


class ARM(NG.Sense, D.Mass, WSR):
    pass


def child(block, port):
    B = BLOCKS[block]
    N.set_task('Egg')
    tools = E.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    root = OUT / block
    root.mkdir(parents=True, exist_ok=True)
    env = make_env('Egg', log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / 'w0.jsonl').open('a')

    def rec(r):
        log.write(json.dumps(r, default=float) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r, default=float)[:400], flush=True)
    done = {}
    for l in open(root / 'w0.jsonl', errors='replace'):
        try:
            r = json.loads(l)
        except ValueError:
            continue
        if r.get('kind') == 'episode':
            done[(r['arm'], r['mass_scale'], r['seed'])] = r

    def run(arm, k, seed, fork):
        nonlocal client
        D.K = k
        ARM.CAP, ARM.NEXT = B['cap'], B['nxt']
        out = root / f'x{k:g}' / arm
        for attempt in range(4):
            try:
                ep = ARM(env, client, tools, seed, arm, out, snap=fork)
                r = ep.run(); r['block'] = block
                rec(r); done[(arm, k, seed)] = r; return r
            except ConnectionClosed as ex:
                rec(dict(kind='reconnect', arm=arm, seed=seed, mass_scale=k, attempt=attempt, error=repr(ex)))
                if attempt == 3:
                    rec(dict(kind='error', arm=arm, seed=seed, mass_scale=k, error=repr(ex))); return None
                time.sleep(5); client = make_client('127.0.0.1', port)
            except Exception as ex:
                import traceback
                rec(dict(kind='error', arm=arm, seed=seed, mass_scale=k, error=repr(ex), tb=traceback.format_exc()[-1500:])); return None

    for k, seed in B['items']:
        need = [a for a in ('W', 'S', 'R') if (a, k, seed) not in done]
        if not need:
            continue
        fork = None
        for arm in ('W', 'S', 'R'):
            if (arm, k, seed) in done:
                continue
            w = done.get(('W', k, seed))
            if arm != 'W' and not (w and w['fl'].get('failed')):
                break                                                     # no failed first lift: S and R not run
            if fork is None:
                with open(FP / f'fp_seed{seed:03d}.pkl', 'rb') as f:
                    fork = pickle.load(f)
            if run(arm, k, seed, fork) is None:
                break
    rec(dict(kind='block_done', block=block))
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--block', required=True, choices=list(BLOCKS)); ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    sys.exit(child(a.block, a.port))
