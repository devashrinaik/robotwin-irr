"""M25-E runner = tools/m25c/m25c_runner.py copied (M25-C's not edited). Changes marked "M25-E:".
  Arms CEN20 / CEN3, forked (--mode fp:) from M25-C Part 1's REC fork points (query before the first closing command).
  At the fork, before the policy is queried again:
   a. CENTRE: gripper open (a[6] = -1), policy not queried. The wrapper translates the hand (a[3:6] = 0) so that the
      object's centre (its true COM, sim xipos; privileged) lies midway between the two pads horizontally, both across the
      pads (axis u = pad L -> pad R, horizontal part) and along them (v = z x u), and the pad centre is at the object's
      centre height, but never lower than the pad centre was at the fork. Pad centre = mean of the pad geoms' positions per
      finger (task._mp_pad_geoms). Per step the commanded offset is the remaining error clipped to CEN_STEP (OSC delta,
      a[:3] = offset / 0.05), and halved again while the measured hand speed exceeds CEN_VBRAKE; done when every axis is
      within CEN_TOL, or after CEN_MAX = 60 steps.
   b. CLOSE: a[6] = +1, arm held still (a[:6] = 0) with FC3W's window (until both fingers have moved >= 1 mm and stopped,
      or 100 steps). Only this wrapper close waits; later policy closings do not (FC3W re-arms, these arms do not).
   c. The policy resumes with a fresh query (plan empty).
  CEN20: stock force. CEN3: 3 N closing limit from the fork to the end of the episode (as FC3; recorder _mp_flim 3).
  Per step 'cen' = 1 centring, 2 close-hold, 0 policy; per episode the correction per axis (mm), residual, steps, max
  measured hand speed during centring. Output results/m25e/<stage>/<ARM>.
M25-C docstring follows.
M25-C runner = tools/n25c/n25c_runner.py copied (N25-C's not edited), task a parameter. Changes marked "M25-C:".
  --mode parent : per seed REC (stock PARENT, run once), FORK POINT saved under <stage>/forkpoints, then --arms forked.
  --mode fp:DIR : per seed load DIR/fp_seedNNN.pkl, run --arms forked from it (no REC).
  Arms: FC3/FC2 (cap 3/2 N from the fork), FC3W/FC2W (cap + F2 FC3W window, a[:6] = 0),
        FC3S/FC2S (cap + same window, a[:6] = policy a[:6] x 0.1517 / S2 = 0.0759). Output results/m25c/<stage>/<ARM>.
N25-C docstring follows.
N25-C runner = tools/f2/f2_runner.py copied (F2's file is not edited). Changes are marked "N25-C:".
  Part 1 (--stage p1 ...): Egg, arms FC3 and FC3S forked from F2's on-disk FORK POINT snapshots
    (results/f2/full/forkpoints/fp_seedNNN.pkl), interleaved per seed (FC3 then FC3S).
    FC3  : F2's FC3 code path, unchanged.
    FC3S : F2's FC3W code path with ONE change: inside FC3W's window (from a CLOSING COMMAND until both fingers have
           moved >= 1 mm and stopped, or WAIT_MAX steps), the executed arm command is a[:6] = policy a[:6] x S_EGG
           instead of 0. S_EGG = 0.1517 (results/n25c/NOTES.md, bench of 2026-11-25).
  Part 4 (--stage p4_<Task> ...): container task given by --task. Per seed: F2's PARENT at stock (recorded as arm REC;
    F2 P-2 showed a REC fork is bit-identical to its PARENT), FORK POINT saved, then FC3 forked from it.
  Reconnect and skip-done as F4 (tools/f4/f4_runner.py D2).
Original F2 docstring follows.

JOB F2 Stage 1b/1c: logging runner and the six arms (results/f2/NOTES.md for every definition).

Episode setup as src/pocg2_a3.py episode() (POC-G2 batch of 3 Nov): Egg task, env.seed(seed), 10 wait steps with the
dummy action, chunk = first 5 of the 10 policy actions, 224 px policy input, 256 px cameras, 600 steps, +-20 N.
Added (F1 Part 3d): per query both policy images, prompt, noise seed, chunk, mj state; per control step the policy
action and the executed action; per substep the egg's normal force against the table / other bodies / fingers.
Seeded noise: request key noise_seed -> tools/f2/serve_policy_seeded.py.

Per PARENT seed s (one process): PARENT run 1, PARENT run 2 (P-1), then the six forks from the FORK POINT snapshot.
Outputs under results/f2/<stage>/<ARM>/ : traj/ (recorder npz + json, as 3 Nov), steps/, queries/, egg/, and
records in results/f2/<stage>/w<k>.jsonl.
usage: envs/libero/bin/python tools/f2/f2_runner.py --child K --nw N --stage smoke|full --seeds 0,1,2 --port P
"""
import argparse, collections, copy, hashlib, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import pocg2_run as p2  # noqa: E402  (unchanged: _setup)

TASK, MAX_STEPS, WAIT, REPLAN = 'Egg', 600, 10, 5      # N25-C: TASK set from --task
S_EGG = 0.1517                                                     # N25-C: bench, fixed before any policy run
S2 = 0.0759                                                        # M25-C: results/m25c/bench2, fixed before any policy run
CEN_TOL, CEN_MAX, CEN_ARMS = 0.001, 60, ('CEN20', 'CEN3')                                    # M25-E
CEN_VMAX, CEN_VHI, CEN_VLO, CEN_OFF0, CEN_OFFMAX = 0.018, 0.015, 0.010, 0.001, 0.008          # M25-E: speed loop (m/s, m)
CAP = {'CEN3': 3.0, 'FC3': 3.0, 'FC3W': 3.0, 'FC3S': 3.0, 'FC2': 2.0, 'FC2W': 2.0, 'FC2S': 2.0}   # M25-C
SCALE = {'FC3W': 0.0, 'FC3S': S_EGG, 'FC2W': 0.0, 'FC2S': S2}                       # M25-C: arm factor in the window
FP = MPB / 'results/f2/full/forkpoints'                            # N25-C
F_DEFAULT, A40, FCAP = 20.0, 0.0, 3.0
ARMS = ['FC3', 'FC3S']                                             # N25-C (Part 1; Part 4 = REC as PARENT, then FC3)
HOLD_PAST, MOVE_MIN, STOP_TOL, WAIT_MAX = 0.002, 0.001, 0.0001, 100


def h32(*parts):
    return int.from_bytes(hashlib.sha256('|'.join(map(str, parts)).encode()).digest()[:4], 'little')


class Episode:
    """One run: PARENT (snap=None) or a fork of ARM from the PARENT's FORK POINT snapshot."""

    def __init__(self, env, client, tools, seed, arm, out, snap=None):
        self.env, self.task, self.client, self.tools = env, env.env, client, tools
        self.seed, self.arm, self.out, self.snap = seed, arm, out, snap

    def bind(self):
        """After env.reset(): robosuite hard_reset rebuilds model, sim and robots (base.py:247-262)."""
        np = self.tools[0]
        r = self.task.robots[0]
        self.ids = list(r._ref_joint_gripper_actuator_indexes)
        self.qidx = list(r._ref_gripper_joint_pos_indexes)
        cr = self.task.sim.model.actuator_ctrlrange[self.ids]
        self.bias, self.weight = 0.5 * (cr[:, 1] + cr[:, 0]), 0.5 * (cr[:, 1] - cr[:, 0])
        self.close_sign = np.where(cr[:, 1] > 0, -1.0, 1.0)     # finger 1 closes toward 0 from +, finger 2 from -
        self.gripper = r.gripper

    # ---------------------------------------------------------------- helpers
    def fq(self):
        return self.tools[0].array([self.task.sim.data.qpos[i] for i in self.qidx], dtype=float)

    def set_cap(self, F):
        np = self.tools[0]
        fr = self.task.sim.model.actuator_forcerange
        for k, i in enumerate(self.ids):
            fr[i] = [-F, F_DEFAULT] if self.close_sign[k] < 0 else [-F_DEFAULT, F]

    def reset_cap(self):
        fr = self.task.sim.model.actuator_forcerange
        for i in self.ids:
            fr[i] = [-F_DEFAULT, F_DEFAULT]

    def hold_on(self, q):
        np = self.tools[0]
        tgt = q + self.close_sign * HOLD_PAST
        ca = (tgt - self.bias) / self.weight
        self.gripper.format_action = lambda action, _ca=ca: np.array(_ca, copy=True)
        self.L['hold_events'].append((self.t, q.tolist(), tgt.tolist()))

    def hold_off(self):
        self.gripper.__dict__.pop('format_action', None)

    def noise_seed(self, q):
        if self.arm == 'REC-b' and self.snap is not None:
            return h32('f2fresh', self.seed, q)
        return h32('f2noise', self.seed, q)

    def install_hook(self):
        np, task = self.tools[0], self.task
        import mujoco
        m = task.sim.model._model
        OBJ, PAD = set(task._mp_obj_geoms), set(task._mp_pad_geoms)
        bname = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or '' for g in range(m.ngeom)]
        def cls(g):                       # D3: the Egg scene has no table body; classes by the other geom's body
            b = bname[g].lower()
            if g in PAD:
                return 4
            if b in ('floor', 'world') or 'table' in b:
                return 0
            if 'carton' in b:
                return 1
            if 'basket' in b:
                return 2
            return 3                      # robot links / non-pad finger geoms / anything else
        CLS = [cls(g) for g in range(m.ngeom)]
        self.class_bodies = {k: sorted({bname[g] for g in range(m.ngeom) if CLS[g] == i})
                             for i, k in enumerate(('floor', 'carton', 'basket', 'other', 'pads'))}
        FG = [{g for g in range(m.ngeom) if bname[g].endswith(('leftfinger', 'finger_joint1_tip'))},
              {g for g in range(m.ngeom) if bname[g].endswith(('rightfinger', 'finger_joint2_tip'))}]
        self.finger_bodies = [sorted({bname[g] for g in G_}) for G_ in FG]
        assert all(FG), 'finger geoms not found'
        fb = np.zeros(6)
        E = self.E

        def hook(force=False, _o=type(task)._update_observables):
            _o(task, force=force)
            b = task._mp_buf
            if b is None:
                return
            n = len(b)
            if n == E['n']:
                return
            E['n'] = n
            mm, d = task.sim.model._model, task.sim.data._data
            acc = [0.0] * 5
            f1 = f2 = 0.0
            for i in range(d.ncon):
                c = d.contact[i]
                g1, g2 = int(c.geom1), int(c.geom2)
                k1 = (g1 in FG[0]) != (g2 in FG[0])
                k2 = (g1 in FG[1]) != (g2 in FG[1])
                eg = (g1 in OBJ) != (g2 in OBJ)
                if not (k1 or k2 or eg):
                    continue
                mujoco.mj_contactForce(mm, d, i, fb)
                f = abs(fb[0])
                f1 += f if k1 else 0.0
                f2 += f if k2 else 0.0
                if not eg:
                    continue
                acc[CLS[g2 if g1 in OBJ else g1]] += f
            E['rows'].append((n - 1, *acc, f1, f2))
        task._update_observables = hook

    # ---------------------------------------------------------------- M25-E: centring wrapper
    def cen_geom(self):
        np, task = self.tools[0], self.task
        d = task.sim.data
        if not hasattr(self, 'PL'):
            import mujoco
            m = task.sim.model._model
            bn = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or ''
            gn = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ''
            P = sorted(task._mp_pad_geoms)
            P = [g for g in P if 'pad' in gn(g)] or P                    # M25-E: the pad geoms themselves (FLAG)
            self.PL = [g for g in P if bn(g).endswith(('leftfinger', 'finger_joint1_tip'))]
            self.PR = [g for g in P if bn(g).endswith(('rightfinger', 'finger_joint2_tip'))]
            assert self.PL and self.PR and len(self.PL) + len(self.PR) == len(P), (P, self.PL, self.PR)
            self.pad_names = [gn(g) for g in self.PL + self.PR]
        import mujoco
        mujoco.mj_forward(task.sim.model._model, task.sim.data._data)   # M25-E: derived positions current (fork restore leaves them stale)
        pL = np.array(d.geom_xpos[self.PL]).mean(axis=0); pR = np.array(d.geom_xpos[self.PR]).mean(axis=0)
        c = np.array(d.xipos[task._mp_body_id], dtype=float)
        return pL, pR, c

    def cen_action(self, np):
        """One wrapper control step (phase 'centre' or 'close'); returns the action to execute."""
        pL, pR, c = self.cen_geom(); mid = 0.5 * (pL + pR)
        I = self.cen_info
        if I is None:                                                   # first call = the fork step
            u = pR - pL; u[2] = 0.0; u /= np.linalg.norm(u)
            v = np.cross([0.0, 0.0, 1.0], u)
            I = self.cen_info = dict(u=u.tolist(), v=v.tolist(), z_floor=float(mid[2]), mid0=mid.tolist(), steps=0,
                                     vmax_cmd=0.0, off=CEN_OFF0, close_steps=None, start_t=self.t, pad_gap_mm=float(np.linalg.norm(pR - pL) * 1e3), pads=self.pad_names)
            e0 = self.cen_err(np, mid, c); I['err0_mm'] = (e0 * 1e3).round(2).tolist()
        a = np.zeros(7)
        if self.cen == 'centre':
            e = self.cen_err(np, mid, c)
            if np.abs(e).max() < CEN_TOL or I['steps'] >= CEN_MAX:
                self.cen = 'close'
                d = mid - np.array(I['mid0']); u, v = np.array(I['u']), np.array(I['v'])
                I.update(corr_across_mm=round(float(d @ u) * 1e3, 2), corr_along_mm=round(float(d @ v) * 1e3, 2),
                         corr_vertical_mm=round(float(d[2]) * 1e3, 2), resid_mm=(e * 1e3).round(2).tolist(),
                         converged=bool(np.abs(e).max() < CEN_TOL), end_t=self.t)
            else:
                u, v = np.array(I['u']), np.array(I['v'])
                E = e[0] * u + e[1] * v + np.array([0.0, 0.0, e[2]])
                n = np.linalg.norm(E)
                rows = self.task._mp_buf.rows[-25:] if (self.task._mp_buf is not None and I['steps']) else []
                sp = max([float(np.linalg.norm(r['tcp_v'])) for r in rows], default=float(np.linalg.norm(self.task._mp_site_vel())))
                if sp > CEN_VMAX:                                        # still moving too fast (incl. motion from before the fork): hold
                    I['off'] = CEN_OFF0; off = np.zeros(3)
                else:
                    if sp > CEN_VHI:
                        I['off'] = max(CEN_OFF0 * 0.25, I['off'] * 0.5)
                    elif sp < CEN_VLO:
                        I['off'] = min(CEN_OFFMAX, I['off'] * 1.25)
                    off = E * min(1.0, I['off'] / n) if n > 0 else E
                a[:3] = off / 0.05; a[6] = -1.0
                I['steps'] += 1; I['vmax_cmd'] = max(I['vmax_cmd'], sp)
                self.cen_step_phase = 'centre'
                return a
        a[6] = 1.0                                                      # 'close': hold the arm, close
        self.cen_step_phase = 'close'
        return a

    def cen_err(self, np, mid, c):
        I = self.cen_info; u, v = np.array(I['u']), np.array(I['v'])
        tgt = np.array([c[0], c[1], max(c[2], I['z_floor'])])
        E = tgt - mid
        return np.array([E @ u, E @ v, E[2]])

    # ---------------------------------------------------------------- run
    def run(self):
        np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = self.tools
        env, task = self.env, self.task
        t0 = time.time()
        task._mp_buf = None
        env.seed(self.seed)
        obs = env.reset()
        self.bind()
        self.reset_cap()
        if self.snap is None:
            self.L = dict(steps=collections.defaultdict(list), queries=collections.defaultdict(list), hold_events=[])
            self.E = dict(n=0, rows=[])
            plan, self.t, self.q, self.prev_raw = collections.deque(), 0, 0, -1.0
            self.C, self.first_close_t, self.fork = None, None, None
        else:
            plan, self.t, obs = gf.restore(env, self.snap['gf'])
            S = copy.deepcopy(self.snap['loop'])
            self.L, self.E = S['L'], S['E']
            self.E['n'] = len(task._mp_buf)
            self.q, self.prev_raw, self.C = S['q'], S['prev_raw'], None
            self.first_close_t, self.fork = S['first_close_t'], None
            if self.arm in CAP:                                          # M25-C
                self.set_cap(CAP[self.arm])
        self.install_hook()
        self.cen = 'centre' if (self.snap is not None and self.arm in CEN_ARMS) else 'done'; self.cen_info = None   # M25-E
        lang = env.language_instruction
        success, cur_snap = False, None
        wrap = self.snap is not None
        try:
            while self.t < MAX_STEPS:
                t = self.t
                self.cen_step_phase = None
                if self.cen in ('centre', 'close'):                       # M25-E: wrapper steps, policy not queried
                    pol = self.cen_action(np); raw, qflag = float(pol[6]), 0
                elif t < WAIT:
                    pol = np.asarray(DUMMY, dtype=np.float64); raw, qflag = -1.0, 0
                else:
                    qflag = 0
                    if not plan:
                        if self.snap is None and self.first_close_t is None:   # PARENT: snapshot at every query
                            cur_snap = dict(gf=gf.snapshot(env, plan=plan, t=t, obs=obs, n_grips=0),
                                            loop=copy.deepcopy(dict(L=self.L, E=self.E, q=self.q, prev_raw=self.prev_raw,
                                                                    first_close_t=None)), q=self.q, t=t)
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
                        plan.extend(chunk[:REPLAN]); self.q += 1; qflag = 1
                    pol = np.array(plan.popleft(), dtype=np.float64); raw = float(pol[6])
                closing = t >= WAIT and raw > 0 and self.prev_raw <= 0
                opening = t >= WAIT and raw <= 0 and self.prev_raw > 0
                if closing and self.snap is None and self.first_close_t is None:
                    self.first_close_t = t
                    self.fork = cur_snap
                    self.fork['loop']['first_close_t'] = t
                if closing:
                    self.C = dict(t0=t, q0=self.fq(), moved=np.zeros(2, bool), stopped=False, prevq=self.fq(),
                                  wait=(wrap and (self.arm in SCALE or (self.arm in CEN_ARMS and self.cen == 'close'))))   # M25-C; M25-E
                if opening:
                    if self.C is not None and self.arm == 'HOLD':
                        self.hold_off()
                    self.C = None
                a = pol.copy()
                if wrap and self.arm == 'W40':
                    a[6] = min(a[6], A40)
                waiting = bool(self.C and self.C['wait'])
                if waiting:
                    if SCALE.get(self.arm, 0.0) != 0.0:                  # M25-C: FC3S / FC2S; M25-E: CEN -> 0
                        a[:6] = pol[:6] * SCALE[self.arm]
                    else:                                                # FC3W / FC2W: F2's FC3W, unchanged
                        a[:6] = 0.0
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                stop_now = False
                if self.C is not None and not self.C['stopped']:
                    self.C['moved'] |= np.abs(qn - self.C['q0']) >= MOVE_MIN
                    if self.C['moved'].all() and (np.abs(qn - self.C['prevq']) < STOP_TOL).all():
                        self.C['stopped'] = stop_now = True
                        if wrap and self.arm == 'HOLD':
                            self.hold_on(qn)
                    self.C['prevq'] = qn
                if self.C is not None and self.C['wait'] and (self.C['stopped'] or t + 1 - self.C['t0'] >= WAIT_MAX):
                    self.C['wait'] = False
                    if self.cen == 'close':                                  # M25-E: step c, fresh query next step
                        self.cen = 'done'; self.cen_info['close_steps'] = t + 1 - self.C['t0']; plan.clear()
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', int(stop_now)),
                             ('stopped', int(bool(self.C and self.C['stopped']))),
                             ('hold', int('format_action' in self.gripper.__dict__)), ('wait', int(waiting)),
                             ('cen', {'centre': 1, 'close': 2}.get(self.cen_step_phase, 0) if self.cen_step_phase else 0)):
                    St[k].append(v)
                self.prev_raw = raw
                self.t += 1
                if done:
                    success = True
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            self.hold_off()
            self.reset_cap()
        task._mp_flim = CAP.get(self.arm, F_DEFAULT) if wrap else F_DEFAULT   # M25-C
        task._mp_ep_idx = self.seed
        task._mp_log_dir = self.out / 'traj'
        path = finalize(env, success, self.seed, TASK, None)
        task._mp_flim = F_DEFAULT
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
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    first_close_t=self.first_close_t,
                    fork_q=(self.snap['q'] if self.snap else (self.fork['q'] if self.fork else None)),
                    fork_t=(self.snap['t'] if self.snap else (self.fork['t'] if self.fork else None)),
                    trajectory=str(path), n_rows=len(e), wall_s=round(time.time() - t0, 1),
                    cen=self.cen_info)                                       # M25-E


def child(worker, nw, stage, seeds, port, task_name, mode, arms, stop_new=0.0):   # M25-C: mode, arms      # N25-C: rewritten (F4-style fork loading, reconnect, skip-done)
    global TASK
    TASK = task_name
    tools = p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/m25e' / stage                          # M25-E
    root.mkdir(parents=True, exist_ok=True)
    env = make_env(TASK, log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / f'w{worker}.jsonl').open('a')

    def rec(r):
        log.write(json.dumps(r) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r), flush=True)

    done = set()
    for f in root.glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') in ('episode', 'no_closing_command'):
                done.add((r.get('arm', 'REC'), r['seed']))

    def run(seed, arm, out, snap):
        nonlocal client
        for attempt in range(4):
            try:
                ep = Episode(env, client, tools, seed, arm, out, snap=snap)
                r = ep.run(); rec(r)
                return ep
            except ConnectionClosed as ex:
                rec(dict(kind='reconnect', arm=arm, seed=seed, attempt=attempt, error=repr(ex)))
                if attempt == 3:
                    rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex))); return None
                time.sleep(5); client = make_client('127.0.0.1', port)
            except Exception as ex:
                import traceback
                rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex), tb=traceback.format_exc()[-1500:]))
                return None

    for seed in seeds[worker::nw]:                              # M25-C: rewritten for --mode / --arms
        if stop_new and time.time() > stop_new:                 # M25-C amendment: no new seed after this time
            rec(dict(kind='stopped_new_seeds', seed=seed, at=time.strftime('%H:%M:%S'))); break
        if mode.startswith('fp:'):
            fpp = Path(mode[3:]) / f'fp_seed{seed:03d}.pkl'
            if not fpp.exists():
                rec(dict(kind='no_fork_point', seed=seed, path=str(fpp))); continue
            with fpp.open('rb') as f:
                fork = pickle.load(f)
        else:                                                   # parent
            if all((arm, seed) in done for arm in arms):
                continue
            fpp = root / 'forkpoints' / f'fp_seed{seed:03d}.pkl'
            if ('REC', seed) in done and fpp.exists():
                with fpp.open('rb') as f:
                    fork = pickle.load(f)
            elif ('REC', seed) in done:
                continue                                        # REC done, no closing command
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
        for arm in arms:
            if (arm, seed) not in done:
                run(seed, arm, root / arm, fork)
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True)
    ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', required=True)
    ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True)
    ap.add_argument('--task', default='Egg')
    ap.add_argument('--mode', required=True)                   # M25-C
    ap.add_argument('--arms', required=True)                   # M25-C
    ap.add_argument('--stop-new', type=float, default=0.0)     # M25-C amendment (continuation launch only)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in CAP or x in CEN_ARMS for x in arms), arms   # M25-E
    sys.exit(child(a.child, a.nw, a.stage, [int(x) for x in a.seeds.split(',')], a.port, a.task, a.mode, arms, a.stop_new))
