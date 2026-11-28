"""N26-C runner. Imports tools/t25d/t25d_runner.py (and through it t25c, m25e, m25g, f2, f4, f5) and
tools/m25c/m25c_runner.py UNCHANGED. Forms: results/n26c/NOTES.md.
  REC   (Strawberry, Plum; --mode parent): M25-C's Episode unchanged (stock PARENT, run once); its FORK POINT (the query
        snapshot before the first closing command) saved under <stage>/forkpoints, as M25-C Part 1 did.
  OFF3  T25-D's Offset, unchanged (move by the stored Walnut offset (-20, 0) mm at every closing command, close with the
        arm still under 3 N, resume the policy).
  OFF20 the same class with T25-D's module constant CAP3 set to the stock limit F_DEFAULT = 20 N for that episode only
        (set_cap(20) == the stock force range; recorder _mp_flim 20): closing at stock force, no limit.
  LAD2  T25-D's OffsetLadder.run copied with the brief's two changes (marked "N26-C:"):
        1. if the first close (ladder step a, 3 N, arm still) does not end with both pads in contact (SENSED: pad_any,
           any contact on the pad geom except the other pad): open (gripper -1, arm still, until both fingers moved
           >= 1 mm and stopped, <= 100 steps) and resume the policy (plan cleared, gripper counted open); the routine
           (move + ladder) runs again at the next closing command. Not a refusal.
        2. REFUSE (open, retreat 5 cm, end) only when both pads are in contact (sensed, at the end of the last test lift;
           step a had ended in two-pad contact) and no level up to the 4 N ceiling holds. If contact was lost by then:
           open and resume as in 1 (not a refusal; FLAG).
        Step a's stop rule uses the sensed two-pad contact too (FLAG: T25-D used pad-object contacts); the pad-object
        contacts are logged beside it (privileged). Retreat = 50 steps of 1 mm (5 cm; FLAG: M25-G's code stops at 25).
  ARR/OFF rerun check: OFF3 on Potato seeds 0-2 vs results/t25d/p1_Potato/OFF3.
  The object's position is never used to act; PRIVILEGED COM - pad midpoint is logged before and after each move.
usage: envs/libero/bin/python tools/n26c/n26c_runner.py --child K --nw N --stage S --task T --mode parent|fp:DIR
       --arms A,B --seeds .. --port P
"""
import argparse, copy, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/t25d')); sys.path.insert(0, str(MPB / 'tools/m25c'))
import t25d_runner as R  # noqa: E402  (unchanged)
import m25c_runner as M  # noqa: E402  (unchanged; REC only)
C, E, G = R.C, R.E, R.G
OUT = MPB / 'results/n26c'
RETREAT_STEPS = 50                                                 # N26-C: 5 cm at 1 mm per step
ARMS = ('REC', 'OFF3', 'OFF20', 'LAD2')


class Offset20(R.Offset):
    """OFF20: T25-D's Offset with CAP3 = stock 20 N for this episode (restored afterwards)."""

    def run(self):
        old = R.CAP3
        R.CAP3 = E.F_DEFAULT
        try:
            return super().run()
        finally:
            R.CAP3 = old


class Lad2(R.Mover, C.Sensing, G.Ladder):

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
                  margin=None, refused=False, close3_steps=None, move=None, attempts=[], reopen_no_contact=0,
                  reopen_contact_lost=0, wrapper_steps=0)                # N26-C: attempts, reopen counts, time added
        X = {}
        LADDER = ('close3', 'settle', 'lift', 'lower', 'open', 'retreat', 'open1')   # N26-C: open1 = open and resume
        lang = env.language_instruction
        success, refused, reopens = False, False, 0
        self.prev_sent = float(self.prev_raw)
        pos = self.pos
        ar, cur, M_, Cl, EV = 'policy', None, None, None, []
        AT = None                                                        # N26-C: the current attempt's record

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
                if closing and st0 == 'pending':                         # OFFSET move first, then the ladder
                    LD['state'] = 'move'
                    M_, cur = self.mv_start(t); cur['first'] = True
                    AT = dict(t_cmd=t, n=len(LD['attempts']))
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
                elif ph in ('open', 'open1'):
                    a = np.zeros(7); a[6] = -1.0
                elif ph == 'retreat':
                    tgt = X['p0'] + np.array([0, 0, min(0.001 * (X['n'] + 1), 0.05)]); a = move_to(tgt); a[6] = -1.0
                if ph == 'done' and self.prev_sent > 0 >= a[6] and self.TP['latched']:   # RCM's un-latch on opening
                    self.TP['latched'] = False
                    self.reset_cap()
                self.TP['closing'] = t >= f2.WAIT and a[6] > 0 and LD['state'] == 'done'
                if active or ph == 'move' or ar == 'move':
                    LD['wrapper_steps'] += 1                             # N26-C: time added (steps x 0.05 s)
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                # ---- OFFSET move transitions
                if ph == 'move' or ar == 'move':
                    if self.mv_after(M_):
                        cur.update(move_steps=M_['n'], move_err_mm=float(np.linalg.norm(pos() - M_['goal']) * 1e3),
                                   t_close=t + 1, priv_after=self.priv())          # PRIVILEGED, logged only
                        if ph == 'move':                                 # ladder step a starts next step
                            EV.append(cur); LD['move'] = cur; cur = None
                            LD.update(state='close3', t_start=t + 1 if LD['t_start'] is None else LD['t_start'], level=None)
                            self.set_cap(3.0)
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                        else:
                            ar = 'close'; Cl = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0)
                elif ar == 'close':
                    Cl['n'] += 1
                    Cl['moved'] |= np.abs(qn - Cl['q0']) >= f2.MOVE_MIN
                    rest = Cl['moved'].all() and (np.abs(qn - Cl['prevq']) < f2.STOP_TOL).all()
                    Cl['prevq'] = qn
                    if rest or Cl['n'] >= R.CLOSE_MAX:
                        fL, fR = self.pad_any()
                        cur.update(close_steps=Cl['n'], close_rested=bool(rest), gap_mm=float(qn[0] - qn[1]) * 1e3, pads=[fL, fR],
                                   latched=bool(self.TP['latched']))
                        EV.append(cur); cur = None
                        ar = 'policy'; plan.clear(); self.prev_raw = 1.0; raw = 1.0
                # ---- ladder transitions (M25-G / T25-C; N26-C changes marked)
                elif ph == 'close3':
                    X['n'] += 1
                    sL, sR = self.pad_any()                              # N26-C: SENSED two-pad contact decides
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if (sL > 0 and sR > 0) or rest or X['n'] >= G.CLOSE_MAX:
                        eL, eR = self.pads()                             # pad-object contacts: PRIVILEGED, logged only
                        two = sL > 0 and sR > 0
                        how = 'two_pad_contact' if two else ('rest_without_two_pad_contact' if rest else 'close_max_without_two_pad_contact')
                        AT.update(t_close3_end=t + 1, close3_steps=X['n'], close3_pads=[sL, sR], close3_pads_obj_priv=[eL, eR],
                                  width_how=how, gap_mm=float(qn[0] - qn[1]) * 1e3)
                        LD.update(width_how=how, close3_steps=X['n'], close3_pads=[sL, sR], close3_pads_obj_priv=[eL, eR])
                        if two:
                            LD.update(width=float(qn[0] - qn[1])); LD['level'] = 0
                            self.set_cap(G.LEVELS[0])
                            X = dict(prevq=qn, n=0, rest=0)
                            LD['state'] = 'settle'
                        else:                                            # N26-C change 1: open and resume
                            AT['result'] = 'reopen_no_two_pad_contact'
                            LD['reopen_no_contact'] += 1
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open1'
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
                        LD['tests'].append(dict(attempt=AT['n'], level=lv, t=t + 1 - 26 - X['settle_steps'], settle_steps=X['settle_steps'],
                                                egg_rise_mm_priv=rise * 1e3, hand_rise_mm=float(pos()[2] - X['p0'][2]) * 1e3,
                                                pads_end=[fL, fR], pads_egg_end=[eL, eR], gap_end_mm=gap * 1e3, holds=holds,
                                                m25g_rule_priv=bool(rise >= G.RISE_MIN and eL > 0 and eR > 0), sensed=X['sense']))
                        if holds:
                            LD['margin'] = G.MARGIN[lv]; self.set_cap(LD['margin'])
                            AT.update(result='held', level=lv)
                            X = dict(n=0, p0=X['p0'], after='done'); LD['state'] = 'lower'
                        elif LD['level'] + 1 < len(G.LEVELS):
                            X = dict(n=0, p0=X['p0'], after='next'); LD['state'] = 'lower'
                        elif fL > 0 and fR > 0:                          # N26-C change 2: refuse only in two-pad contact
                            AT.update(result='refused', pads_at_refusal=[fL, fR], gap_at_refusal_mm=gap * 1e3)
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open'
                        else:                                            # N26-C: contact lost -> open and resume (FLAG)
                            AT.update(result='reopen_contact_lost_at_ceiling', pads_end=[fL, fR], gap_end_mm=gap * 1e3)
                            LD['reopen_contact_lost'] += 1
                            X = dict(q0=qn, prevq=qn, moved=np.zeros(2, bool), n=0); LD['state'] = 'open1'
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
                            LD['attempts'].append(AT); AT = None
                        else:
                            LD['level'] += 1; self.set_cap(G.LEVELS[LD['level']])
                            X = dict(prevq=qn, n=0, rest=0); LD['state'] = 'settle'
                elif ph in ('open', 'open1'):
                    X['n'] += 1
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if rest or X['n'] >= G.CLOSE_MAX:
                        if ph == 'open':
                            X = dict(n=0, p0=pos()); LD['state'] = 'retreat'
                        else:                                            # N26-C change 1: resume the policy
                            AT['t_resume'] = t + 1
                            LD['attempts'].append(AT); AT = None
                            self.reset_cap()
                            LD.update(state='pending', level=None)
                            plan.clear()                                 # fresh query
                            self.prev_raw = -1.0                         # the gripper is open (FLAG)
                            raw = -1.0
                elif ph == 'retreat':
                    X['n'] += 1
                    if X['n'] >= RETREAT_STEPS:                          # N26-C: 5 cm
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
        if AT is not None:
            LD['attempts'].append(dict(AT, unfinished=LD['state']))
        if cur is not None:
            n_so_far = M_['n'] if (LD['state'] == 'move' or ar == 'move') else (Cl['n'] if Cl else None)
            EV.append(dict(cur, unfinished=LD['state'] + '/' + ar, n_so_far=n_so_far))
        task._mp_flim = LD['margin'] or G.LEVELS[-1]                   # as M25-G: recorder limit = the margin cap
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, f2.TASK, None)
        task._mp_flim = f2.F_DEFAULT
        C.Arrive.save(self, np, EV, extra=dict(offset_mm=list(R.OFFSET)))
        (self.out / 'tp').mkdir(parents=True, exist_ok=True)
        r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 7)
        np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int),
                            t=r[:, 1].astype(int), gap=r[:, 2], cap1=r[:, 3], cap2=r[:, 4], latched=r[:, 5], closing=r[:, 6])
        (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(dict(G=self.G, switches=self.TP['events'], ladder=LD)))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, refused=refused, steps=self.t,
                    queries=self.q, fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(self.E['rows']),
                    wall_s=round(time.time() - t0, 1), G=self.G, tp_switches=len(self.TP['events']), reopens=reopens,
                    offset_mm=list(R.OFFSET), ladder={k: v for k, v in LD.items() if k != 'tests'},
                    tests=[{k: v for k, v in x.items() if k != 'sensed'} for x in LD['tests']], events=EV)


def make(arm, env, client, tools, seed, out, fork):
    if arm == 'OFF3':
        return R.Offset(env, client, tools, seed, arm, out, snap=fork)
    if arm == 'OFF20':
        return Offset20(env, client, tools, seed, arm, out, snap=fork)
    if arm == 'LAD2':
        return Lad2(env, client, tools, seed, arm, out, snap=fork)
    raise ValueError(arm)


def set_task(task_name):
    E.TASK = task_name; C.E.TASK = task_name; G.f2.TASK = task_name; M.TASK = task_name


def child(worker, nw, stage, task_name, mode, arms, seeds, port):
    set_task(task_name)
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
                continue                                                 # a line cut by a crash: that episode reruns
            if r.get('kind') in ('episode', 'no_closing_command'):
                done.add((r.get('arm', 'REC'), r['seed']))

    def run(seed, arm, out, fork):
        nonlocal client
        for attempt in range(4):
            try:
                ep = (M.Episode(env, client, tools, seed, 'REC', out, snap=None) if arm == 'REC'
                      else make(arm, env, client, tools, seed, out, fork))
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
        else:                                                            # parent: REC first (M25-C Part 1)
            fpp = root / 'forkpoints' / f'fp_seed{seed:03d}.pkl'
            if ('REC', seed) in done and fpp.exists():
                with fpp.open('rb') as f:
                    fork = pickle.load(f)
            elif ('REC', seed) in done:
                continue                                                 # REC done, no closing command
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
    ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in ARMS for x in arms), arms
    assert ('REC' in arms) == (a.mode == 'parent'), (arms, a.mode)
    sys.exit(child(a.child, a.nw, a.stage, a.task, a.mode, arms, [int(x) for x in a.seeds.split(',')], a.port))
