"""JOB F4 Amendment 3 scoring driver = tools/f4/score.py copied; changes marked A3: order FC6, FC4, FC2, TP40, W34, TP34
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

F2 = MPB / 'results/f4'                                          # F4 (name kept so the code below is unchanged)
LOG = F2 / 'score_events.log'
W = 16
KEEP, HI, LO = 4, 40, 30
CAP_S = 20 * 3600                                                # F4 Amendment 1
ARMS = ['FC6', 'FC4', 'FC2', 'TP40', 'W34', 'TP34']               # A3 order (TP46 done; W46 no scored grasp)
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


OUTNAME = {'TP46': 'TP46_r2'}                                       # D4
MB_PER_EVENT, DISK_KEEP_GB = 65, 20                               # A3: floor 20 GB                               # F4 disk pre-check (F2 cache: ~60 MB per solve)


def need_gb(src):
    """F4: grasp events the scorer will solve (its own extractor, chicken-egg drift), x 65 MB."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('ev', MPB / 'ManiPhysicsBench/src/maniphysics/assessment/core/events.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    n = sum(len(m.extract(f, sustain_s=.2, max_drift_m=.0005115)['events']) for f in sorted(src.glob('*_traj.npz')))
    return n, n * MB_PER_EVENT / 1000


def run(arm, t_start):
    src = F2 / 'full' / arm / 'traj'
    out = F2 / 'assessment' / OUTNAME.get(arm, arm)                  # D4: fresh dir where an aborted run left markers
    n_ev, need = need_gb(src)                                       # F4: skip an arm that would cross the disk floor
    free = res()['disk_gb']
    if free - need < DISK_KEEP_GB:
        ev(f'{arm} NOT STARTED (disk, A3 stop): events={n_ev} est_need={need:.1f}GB free={free:.1f}GB floor={DISK_KEEP_GB}GB')
        return 'not_started'
    ev(f'{arm} disk pre-check: events={n_ev} est_need={need:.1f}GB free={free:.1f}GB')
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
            ev(f'CAP {arm}: 20 h wall reached'); kill_all(proc); return 'cap'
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
    """A3: checks, per-episode CSV, row and readings, then that arm's solver scratch deletion (tools/f4/arm_done.py)."""
    p = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-B', str(MPB / 'tools/f4/arm_done.py'), arm],
                       capture_output=True, text=True, env={**os.environ, 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src'),
                                                            'PYTHONDONTWRITEBYTECODE': '1'})
    with (F2 / 'arm_rows.md').open('a') as f:
        f.write(p.stdout + p.stderr[-2000:] + '\n')
    ev(f'{arm} ARM_DONE rc={p.returncode} ' + ' | '.join(l for l in p.stdout.splitlines() if l.startswith(('scored', 'CHECKS', '20'))))
    return p.returncode


def a3_start():
    """A3: TP46 (scored into TP46_r2 by the previous driver) post-processing; stale TP46 folder deletion (approved)."""
    if (F2 / 'assessment/TP46_r2/summary.json').exists() and 'TP46 ARM_DONE' not in LOG.read_text():
        done_arm('TP46')
    stale = F2 / 'assessment/TP46'
    if stale.is_dir():
        n = sum(1 for p in stale.rglob('*') if p.is_file())
        b = sum(p.stat().st_size for p in stale.rglob('*') if p.is_file())
        shutil.rmtree(stale)
        line = (f"{time.strftime('%Y-%m-%d %H:%M:%S')} deleted stale scoring folder results/f4/assessment/TP46 "
                f"(stopped 13:04 run + 14:30 run on top of it, D2/D4): {n} files, {b / 1e9:.2f} GB")
        with (F2 / 'deletions.log').open('a') as f:
            f.write(line + '\n')
        ev(line)


def _term(signum, frame):
    for p in CUR:
        kill_all(p)
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGHUP, _term)
    t0 = time.mktime((2026, 11, 23, 14, 30, 48, 0, 0, -1))           # A3: 20 h cap from the first F4 scoring start
    head = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'rev-parse', 'HEAD'], capture_output=True,
                          text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'status', '--porcelain', '--untracked-files=no'],
                           capture_output=True, text=True).stdout.strip()
    a3_start()
    ev(f'F4 A3 SCORING START W={W} ManiPhysicsBench={head} tracked_changes={"none" if not dirty else dirty[:200]}')
    rcs = {}
    for arm in ARMS:
        rcs[arm] = run(arm, t0)
        if rcs[arm] == 0:
            done_arm(arm)
        if rcs[arm] in ('cap', 'halted', 'not_started'):
            break                                                    # F4: 'skipped_disk' goes on to the next arm
    ev(f'F4 A3 SCORING END rcs={rcs} wall_s={round(time.time() - t0)}')
