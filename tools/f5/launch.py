"""JOB F5 launcher = tools/f4/launch.py copied; changes marked F5: port 7864, runner tools/f5/f5_runner.py,
root results/f5/<stage>, GPU budget 4 h from results/f5/gpu_t0 (F5 Amendment 1), disk floor 20 GB.
JOB F4 Step 3 launcher = tools/f2/launch.py copied; changes marked F4: GPU 0 only, port 7863, runner
tools/f4/f4_runner.py, root results/f4/<stage>, deadline = 3 h GPU from the first smoke launch (results/f4/gpu_t0).
Original F2 docstring follows.


usage: source env.sh; python3 tools/f2/launch.py smoke      (seeds 0,1,2;  NW 3)
       python3 tools/f2/launch.py full       (seeds 0..99;  NW 4)
Server: the 3 Nov launch template (results/census_mpb/pi05/run/Egg/launch.json) with serve_policy.py replaced by
tools/f2/serve_policy_seeded.py, port 7862, XLA_FLAGS=--xla_gpu_deterministic_ops=true. Offline: HF_HUB_OFFLINE=1,
HF_TOKEN / HF_TOKEN_PATH removed from the environment. Everything at nice 19, each in its own session.
Card: the one whose free memory fits NEED_MIB (server 9,000 + 2,000 per worker) + 2,048 MiB spare.
Guards (every 10 s), acting only on the process groups this launcher started:
  load1 > 40      -> SIGSTOP the workers;  SIGCONT when load1 < 30
  MemAvailable < 16 GB or /ssd_4TB free < 25 GB or our server > 10,024 MiB -> stop all, exit
  DEADLINE (stages 1-3: 7 h from NOTES.md creation, 2026-11-22 19:24 CST -> 2026-11-23 02:24 CST) -> stop all
Logs: results/f2/<stage>/{launch.log, server.log, w<k>.log}.
"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
PORT = 7864                                                     # F5
_T0 = MPB / 'results/f5/gpu_t0'                                 # F4: 3 h GPU budget from the first launch
if not _T0.exists():
    _T0.parent.mkdir(parents=True, exist_ok=True); _T0.write_text(str(time.time()))
def _used_gpu_h():                                       # F5 A3: the cap is GPU-hours USED (sum of our launches)
    import re
    return sum(float(m) for f in (MPB / 'results/f5').glob('*/launch.log')
               for m in re.findall(r' END wall_s=\d+ gpu_h=([0-9.]+)', f.read_text()))
DEADLINE = time.time() + 4 * 3600 - _used_gpu_h() * 3600   # F5 A3 (was wall clock from gpu_t0)
CFG = {'smoke': (list(range(3)), 3), 'smoke_pause': (list(range(3)), 3), 'full': (list(range(100)), 4),
       'smoke2': (list(range(3)), 3), 'smoke2_pause': (list(range(3)), 3),                       # F5 A2
       'smoke3': (list(range(3)), 3), 'smoke3_pause': (list(range(3)), 3),                       # F5 A3
       'full_pause': (list(range(100)), 4)}                     # F5
SRV_MIB, WRK_MIB, SPARE_MIB, SRV_KILL = 9000, 2000, 2048, 10024
LOAD_HI, LOAD_LO, MEM_MIN_GB, DISK_MIN_GB = float('inf'), 30.0, 16, 20   # D2: no load pause (it closes the websocket); user: finish first


def mem_gb():
    return int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 2**20


def disk_gb():
    return shutil.disk_usage('/ssd_4TB').free / 2**30


def gpu_state():
    q = subprocess.run(['nvidia-smi', '--query-gpu=index,memory.used,memory.total', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True).stdout.strip().splitlines()
    cards = {int(a): (int(b), int(c)) for a, b, c in (l.split(', ') for l in q)}
    apps = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                          capture_output=True, text=True).stdout.strip().splitlines()
    return cards, {int(a): int(b) for a, b in (l.split(', ') for l in apps if l)}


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


def sig(procs, s):
    for p in procs:
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, s)
            except ProcessLookupError:
                pass


def stop(procs):
    sig(procs, signal.SIGCONT)
    sig(procs, signal.SIGTERM)
    for p in procs:
        if p is not None:
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


def main(stage):
    seeds, nw = CFG[stage]
    root = MPB / 'results/f5' / stage                           # F5
    root.mkdir(parents=True, exist_ok=True)

    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        with (root / 'launch.log').open('a') as f:
            f.write(line + '\n')

    t0 = time.time()
    for k in ('OPENPI_DATA_HOME', 'XDG_CACHE_HOME', 'HF_HOME', 'TMPDIR', 'CUDA_CACHE_PATH'):   # set by env.sh
        if not os.environ.get(k, '').startswith('/ssd_4TB/'):
            ev(f'{stage} NOT STARTED: {k} not under /ssd_4TB (source env.sh first)'); return 2
    need = SRV_MIB + nw * WRK_MIB + SPARE_MIB
    cards, _ = gpu_state()
    fit = {i: tot - used for i, (used, tot) in cards.items() if i == 0 and tot - used >= need}   # F4: GPU 0 only
    ev(f'{stage} preflight cards(used,total)={cards} need={need} load1={os.getloadavg()[0]:.1f} '
       f'mem={mem_gb():.0f}GB disk={disk_gb():.0f}GB fit={fit} deadline={time.ctime(DEADLINE)}')
    if not fit or mem_gb() < MEM_MIN_GB or disk_gb() < DISK_MIN_GB or time.time() > DEADLINE:
        ev(f'{stage} NOT STARTED'); return 2
    g = max(fit, key=fit.get)
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    base = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    base['HF_HUB_OFFLINE'] = '1'
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55', 'XLA_FLAGS': '--xla_gpu_deterministic_ops=true'}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'):
        senv.pop(k, None)
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820'
    scmd[1], scmd[3] = str(MPB / 'tools/f2/serve_policy_seeded.py'), str(PORT)
    scmd = ['nice', '-n', '19'] + scmd
    jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'MPB_RUNTIME_ROOT': str(root / 'generated/Egg')}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'):
        jenv.pop(k, None)
    ev(f'{stage} START server gpu={g} port={PORT} cmd={scmd}')
    sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(root / 'server.log').open('a'),
                          stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    kids, rcs, paused = [], {}, False
    try:
        while True:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex(('127.0.0.1', PORT)) == 0:
                    break
            if sp.poll() is not None:
                ev(f'{stage} FAILED server rc={sp.returncode}'); return 1
            if time.time() > DEADLINE:
                ev(f'{stage} DEADLINE before serving'); return 1
            time.sleep(5)
        ev(f'{stage} SERVING after {time.time() - t0:.0f} s')
        sarg = ','.join(map(str, seeds))
        for k in range(nw):
            cmd = ['nice', '-n', '19', str(MPB / 'envs/libero/bin/python'), str(MPB / 'tools/f5/f5_runner.py'),
                   '--child', str(k), '--nw', str(nw), '--stage', stage, '--seeds', sarg, '--port', str(PORT)]
            kids.append(subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(root / f'w{k}.log').open('a'),
                                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True))
            ev(f'{stage} worker {k} pid={kids[-1].pid}')
        peak = 0
        while any(p.poll() is None for p in kids):
            _, per = gpu_state()
            s_m = sum(per.get(p, 0) for p in tree(sp.pid))
            peak = max(peak, s_m)
            l1 = os.getloadavg()[0]
            why = None
            if time.time() > DEADLINE:
                why = 'deadline (F5 4 h GPU cap)'
            elif mem_gb() < MEM_MIN_GB:
                why = 'MemAvailable < 16 GB'
            elif disk_gb() < DISK_MIN_GB:
                why = '/ssd_4TB free < 20 GB'
            elif s_m > SRV_KILL:
                why = f'own server {s_m} MiB'
            elif sp.poll() is not None:
                why = f'server exited rc={sp.returncode}'
            if why:
                ev(f'{stage} STOP: {why}'); stop(kids); return 1
            if not paused and l1 > LOAD_HI:
                sig(kids, signal.SIGSTOP); paused = True; ev(f'{stage} PAUSE workers load1={l1:.1f}')
            elif paused and l1 < LOAD_LO:
                sig(kids, signal.SIGCONT); paused = False; ev(f'{stage} RESUME workers load1={l1:.1f}')
            time.sleep(10)
        rcs = {k: p.returncode for k, p in enumerate(kids)}
        ev(f'{stage} workers done rcs={rcs} wall_s={time.time() - t0:.0f} peak_server_MiB={peak}')
        return 0 if all(v == 0 for v in rcs.values()) else 1
    finally:
        stop(kids + [sp])
        ev(f'{stage} END wall_s={time.time() - t0:.0f} gpu_h={(time.time() - t0) / 3600:.3f} (one card)')


def _term(signum, frame):              # D3: SIGTERM/SIGHUP -> SystemExit, so main()'s finally stops our groups
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGHUP, _term)
    sys.exit(main(sys.argv[1]))
