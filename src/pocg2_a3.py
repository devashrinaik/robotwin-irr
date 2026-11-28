"""POC-G2 Amendment 3: standing constraints over whole episodes (prereg/PREREG_pocg2_grip.md, Amendment 3).

driver: --stage pilot (seeds 0, 4, 6 x {W40, ESC, PRE, ESCPRE}) | --stage batch APPROVED (seeds 0-99 x the four).
REC is POC-G phase 1 (results/pocg/phase1, seeds 0-99); it is not re-run.
Episodes: census launcher loop (10 wait steps, chunk = first 5 of the 10 policy actions, 224 px input, 256 px cameras,
600 steps), fresh policy noise, egg task, env.seed(seed).

W40     gripper action = min(policy, 0.0) on every step (commanded finger-joint gap >= 40.0 mm).
ESC     (Amendment 3.1) per physics substep (wrapper on the recorder's _update_observables, logger.py:276):
        armed at the first substep with contact_f_L > 0 or contact_f_R > 0 (egg geoms) while the command is closing;
        held while either fingertip is within 10 mm (min(d_L, d_R) <= 10 mm, mj_geomDistance on _mp_pad_L/_mp_pad_R
        vs the egg collision geoms); released when both are clear or the raw policy command is open (a <= 0).
        Force range for the next substep = +-LEVELS[k] if armed, else +-20 N. LEVELS = 1.5, 2.0, 2.3 N (floor 1.5;
        egg ceiling 2.3, docs/IRREVERSIBILITY_MAP.md). Escalation triggers: (a) drift: during bilateral contact,
        contact_pos_L/R (object frame) moves > 0.5115 mm from its reference (start of the bilateral run, re-taken at
        each escalation; drift part of assessment/core/events.py:52); (b) bilateral contact lost while closing;
        (c) stall: armed, commanded closed, no bilateral contact, finger-joint gap decreased by < 0.5 mm over the
        last 0.1 s (50 substeps; window restarted at each escalation). On a trigger: k += 1 if below the ceiling and
        >= 25 substeps (50 ms) since the last escalation. k = 0 at every control step whose raw command is open.
        Schedule per substep saved to <cand>/sched_seedNNN.npz. Metadata gripper_force_limit = 2.3 N.
PRE     each 5-step chunk is executed only up to and including its first closing-flip step (raw a > 0 after the
        previous sent gripper command <= 0). Then the flip's gripper command is held, arm deltas 0, until
        bilateral contact has been sustained 100 substeps (0.2 s) or 10 hold steps have passed; then a new chunk is
        requested. Force as REC (+-20 N).
ESCPRE  PRE's truncation with ESC's schedule (arming runs during PRE holds). Hold end (Amendment 3.2), checked at
        the end of each hold step, counted from the hold's first substep: (a) the last 100 substeps (0.2 s) all
        inside the hold with min(f_L, f_R) > 0 and the same force range set at each; (b) the last 100 substeps all
        inside the hold with the range set at the ceiling (2.3 N, armed); (c) 40 hold steps. The rule that ended each
        hold is recorded (escpre_hold_ends).
Per control step saved to <cand>/steps_seedNNN.npz: raw policy gripper a, sent gripper a, mode (0 normal,
1 PRE flip step, 2 hold), query flag.
"""
import argparse, collections, json, os, signal, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import pocg2_run as p2  # noqa: E402

OUT = MPB / 'results/pocg2/a3'
EV = p2.EV
PORT, TASK, MAX_STEPS, WAIT, REPLAN = p2.PORT, 'Egg', 600, 10, 5
CANDS = ['W40', 'ESC', 'PRE', 'ESCPRE']
PILOT_SEEDS, BATCH_SEEDS = [0, 4, 6], list(range(100))
F_DEFAULT, A40 = 20.0, 0.0
LEVELS = [1.5, 2.0, 2.3]                 # Amendment 3.1 (was 1.0, 1.5, 2.0, 2.3 in A3)
ARM_M, DRIFT_M, ESC_GAP, SUSTAIN, HOLD_MAX = 0.010, 0.0005115, 25, 100, 10
STALL_N, STALL_M, ESCPRE_CAP = 50, 0.0005, 40    # A3.1: 0.1 s, 0.5 mm; ESC+PRE hold safety cap (steps)
FORCE_GPU = None                                  # --gpu: operator-named card (A3.9)


def episode(env, task, client, lang, seed, cand, tools, wdir):
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    import mujoco
    G = {}                                   # model/data/geoms, looked up after env.reset() (recorder _mp_setup)
    ft = np.zeros(6)

    def cap(n):
        task.sim.model.actuator_forcerange[G['ids']] = [-n, n]

    esc = cand in ('ESC', 'ESCPRE')
    pre = cand in ('PRE', 'ESCPRE')
    S = dict(k=0, last_esc=-10**9, last_change=0, last_slip=-10**9, ref=None, prev_bil=False, closing=False, i=0,
             esc_n=0, armed=False, open=True, arm_n=0, stall_n=0, gaps=collections.deque(maxlen=STALL_N + 1))
    sched = collections.defaultdict(list)

    def hook(force=False, _o=type(task)._update_observables):
        _o(task, force=force)
        b = task._mp_buf
        if b is None or not len(b):
            return
        r = b.rows[-1]
        i = S['i']; S['i'] += 1
        dmin = min(mujoco.mj_geomDistance(G['m'], G['d'], int(g), int(o), 0.05, ft)
                   for side in (task._mp_pad_L, task._mp_pad_R) for g in side for o in G['obj'])
        bil = min(r['contact_f_L'], r['contact_f_R']) > 0
        touch = r['contact_f_L'] > 0 or r['contact_f_R'] > 0
        # A3.1 arming: armed at first contact of either finger with the egg; held while either fingertip is within
        # 10 mm; released when both are clear (dmin > 10 mm) or the policy commands open.
        if S['armed'] and (dmin > ARM_M or S['open']):
            S['armed'] = False
        if not S['armed'] and touch and not S['open']:
            S['armed'] = True; S['arm_n'] += 1
        armed = S['armed']
        gq = np.asarray(r['grip_qpos'])
        gap_now = float(gq[0] - gq[1])
        S['gaps'].append(gap_now)
        pL, pR = np.asarray(r['contact_pos_L']), np.asarray(r['contact_pos_R'])
        slip = stall = False
        if bil:
            if not S['prev_bil'] or S['ref'] is None:
                S['ref'] = (pL.copy(), pR.copy())
            elif np.linalg.norm(pL - S['ref'][0]) > DRIFT_M or np.linalg.norm(pR - S['ref'][1]) > DRIFT_M:
                slip = True                                       # drift
        else:
            if S['prev_bil'] and S['closing']:
                slip = True                                       # bilateral contact lost during the hold
            S['ref'] = None
            if (armed and S['closing'] and len(S['gaps']) == STALL_N + 1
                    and S['gaps'][0] - S['gaps'][-1] < STALL_M):
                stall = True; S['stall_n'] += 1                   # gap not decreasing by 0.5 mm over 0.1 s
        trig = slip or stall
        esc_now = False
        if trig:
            S['last_slip'] = i
            if S['k'] < len(LEVELS) - 1 and i - S['last_esc'] >= ESC_GAP:
                S['k'] += 1; S['last_esc'] = i; S['last_change'] = i; S['esc_n'] += 1; esc_now = True
                S['ref'] = (pL.copy(), pR.copy()) if bil else None
                S['gaps'].clear()
        lvl = LEVELS[S['k']] if armed else F_DEFAULT
        cap(lvl)
        S['prev_bil'] = bil
        for k_, v_ in (('row', len(b) - 1), ('armed', armed), ('dmin_m', dmin), ('level_idx', S['k']),
                       ('range_next_N', lvl), ('slip', slip), ('stall', stall), ('escalate', esc_now),
                       ('bilateral', bil), ('gap_m', gap_now)):
            sched[k_].append(v_)

    def settled():                                       # A3.1 rule (superseded for ESCPRE by A3.2; kept for the record)
        i = S['i']
        return S['k'] == len(LEVELS) - 1 or (i - max(S['last_slip'], S['last_change']) >= SUSTAIN)

    def hold_end_32():
        # A3.2: counted from the hold's first substep. End when the last 100 substeps all lie inside the hold and
        # (a) min(f_L, f_R) > 0 in all of them with the same force range set at each, or (b) the range set at each is
        # the ceiling (armed at 2.3 N). Returns 'a', 'b' or None.
        if S['i'] - S['hold_i0'] < SUSTAIN:
            return None
        rng = sched['range_next_N'][-SUSTAIN:]
        if all(x == LEVELS[-1] for x in rng):
            return 'b'
        if all(sched['bilateral'][-SUSTAIN:]) and all(x == rng[0] for x in rng):
            return 'a'
        return None

    def bil_run():
        n = 0
        for r in reversed(task._mp_buf.rows):
            if min(r['contact_f_L'], r['contact_f_R']) > 0:
                n += 1
                if n >= SUSTAIN:
                    break
            else:
                break
        return n

    t0 = time.time()
    task._mp_buf = None
    env.seed(seed)
    obs = env.reset()
    G['ids'] = list(task.robots[0]._ref_joint_gripper_actuator_indexes)
    G['m'], G['d'] = task.sim.model._model, task.sim.data._data
    G['obj'] = [o for o in task._mp_obj_geoms if G['m'].geom_contype[o] or G['m'].geom_conaffinity[o]]
    cap(F_DEFAULT)
    if esc:
        task._update_observables = hook
    steps = collections.defaultdict(list)
    plan, prev_a, success, queries, t = collections.deque(), -1.0, False, 0, 0
    hold_a, hold_n, hold_mode = None, 0, False
    hold_ends = []                                   # ESCPRE (A3.2): (control step, hold steps, rule a|b|c)
    try:
        while t < MAX_STEPS:
            if t < WAIT:
                a = np.asarray(DUMMY, dtype=np.float64); raw, mode, q = a[6], 0, 0
            elif hold_mode:
                a = np.zeros(7); a[6] = hold_a; raw, mode, q = hold_a, 2, 0
            else:
                q = 0
                if not plan:
                    el, _ = build_element(obs, lang, 224, image_tools)
                    chunk = list(np.asarray(client.infer(el)['actions'])[:REPLAN]); queries += 1; q = 1
                    if pre:
                        pa = prev_a
                        for j, x in enumerate(chunk):
                            if float(x[6]) > 0 and pa <= 0:
                                chunk = chunk[:j + 1]; break
                            pa = float(x[6])
                    plan.extend(chunk)
                a = np.array(plan.popleft(), dtype=np.float64); raw, mode = float(a[6]), 0
                if pre and raw > 0 and prev_a <= 0:
                    mode = 1
                if cand == 'W40':
                    a[6] = min(a[6], A40)
            if esc:
                S['closing'] = float(a[6]) > 0
                S['open'] = raw <= 0
                if t >= WAIT and raw <= 0 and mode != 2:
                    if S['k'] != 0:
                        S['last_change'] = S['i']
                    S['k'] = 0; S['ref'] = None
            obs, _, done, _ = env.step(a.tolist())
            steps['raw_a'].append(raw); steps['sent_a'].append(float(a[6])); steps['mode'].append(mode)
            steps['query'].append(q); steps['t'].append(t)
            prev_a = float(a[6])
            t += 1
            if done:
                success = True
                break
            if mode == 1:                                    # PRE: flip step executed -> start the hold
                hold_mode, hold_a, hold_n = True, float(a[6]), 0
                S['hold_i0'] = S['i']                        # substeps run so far; the hold's first substep is next
                plan.clear()
            elif mode == 2:
                hold_n += 1
                if cand == 'ESCPRE':
                    why = hold_end_32() or ('c' if hold_n >= ESCPRE_CAP else None)
                    end = why is not None
                    if end:
                        hold_ends.append((t, hold_n, why))
                else:
                    end = bil_run() >= SUSTAIN or hold_n >= HOLD_MAX
                if end:
                    hold_mode = False
                    plan.clear()
    finally:
        task.__dict__.pop('_update_observables', None)
        cap(F_DEFAULT)
    task._mp_flim = LEVELS[-1] if esc else F_DEFAULT
    task._mp_ep_idx = seed
    path = finalize(env, success, seed, TASK, None)
    task._mp_flim = F_DEFAULT
    np.savez_compressed(wdir / f'steps_seed{seed:03d}.npz', **{k: np.asarray(v) for k, v in steps.items()})
    if esc:
        np.savez_compressed(wdir / f'sched_seed{seed:03d}.npz', **{k: np.asarray(v) for k, v in sched.items()})
    return dict(kind='episode', cand=cand, seed=seed, success=success, steps=t, queries=queries,
                esc_final_level_N=LEVELS[S['k']] if esc else None, esc_escalations=S['esc_n'] if esc else None,
                esc_armings=S['arm_n'] if esc else None, esc_stall_substeps=S['stall_n'] if esc else None,
                escpre_hold_ends=hold_ends if cand == 'ESCPRE' else None,
                trajectory=str(path), wall_s=round(time.time() - t0, 1))


def child(worker, nw, stage, cands):
    tools = p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    client = make_client('127.0.0.1', PORT)
    seeds = PILOT_SEEDS if stage == 'pilot' else BATCH_SEEDS
    jobs = [(c, s) for s in seeds for c in cands][worker::nw]
    sub = OUT / stage
    envs = {}
    log = (sub / f'w{worker}.jsonl').open('a')
    for cand, seed in jobs:
        if cand not in envs:
            wdir = sub / cand
            wdir.mkdir(parents=True, exist_ok=True)
            env = make_env(TASK, log_dir=str(wdir / 'traj'), camera_size=256)
            envs[cand] = (env, wdir)
        env, wdir = envs[cand]
        rec = episode(env, env.env, client, env.language_instruction, seed, cand, tools, wdir)
        log.write(json.dumps(rec) + '\n'); log.flush()
        p2.event(f"A3{stage[0]} w{worker} {cand} seed {seed}: success={rec['success']} steps={rec['steps']} "
                 f"queries={rec['queries']} esc_final={rec['esc_final_level_N']} esc_n={rec['esc_escalations']}")
    for env, _ in envs.values():
        env.close()
    return 0


def driver(stage, cands):
    import census_run as cr
    cr.RES_LOG = MPB / 'logs/pocg2_resources.log'
    (OUT / stage).mkdir(parents=True, exist_ok=True)
    r = cr.resources()
    bad = cr.hard_limits(r, None)
    if r['load1'] > cr.LOAD_MULT * cr.NCPU:
        bad.append(f"load1 {r['load1']} > {cr.LOAD_MULT * cr.NCPU}")
    g = cr.pick_gpu(r)
    if FORCE_GPU is not None:                    # operator named the card; the launch rule must still hold for it
        ok = (r['gpus'][FORCE_GPU]['used_mib'] <= r['gpus'][FORCE_GPU]['busy_lim_mib']
              and r['gpus'][FORCE_GPU]['used_mib'] + cr.NEED_MIB < r['gpus'][FORCE_GPU]['launch_lim_mib'])
        g = FORCE_GPU if ok else None
    if g is None:
        bad.append('no GPU satisfies the launch rule (used + need < 0.8, card <= 0.8)')
    cr.log_res('preflight a3', r)
    if bad:
        p2.event('A3 NOT STARTED: ' + '; '.join(bad)); return 2
    tpl = json.loads(p2.TEMPLATE.read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    senv = {**os.environ, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55'}
    scmd = [str(x) if str(x) != '7820' else str(PORT) for x in srv['command']]
    jenv = {**os.environ, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'MPB_RUNTIME_ROOT': str(OUT / 'generated' / TASK)}
    p2.event(f'A3 START {stage} cands={cands} server gpu={g} port={PORT} card_before={r["gpus"][g]["used_mib"]}/{r["gpus"][g]["total_mib"]} MiB')
    with (OUT / 'server.log').open('a') as slog:
        sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=slog, stderr=subprocess.STDOUT, start_new_session=True)
    me = [str(MPB / 'envs/libero/bin/python'), str(Path(__file__).resolve())]
    nw = 3 if stage == 'pilot' else 4
    try:
        t0 = time.time()
        while not p2.port_open():
            if sp.poll() is not None or time.time() - t0 > 1800:
                p2.event(f'A3 FAILED server rc={sp.poll()}'); return 1
            time.sleep(5)
        kids = []
        for w in range(nw):
            lg = (OUT / stage / f'w{w}.log').open('a')
            kids.append(subprocess.Popen(me + ['--child', '--worker', str(w), '--nw', str(nw), '--stage', stage,
                                               '--cands', ','.join(cands), '--port', str(PORT)],
                                         cwd=job['cwd'], env=jenv, stdout=lg, stderr=subprocess.STDOUT,
                                         start_new_session=True))
        while any(c.poll() is None for c in kids):
            cr.OUR_PIDS = set(cr.tree(sp.pid)).union(*[set(cr.tree(c.pid)) for c in kids])
            why = cr.hard_limits(cr.log_res('tick a3'), g)
            if why:
                p2.event('A3 HALT ' + '; '.join(why))
                for c in kids:
                    if c.poll() is None:
                        os.killpg(c.pid, signal.SIGTERM)
                return 1
            time.sleep(30)
        p2.event(f'A3 {stage.upper()}_EXIT cands={",".join(cands)} rcs={[k.returncode for k in kids]}')
        return 0 if all(k.returncode == 0 for k in kids) else 1
    finally:
        try:
            os.killpg(sp.pid, signal.SIGTERM); sp.wait(timeout=30)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            os.killpg(sp.pid, signal.SIGKILL)
        p2.event('A3 STOP server')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=['pilot', 'batch'], required=True)
    ap.add_argument('approval', nargs='?')
    ap.add_argument('--child', action='store_true')
    ap.add_argument('--worker', type=int, default=0)
    ap.add_argument('--nw', type=int, default=3)
    ap.add_argument('--cands', default=','.join(CANDS))
    ap.add_argument('--port', type=int, default=PORT)
    ap.add_argument('--gpu', type=int, default=None)
    a = ap.parse_args()
    PORT = p2.PORT = a.port
    FORCE_GPU = a.gpu
    if a.child:
        sys.exit(child(a.worker, a.nw, a.stage, a.cands.split(',')))
    if a.stage == 'batch' and a.approval != 'APPROVED':
        print("batch requires the operator's APPROVED: --stage batch APPROVED"); sys.exit(6)
    cands = a.cands.split(',')
    assert all(c in CANDS for c in cands), cands
    sys.exit(driver(a.stage, cands))
