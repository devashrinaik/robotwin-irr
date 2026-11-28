"""N25-C launcher (tools/f5/launch.py copied and adapted; F5's file is not edited).
One seeded policy server (tools/f2/serve_policy_seeded.py, F5 settings: XLA_PYTHON_CLIENT_PREALLOCATE=false,
XLA_PYTHON_CLIENT_MEM_FRACTION=0.55, deterministic XLA ops, offline) + 4 simulator workers (tools/n25c/n25c_runner.py)
on ONE card, everything at nice 19, each in its own session. Jobs of a part run one after another under the same server.
  p1  : Part 1, Egg, seeds 0..99, arms FC3, FC3S.
  p4  : Part 4, PaperCup, Yakult, PortionCup in turn, seeds 0..49 (REC = PARENT, then FC3).
Card: the one with more free memory. Gate (brief): free >= 8,682 + 2,048 MiB at launch; else retry every 10 min until
the part's wall limit (3 h from the first try). Guards every 10 s, acting only on process groups this launcher started:
  our server > 10,024 MiB, /ssd_4TB free < 20 GB, MemAvailable < 16 GB, server exit -> stop all.
  rollout cap 2 h from SERVING -> stop all, mark partial.
Every child's exit code is checked and logged. Log: results/n25c/<part>/launch.log
usage: source env.sh; python3 tools/n25c/launch.py p1|p4"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
PORT = 7865
GATE_MIB = 8682 + 2048
SRV_KILL, MEM_MIN_GB, DISK_MIN_GB = 10024, 16, 20
CAP_S, PART_S, RETRY_S = 2 * 3600, 3 * 3600, 600
JOBS = {'p1': [('p1', 'Egg', list(range(100)))],
        'p4': [(f'p4_{t}', t, list(range(50))) for t in ('PaperCup', 'Yakult', 'PortionCup')]}
NW = 4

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
            try: os.killpg(p.pid, s)
            except ProcessLookupError: pass
def stop(procs):
    sig(procs, signal.SIGCONT); sig(procs, signal.SIGTERM)
    for p in procs:
        if p is not None:
            try: p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                try: os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError: pass

def main(part):
    root = MPB / 'results/n25c' / part; root.mkdir(parents=True, exist_ok=True)
    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        with (root / 'launch.log').open('a') as f: f.write(line + '\n')
    for k in ('OPENPI_DATA_HOME', 'XDG_CACHE_HOME', 'HF_HOME', 'TMPDIR', 'CUDA_CACHE_PATH'):
        if not os.environ.get(k, '').startswith('/ssd_4TB/'):
            ev(f'{part} NOT STARTED: {k} not under /ssd_4TB (source env.sh first)'); return 2
    t_first = time.time()
    while True:
        cards, _ = gpu_state()
        free = {i: tot - used for i, (used, tot) in cards.items()}
        g = max(free, key=free.get)
        ok = free[g] >= GATE_MIB and mem_gb() >= MEM_MIN_GB and disk_gb() >= DISK_MIN_GB
        ev(f'{part} preflight cards(used,total)={cards} free={free} gate={GATE_MIB} pick={g} mem={mem_gb():.0f}GB '
           f'disk={disk_gb():.0f}GB load1={os.getloadavg()[0]:.1f} -> {"GO" if ok else "WAIT"}')
        if ok: break
        if time.time() + RETRY_S > t_first + PART_S:
            ev(f'{part} NOT STARTED: gate not met within the part limit'); return 2
        time.sleep(RETRY_S)
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    base = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    base['HF_HUB_OFFLINE'] = '1'
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'XLA_PYTHON_CLIENT_PREALLOCATE': 'false', 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55',
            'XLA_FLAGS': '--xla_gpu_deterministic_ops=true'}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): senv.pop(k, None)
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820'
    scmd[1], scmd[3] = str(MPB / 'tools/f2/serve_policy_seeded.py'), str(PORT)
    scmd = ['nice', '-n', '19'] + scmd
    t0 = time.time()
    ev(f'{part} START server gpu={g} port={PORT} cmd={scmd}')
    sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(root / 'server.log').open('a'),
                          stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    kids, peak, peak_all, result = [], 0, 0, 0
    try:
        while True:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex(('127.0.0.1', PORT)) == 0: break
            if sp.poll() is not None:
                ev(f'{part} FAILED server rc={sp.returncode}'); return 1
            if time.time() - t0 > 900:
                ev(f'{part} server not serving after 900 s'); return 1
            time.sleep(5)
        t_srv = time.time(); deadline = t_srv + CAP_S
        ev(f'{part} SERVING after {t_srv - t0:.0f} s; rollout cap at {time.ctime(deadline)}')
        for stage, task, seeds in JOBS[part]:
            sroot = MPB / 'results/n25c' / stage; sroot.mkdir(parents=True, exist_ok=True)
            jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                    'MPB_RUNTIME_ROOT': str(sroot / f'generated/{task}')}
            for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): jenv.pop(k, None)
            kids = []
            ts = time.time()
            for k in range(NW):
                cmd = ['nice', '-n', '19', str(MPB / 'envs/libero/bin/python'), str(MPB / 'tools/n25c/n25c_runner.py'),
                       '--child', str(k), '--nw', str(NW), '--stage', stage, '--seeds', ','.join(map(str, seeds)),
                       '--port', str(PORT), '--task', task]
                kids.append(subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(sroot / f'w{k}.log').open('a'),
                                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True))
                ev(f'{stage} worker {k} pid={kids[-1].pid} task={task}')
            while any(p.poll() is None for p in kids):
                _, per = gpu_state()
                s_m = sum(per.get(p, 0) for p in tree(sp.pid)); peak = max(peak, s_m)
                ours = sum(per.get(p, 0) for q in [sp] + kids for p in tree(q.pid)); peak_all = max(peak_all, ours)
                why = None
                if time.time() > deadline: why = 'rollout cap 2 h (partial)'
                elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
                elif disk_gb() < DISK_MIN_GB: why = '/ssd_4TB free < 20 GB'
                elif s_m > SRV_KILL: why = f'own server {s_m} MiB'
                elif sp.poll() is not None: why = f'server exited rc={sp.returncode}'
                if why:
                    ev(f'{stage} STOP: {why}'); stop(kids)
                    ev(f'{stage} workers stopped rcs={ {k: p.returncode for k, p in enumerate(kids)} }')
                    return 3 if why.startswith('rollout cap') else 1
                time.sleep(10)
            rcs = {k: p.returncode for k, p in enumerate(kids)}
            ev(f'{stage} workers done rcs={rcs} wall_s={time.time() - ts:.0f} peak_server_MiB={peak} peak_ours_MiB={peak_all}')
            if not all(v == 0 for v in rcs.values()):
                result = 1
            (sroot / 'DONE').write_text(json.dumps(dict(rcs=rcs, wall_s=round(time.time() - ts))))
        return result
    finally:
        stop(kids + [sp])
        ev(f'{part} END wall_s={time.time() - t0:.0f} gpu_h={(time.time() - t0) / 3600:.3f} (one card) '
           f'peak_server_MiB={peak} peak_ours_MiB={peak_all}')

def _term(signum, frame):
    raise SystemExit(f'signal {signum}')

if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    sys.exit(main(sys.argv[1]))
