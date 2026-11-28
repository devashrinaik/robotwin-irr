"""JOB F1 Part 1: the 3-4 Nov REC scoring command, unchanged except --output, on W40 then ESC.

cmd (src/pocg2_a3_score.py:73-75): python -m maniphysics.evaluation.batch <traj> --runtime runtime/fem.json
     --output <out> --workers W, cwd ManiPhysicsBench, env.sh + fem conda env, nice 19 (census_run.bash, unchanged).
Guard (every 5 s): load1 > 40 or MemAvailable < 24 GB -> SIGSTOP all pool workers but 4; resume when load1 < 30 and
MemAvailable >= 32 GB. MemAvailable < 16 GB or /ssd_4TB free < 25 GB -> SIGTERM the scorer's process group (its own session, started here).
Wall cap: 6 h from the start of W40; at the cap the running scorer is stopped.
Log: results/f1/score_events.log. Signals go only to processes this launcher started (the scorer, its pool workers and their solver subtrees).
"""
import os, shutil, signal, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import census_run as cr  # noqa: E402  (unchanged; only bash() and FEM are used)

F1 = MPB / 'results/f1'
LOG = F1 / 'score_events.log'
W = int(sys.argv[1]) if len(sys.argv) > 1 else 16
KEEP, HI, LO = 4, 40, 30
CAP_S = 6 * 3600
JOBS = [('W40', MPB / 'results/pocg2/a3/batch/W40/traj'), ('ESC', MPB / 'results/pocg2/a3/batch/ESC/traj')]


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
    """Pool workers beyond KEEP, each with its whole subtree (the ccx/febio solver it runs)."""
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


def run(cand, src, t_start):
    out = F1 / 'assessment' / cand
    cmd = (cr.FEM + 'unset HF_TOKEN HF_TOKEN_PATH; export HF_HUB_OFFLINE=1; '
           f'exec python -m maniphysics.evaluation.batch {src} --runtime runtime/fem.json --output {out} --workers {W}')
    r = res()
    if r['mem_gb'] < 16 or r['disk_gb'] < 25:
        ev(f'{cand} NOT STARTED {r}'); return 'not_started'
    proc = cr.bash(cmd, (F1 / f'score_{cand}.log').open('a'), nice=True)
    ev(f'START {cand} pid={proc.pid} workers={W} {r} cmd: {cmd}')
    low, stopped, last = False, [], 0
    while proc.poll() is None:
        r = res()
        if time.time() - last > 600:
            ev(f'tick {cand} {r} stopped={len(stopped)}'); last = time.time()
        if r['mem_gb'] < 16 or r['disk_gb'] < 25:
            ev(f'HALT {cand}: {r}'); kill_all(proc); return 'halted'
        if time.time() - t_start > CAP_S:
            ev(f'CAP {cand}: 6 h wall reached'); kill_all(proc); return 'cap'
        if not low and (r['load1'] > HI or r['mem_gb'] < 24):
            stopped = stop_extra(proc); sig(stopped, signal.SIGSTOP); low = True
            ev(f'THROTTLE {cand}: {r}; stopped {len(stopped)} workers')
        elif low and r['load1'] < LO and r['mem_gb'] >= 32:
            sig(stopped, signal.SIGCONT); ev(f'UNTHROTTLE {cand}: {r}; resumed {len(stopped)}'); low, stopped = False, []
        time.sleep(5)
    ev(f'{cand} rc={proc.returncode} wall_s={round(time.time() - t_start)}')
    return proc.returncode


if __name__ == '__main__':
    t0 = time.time()
    ev(f'F1 PART1 START W={W}')
    rcs = {}
    for cand, src in JOBS:
        rcs[cand] = run(cand, src, t0)
        if rcs[cand] in ('cap', 'halted', 'not_started'):
            break
    ev(f'F1 PART1 END rcs={rcs} wall_s={round(time.time() - t0)}')
