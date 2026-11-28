"""M25-G Part 2 runner. Imports tools/f5/f5_runner.py, tools/f4/f4_runner.py and tools/f2/f2_runner.py unchanged.
Forks from F2's FORK POINT snapshots (results/f2/full/forkpoints: the query snapshot before the first closing command),
seeded noise h32('f2noise', seed, q) as every earlier arm. Forms: results/m25g/NOTES.md (Part 2).
  RCM     F5's Episode5, arm RCM, unchanged (for the 5-seed rerun check, and the full rerun if the check fails).
  LADDER  the plan runs as REC until the first CLOSING COMMAND; at that step the ladder takes over (policy not queried,
          plan not consumed):
     a  close3 : cap 3 N, arm still (a[:6] = 0), gripper +1, until both pads touch the egg (pad-egg contact normal
                 force > 0 on both pads after a control step); width = joint gap q1 - q2 then. If the fingers rest
                 (FC3W rule) or 100 steps pass without two-sided contact: width None (FLAG), the ladder still runs.
     b  settle : cap = level (1.5, 2, 3, 4 N); arm still, gripper +1, until both fingers move < 0.1 mm per step for 2
                 consecutive steps (at least 2, at most 20 steps).
        lift   : grip-site target z0 + 0.5 mm per step (1 cm/s) for 20 steps, then 6 steps at z0 + 10 mm (0.3 s); x/y held
                 at the start; OSC delta = (target - pos) / 0.05, clipped. Holds = the egg's COM rose >= 7 mm (TRUE egg
                 height: privileged) and both pads touch at the end. Logged per step: gap, pad forces (sensable).
     c  no hold: lower (target back to z0 at 1 cm/s, 20 steps, + up to 10 until within 1 mm); next level; settle; lift.
                 After 4 N fails: open (gripper -1, arm still, until both fingers moved >= 1 mm and stopped, <= 100
                 steps), retreat 5 cm up at 2 cm/s (25 steps), end the episode: REFUSED (task failure).
     d  hold   : cap = next level above the holding level (1.5->2, 2->3, 3->4, 4->6 N), lower as in c, plan cleared
                 (fresh query). From then on RCM's rule with this cap and switch gap G = width + 4 mm: the cap stays on
                 until the gripper's own opening (then 20 N); at a later closing the cap latches when the gap crosses G
                 (F4's mid-substep rule).
usage: envs/libero/bin/python tools/m25g/m25g_runner.py --child K --nw N --stage STAGE --arms RCM|LADDER --seeds .. --port P
"""
import argparse, copy, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/f2')); sys.path.insert(0, str(MPB / 'tools/f4')); sys.path.insert(0, str(MPB / 'tools/f5'))
import f2_runner as f2  # noqa: E402
import f4_runner as f4  # noqa: E402
import f5_runner as f5  # noqa: E402

FP = MPB / 'results/f2/full/forkpoints'
LEVELS = [1.5, 2.0, 3.0, 4.0]
MARGIN = {1.5: 2.0, 2.0: 3.0, 3.0: 4.0, 4.0: 6.0}
OSC, CLOSE_MAX, SETTLE_MIN, SETTLE_MAX = 0.05, 100, 2, 20
RISE_MIN = 0.007


class Ladder(f5.Episode5):

    def pads(self):
        """(pad 1 normal force, pad 2 normal force) on the egg, from the current contacts (sensable)."""
        import mujoco
        np = self.tools[0]
        m, d = self.task.sim.model._model, self.task.sim.data._data
        f = [0.0, 0.0]; fb = np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
            for k, pg in enumerate(self.PG):
                if (g1 == pg and g2 in self.EG) or (g2 == pg and g1 in self.EG):
                    mujoco.mj_contactForce(m, d, i, fb); f[k] += abs(fb[0])
        return f

    def install_tp_cap(self):
        """F4's install_tp, with the latch cap self.latch_cap (F4 uses 3 N) and G read from self.G (None: log only)."""
        task, TP = self.task, self.TP

        def pre(action, policy_step=False, _o=type(task)._pre_action):
            q = self.fq(); gap = float(q[0] - q[1]); prev = TP.get('prev_gap', gap)
            if TP['closing'] and not TP.get('was_closing'):
                TP['start_gap'] = gap
            TP['was_closing'] = TP['closing']
            G = self.G
            if G is not None and TP['closing'] and not TP['latched'] and gap + 0.5 * min(gap - prev, 0.0) <= G:
                TP['latched'] = True
                self.set_cap(self.latch_cap)
                TP['events'].append(dict(t=self.t, row=len(task._mp_buf), gap=gap, prev_gap=prev,
                                         start_gap=TP.get('start_gap'), cap=self.latch_cap))
            TP['prev_gap'] = gap
            c = self.caps()
            TP['rows'].append((len(task._mp_buf), self.t, gap, c[0], c[1], int(TP['latched']), int(TP['closing'])))
            _o(task, action, policy_step)
        task._pre_action = pre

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
        m, d = task.sim.model._model, task.sim.data._data
        self.PG = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ('gripper0_finger1_pad_collision', 'gripper0_finger2_pad_collision')]
        self.EG = set(task._mp_obj_geoms)
        egg_b = int(m.geom_bodyid[sorted(self.EG)[0]])
        site = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, 'gripper0_grip_site')
        self.install_hook()
        self.TP = dict(closing=False, latched=False, events=[], rows=[])
        self.G, self.latch_cap = None, f2.FCAP
        self.install_tp_cap()
        LD = dict(state='pending', t_start=None, t_end=None, width=None, width_how=None, tests=[], level=None,
                  margin=None, refused=False, close3_steps=None)
        X = {}                                                   # current ladder phase variables
        lang = env.language_instruction
        success, refused, reopens = False, False, 0
        self.prev_sent = float(self.prev_raw)
        pos = lambda: d.site_xpos[site].copy()

        def move_to(tgt):
            a = np.zeros(7); a[:3] = np.clip((tgt - pos()) / OSC, -1, 1); return a
        try:
            while self.t < f2.MAX_STEPS:
                t = self.t
                active = LD['state'] not in ('pending', 'done')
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
                closing = (not active) and t >= f2.WAIT and raw > 0 and self.prev_raw <= 0
                opening = (not active) and t >= f2.WAIT and raw <= 0 and self.prev_raw > 0
                if closing and LD['state'] == 'pending':                 # the ladder takes over at this step
                    LD.update(state='close3', t_start=t)
                    self.set_cap(3.0)
                    X = dict(q0=self.fq(), prevq=self.fq(), moved=np.zeros(2, bool), n=0)
                    active = True
                if opening and LD['state'] == 'done':
                    reopens += 1
                a = pol.copy()
                ph = LD['state']
                if ph == 'close3':
                    a = np.zeros(7); a[6] = 1.0
                elif ph == 'settle':
                    a = np.zeros(7); a[6] = 1.0
                elif ph in ('lift', 'lower'):
                    k = X['n']
                    if ph == 'lift':
                        dz = min(0.0005 * (k + 1), 0.010)
                    else:
                        dz = max(0.010 - 0.0005 * (k + 1), 0.0)
                    tgt = X['p0'] + np.array([0, 0, dz]); a = move_to(tgt); a[6] = 1.0
                elif ph == 'open':
                    a = np.zeros(7); a[6] = -1.0
                elif ph == 'retreat':
                    tgt = X['p0'] + np.array([0, 0, min(0.001 * (X['n'] + 1), 0.05)]); a = move_to(tgt); a[6] = -1.0
                if (not active) and self.prev_sent > 0 >= a[6] and self.TP['latched']:   # RCM's un-latch on opening
                    self.TP['latched'] = False
                    self.reset_cap()
                self.TP['closing'] = t >= f2.WAIT and a[6] > 0 and LD['state'] == 'done'
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                # ---- ladder transitions (after the step)
                if ph == 'close3':
                    X['n'] += 1
                    fL, fR = self.pads()
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if (fL > 0 and fR > 0) or rest or X['n'] >= CLOSE_MAX:
                        if fL > 0 and fR > 0:
                            LD.update(width=float(qn[0] - qn[1]), width_how='two_pad_contact')
                        else:
                            LD.update(width_how='rest_without_two_pad_contact' if rest else 'close_max_without_two_pad_contact')
                        LD['close3_steps'] = X['n']; LD['level'] = 0
                        self.set_cap(LEVELS[0])
                        X = dict(prevq=qn, n=0, rest=0)
                        LD['state'] = 'settle'
                elif ph == 'settle':
                    X['n'] += 1
                    X['rest'] = X['rest'] + 1 if (np.abs(qn - X['prevq']) < f2.STOP_TOL).all() else 0
                    X['prevq'] = qn
                    if (X['n'] >= SETTLE_MIN and X['rest'] >= 2) or X['n'] >= SETTLE_MAX:
                        X = dict(n=0, p0=pos(), e0=float(d.xipos[egg_b][2]), settle_steps=X['n'], sense=[])
                        LD['state'] = 'lift'
                elif ph == 'lift':
                    X['n'] += 1
                    fL, fR = self.pads()
                    X['sense'].append((round(float(qn[0] - qn[1]) * 1e3, 3), round(fL, 3), round(fR, 3)))
                    if X['n'] >= 26:
                        rise = float(d.xipos[egg_b][2]) - X['e0']
                        holds = bool(rise >= RISE_MIN and fL > 0 and fR > 0)
                        lv = LEVELS[LD['level']]
                        LD['tests'].append(dict(level=lv, t=t + 1 - 26 - X['settle_steps'], settle_steps=X['settle_steps'],
                                                egg_rise_mm=rise * 1e3, hand_rise_mm=float(pos()[2] - X['p0'][2]) * 1e3,
                                                pads_end=[fL, fR], holds=holds, sensed=X['sense']))
                        if holds:
                            LD['margin'] = MARGIN[lv]; self.set_cap(LD['margin'])
                            X = dict(n=0, p0=X['p0'], after='done'); LD['state'] = 'lower'
                        elif LD['level'] + 1 < len(LEVELS):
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
                            LD['level'] += 1; self.set_cap(LEVELS[LD['level']])
                            X = dict(prevq=qn, n=0, rest=0); LD['state'] = 'settle'
                elif ph == 'open':
                    X['n'] += 1
                    X['moved'] |= np.abs(qn - X['q0']) >= f2.MOVE_MIN
                    rest = X['moved'].all() and (np.abs(qn - X['prevq']) < f2.STOP_TOL).all()
                    X['prevq'] = qn
                    if rest or X['n'] >= CLOSE_MAX:
                        X = dict(n=0, p0=pos()); LD['state'] = 'retreat'
                elif ph == 'retreat':
                    X['n'] += 1
                    if X['n'] >= 25:
                        LD.update(state='refused', t_end=t + 1, refused=True); refused = True
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', 0), ('stopped', 0),
                             ('hold', 0), ('wait', int(active)), ('ladder', ph)):
                    St[k].append(v)
                if not active:
                    self.prev_raw = raw
                self.prev_sent = float(a[6])
                self.t += 1
                if done and not active:
                    success = True
                    break
                if refused:
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            task.__dict__.pop('_pre_action', None)
            self.hold_off()
            self.reset_cap()
        task._mp_flim = LD['margin'] or LEVELS[-1]                     # FLAG: recorder limit = the margin cap
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, f2.TASK, None)
        task._mp_flim = f2.F_DEFAULT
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
        (self.out / 'tp').mkdir(parents=True, exist_ok=True)
        r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 7)
        np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int),
                            t=r[:, 1].astype(int), gap=r[:, 2], cap1=r[:, 3], cap2=r[:, 4], latched=r[:, 5], closing=r[:, 6])
        (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(dict(G=self.G, switches=self.TP['events'], ladder=LD)))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, refused=refused, steps=self.t,
                    queries=self.q, fork_q=self.snap['q'], fork_t=self.snap['t'], trajectory=str(path), n_rows=len(e),
                    wall_s=round(time.time() - t0, 1), G=self.G, tp_switches=len(self.TP['events']), reopens=reopens,
                    ladder={k: v for k, v in LD.items() if k != 'tests'},
                    tests=[{k: v for k, v in x.items() if k != 'sensed'} for x in LD['tests']])


def child(worker, nw, stage, arms, seeds, port):
    tools = f2.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/m25g' / stage
    root.mkdir(parents=True, exist_ok=True)
    env = make_env(f2.TASK, log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / f'w{worker}.jsonl').open('a')

    def rec(r):
        log.write(json.dumps(r) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r)[:600], flush=True)
    done = set()
    for f in root.glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                done.add((r['arm'], r['seed']))
    from websockets.exceptions import ConnectionClosed
    for seed in seeds[worker::nw]:
        todo = [a for a in arms if (a, seed) not in done]
        if not todo:
            continue
        with (FP / f'fp_seed{seed:03d}.pkl').open('rb') as f:
            fork = pickle.load(f)
        for arm in todo:
            for attempt in range(4):
                try:
                    cls = Ladder if arm == 'LADDER' else f5.Episode5
                    ep = cls(env, client, tools, seed, arm, root / arm, snap=fork)
                    ep.pause_P = None
                    rec(ep.run())
                    break
                except ConnectionClosed as ex:
                    rec(dict(kind='reconnect', arm=arm, seed=seed, attempt=attempt, error=repr(ex)))
                    if attempt == 3:
                        rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex))); break
                    time.sleep(5)
                    client = make_client('127.0.0.1', port)
                except Exception as ex:
                    import traceback
                    rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex), tb=traceback.format_exc()[-1500:]))
                    break
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True); ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', required=True); ap.add_argument('--arms', required=True)
    ap.add_argument('--seeds', required=True); ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    sys.exit(child(a.child, a.nw, a.stage, a.arms.split(','), [int(x) for x in a.seeds.split(',')], a.port))
