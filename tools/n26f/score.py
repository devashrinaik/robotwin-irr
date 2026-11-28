"""N26-F Part 0 scorer = tools/n26d/score.py copied (not edited); changes marked "N26-F:": results/n26f; queue = the brief's
list (Strawberry_LAD2, Egg_m6_OFF3, Egg_m6_LAD2, Potato_LAD2 (from scratch, new folder results/n26f/assessment/Potato_LAD2),
Egg_LAD3, Egg_m3_LAD2); alive(pid) no longer reads pid 0 as alive; lanes A (starts when N26-D lane 2 is gone) and B (starts
when N26-D lane 1, scoring Strawberry_OFF3, is gone: it then takes the next unclaimed item of this list). Same scorer,
runtime (tools/n26d/fem45.json, 45-min rule), throttle, 16 workers, 12 h per lane, floor 25 GB.
usage: envs/libero/bin/python -B tools/n26f/score.py A|B
N26-D docstring follows.
N26-D scorer (CPU) = tools/n26c/score.py copied and adapted (N26-C's not edited); changes marked "N26-D:".
Order (brief Part 0c): [Egg OFF3: N26-C lane A], Egg LAD2, Strawberry OFF3, Strawberry OFF20 (N26-C rollouts), Potato LAD2
(N26-C), then Part 1 (Egg mass x 6: OFF20, OFF3, LAD2, LADX; x 3: LAD2, LADX), then Part 2 (Strawberry LAD2C2, LAD2;
Egg LAD3). Not scored (brief): CherryTomatoW30L40, Plum, Walnut arms closing under a limit (damage forces 12.8, 30, 51 N).
At most two scorers: lane 1 starts when T25-D's queue (tools/t25d/score.py) is gone; lane 2 when N26-C's lane A
(tools/n26c/score.py A) is gone. Both take the next unclaimed ready item (claims results/n26d/assessment/claims).
45-min rule: --runtime tools/n26d/fem45.json (timeout_s 2700); tools/n26d/arm_done.py counts stopped solves unknown.
Otherwise as N26-C / T25-C (16 workers, nice 19, throttle, halt, resumable, 12 h per lane, disk pre-check floor 25 GB).
usage: envs/libero/bin/python tools/n26d/score.py 1|2
N26-C docstring follows (its usage line is N26-C's).
N26-C Part 3 scorer (CPU) = tools/t25d/score.py adapted (T25-D's not edited); changes marked "N26-C:".
Two lanes take items from ONE queue (claims: results/n26c/assessment/claims/<LABEL>, atomic mkdir):
  lane A starts now; lane B starts only after T25-D's queue has ended ("T25-D SCORING END" in
  results/t25d/score_events.log, or no tools/t25d/score.py process of ours alive) -> at most two scorers at once.
Queue (brief order): Egg_OFF3, Egg_OFF-LADDER (T25-D's rollouts; separate folders, FLAG in NOTES.md); then, when that
object's Part 2 rollouts are complete (or p2 ended): Egg_LAD2, Potato_LAD2, CherryTomatoW30L40_LAD2; then, after Part 1
ended, the Strawberry and Plum arms (REC, OFF3, OFF20) with >= 1 stable grasp (tools/m25c/stage.py).
Settings as T25-C: maniphysics.evaluation.batch, 16 workers, nice 19, raw and coupled (the batch's default output has
both), throttle (load1 > 40 -> SIGSTOP pool workers but 4; resume < 30 and MemAvailable >= 32 GB), halt at MemAvailable <
16 GB, resumable (LABEL.PASSED skipped; an interrupted arm scored into LABEL_r2), 12 h limit per lane from its start
(FLAG: T25-C's setting). ONE change: --runtime tools/n26c/fem45.json (timeout_s 2700: a solve past 45 min is killed by
the backend; tools/n26c/arm_done.py counts it unknown). Disk (FLAG): pre-check events x measured MB per event of the
object; floor 25 GB for our lanes (5 GB above the 20 GB rule, so our scoring halts before T25-D's queue would halt at
20 GB); an item that would cross it is not started (recorded) and the next is tried.
usage: envs/libero/bin/python tools/n26c/score.py A|B
"""
import json, os, shutil, signal, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import census_run as cr  # noqa: E402  (unchanged; only bash() and FEM are used)
N = MPB / 'results/n26f'                                          # N26-F
ND = MPB / 'results/n26d'                                         # N26-F
A_ = N / 'assessment'
CL = A_ / 'claims'
LOG = N / 'score_events.log'
W = 16
KEEP, HI, LO = 4, 40, 30
CAP_S = 12 * 3600
FLOOR = 25
RT = MPB / 'tools/n26d/fem45.json'                                # N26-F: same runtime file (read only)
R_ = MPB / 'results'
MB = {'Egg': 35, 'Potato': 75, 'Walnut': 75, 'CherryTomatoW30L40': 400, 'Strawberry': 75, 'Plum': 400}   # N26-D: peak MB/event during an arm; Strawberry = febio like Potato (72 measured), Egg 33 before deletion
DRIFT = {'Egg': 0.0005115}                                         # benchmark CONTACT_DRIFT_M; foods 0.001
NC = MPB / 'results/n26c'                                         # N26-D


def items():                                                        # N26-F: the brief's list, in order
    """[(label, traj, jsonl dir, arm, object, ready())] in queue order. Strawberry_LAD2C2 not scored: its executed actions
    equal Strawberry_LAD2's in 50/50 episodes (tools/n26f/same_exe.py)."""
    return [('Strawberry_LAD2', ND / 'p2_Strawberry/LAD2/traj', ND / 'p2_Strawberry', 'LAD2', 'Strawberry', lambda: True),
            ('Egg_m6_OFF3', ND / 'p1_Egg_m6/OFF3/traj', ND / 'p1_Egg_m6', 'OFF3', 'Egg', lambda: True),
            ('Egg_m6_LAD2', ND / 'p1_Egg_m6/LAD2/traj', ND / 'p1_Egg_m6', 'LAD2', 'Egg', lambda: True),
            ('Potato_LAD2', NC / 'p2_Potato/LAD2/traj', NC / 'p2_Potato', 'LAD2', 'Potato', lambda: True),
            ('Egg_LAD3', ND / 'p2_Egg/LAD3/traj', ND / 'p2_Egg', 'LAD3', 'Egg', lambda: True),
            ('Egg_m3_LAD2', ND / 'p1_Egg_m3/LAD2/traj', ND / 'p1_Egg_m3', 'LAD2', 'Egg', lambda: True)]


def complete(part, stage, arm, n):
    return ended(part) or n_eps(N / stage, arm) >= n


def ended(part):
    f = N / part / 'launch.log'
    return f.exists() and f' {part} END ' in f.read_text()


def n_eps(jdir, arm):
    n = set()
    for f in Path(jdir).glob('w*.jsonl'):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r.get('arm') == arm:
                n.add(r['seed'])
    return len(n)


def stable_any(traj):
    sys.path.insert(0, str(MPB / 'tools/m25c'))
    import stage
    return sum(stage.analyze(z)['stable'] for z in sorted(Path(traj).glob('*_traj.npz')))


def ev(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{LANE}] {msg}"
    print(line, flush=True)
    with LOG.open('a') as f:
        f.write(line + '\n')


def res():
    mem = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')}
    return dict(load1=round(os.getloadavg()[0], 2), mem_gb=round(mem['MemAvailable'] / 2**20, 1),
                disk_gb=round(shutil.disk_usage('/ssd_4TB').free / 1e9, 1))


def kids(pid):
    out = []
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                f = (p / 'stat').read_text().rsplit(')', 1)[1].split()
                if int(f[1]) == pid:
                    out.append((int(f[19]), int(p.name)))
            except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
                pass
    return [q for _, q in sorted(out)]


def tree(pid):
    out = [pid]
    for k in kids(pid):
        out += tree(k)
    return out


def stop_extra(proc):
    pids = []
    for w in kids(proc.pid)[KEEP:]:
        pids += tree(w)
    return pids


def kill_all(proc):
    try:
        os.killpg(proc.pid, signal.SIGCONT); os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    proc.wait()


def sig(pids, s):
    for q in pids:
        try:
            os.kill(q, s)
        except ProcessLookupError:
            pass


def need_gb(src, drift, obj):
    import importlib.util
    spec = importlib.util.spec_from_file_location('ev', MPB / 'ManiPhysicsBench/src/maniphysics/assessment/core/events.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    n = sum(len(m.extract(f, sustain_s=.2, max_drift_m=drift)['events']) for f in sorted(src.glob('*_traj.npz')))
    return n, n * MB[obj] / 1000


CUR = []


def run(name, src, obj, t_start):
    out = A_ / name
    n_ev, need = need_gb(src, DRIFT.get(obj, 0.001), obj)
    r = res()
    if r['disk_gb'] - need < FLOOR:
        ev(f'{name} NOT STARTED (disk): events={n_ev} est_need={need:.1f}GB ({MB[obj]} MB/event) free={r["disk_gb"]:.1f}GB floor={FLOOR}GB')
        return 'not_started_disk'
    if r['mem_gb'] < 16:
        ev(f'{name} NOT STARTED (memory) {r}'); return 'not_started_mem'
    ev(f'{name} disk pre-check: events={n_ev} est_need={need:.1f}GB free={r["disk_gb"]:.1f}GB')
    cmd = (cr.FEM + 'unset HF_TOKEN HF_TOKEN_PATH; export HF_HUB_OFFLINE=1; '
           f'exec python -m maniphysics.evaluation.batch {src} --runtime {RT} --output {out} --workers {W}')
    proc = cr.bash(cmd, (N / f'score_{name}.log').open('a'), nice=True)
    CUR[:] = [proc]
    ev(f'START {name} pid={proc.pid} workers={W} n_traj={len(list(src.glob("*_traj.npz")))} {r} cmd: {cmd}')
    low, stopped, last, t_arm = False, [], 0, time.time()
    while proc.poll() is None:
        r = res()
        if time.time() - last > 600:
            ev(f'tick {name} {r} stopped={len(stopped)} direct={len(list(out.glob("direct_*.json")))}'); last = time.time()
        if r['mem_gb'] < 16 or r['disk_gb'] < FLOOR:
            ev(f'HALT {name}: {r}'); kill_all(proc); CUR[:] = []; return 'halted'
        if time.time() - t_start > CAP_S:
            ev(f'CAP {name}: 12 h lane limit reached (partial)'); kill_all(proc); CUR[:] = []; return 'cap'
        if not low and (r['load1'] > HI or r['mem_gb'] < 24):
            stopped = stop_extra(proc); sig(stopped, signal.SIGSTOP); low = True
            ev(f'THROTTLE {name}: {r}; stopped {len(stopped)} workers')
        elif low and r['load1'] < LO and r['mem_gb'] >= 32:
            sig(stopped, signal.SIGCONT); ev(f'UNTHROTTLE {name}: {r}; resumed {len(stopped)}'); low, stopped = False, []
        time.sleep(5)
    CUR[:] = []
    ev(f'{name} rc={proc.returncode} arm_wall_s={round(time.time() - t_arm)}')
    return proc.returncode


def done_arm(name, jdir, arm, label):
    p = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-B', str(MPB / 'tools/n26f/arm_done.py'), name, str(jdir), arm, label],
                       capture_output=True, text=True, env={**os.environ, 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src'),
                                                            'PYTHONDONTWRITEBYTECODE': '1'})
    with (N / 'arm_rows.md').open('a') as f:
        f.write(p.stdout + p.stderr[-2000:] + '\n')
    ev(f'{name} ARM_DONE rc={p.returncode} ' + ' | '.join(l for l in p.stdout.splitlines() if l.startswith(('raw', 'coupled', 'solves', 'CHECKS'))))
    return p.returncode


def gone(cmd):                                                      # N26-D: argv match (a python running the script)
    want = cmd.split()
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                argv = (p / 'cmdline').read_bytes().decode(errors='replace').split('\0')
                if p.stat().st_uid == os.getuid() and 'python' in argv[0]:
                    for i, x in enumerate(argv):
                        if x.endswith(want[0]) and argv[i + 1:i + len(want)] == want[1:]:
                            return False
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                pass
    return True


def t25d_ended():
    f = R_ / 't25d/score_events.log'
    if f.exists() and 'T25-D SCORING END' in f.read_text():
        return 'END line'
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                if p.stat().st_uid == os.getuid() and 'tools/t25d/score.py' in (p / 'cmdline').read_bytes().decode(errors='replace'):
                    return None
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                pass
    return 'no tools/t25d/score.py process alive'


def alive(pid):
    """N26-F fix: pid <= 0 (or not an int) is not a live process. os.kill(0, 0) signals our own process group and
    succeeded, so N26-D read pid 0 as alive."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0); return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def claim(label):
    """Atomic claim; a claim left by a dead lane process (no PASSED) is taken over."""
    c = CL / label
    try:
        c.mkdir()
    except FileExistsError:
        st = c / 'state'
        s = json.loads(st.read_text()) if st.exists() else {}
        if s.get('state') == 'running' and not alive(s.get('pid', 0)):
            pass                                                        # stale: take over
        else:
            return False
    (c / 'state').write_text(json.dumps(dict(lane=LANE, pid=os.getpid(), state='running', t=time.ctime())))
    return True


def finish(label, state):
    (CL / label / 'state').write_text(json.dumps(dict(lane=LANE, pid=os.getpid(), state=state, t=time.ctime())))


def state_of(label):
    try:
        return json.loads((CL / label / 'state').read_text())
    except (FileNotFoundError, ValueError):
        return None


def _term(signum, frame):
    for p in CUR:
        kill_all(p)
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    LANE = sys.argv[1]
    assert LANE in ('A', 'B')
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    CL.mkdir(parents=True, exist_ok=True)
    wait_for = {'A': 'tools/n26d/score.py 2', 'B': 'tools/n26d/score.py 1'}[LANE]       # N26-F: at most two scorers
    ev(f'lane {LANE} WAIT: until no "{wait_for}" process of ours is alive (at most two scorers at once)')
    while not gone(wait_for):
        time.sleep(30)
    ev(f'lane {LANE} GO: "{wait_for}" gone')
    t0 = time.time()
    head = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    ev(f'N26-F SCORING lane {LANE} START queue={[q[0] for q in items()]} limit_end={time.ctime(t0 + CAP_S)} W={W} runtime={RT} '
       f'(timeout_s {json.loads(RT.read_text())["timeout_s"]}) ManiPhysicsBench={head}')
    rcs = {}
    while time.time() - t0 < CAP_S:
        pending, took = False, False
        for label, traj, jdir, arm, obj, ready in items():
            st = state_of(label)
            if (A_ / f'{label}.PASSED').exists() or (st and st.get('state') != 'running'):
                continue                                                # finished (any outcome)
            if (CL / label).exists() and (not st or alive(st.get('pid', 0))):
                continue                                                # the other lane has it
            if not ready():
                pending = True; continue
            if not claim(label):
                continue
            k, name = 1, label
            while (A_ / name).exists():
                k += 1; name = f'{label}_r{k}'
            ev(f'{label} -> folder assessment/{name}')
            rc = run(name, Path(traj), obj, t0)
            rcs[label] = rc
            if rc == 0:
                rc2 = done_arm(name, jdir, arm, label)
                finish(label, 'passed' if rc2 == 0 else 'checks_failed')
            else:
                finish(label, f'rc_{rc}')
            took = True
            if rc in ('halted', 'cap'):
                pending = False; break
            break                                                       # re-scan from the top (queue order)
        if not took and not pending or rcs and list(rcs.values())[-1] in ('halted', 'cap'):
            break
        if not took:
            time.sleep(60)
    ev(f'N26-F SCORING lane {LANE} END rcs={rcs} wall_s={round(time.time() - t0)}')
