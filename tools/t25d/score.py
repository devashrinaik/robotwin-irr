"""T25-D second scoring queue = tools/t25c/score.py copied (T25-C's not edited); changes marked "T25-D:".
  Queue (brief order): Potato OFF3, CherryTomatoW30L40 OFF3, Egg OFF-LADDER, Egg OFF3 (results/t25d/p1_<obj>).
  Starts only when T25-C's queue has ended ("T25-C SCORING END" in results/t25c/score_events.log, or no
  tools/t25c/score.py process of this user alive) AND T25-D's Part 1 launcher has ended (" p1 END " in
  results/t25d/p1/launch.log). Same settings as T25-C: 16 workers, nice 19, throttle, disk pre-check, 12 h limit from this
  queue's first start (results/t25d/assessment/QUEUE_START), strict order, resumable. At the end: PART2.md
  (tools/t25d/p2_table.py), then DONE.md.
  usage: nice -n 19 envs/libero/bin/python -B tools/t25d/score.py
T25-C docstring follows.
T25-C Part 2 scoring queue = tools/m25g/score.py copied (M25-G's not edited); changes marked "T25-C:".
  Queue (brief order) in QUEUE below; each item LABEL -> (traj dir, jsonl dir, arm, drift, needs Part 1 END).
  12 h limit from the queue's first start (results/t25c/assessment/QUEUE_START, kept on restart). Arms run strictly in
  order (none skipped for time: the F5 "fits in the cap" skip is off); at the limit the running arm is stopped (partial).
  Resumable: LABEL.PASSED -> skipped; otherwise scored into the first free folder LABEL, LABEL_r2, ... (the scorer refuses
  a folder with an interrupted solve). An arm of Part 1 waits for " p1 END " in results/t25c/p1/launch.log.
  usage: nice -n 19 envs/libero/bin/python -B tools/t25c/score.py
M25-G: = tools/m25e/score.py copied (M25-E's not edited); its results/m25e and tools/m25e paths changed to m25g.
M25-C scoring = tools/n25c/score.py copied (not edited); changes marked M25-C: arms given as LABEL=TRAJ_DIR=JSONL_DIR=ARM=DRIFT_M
after argv[1] (cap end, epoch); output results/m25g/assessment/<LABEL>; log results/m25g/score_events.log;
event count for the disk pre-check with the object's drift; arm_done = tools/m25g/arm_done.py LABEL JSONL_DIR ARM.
N25-C docstring follows.
N25-C Part 1 scoring = tools/f5/score_f5.py copied (F5's not edited); changes marked N25-C: input results/n25c/p1/<ARM>/traj,
output results/n25c/p1_assessment/<ARM>, log results/n25c/score_events.log, arms from argv, cap = argv[1] (epoch, the
part's 3 h end), arm_done = tools/n25c/arm_done.py. 16 workers, 20 GB floor, throttle as F5.
JOB F5 scoring driver (Amendment 4) = tools/f4/score_a3.py copied; changes marked F5:
input results/f5/full/<ARM>/traj, output results/f5/assessment/<ARM>, log results/f5/score_events.log; order RC1, RCM,
RC5X, FC2+LATCH, RCM+LATCH, then RCM+PAUSE, RCM+HS2, RCM+HS; cap 18 h from this driver's start; an arm is started only
if it can finish inside the cap: est = 600 s + events x RATE, RATE = the slowest per-event wall time of the F4 arms with
>= 100 grasp events (from results/f4/score_events.log); an arm that does not fit is recorded "not scored (cap)" and the
next one is checked; disk floor 20 GB (pre-check; an arm that would cross it stops the run, as F4 A3); after each arm
rc 0 -> tools/f5/arm_done.py (checks, CSV, row, readings R-2/R-3/R-9, scratch deletion). Started by
tools/f5/score_handover.sh only after F4 scoring ends. F4 A3 docstring follows.
JOB F4 Amendment 3 scoring driver = tools/f4/score.py copied; changes marked A3: order FC6, FC4, FC2, TP40, W34, TP34
(W46 not scored: no grasp events); disk floor 20 GB (pre-check and in-run halt); an arm that would cross the floor
stops the run before it starts (no skip); after each arm rc 0 -> tools/f4/arm_done.py (checks, CSV, row, scratch
deletion); at start: arm_done TP46 (scored by the previous driver into TP46_r2) and deletion of the stale
results/f4/assessment/TP46 (approved); 20 h cap counted from the first F4 scoring start (2026-11-23 14:30:48).
JOB F4 scoring = tools/f2/score.py copied; changes marked F4: input results/f4/full/<ARM>/traj, output
results/f4/assessment/<ARM>, log results/f4/score_events.log, order (Amendment 2) TP46, FC2, TP40, FC4, W34, FC6,
TP34, W46, wall cap 20 h (Amendment 1); disk pre-check per arm (skip an arm if free - events x 65 MB < 25 GB).
Run with envs/libero/bin/python (numpy for the pre-check). Original F2 docstring follows.
JOB F2 Stage 4: the F1 / 3-4 Nov scoring command, unchanged except --output, on the six arms in the job's order.

cmd (as tools/f1/score.py and src/pocg2_a3_score.py:73-75): python -m maniphysics.evaluation.batch <traj>
     --runtime runtime/fem.json --output <out> --workers 16, cwd ManiPhysicsBench, env.sh + fem conda env, nice 19
     (census_run.bash, unchanged). Code version: ManiPhysicsBench db717ec (checked at start, logged).
Order: HOLD, FC3W, W40, REC, REC-b, FC3. Input: results/f2/full/<ARM>/traj (one trajectory per PARENT with a fork).
Guard (every 5 s), as F1: load1 > 40 or MemAvailable < 24 GB -> SIGSTOP all pool workers but 4 (with their solver
subtrees); resume when load1 < 30 and MemAvailable >= 32 GB. MemAvailable < 16 GB or /ssd_4TB free < 25 GB -> stop.
Wall cap: 12 h from the start of HOLD; at the cap the running scorer is stopped and the remaining arms are not run.
Log: results/f2/score_events.log. Signals go only to processes this launcher started.
"""
import os, shutil, signal, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import census_run as cr  # noqa: E402  (unchanged; only bash() and FEM are used)

F2 = MPB / 'results/t25d'   # M25-C; M25-E; M25-G; T25-C; T25-D                                        # F5 (name kept so the code below is unchanged)
LOG = F2 / 'score_events.log'
W = 16
KEEP, HI, LO = 4, 40, 30
CAP_S = 18 * 3600                                                # N25-C: replaced in __main__ by the part end                                                # F5 A3/A4: 18 h
R_ = str(MPB / 'results')                                      # T25-C: the queue
QUEUE = [('Potato_OFF3', f'{R_}/t25d/p1_Potato/OFF3/traj', f'{R_}/t25d/p1_Potato', 'OFF3', 0.001, True),        # T25-D
         ('CherryTomatoW30L40_OFF3', f'{R_}/t25d/p1_CherryTomatoW30L40/OFF3/traj', f'{R_}/t25d/p1_CherryTomatoW30L40', 'OFF3', 0.001, True),
         ('Egg_OFF-LADDER', f'{R_}/t25d/p1_Egg/OFF-LADDER/traj', f'{R_}/t25d/p1_Egg', 'OFF-LADDER', 0.0005115, True),
         ('Egg_OFF3', f'{R_}/t25d/p1_Egg/OFF3/traj', f'{R_}/t25d/p1_Egg', 'OFF3', 0.0005115, True)]
SPEC = {}                                                          # T25-C: filled per item (output folder name -> spec)
CUR = []


def ev(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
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


OUTNAME = {}
MB_PER_EVENT, DISK_KEEP_GB = 65, 20                               # A3: floor 20 GB                               # F4 disk pre-check (F2 cache: ~60 MB per solve)


def f4_rate():
    """F5: slowest wall seconds per grasp event over the F4 A3 arms with >= 100 events."""
    import re
    t = (MPB / 'results/f4/score_events.log').read_text()
    ev_ = {a: int(n) for a, n in re.findall(r' (\S+) disk pre-check: events=(\d+)', t)}
    w = {a: int(x) for a, x in re.findall(r' (\S+) rc=0 arm_wall_s=(\d+)', t)}
    r = [w[a] / ev_[a] for a in w if ev_.get(a, 0) >= 100]
    return max(r) if r else 90.0


def need_gb(src, drift):
    """F4: grasp events the scorer will solve (its own extractor, chicken-egg drift), x 65 MB."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('ev', MPB / 'ManiPhysicsBench/src/maniphysics/assessment/core/events.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    n = sum(len(m.extract(f, sustain_s=.2, max_drift_m=drift)['events']) for f in sorted(src.glob('*_traj.npz')))
    return n, n * MB_PER_EVENT / 1000


def run(arm, t_start):
    src = Path(SPEC[arm][0])                                         # M25-C
    out = F2 / 'assessment' / arm                                    # M25-C                  # D4: fresh dir where an aborted run left markers
    n_ev, need = need_gb(src, float(SPEC[arm][3]))                                       # F4: skip an arm that would cross the disk floor
    free = res()['disk_gb']
    if free - need < DISK_KEEP_GB:
        ev(f'{arm} NOT STARTED (disk, A3 stop): events={n_ev} est_need={need:.1f}GB free={free:.1f}GB floor={DISK_KEEP_GB}GB')
        return 'not_started'
    est = 600 + n_ev * RATE                                         # F5 A4: start only if it can finish inside the cap
    left = CAP_S - (time.time() - t_start)
    # T25-C: no skip for time (strict order); at the limit the running arm is stopped
    ev(f'{arm} disk pre-check: events={n_ev} est_need={need:.1f}GB free={free:.1f}GB; time est_s={est:.0f} left_s={left:.0f}')
    cmd = (cr.FEM + 'unset HF_TOKEN HF_TOKEN_PATH; export HF_HUB_OFFLINE=1; '
           f'exec python -m maniphysics.evaluation.batch {src} --runtime runtime/fem.json --output {out} --workers {W}')
    r = res()
    if r['mem_gb'] < 16 or r['disk_gb'] < 20 or time.time() - t_start > CAP_S:
        ev(f'{arm} NOT STARTED {r}'); return 'not_started'
    proc = cr.bash(cmd, (F2 / f'score_{arm}.log').open('a'), nice=True)
    CUR[:] = [proc]
    ev(f'START {arm} pid={proc.pid} workers={W} n_traj={len(list(src.glob("*_traj.npz")))} {r} cmd: {cmd}')
    low, stopped, last, t_arm = False, [], 0, time.time()
    while proc.poll() is None:
        r = res()
        if time.time() - last > 600:
            ev(f'tick {arm} {r} stopped={len(stopped)} done={len(list(out.glob("episode_*.json")))}'); last = time.time()
        if r['mem_gb'] < 16 or r['disk_gb'] < 20:                   # A3: 20 GB
            ev(f'HALT {arm}: {r}'); kill_all(proc); return 'halted'
        if time.time() - t_start > CAP_S:
            ev(f'CAP {arm}: 12 h queue limit reached (partial)'); kill_all(proc); return 'cap'
        if not low and (r['load1'] > HI or r['mem_gb'] < 24):
            stopped = stop_extra(proc); sig(stopped, signal.SIGSTOP); low = True
            ev(f'THROTTLE {arm}: {r}; stopped {len(stopped)} workers')
        elif low and r['load1'] < LO and r['mem_gb'] >= 32:
            sig(stopped, signal.SIGCONT); ev(f'UNTHROTTLE {arm}: {r}; resumed {len(stopped)}'); low, stopped = False, []
        time.sleep(5)
    CUR[:] = []
    ev(f'{arm} rc={proc.returncode} arm_wall_s={round(time.time() - t_arm)} total_wall_s={round(time.time() - t_start)}')
    return proc.returncode


def done_arm(arm):
    """F5: checks, per-episode CSV, row and readings, then that arm's solver scratch deletion (tools/f5/arm_done.py)."""
    p = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-B', str(MPB / 'tools/t25d/arm_done.py'), arm, SPEC[arm][1], SPEC[arm][2], SPEC[arm][4]],   # T25-C
                       capture_output=True, text=True, env={**os.environ, 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src'),
                                                            'PYTHONDONTWRITEBYTECODE': '1'})
    with (F2 / 'arm_rows.md').open('a') as f:
        f.write(p.stdout + p.stderr[-2000:] + '\n')
    ev(f'{arm} ARM_DONE rc={p.returncode} ' + ' | '.join(l for l in p.stdout.splitlines() if l.startswith(('scored', 'CHECKS', '20'))))
    return p.returncode


def _term(signum, frame):
    for p in CUR:
        kill_all(p)
    raise SystemExit(f'signal {signum}')


def p1_ended():
    f = MPB / 'results/t25d/p1/launch.log'                         # T25-D
    return f.exists() and ' p1 END ' in f.read_text()


def t25c_ended():                                                  # T25-D
    f = MPB / 'results/t25c/score_events.log'
    if f.exists() and 'T25-C SCORING END' in f.read_text():
        return 'END line'
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                if p.stat().st_uid == os.getuid() and 'tools/t25c/score.py' in (p / 'cmdline').read_bytes().decode(errors='replace'):
                    return None
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                pass
    return 'no tools/t25c/score.py process alive'


if __name__ == '__main__':                                          # T25-C
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGHUP, _term)
    RATE = f4_rate()
    F2.mkdir(parents=True, exist_ok=True)
    ev('T25-D SCORING WAIT: for the end of T25-C\'s queue and of T25-D Part 1')
    while True:                                                    # T25-D
        why = t25c_ended()
        if why and p1_ended():
            ev(f'T25-D SCORING GO: T25-C queue ended ({why}); T25-D Part 1 ended'); break
        time.sleep(60)
    (F2 / 'assessment').mkdir(parents=True, exist_ok=True)
    qs = F2 / 'assessment' / 'QUEUE_START'
    if not qs.exists():
        qs.write_text(f'{time.time():.0f}\n')
    t0 = float(qs.read_text().split()[0])
    CAP_S = 12 * 3600
    head = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'status', '--porcelain', '--untracked-files=no'],
                           capture_output=True, text=True).stdout.strip()
    ev(f'T25-D SCORING START queue={[q[0] for q in QUEUE]} queue_start={time.ctime(t0)} limit_end={time.ctime(t0 + CAP_S)} W={W} '
       f'ManiPhysicsBench={head} tracked_changes={"none" if not dirty else dirty[:200]}')
    rcs = {}
    for label, traj, jdir, arm, drift, need_p1 in QUEUE:
        if (F2 / 'assessment' / f'{label}.PASSED').exists():
            ev(f'{label} SKIP: checks already passed'); rcs[label] = 'passed_before'; continue
        while need_p1 and not p1_ended() and time.time() - t0 < CAP_S:
            time.sleep(60)
        if time.time() - t0 >= CAP_S:
            ev(f'{label} NOT STARTED: 12 h limit'); rcs[label] = 'limit'; break
        k, name = 1, label
        while (F2 / 'assessment' / name).exists():
            k += 1; name = f'{label}_r{k}'
        SPEC[name] = [traj, jdir, arm, str(drift), label]
        ev(f'{label} -> folder assessment/{name}')
        rcs[label] = run(name, t0)
        if rcs[label] == 0:
            done_arm(name)
        if rcs[label] in ('cap', 'halted', 'not_started'):
            break
    ev(f'T25-D SCORING END rcs={rcs} wall_s={round(time.time() - t0)}')
    q = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-B', str(MPB / 'tools/t25d/p2_table.py')], capture_output=True, text=True,
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})                       # T25-D: PART2.md, then DONE.md
    (F2 / 'PART2.md').write_text('# T25-D Part 2 — second scoring queue (CPU)\n\nOutput of `tools/t25d/p2_table.py`, verbatim:\n\n' + q.stdout)
    ev(f'PART2 table rc={q.returncode} {q.stderr.strip()[-300:]}')
    (F2 / 'DONE.md').write_text(f"# T25-D DONE ({time.strftime('%Y-%m-%d %H:%M:%S')})\n\n"
                                f"- Part 1 (policy runs): results/t25d/PART1.md; launcher log results/t25d/p1/launch.log.\n"
                                f"- Part 2 (second scoring queue): results/t25d/PART2.md; rcs {rcs}; log results/t25d/score_events.log.\n"
                                f"- Notes, readings, flags: results/t25d/NOTES.md.\n")
    ev('DONE.md written')
