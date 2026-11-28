"""JOB F1 Part 3: 12-episode pilot through the POC-G2 A3 runner (src/pocg2_a3.py), code unchanged.

Only module globals are set (results/f1/NOTES.md, Part 3 deviations):
  pocg2_a3.OUT -> results/f1/pilot/run<N>; pocg2_run.EV -> results/f1/pilot/events.log; BATCH_SEEDS -> [0, 1, 2];
  PORT -> 7861. Episodes run through the unchanged pocg2_a3.child(worker 0, nw 1, 'batch', ['REC', 'W40']).
Driver: one policy server (launch template of 3 Nov, results/census_mpb/pi05/run/Egg/launch.json) and one simulator
worker, on the card whose free memory fits NEED_MIB + 2,048 MiB. Run 1, then run 2, sequential, same server.
Limits:
  45 min wall from driver start;
  our server above 10,024 MiB or our client above 7,024 MiB (declared 9,000 / 6,000 + 1 GiB) -> stop;
  MemAvailable < 16 GB -> stop.
A stop sends SIGTERM to the process groups this driver started, and only those.
usage: source env.sh; python tools/f1/pilot.py            (driver, system python ok)
       envs/libero/bin/python tools/f1/pilot.py --child N  (started by the driver)
"""
import json, os, signal, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
F1P = MPB / 'results/f1/pilot'
PORT, SEEDS, CANDS = 7861, [0, 1, 2], ['REC', 'W40']
NEED_MIB, SPARE_MIB = 9000 + 6000, 2048
CAP_S, SRV_KILL, CLI_KILL = 45 * 60, 9000 + 1024, 6000 + 1024


def ev(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with (F1P / 'driver.log').open('a') as f:
        f.write(line + '\n')


def child(run):
    sys.path.insert(0, str(MPB / 'src'))
    import pocg2_run as p2
    import pocg2_a3 as a3
    p2.EV = F1P / 'events.log'
    a3.OUT = F1P / f'run{run}'
    a3.BATCH_SEEDS = list(SEEDS)
    a3.PORT = p2.PORT = PORT
    (a3.OUT / 'batch').mkdir(parents=True, exist_ok=True)
    return a3.child(0, 1, 'batch', list(CANDS))


def gpu_state():
    q = subprocess.run(['nvidia-smi', '--query-gpu=index,memory.used,memory.total', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True).stdout.strip().splitlines()
    cards = {int(a): (int(b), int(c)) for a, b, c in (l.split(', ') for l in q)}
    apps = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                          capture_output=True, text=True).stdout.strip().splitlines()
    per_pid = {int(a): int(b) for a, b in (l.split(', ') for l in apps if l)}
    return cards, per_pid


def tree(pid):
    out = [pid]
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                if int((p / 'stat').read_text().rsplit(')', 1)[1].split()[1]) == pid:
                    out += tree(int(p.name))
            except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
                pass
    return out


def stop(procs):
    for p in procs:
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    for p in procs:
        if p is not None:
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)


def mem_gb():
    return int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 2**20


def driver():
    F1P.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    cards, _ = gpu_state()
    fit = {i: tot - used for i, (used, tot) in cards.items() if tot - used >= NEED_MIB + SPARE_MIB}
    ev(f'PILOT preflight cards(used,total)={cards} load1={os.getloadavg()[0]:.1f} mem={mem_gb():.0f}GB fit={fit}')
    if not fit:
        ev('PILOT NOT STARTED: no card fits server + worker with 2 GB to spare'); return 2
    g = max(fit, key=fit.get)
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    base = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    base['HF_HUB_OFFLINE'] = '1'
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55'}
    scmd = [str(x) if str(x) != '7820' else str(PORT) for x in srv['command']]
    jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'MPB_RUNTIME_ROOT': str(F1P / 'generated/Egg')}
    ev(f'PILOT START server gpu={g} port={PORT} cmd={scmd}')
    sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(F1P / 'server.log').open('a'),
                          stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    kid, rcs = None, {}
    try:
        import socket
        while True:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex(('127.0.0.1', PORT)) == 0:
                    break
            if sp.poll() is not None:
                ev(f'PILOT FAILED server rc={sp.returncode}'); return 1
            if time.time() - t0 > CAP_S:
                ev('PILOT CAP before serving'); return 1
            time.sleep(5)
        ev(f'PILOT SERVING after {time.time() - t0:.0f} s')
        for run in (1, 2):
            kid = subprocess.Popen([str(MPB / 'envs/libero/bin/python'), __file__, '--child', str(run)],
                                   cwd=job['cwd'], env=jenv, stdout=(F1P / f'run{run}.log').open('a'),
                                   stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            ev(f'PILOT run{run} child pid={kid.pid}')
            peak = [0, 0]
            while kid.poll() is None:
                _, per = gpu_state()
                s_m = sum(per.get(p, 0) for p in tree(sp.pid))
                c_m = sum(per.get(p, 0) for p in tree(kid.pid))
                peak = [max(peak[0], s_m), max(peak[1], c_m)]
                why = None
                if time.time() - t0 > CAP_S:
                    why = '45 min cap'
                elif s_m > SRV_KILL or c_m > CLI_KILL:
                    why = f'own memory server {s_m} / client {c_m} MiB'
                elif mem_gb() < 16:
                    why = 'MemAvailable < 16 GB'
                if why:
                    ev(f'PILOT STOP run{run}: {why}'); stop([kid]); rcs[run] = why; return 1
                time.sleep(10)
            rcs[run] = kid.returncode
            ev(f'PILOT run{run} rc={kid.returncode} wall_s={time.time() - t0:.0f} peak_gpu_MiB server={peak[0]} client={peak[1]}')
        return 0 if all(v == 0 for v in rcs.values()) else 1
    finally:
        stop([kid, sp])
        ev(f'PILOT END rcs={rcs} wall_s={time.time() - t0:.0f}')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--child':
        sys.exit(child(int(sys.argv[2])))
    sys.exit(driver())
