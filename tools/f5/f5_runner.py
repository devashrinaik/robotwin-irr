"""JOB F5 runner (F5 Amendment 3 semantics; the A2 block below is superseded where A3 differs: see results/f5/NOTES.md): probe-recalled switch gaps, handshake (HS), pause. Forks from F2's on-disk FORK POINT snapshots
(same seeds and fork points as F2's REC). Imports tools/f4/f4_runner.py (Episode4: caps, install_tp with the D1
mid-substep latch, logging) and tools/f2/f2_runner.py unchanged. Episode5.run = Episode4.run copied; additions "F5:".

Arms (results/f5/NOTES.md):
  RC1        switch gap G = recorded width of the next seed (cyclic, != s) with a stable FC3 probe + 4 mm.
  RCM        G = median recorded width over all other seeds' probes + 4 mm.
  RC5X       G = max recorded width among the next 5 seeds with a probe + 2 mm.
  RCM+HS     RCM + handshake (max 12 steps).    TP46+HS  F4 TP46 (G 48 mm) + handshake (max 12 steps).
  FC2+HS40   constant 2 N cap from the fork + handshake (max 40 steps).
  RCM+PAUSE  RCM; arm held at the fork point for P steps (P from the RCM+HS full run), no handshake.
Handshake (option (a), as F2's WAIT): at every CLOSING COMMAND, the executed action's arm part a[0:6] is 0 (this step
included); the gripper keeps that closing command; the policy's plan is NOT consumed during the hold. Release when both
fingers have moved >= MOVE_MIN since the command and both have been at rest (|dq| < STOP_TOL per control step) for 2
consecutive control steps, or after HSMAX steps. On release the plan is cleared, so the policy is re-queried. An OPENING
COMMAND can only come from the policy after release; the next CLOSING COMMAND re-arms the handshake.
PAUSE: from the restored fork step, P steps of a[0:6] = 0 with the gripper at the fork's last command (plan not
consumed), then the plan is cleared (re-query), as after a handshake release.
A2 (F5 Amendment 2 + D-F5-1): hold limit 20 steps (40 for FC2+HS2), counted from the moment the closing command
reaches the gripper. During a handshake the policy's plan IS consumed (as F2's WAIT: the gripper part follows the
policy, the arm part is zeroed), so a hold can end by the policy reopening ('reopen'). On release by rest or limit the
plan is cleared (re-query). HS2: also a[6] = the gripper's previous command until |v_eef| < 1 cm/s (at most 20 steps,
FLAG), then the closing command goes through. The PAUSE plan is not consumed (unchanged).
A3: LATCH = from a CLOSING COMMAND the gripper keeps that command until both fingers rest 2 steps or the limit;
policy reopen commands in the window are ignored (counted); the arm follows the policy (plan consumed, no re-query).
HS = latch + a[0:6] = 0, plan NOT consumed, re-query at release (smoke-1 behaviour). HS2 = HS with the close withheld
until |v_eef| < 1 cm/s. Every latch/hold re-arms at the next CLOSING COMMAND after release.
usage: envs/libero/bin/python tools/f5/f5_runner.py --child K --nw N --stage smoke|smoke_pause|full|full_pause --seeds .. --port P
"""
import argparse, copy, csv, json, pickle, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/f2'))
sys.path.insert(0, str(MPB / 'tools/f4'))
import f2_runner as f2  # noqa: E402  (unchanged)
import f4_runner as f4  # noqa: E402  (unchanged)

FP = MPB / 'results/f2/full/forkpoints'
ARMS = {'smoke': ['RC1', 'RCM', 'RC5X', 'RCM+HS', 'TP46+HS', 'FC2+HS40'], 'smoke_pause': ['RCM+PAUSE'],
        'smoke2': ['RCM+HS', 'RCM+HS2', 'FC2+HS2'], 'smoke2_pause': ['RCM+PAUSE'],                     # A2
        'smoke3': ['RCM+LATCH', 'RCM+HS', 'RCM+HS2', 'FC2+LATCH'], 'smoke3_pause': ['RCM+PAUSE'],          # A3
        'full': ['RCM', 'RCM+LATCH', 'FC2+LATCH', 'RC1', 'RCM+HS2', 'RC5X', 'RCM+HS'], 'full_pause': ['RCM+PAUSE']}
HSMAX = {'RCM+HS': 20, 'RCM+HS2': 20, 'RCM+LATCH': 20, 'FC2+LATCH': 40}   # A3 limits
KIND = {'RCM+LATCH': 'latch', 'FC2+LATCH': 'latch', 'RCM+HS': 'hs', 'RCM+HS2': 'hs2'}   # A3
WMAX = 20                                                          # HS2: withhold at most 20 steps (FLAG)
FCAPS = {'FC2+HS40': 2.0, 'FC2+HS2': 2.0, 'FC2+LATCH': 2.0}


def probes():
    R = {int(r['seed']): float(r['gap_stable_mm']) / 1e3 for r in
         csv.DictReader(open(MPB / 'results/f5/part0_widths.csv')) if r.get('stable_row')}
    return R


def next_k(R, s, k):
    S = sorted(R)
    order = [x for x in S if x > s] + [x for x in S if x <= s]
    return [x for x in order if x != s][:k]


def switch_gap(arm, seed, R):
    """F5: per-seed switch gap (m) and the probe seeds it came from."""
    import statistics
    base = arm.split('+')[0]
    if base == 'RC1':
        p = next_k(R, seed, 1); return R[p[0]] + 0.004, p
    if base == 'RC5X':
        p = next_k(R, seed, 5); return max(R[x] for x in p) + 0.002, p
    if base == 'RCM':
        p = [x for x in R if x != seed]; return statistics.median(R[x] for x in p) + 0.004, p
    if base == 'TP46':
        return f4.TPG['TP46'], []
    return None, []


def pause_steps(stage):
    p = MPB / 'results/f5' / {'smoke': 'pause_steps_smoke.json', 'smoke2': 'pause_steps_smoke2.json', 'smoke3': 'pause_steps_smoke3.json'}.get(stage.replace('_pause', ''), 'pause_steps.json')
    return json.loads(p.read_text())['P'] if p.exists() else None


class Episode5(f4.Episode4):

    def run(self):
        np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = self.tools
        env, task = self.env, self.task
        t0 = time.time()
        task._mp_buf = None
        env.seed(self.seed)
        obs = env.reset()
        self.bind()
        self.reset_cap()
        assert self.snap is not None, 'F5 runs forks only'
        plan, self.t, obs = gf.restore(env, self.snap['gf'])
        S = copy.deepcopy(self.snap['loop'])
        self.L, self.E = S['L'], S['E']
        self.E['n'] = len(task._mp_buf)
        self.q, self.prev_raw, self.C = S['q'], S['prev_raw'], None
        self.first_close_t, self.fork = S['first_close_t'], None
        G, src = switch_gap(self.arm, self.seed, probes())                     # F5
        if self.arm in FCAPS:
            self.set_cap(FCAPS[self.arm])
        self.install_hook()
        self.TP = dict(closing=False, latched=False, events=[], rows=[])
        self.install_tp(G)                                                     # F5: G None for FC2+HS40 (log only)
        hsmax = HSMAX.get(self.arm)                                            # F5
        kind = KIND.get(self.arm)                                              # A3
        self.H, HS = None, []
        pause_left = 0
        if self.arm == 'RCM+PAUSE':
            pause_left = int(self.pause_P)
        pause0 = dict(t0=self.t, P=pause_left, cmd=float(self.prev_raw))
        self.prev_sent = float(self.prev_raw)                                  # A2: last command the gripper got
        lang = env.language_instruction
        success = False
        try:
            while self.t < f2.MAX_STEPS:
                t = self.t
                Hon = self.H is not None and self.H['on']
                held = pause_left > 0
                noplan = Hon and self.H['kind'] in ('hs', 'hs2')                 # A3: HS/HS2 hold, plan not consumed
                if pause_left > 0:                                             # F5: PAUSE, plan not consumed
                    pol = np.zeros(7, dtype=np.float64); pol[6] = pause0['cmd']; raw, qflag = pause0['cmd'], 0
                elif noplan:
                    pol = np.zeros(7, dtype=np.float64); pol[6] = self.H['cmd']; raw, qflag = float(self.H['cmd']), 0
                elif t < f2.WAIT:
                    pol = np.asarray(DUMMY, dtype=np.float64); raw, qflag = -1.0, 0
                else:
                    qflag = 0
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
                closing = t >= f2.WAIT and raw > 0 and self.prev_raw <= 0
                opening = t >= f2.WAIT and raw <= 0 and self.prev_raw > 0
                if closing and not Hon:
                    self.C = dict(t0=t, q0=self.fq(), moved=np.zeros(2, bool), stopped=False, prevq=self.fq(),
                                  wait=False)
                    if kind:                                                   # A3: arm the latch / hold
                        self.H = dict(on=True, kind=kind, t0=t, row0=len(task._mp_buf), q0=self.fq(), prevq=self.fq(),
                                      moved=np.zeros(2, bool), rest=0, cmd=raw, ignored=0,
                                      withhold=kind == 'hs2', pre_cmd=self.prev_sent,
                                      tg=None if kind == 'hs2' else t,
                                      row_grip=None if kind == 'hs2' else len(task._mp_buf), v_grip=None)
                        Hon = True
                if opening:
                    if Hon:
                        self.H['ignored'] += 1                                 # A3: reopen ignored during the latch
                    else:
                        self.C = None
                a = pol.copy()
                if Hon:
                    H = self.H
                    if H['kind'] in ('hs', 'hs2'):                             # zero arm motion
                        a[:6] = 0.0
                    a[6] = H['pre_cmd'] if H['withhold'] else H['cmd']         # gripper: latched close (or withheld)
                if pause_left > 0:
                    a[:6] = 0.0
                if self.prev_sent > 0 >= a[6] and self.TP['latched'] and G is not None:   # A3: un-latch on the
                    self.TP['latched'] = False                                 # gripper's own opening (as F4)
                    self.reset_cap()
                self.TP['closing'] = t >= f2.WAIT and a[6] > 0
                hs_now = Hon
                obs, _, done, _ = env.step(a.tolist())
                qn = self.fq()
                stop_now = False
                if self.C is not None and not self.C['stopped']:
                    self.C['moved'] |= np.abs(qn - self.C['q0']) >= f2.MOVE_MIN
                    if self.C['moved'].all() and (np.abs(qn - self.C['prevq']) < f2.STOP_TOL).all():
                        self.C['stopped'] = stop_now = True
                    self.C['prevq'] = qn
                if Hon:                                                        # release rule
                    H = self.H
                    if H['withhold']:                                          # HS2: wait for the arm to stop
                        v = float(np.linalg.norm(task._mp_site_vel()))
                        if v < 0.01 or t + 1 - H['t0'] >= WMAX:
                            H.update(withhold=False, tg=t + 1, row_grip=len(task._mp_buf), v_grip=v,
                                     q0=qn, prevq=qn, why_grip='speed' if v < 0.01 else 'withhold_max')
                    else:
                        H['moved'] |= np.abs(qn - H['q0']) >= f2.MOVE_MIN
                        H['rest'] = H['rest'] + 1 if (H['moved'].all() and (np.abs(qn - H['prevq']) < f2.STOP_TOL).all()) else 0
                        H['prevq'] = qn
                        if H['rest'] >= 2 or t + 1 - H['tg'] >= hsmax:         # limit counted from grip release
                            H['on'] = False
                            HS.append(dict(kind=H['kind'], t0=H['t0'], t_release=t + 1, steps=t + 1 - H['t0'],
                                           row0=H['row0'], row_release=len(task._mp_buf),
                                           reason='rest' if H['rest'] >= 2 else 'limit', ignored_reopens=H['ignored'],
                                           t_grip=H['tg'], row_grip=H['row_grip'], v_grip=H['v_grip'],
                                           why_grip=H.get('why_grip')))
                            if H['kind'] in ('hs', 'hs2'):
                                plan.clear()                                   # re-query the policy
                if pause_left > 0:                                             # F5
                    pause_left -= 1
                    if pause_left == 0:
                        pause0.update(t_release=t + 1, row_release=len(task._mp_buf))
                        plan.clear()
                St = self.L['steps']
                for k, v in (('t', t), ('pol', pol), ('exe', a), ('raw', raw), ('sent', float(a[6])), ('query', qflag),
                             ('qidx', self.q - 1), ('ctrl', np.array(task.sim.data.ctrl[self.ids])), ('fq', qn),
                             ('closing', int(closing)), ('opening', int(opening)), ('stopped_now', int(stop_now)),
                             ('stopped', int(bool(self.C and self.C['stopped']))),
                             ('hold', int('format_action' in self.gripper.__dict__)), ('wait', int(hs_now or held))):
                    St[k].append(v)
                self.prev_raw = raw
                self.prev_sent = float(a[6])
                self.t += 1
                if done:
                    success = True
                    break
        finally:
            task.__dict__.pop('_update_observables', None)
            task.__dict__.pop('_pre_action', None)
            self.hold_off()
            self.reset_cap()
        if self.H is not None and self.H['on']:                                # F5: hold open at episode end
            HS.append(dict(kind=self.H['kind'], t0=self.H['t0'], t_release=None, steps=self.t - self.H['t0'],
                           row0=self.H['row0'], row_release=None, reason='episode_end', ignored_reopens=self.H['ignored'],
                           t_grip=self.H['tg'], row_grip=self.H['row_grip'],
                           v_grip=self.H['v_grip']))
        task._mp_flim = FCAPS.get(self.arm, f2.FCAP)                           # F5: 3 N (RC/TP), 2 N (FC2+HS40)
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
        (self.out / 'tp').mkdir(parents=True, exist_ok=True)
        r = np.asarray(self.TP['rows'], dtype=float).reshape(-1, 7)
        np.savez_compressed(self.out / 'tp' / f'tp_seed{self.seed:03d}.npz', row=r[:, 0].astype(int),
                            t=r[:, 1].astype(int), gap=r[:, 2], cap1=r[:, 3], cap2=r[:, 4], latched=r[:, 5],
                            closing=r[:, 6])
        (self.out / 'tp' / f'tp_seed{self.seed:03d}.json').write_text(json.dumps(dict(
            G=G, probe_seeds=src if len(src) <= 5 else f'{len(src)} other seeds', switches=self.TP['events'],
            handshakes=HS, pause=pause0 if self.arm == 'RCM+PAUSE' else None)))
        return dict(kind='episode', arm=self.arm, seed=self.seed, success=success, steps=self.t, queries=self.q,
                    first_close_t=self.first_close_t, fork_q=self.snap['q'], fork_t=self.snap['t'],
                    trajectory=str(path), n_rows=len(e), wall_s=round(time.time() - t0, 1),
                    G=G, tp_switches=len(self.TP['events']), hs=len(HS), hs_steps=sum(h['steps'] for h in HS),
                    pause_P=pause0['P'] if self.arm == 'RCM+PAUSE' else None)


def child(worker, nw, stage, seeds, port):
    tools = f2.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    client = make_client('127.0.0.1', port)
    root = MPB / 'results/f5' / stage.replace('_pause', '')
    root.mkdir(parents=True, exist_ok=True)
    env = make_env(f2.TASK, log_dir=str(root / '_scratch'), camera_size=256)
    log = (root / f'w{worker}{"p" if stage.endswith("_pause") else ""}.jsonl').open('a')
    P = pause_steps(stage)
    if 'RCM+PAUSE' in ARMS[stage] and P is None:
        raise SystemExit('pause_steps json missing (P from the RCM+HS run of this stage)')

    def rec(r):
        log.write(json.dumps(r) + '\n'); log.flush()
        print(time.strftime('%H:%M:%S'), json.dumps(r), flush=True)

    done = set()                                          # F4 D2: episodes already recorded are not re-run
    for f in root.glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                done.add((r['arm'], r['seed']))
    from websockets.exceptions import ConnectionClosed
    for seed in seeds[worker::nw]:
        todo = [a for a in ARMS[stage] if (a, seed) not in done]
        if not todo:
            continue
        with (FP / f'fp_seed{seed:03d}.pkl').open('rb') as f:
            fork = pickle.load(f)
        for arm in todo:
            for attempt in range(4):
                try:
                    ep = Episode5(env, client, tools, seed, arm, root / arm, snap=fork)
                    ep.pause_P = P
                    rec(ep.run())
                    break
                except ConnectionClosed as ex:            # F4 D2: reconnect, re-run from the fork snapshot
                    rec(dict(kind='reconnect', arm=arm, seed=seed, attempt=attempt, error=repr(ex)))
                    if attempt == 3:
                        rec(dict(kind='error', arm=arm, seed=seed, error=repr(ex)))
                        break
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
    ap.add_argument('--child', type=int, required=True)
    ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', choices=list(ARMS), required=True)
    ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    sys.exit(child(a.child, a.nw, a.stage, [int(x) for x in a.seeds.split(',')], a.port))
