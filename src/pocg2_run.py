"""POC-G2 rollouts and forks (prereg/PREREG_pocg2_grip.md).

driver (default): standing-clause preflight, one pi05 server (XLA fraction 0.55) on the chosen card, then the stage:
  --stage phase1            Egg seeds 0, 1, ... until 40 pre-contact onsets (A0.1', O1) -> results/pocg2/states/seedNNN.pkl
  --stage pilot             3 states (first in seed order) x {REC, F3c, W40}, K = 1, traces -> results/pocg2/pilot/
  --stage batch APPROVED    all states x {REC, F3c, W40}, K = 4, plus NC (W2) on the first 10 states, K = 2
--child phase1 | --child forks --worker i --stage pilot|batch: the env processes.

Onset A0.1' (O1): at each control step t >= WAIT, a_t is the raw gripper action about to be sent (plan head).
A closing transition is a_t > 0 after a_{t-1} <= 0 (a_{t-1} = the previous action sent, DUMMY included).
At every closing transition the state is snapshotted BEFORE a_t is stepped (the plan deque still holds a_t), with
both side distances. The latest transition replaces any earlier one. At the first jaw contact (first substep with
contact_f_L > 0 or contact_f_R > 0) the latest transition before it is the onset if both side distances > 2 mm;
otherwise the episode is excluded ('within_2mm'); no transition before contact -> excluded ('no_transition').
Side distance = min over that side's finger + fingerpad collision geoms (the recorder's _mp_pad_L / _mp_pad_R,
logger.py:170-183, the same geoms contact_f_L / contact_f_R are measured on) of mj_geomDistance to every egg geom.

Constraint period (Amendment 2, A2.2): from the snapshot (onset step t) until the first control step whose raw policy
action is <= 0 AFTER a sustained bilateral grasp (>= 100 consecutive substeps, 0.2 s, with min(f_L, f_R) > 0) has
occurred inside the period; that step and later steps are passed unchanged. Otherwise it runs to episode end.
F3c (A2.3): after every physics substep, the force range for the next substep is +-3 N if the substep just recorded has
contact_f_L > 0 or contact_f_R > 0, else +-20 N (re-armed on every new contact); per-fork wrapper on the recorder's
per-substep _update_observables. Restored to +-20 N at the end of the period.
"""
import argparse, collections, json, os, pickle, signal, socket, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
OUT = MPB / 'results/pocg2'
TEMPLATE = MPB / 'results/census_mpb/pi05/run/Egg/launch.json'
EV = MPB / 'logs/pocg2_events.log'
PORT, TASK, MAX_STEPS, WAIT, REPLAN, NW = 7823, 'Egg', 600, 10, 5, 4
N_STATES, MAX_SEED, DIST_MIN, CHECK_STEPS = 40, 300, 0.002, 100
F_DEFAULT = 20.0
A40 = 1.0 - 0.040 / 0.04          # = 0.0  -> commanded finger-joint gap 40.0 mm (gap = 0.04 m * (1 - a))
A_NC = 1.0 - 0.0466 / 0.04        # = -0.165 -> 46.6 mm (egg minor diameter 44.6 mm + 2 mm)
CANDS = [('REC', 'none', None), ('F3c', 'force_rearm', 3.0), ('W40', 'width', A40)]
SUSTAIN = 100                     # substeps = 0.2 s at 500 Hz
NC = ('NC', 'width', A_NC)
ROW_KEYS = ('grasped', 'flags', 'contact_f_L', 'contact_f_R', 'tcp_p')


def event(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with EV.open('a') as f:
        f.write(line + '\n')


def _setup():
    import numpy as np
    sys.path.insert(0, str(MPB / 'src'))
    import grasp_fork as gf
    from openpi_client import image_tools
    from maniphysics.bench.libero.tasks import make_maniphys_env
    from maniphysics.evaluation.libero.openpi.run_libero_openpi import make_client, build_element, DUMMY_ACTION
    from maniphysics.evaluation.record import finalize_episode
    return np, gf, image_tools, make_maniphys_env, make_client, build_element, DUMMY_ACTION, finalize_episode


def _rows(np, rows):
    return {k: np.asarray([r[k] for r in rows]) for k in ROW_KEYS}


def side_distances(task):
    """(d_L, d_R): min signed distance (m) from each side's finger+pad geoms to the egg geoms."""
    import mujoco
    import numpy as np
    m, d = task.sim.model._model, task.sim.data._data
    ft = np.zeros(6)
    obj = [o for o in task._mp_obj_geoms if m.geom_contype[o] or m.geom_conaffinity[o]]   # collision geoms only
    out = []
    for side in (task._mp_pad_L, task._mp_pad_R):
        out.append(min(mujoco.mj_geomDistance(m, d, int(g), int(o), 0.1, ft) for g in side for o in obj))
    return tuple(float(x) for x in out)


def touched(task, n0):
    rows = task._mp_buf.rows[n0:]
    for i, r in enumerate(rows):
        if r['contact_f_L'] > 0 or r['contact_f_R'] > 0:
            return n0 + i
    return None


# --------------------------------------------------------------------------------------------- phase 1
def phase1():
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = _setup()
    client = make_client('127.0.0.1', PORT)
    env = make_env(TASK, log_dir=str(OUT / 'phase1/traj'), camera_size=256)
    task, lang = env.env, env.language_instruction
    (OUT / 'states').mkdir(parents=True, exist_ok=True)
    summary, n_states = [], 0
    for ep in range(MAX_SEED):
        if n_states >= N_STATES:
            break
        t0 = time.time()
        env.seed(ep)
        obs = env.reset()
        plan, prev_a, success, steps = collections.deque(), -1.0, False, 0
        cand = None            # latest closing transition: dict(t, d, snap, n_snap, cont)
        contact_row = contact_t = None
        n_trans = 0
        for t in range(MAX_STEPS):
            if t < WAIT:
                obs, _, done, _ = env.step(DUMMY)
                prev_a = DUMMY[6]
                continue
            if not plan:
                el, _ = build_element(obs, lang, 224, image_tools)
                plan.extend(np.asarray(client.infer(el)['actions'])[:REPLAN])
            a_next = float(np.asarray(plan[0])[6])
            if contact_row is None and a_next > 0 and prev_a <= 0:
                n_trans += 1
                dL, dR = side_distances(task)
                cand = dict(t=t, d=(dL, dR), snap=gf.snapshot(env, plan=plan, t=t, obs=obs, n_grips=0),
                            n_snap=len(task._mp_buf), cont=dict(actions=[], qpos=[], done=[]),
                            fmin_at_snap=float(min(task._mp_buf.rows[-1]['contact_f_L'], task._mp_buf.rows[-1]['contact_f_R']))
                            if len(task._mp_buf) else 0.0)
            a = np.asarray(plan.popleft(), dtype=np.float64)
            n0 = len(task._mp_buf)
            obs, _, done, _ = env.step(a.tolist())
            prev_a, steps = float(a[6]), t + 1
            if cand is not None and len(cand['cont']['actions']) < CHECK_STEPS:
                cand['cont']['actions'].append(a)
                cand['cont']['qpos'].append(np.array(task.sim.data.qpos, copy=True))
                cand['cont']['done'].append(bool(done))
            if contact_row is None:
                r = touched(task, n0)
                if r is not None:
                    contact_row, contact_t = r, t
            if done:
                success = True
                break
            # stop once the onset is decided and its continuation is stored
            if contact_row is not None and (cand is None or len(cand['cont']['actions']) >= CHECK_STEPS):
                break
        rec = dict(seed=ep, success_in_phase1=success, steps=steps, closing_transitions_before_contact=n_trans,
                   first_contact_t=contact_t, secs=round(time.time() - t0, 1))
        if contact_row is None:
            rec['status'] = 'no_contact'
        elif cand is None:
            rec['status'] = 'excluded_no_transition'
        elif min(cand['d']) <= DIST_MIN:
            rec.update(status='excluded_within_2mm', onset_t=cand['t'], d_L_m=cand['d'][0], d_R_m=cand['d'][1])
        else:
            cont = cand['cont']
            n = len(cont['actions'])
            cont['rows'] = _rows(np, task._mp_buf.rows[cand['n_snap']:cand['n_snap'] + 25 * n])
            info = dict(seed=ep, onset_t=cand['t'], launcher_t=cand['t'], n_rows_at_snap=cand['n_snap'],
                        d_L_m=cand['d'][0], d_R_m=cand['d'][1], fmin_at_snap_N=cand['fmin_at_snap'],
                        phase1_lead_steps=contact_t - cand['t'], first_contact_row=contact_row)
            with (OUT / 'states' / f'seed{ep:03d}.pkl').open('wb') as f:
                pickle.dump(dict(info=info, snap=cand['snap'], cont=cont), f)
            rec.update(status='state', **info)
            n_states += 1
        finalize(env, success, ep, TASK, None)
        summary.append(rec)
        event(f"P1 seed {ep}: {rec['status']} transitions={n_trans} contact_t={contact_t}"
              + (f" onset_t={rec['onset_t']} d=({rec['d_L_m'] * 1e3:.2f},{rec['d_R_m'] * 1e3:.2f}) mm" if 'd_L_m' in rec else '')
              + f" states={n_states}/{N_STATES}")
        (OUT / 'phase1_summary.json').write_text(json.dumps(summary, indent=1))
    env.close()
    c = collections.Counter(r['status'] for r in summary)
    event(f"P1 DONE states={n_states}/{N_STATES} seeds={len(summary)} {dict(c)}")
    return 0 if n_states >= N_STATES else 4


def precondition():
    """Gate: min(f_L, f_R) < 5.8 N at the snapshot in >= 95% of states."""
    # read from phase1_summary.json (same info dicts as the pickles; the driver process cannot unpickle snapshots)
    st = [r for r in json.loads((OUT / 'phase1_summary.json').read_text()) if r['status'] == 'state']
    ok = sum(s['fmin_at_snap_N'] < 5.8 for s in st)
    passed = len(st) > 0 and ok >= 0.95 * len(st)
    event(f'PRECONDITION min(f_L,f_R) < 5.8 N at snapshot: {ok}/{len(st)} -> {"PASS" if passed else "FAIL"}')
    return passed


# --------------------------------------------------------------------------------------------- forks
def forks(worker, stage):
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = _setup()
    client = make_client('127.0.0.1', PORT)
    sub = 'pilot' if stage == 'pilot' else 'forks'
    wdir = OUT / sub / f'w{worker}'
    env = make_env(TASK, log_dir=str(wdir), camera_size=256)
    task, lang = env.env, env.language_instruction
    ids = list(task.robots[0]._ref_joint_gripper_actuator_indexes)

    def cap(n):
        task.sim.model.actuator_forcerange[ids] = [-n, n]
        task._mp_flim = float(n)

    allst = sorted((OUT / 'states').glob('seed*.pkl'))
    if stage == 'pilot':
        plan_list = [(sp, CANDS, 1) for sp in allst[:3]]
    else:
        nc_set = set(allst[:10])
        plan_list = [(sp, CANDS + ([NC] if sp in nc_set else []), 4) for sp in allst]
    plan_list = plan_list[worker::NW]
    log = (OUT / f'{sub}_w{worker}.jsonl').open('a')
    for sp, cands, K in plan_list:
        S = pickle.load(sp.open('rb'))
        info, snap, cont = S['info'], S['snap'], S['cont']
        seed = info['seed']
        task._mp_buf = None
        env.seed(seed)
        env.reset()
        cap(F_DEFAULT)
        gf.restore(env, snap)
        n = len(cont['actions'])
        n0, qp, dn = len(task._mp_buf), [], []
        for a in cont['actions'][:n]:
            _, _, done, _ = env.step(a.tolist())
            qp.append(np.array(task.sim.data.qpos, copy=True)); dn.append(bool(done))
            if done:
                break
        mine = _rows(np, task._mp_buf.rows[n0:])
        m = len(mine['tcp_p'])
        ok = (m == len(qp) * 25 and len(qp) == n and all(np.array_equal(mine[k], cont['rows'][k][:m]) for k in ROW_KEYS)
              and np.array_equal(np.array(qp), np.array(cont['qpos'][:n])) and dn == cont['done'][:n])
        log.write(json.dumps(dict(kind='restore_check', seed=seed, steps=n, bit_exact=bool(ok))) + '\n'); log.flush()
        event(f'F{stage[0]} w{worker} seed {seed}: restore check {n} steps bit_exact={ok}')
        if not ok:
            continue
        for rep in range(K):
            for cname, mode, val in cands:
                if cname == 'NC' and rep >= 2:
                    continue
                ci = [c[0] for c in CANDS + [NC]].index(cname)
                t0 = time.time()
                cap(F_DEFAULT)                                  # model fields are not in the snapshot
                plan, t, obs = gf.restore(env, snap)
                n_snap = len(task._mp_buf)
                onset = info['onset_t']
                active, end_t, end_row, end_reason, success, steps = True, None, None, None, False, t
                run, sus_row, bil_row = 0, None, None           # bilateral run length; first sustained-grasp row
                sw = dict(armed=mode == 'force_rearm', first=None, onsets=0, prev=False)
                if mode == 'force_rearm':
                    def hook(force=False, _o=type(task)._update_observables):
                        _o(task, force=force)
                        b = task._mp_buf
                        if sw['armed'] and b is not None and len(b) > n_snap:
                            r = b.rows[-1]
                            c = r['contact_f_L'] > 0 or r['contact_f_R'] > 0
                            if c and not sw['prev']:
                                sw['onsets'] += 1
                                if sw['first'] is None:
                                    sw['first'] = len(b) - 1
                            cap(val if c else F_DEFAULT)        # applies to the next physics substep
                            sw['prev'] = c
                    task._update_observables = hook
                try:
                    while t < MAX_STEPS:
                        if not plan:
                            el, _ = build_element(obs, lang, 224, image_tools)
                            plan.extend(np.asarray(client.infer(el)['actions'])[:REPLAN])
                        a = np.array(plan.popleft(), dtype=np.float64)
                        if active and t > onset and a[6] <= 0 and sus_row is not None:
                            active, end_t, end_row = False, t, len(task._mp_buf)   # A2.2: this step unchanged
                            end_reason = 'reopen_after_sustained_grasp'
                            if mode == 'force_rearm':
                                sw['armed'] = False
                                cap(F_DEFAULT)
                        if active and mode == 'width':
                            a[6] = min(a[6], val)
                        n1 = len(task._mp_buf)
                        obs, _, done, _ = env.step(a.tolist())
                        if active:
                            for i, r in enumerate(task._mp_buf.rows[n1:]):
                                if min(r['contact_f_L'], r['contact_f_R']) > 0:
                                    run += 1
                                    if bil_row is None:
                                        bil_row = n1 + i
                                    if run >= SUSTAIN and sus_row is None:
                                        sus_row = n1 + i
                                else:
                                    run = 0
                        t += 1
                        steps = t
                        if done:
                            success = True
                            break
                finally:
                    task.__dict__.pop('_update_observables', None)
                if active:
                    end_reason = 'episode_end'
                if mode in ('force', 'force_contact', 'force_rearm'):
                    task._mp_flim = float(val)              # metadata: the cap in force during the grasp window
                rows = task._mp_buf.rows[n_snap:]
                fc = next((i for i, r in enumerate(rows) if r['contact_f_L'] > 0 or r['contact_f_R'] > 0), None)
                fork_id = seed * 100 + rep * 10 + ci
                task._mp_ep_idx = fork_id
                path = finalize(env, success, fork_id, TASK, None)
                cap(F_DEFAULT)
                log.write(json.dumps(dict(kind='fork', fork_id=fork_id, seed=seed, rep=rep, cand=cname, mode=mode, value=val,
                                          success=success, steps=steps, onset_t=onset, window_end_t=end_t,
                                          window_end_row=end_row, window_end_reason=end_reason,
                                          sustained_grasp_in_period=sus_row is not None, sustained_row=sus_row,
                                          first_bilateral_row=bil_row,
                                          f3c_first_contact_row=sw['first'], f3c_contact_onsets=sw['onsets'],
                                          n_rows_at_snap=n_snap, lead_steps=None if fc is None else fc // 25,
                                          first_contact_row=None if fc is None else n_snap + fc,
                                          trajectory=str(path), wall_s=round(time.time() - t0, 2))) + '\n')
                log.flush()
        event(f'F{stage[0]} w{worker} seed {seed}: forks done')
    env.close()
    event(f'F{stage[0]} w{worker} DONE')
    return 0


# ---------------------------------------------------------------------------------------------- driver
def port_open():
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', PORT)) == 0


def driver(stage):
    sys.path.insert(0, str(MPB / 'src'))
    import census_run as cr
    OUT.mkdir(parents=True, exist_ok=True)
    cr.RES_LOG = MPB / 'logs/pocg2_resources.log'
    if stage in ('pilot', 'batch') and not precondition():
        event(f'NOT STARTED {stage}: precondition gate failed'); return 5
    r = cr.resources()
    bad = cr.hard_limits(r, None)
    if r['load1'] > cr.LOAD_MULT * cr.NCPU:
        bad.append(f"load1 {r['load1']} > {cr.LOAD_MULT * cr.NCPU}")
    g = cr.pick_gpu(r)
    if g is None:
        bad.append('no GPU satisfies the launch rule (used + need < 0.8, card <= 0.8)')
    cr.log_res('preflight', r)
    if bad:
        event('NOT STARTED: ' + '; '.join(bad)); return 2
    tpl = json.loads(TEMPLATE.read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    senv = {**os.environ, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55'}
    scmd = [str(x) if str(x) != '7820' else str(PORT) for x in srv['command']]
    jenv = {**os.environ, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'MPB_RUNTIME_ROOT': str(OUT / 'generated' / TASK)}
    event(f'START {stage} server gpu={g} port={PORT} card_before={r["gpus"][g]["used_mib"]}/{r["gpus"][g]["total_mib"]} MiB')
    with (OUT / 'server.log').open('a') as slog:
        sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=slog, stderr=subprocess.STDOUT, start_new_session=True)
    me = [str(MPB / 'envs/libero/bin/python'), str(Path(__file__).resolve())]

    def run(children):
        while any(c.poll() is None for c in children):
            cr.OUR_PIDS = set(cr.tree(sp.pid)).union(*[set(cr.tree(c.pid)) for c in children])
            why = cr.hard_limits(cr.log_res('tick'), g)
            if why:
                event('HALT ' + '; '.join(why))
                for c in children:
                    if c.poll() is None:
                        os.killpg(c.pid, signal.SIGTERM)
                return False
            time.sleep(30)
        return all(c.returncode == 0 for c in children)

    try:
        t0 = time.time()
        while not port_open():
            if sp.poll() is not None or time.time() - t0 > 1800:
                event(f'FAILED server rc={sp.poll()}'); return 1
            time.sleep(5)
        cr.log_res('server_ready')
        if stage == 'phase1':
            with (OUT / 'phase1.log').open('a') as lg:
                c1 = subprocess.Popen(me + ['--child', 'phase1'], cwd=job['cwd'], env=jenv, stdout=lg,
                                      stderr=subprocess.STDOUT, start_new_session=True)
                ok = run([c1])
            event(f'PHASE1_EXIT rc={c1.returncode}')
            if ok:
                precondition()
            return 0 if ok else 1
        nw = 3 if stage == 'pilot' else NW
        kids = []
        for w in range(nw):
            lg = (OUT / f'{stage}_w{w}.log').open('a')
            kids.append(subprocess.Popen(me + ['--child', 'forks', '--worker', str(w), '--stage', stage], cwd=job['cwd'],
                                         env=jenv, stdout=lg, stderr=subprocess.STDOUT, start_new_session=True))
        ok = run(kids)
        event(f'{stage.upper()}_EXIT rcs={[k.returncode for k in kids]}')
        return 0 if ok else 1
    finally:
        try:
            os.killpg(sp.pid, signal.SIGTERM); sp.wait(timeout=30)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            os.killpg(sp.pid, signal.SIGKILL)
        event('STOP server')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=['phase1', 'pilot', 'batch'])
    ap.add_argument('approval', nargs='?')
    ap.add_argument('--child', choices=['phase1', 'forks'])
    ap.add_argument('--worker', type=int, default=0)
    a = ap.parse_args()
    if a.child == 'phase1':
        sys.exit(phase1())
    if a.child == 'forks':
        NW = 3 if a.stage == 'pilot' else NW
        sys.exit(forks(a.worker, a.stage))
    if a.stage == 'batch' and a.approval != 'APPROVED':
        print('batch requires the operator\'s APPROVED: --stage batch APPROVED'); sys.exit(6)
    sys.exit(driver(a.stage))
