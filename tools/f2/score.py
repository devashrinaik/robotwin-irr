"""JOB F2 Stage 4: the F1 / 3-4 Nov scoring command, unchanged except --output, on the six arms in the job's order.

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

F2 = MPB / 'results/f2'
LOG = F2 / 'score_events.log'
W = 16
KEEP, HI, LO = 4, 40, 30
CAP_S = 12 * 3600
ARMS = ['HOLD', 'FC3W', 'W40', 'REC', 'REC-b', 'FC3']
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


def run(arm, t_start):
    src = F2 / 'full' / arm / 'traj'
    out = F2 / 'assessment' / arm
    cmd = (cr.FEM + 'unset HF_TOKEN HF_TOKEN_PATH; export HF_HUB_OFFLINE=1; '
           f'exec python -m maniphysics.evaluation.batch {src} --runtime runtime/fem.json --output {out} --workers {W}')
    r = res()
    if r['mem_gb'] < 16 or r['disk_gb'] < 25 or time.time() - t_start > CAP_S:
        ev(f'{arm} NOT STARTED {r}'); return 'not_started'
    proc = cr.bash(cmd, (F2 / f'score_{arm}.log').open('a'), nice=True)
    CUR[:] = [proc]
    ev(f'START {arm} pid={proc.pid} workers={W} n_traj={len(list(src.glob("*_traj.npz")))} {r} cmd: {cmd}')
    low, stopped, last, t_arm = False, [], 0, time.time()
    while proc.poll() is None:
        r = res()
        if time.time() - last > 600:
            ev(f'tick {arm} {r} stopped={len(stopped)} done={len(list(out.glob("episode_*.json")))}'); last = time.time()
        if r['mem_gb'] < 16 or r['disk_gb'] < 25:
            ev(f'HALT {arm}: {r}'); kill_all(proc); return 'halted'
        if time.time() - t_start > CAP_S:
            ev(f'CAP {arm}: 12 h wall reached'); kill_all(proc); return 'cap'
        if not low and (r['load1'] > HI or r['mem_gb'] < 24):
            stopped = stop_extra(proc); sig(stopped, signal.SIGSTOP); low = True
            ev(f'THROTTLE {arm}: {r}; stopped {len(stopped)} workers')
        elif low and r['load1'] < LO and r['mem_gb'] >= 32:
            sig(stopped, signal.SIGCONT); ev(f'UNTHROTTLE {arm}: {r}; resumed {len(stopped)}'); low, stopped = False, []
        time.sleep(5)
    CUR[:] = []
    ev(f'{arm} rc={proc.returncode} arm_wall_s={round(time.time() - t_arm)} total_wall_s={round(time.time() - t_start)}')
    return proc.returncode


def _term(signum, frame):
    for p in CUR:
        kill_all(p)
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGHUP, _term)
    t0 = time.time()
    head = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'rev-parse', 'HEAD'], capture_output=True,
                          text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(MPB / 'ManiPhysicsBench'), 'status', '--porcelain', '--untracked-files=no'],
                           capture_output=True, text=True).stdout.strip()
    ev(f'F2 STAGE4 START W={W} ManiPhysicsBench={head} tracked_changes={"none" if not dirty else dirty[:200]}')
    rcs = {}
    for arm in ARMS:
        rcs[arm] = run(arm, t0)
        if rcs[arm] in ('cap', 'halted', 'not_started'):
            break
    ev(f'F2 STAGE4 END rcs={rcs} wall_s={round(time.time() - t0)}')
