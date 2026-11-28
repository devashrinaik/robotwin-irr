"""N27-F driver = tools/n27a/n27b_drive.py adapted (copied functions; the original is not edited).
  ONE card: GPU 1 only (GPU 0 is never named in any CUDA_VISIBLE_DEVICES / MUJOCO_EGL_DEVICE_ID). One policy server and
  one worker of ours on the whole machine, at any time.
  Order: black box first (tools/n27f/blackbox.py, watches this pid); server (pi05_libero, port 7897, GPU 1);
    CHK  = W at x 6, 3.0 N, seeds 0-4, then tools/n27f/check.py (vs saved N26-D x 6 OFF3, every traj and steps array).
           Not passed -> no cell runs (driver ends, table written).
    c1..c8 in the brief's order (tools/n27f/n27f_runner.py --block cN); after EVERY cell tools/n27f/table.py rewrites
           results/n27f/PART1.md; a complete cell gets DONE_<cell>.json and is skipped on a rerun.
  Card time: the server's lifetime on GPU 1 (start of the server to its stop, incl. the check and the tables), summed over
    restarts in /hdd_10tb/devashri/mpb_n27f/used.json; cap 3 h. At the cap: the worker is stopped, the table is written from
    what exists, and the missing seeds are listed in it.
  A cell whose worker ends rc 0 but is incomplete (an episode error) is run again (resume skips what counts) at most twice;
    still incomplete -> the driver stops there (no cell is skipped to save time; FLAG conservative).
  Every process: nice 19, ionice -c 3, 2 threads (server also XLA CPU eigen off, intra_op 2, TF 2). After each launch the
  ps line (pid, ni, cls, nlwp, pcpu, rss, cmd) of our processes is logged and nice 19 checked on the whole tree; a tree not
  at nice 19 is stopped and the driver ends. Guards: MemAvailable >= 16 GB, /ssd_4TB >= 20 GB, /hdd_10tb >= 40 GB,
  own server <= 10024 MiB. Kill: only process groups this driver started (by their pid).
  usage: source tools/n27f/env.sh; setsid nice -n 19 ionice -c 3 python3 tools/n27f/n27f_drive.py"""
import json, os, signal, socket, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
H = Path('/hdd_10tb/devashri/mpb_n27f')
L = H / 'launch_n27f'
CARD, PORT = 1, 7897
NEED_MIB = 8794
GATE_MIB = NEED_MIB + 2048
SRV_KILL = 10024
CAP_S = 3 * 3600
MEM_MIN_GB, SSD_MIN_GB, HDD_MIN_GB = 16, 20, 40
CKPT = ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')
PY = str(MPB / 'envs/libero/bin/python')
ENVK = ('HF_HOME', 'HF_HUB_CACHE', 'TRANSFORMERS_CACHE', 'XDG_CACHE_HOME', 'TMPDIR', 'CUDA_CACHE_PATH', 'MPB_RUNTIME_ROOT',
        'TRITON_CACHE_DIR', 'TORCHINDUCTOR_CACHE_DIR', 'WARP_CACHE_PATH', 'PYTORCH_KERNEL_CACHE_PATH', 'PIP_CACHE_DIR',
        'UV_CACHE_DIR', 'CONDA_PKGS_DIRS')
NICE = ['nice', '-n', '19', 'ionice', '-c', '3']
THREADS = {'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'OPENBLAS_NUM_THREADS': '2', 'NUMEXPR_NUM_THREADS': '2'}
SRV_THREADS = {**THREADS, 'TF_NUM_INTRAOP_THREADS': '2', 'TF_NUM_INTEROP_THREADS': '2',
               'XLA_FLAGS': '--xla_gpu_deterministic_ops=true --xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=2'}
CELLS = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8']
JOBK = ('serve_policy', 'n26g_runner.py', 'n27a_runner.py', 'n27b_runner.py', 'n27f_runner.py', 'launch2.py', 'n27b_drive.py',
        'tools/n26g/launch.py', 'p4_lm.py', 'p3_placement.py')


def durable_write(p, text):
    tmp = p.with_name(p.name + '.tmp')
    with open(tmp, 'w') as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)
    fd = os.open(str(p.parent), os.O_RDONLY); os.fsync(fd); os.close(fd)


def ev(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with (L / 'launch.log').open('a') as f:
        f.write(line + '\n'); f.flush(); os.fsync(f.fileno())


def mem_gb():
    return int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 1e6
def ssd_gb():
    s = os.statvfs('/ssd_4TB'); return s.f_bavail * s.f_frsize / 1e9
def hdd_gb():
    s = os.statvfs('/hdd_10tb'); return s.f_bavail * s.f_frsize / 1e9


def gpu_state():
    q = subprocess.run(['nvidia-smi', '--query-gpu=index,memory.used,memory.total', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True).stdout.strip().splitlines()
    cards = {int(a): (int(b), int(c)) for a, b, c in (l.split(', ') for l in q)}
    p = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True).stdout.strip().splitlines()
    per = {}
    for l in p:
        if l.strip():
            a, b = l.split(', '); per[int(a)] = int(b)
    return cards, per


def procs():
    me, out = os.getuid(), []
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                if p.stat().st_uid != me:
                    continue
                st = (p / 'stat').read_text().rsplit(')', 1)[1].split()
                cmd = ' '.join(x.decode(errors='replace') for x in (p / 'cmdline').read_bytes().split(b'\0') if x)
                out.append((int(p.name), int(st[1]), int(st[16]), cmd))
            except (OSError, IndexError, ValueError):
                pass
    return out


def tree(pid, P=None):
    P = P if P is not None else procs()
    out = [pid]
    for _ in range(6):
        for q, pp, _, _ in P:
            if pp in out and q not in out:
                out.append(q)
    return out


STATE = dict(started=[])


def job_procs_alive():
    mine = {os.getpid()}
    for s in STATE['started']:
        mine |= set(tree(s.pid))
    return [(q, c[:120]) for q, _, _, c in procs() if q not in mine and any(k in c for k in JOBK)]


def stop(ps):
    for p in ps:
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)                     # its own session = the process group we started
            except ProcessLookupError:
                pass
    t = time.time()
    while time.time() - t < 20 and any(p is not None and p.poll() is None for p in ps):
        time.sleep(1)
    for p in ps:
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def check_nice(p, what):
    time.sleep(3)
    P = procs()
    t = tree(p.pid, P)
    r = subprocess.run(['ps', '-o', 'pid,ni,cls,nlwp,pcpu,rss,cmd', '-u', str(os.getuid())], capture_output=True, text=True).stdout
    keep = [l for l in r.splitlines() if l.lstrip().startswith('PID') or any(k in l for k in
            ('serve_policy', 'runner.py', 'n27f_drive', 'blackbox.py', 'check.py', 'table.py'))]
    ev(f'{what} ps after launch:\n    ' + '\n    '.join(x[:260] for x in keep))
    bad = [(q, n, c[:120]) for q, _, n, c in P if q in t and n != 19]
    if bad:
        ev(f'{what} NOT AT NICE 19: {bad} -> stopping it'); return False
    ev(f'{what} nice 19 confirmed on {len(t)} process(es): {t}')
    return True


class Clock:
    """card time = server lifetime, summed over restarts (used.json, durable)."""
    def __init__(self):
        self.s = json.loads((H / 'used.json').read_text())['s'] if (H / 'used.json').exists() else 0.0
        self.last = None

    def start(self):
        self.last = time.time()

    def tick(self):
        if self.last is not None:
            now = time.time(); self.s += now - self.last; self.last = now
            durable_write(H / 'used.json', json.dumps(dict(s=self.s)))
        return self.s

    def stop(self):
        self.tick(); self.last = None


def base_env():
    b = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    b['HF_HUB_OFFLINE'] = '1'
    return b


def start_server(tpl, base, clock):
    srv = tpl['server']
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(CARD), 'MUJOCO_EGL_DEVICE_ID': str(CARD),
            'XLA_PYTHON_CLIENT_PREALLOCATE': 'false', 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55',
            **SRV_THREADS, 'MPB_RUNTIME_ROOT': str(H / 'runtime/server')}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'):
        senv.pop(k, None)
    assert all(senv[k].startswith('/hdd_10tb/devashri/') for k in ENVK)
    assert senv['CUDA_VISIBLE_DEVICES'] == '1' and senv['HF_HUB_OFFLINE'] == '1'
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820' and scmd[5] == '--policy.config=pi05_libero'
    cfg, cdir = CKPT
    scmd[1], scmd[3] = str(MPB / 'tools/n26f/serve_policy_seeded.py'), str(PORT)
    scmd[5], scmd[6] = f'--policy.config={cfg}', f'--policy.dir={cdir}'
    scmd = NICE + scmd
    ev(f'START server gpu={CARD} port={PORT} cmd={scmd}')
    sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(L / 'server.log').open('a'),
                          stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    STATE['started'].append(sp); clock.start()
    if not check_nice(sp, 'server'):
        stop([sp]); clock.stop(); return None
    ts = time.time()
    while True:
        with socket.socket() as s:
            s.settimeout(1)
            if s.connect_ex(('127.0.0.1', PORT)) == 0:
                break
        if sp.poll() is not None:
            ev(f'FAILED server rc={sp.returncode}'); clock.stop(); return None
        if time.time() - ts > 900:
            ev('server not serving after 900 s'); stop([sp]); clock.stop(); return None
        clock.tick(); time.sleep(5)
    ev(f'SERVING after {time.time() - ts:.0f} s pid={sp.pid}')
    return sp


def run_cpu(what, cmd, base, clock):
    """CPU step (check / table) at nice 19, 2 threads; returns rc."""
    p = subprocess.Popen(NICE + cmd, cwd=str(MPB), env={**base, **THREADS}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, stdin=subprocess.DEVNULL, start_new_session=True)
    STATE['started'].append(p)
    out, _ = p.communicate()
    clock.tick()
    ev(f'{what} rc={p.returncode} {out.strip()[-700:]}')
    return p.returncode


def run_worker(name, jenv, cwd, sp, clock):
    cmd = [PY, str(MPB / 'tools/n27f/n27f_runner.py'), '--block', name, '--port', str(PORT)]
    (H / name).mkdir(parents=True, exist_ok=True)
    kid = subprocess.Popen(NICE + cmd, cwd=cwd, env=jenv, stdout=open(H / name / 'w1.log', 'a'), stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, start_new_session=True)
    STATE['started'].append(kid)
    ev(f'{name} worker pid={kid.pid} cmd={NICE + cmd}')
    if not check_nice(kid, f'{name} worker'):
        stop([kid]); return 'worker not at nice 19'
    peak = 0
    while kid.poll() is None:
        _, per = gpu_state()
        s_m = sum(per.get(p, 0) for p in tree(sp.pid)); peak = max(peak, s_m)
        used = clock.tick()
        why = None
        if used >= CAP_S: why = 'GPU cap 3 h (cell incomplete)'
        elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
        elif ssd_gb() < SSD_MIN_GB: why = '/ssd_4TB free < 20 GB'
        elif hdd_gb() < HDD_MIN_GB: why = '/hdd_10tb free < 40 GB'
        elif s_m > SRV_KILL: why = f'own server {s_m} MiB'
        elif sp.poll() is not None: why = f'server exited rc={sp.returncode}'
        if why:
            ev(f'{name} STOP: {why}'); stop([kid]); ev(f'{name} worker stopped rc={kid.returncode}')
            return why
        time.sleep(10)
    clock.tick()
    ev(f'{name} worker done rc={kid.returncode} peak_server_MiB={peak} used_h={clock.s / 3600:.3f}')
    return None if kid.returncode == 0 else f'worker rc={kid.returncode}'


def complete(name, k, n):
    """same rule as the runner / table: a row and nine files that load, for every seed."""
    q = subprocess.run(NICE + [PY, '-I', '-c', (
        'import sys; sys.path.insert(0, "/ssd_4TB/devashri/mpb/tools/n27f"); import table as T; '
        f'E = T.cell_eps("{name}", {k}); print(sum(s in E for s in range({n})))')],
        capture_output=True, text=True, cwd=str(MPB), env={**base_env(), **THREADS})
    try:
        return int(q.stdout.strip().splitlines()[-1]) == n
    except (ValueError, IndexError):
        ev(f'{name} completeness check failed: {q.stderr.strip()[-300:]}'); return False


def main():
    L.mkdir(parents=True, exist_ok=True)
    bad = [k for k in ENVK if not os.environ.get(k, '').startswith('/hdd_10tb/devashri/')]
    if bad or os.environ.get('HF_HUB_OFFLINE') != '1' or 'HF_TOKEN' in os.environ or 'HF_TOKEN_PATH' in os.environ:
        print(f'N27F NOT STARTED: env check failed {bad} (source tools/n27f/env.sh first)'); return 2
    if os.getpriority(os.PRIO_PROCESS, 0) != 19:
        print('N27F NOT STARTED: driver not at nice 19'); return 2
    base = base_env()
    bb = subprocess.Popen(NICE + [sys.executable, str(MPB / 'tools/n27f/blackbox.py'), '--watch', str(os.getpid())],
                          stdout=(L / 'blackbox.out').open('a'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                          start_new_session=True, env={**base, **THREADS})
    STATE['started'].append(bb)
    ev(f'N27F driver pid={os.getpid()} black box pid={bb.pid}')
    if not check_nice(bb, 'black box'):
        stop([bb]); return 2
    clock = Clock()
    if clock.s >= CAP_S:
        ev(f'at cap before start (used {clock.s / 3600:.3f} h)'); run_cpu('TABLE', [PY, '-I', 'tools/n27f/table.py'], base, clock); return 0
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    job = tpl['jobs'][0]
    while True:
        other = job_procs_alive()
        cards, _ = gpu_state()
        free = cards[CARD][1] - cards[CARD][0]
        ok = not other and free >= GATE_MIB and mem_gb() >= MEM_MIN_GB and ssd_gb() >= SSD_MIN_GB and hdd_gb() >= HDD_MIN_GB
        ev(f'preflight card={CARD} free={free} gate={GATE_MIB} mem={mem_gb():.0f}GB ssd={ssd_gb():.0f}GB hdd={hdd_gb():.0f}GB '
           f'load1={os.getloadavg()[0]:.1f} other_job_procs={other[:3]} used_h={clock.s / 3600:.3f} -> {"GO" if ok else "WAIT"}')
        if ok:
            break
        time.sleep(60)
    sp = None
    try:
        sp = start_server(tpl, base, clock)
        if sp is None:
            return 1

        def jenv(name):
            e = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(CARD), 'MUJOCO_EGL_DEVICE_ID': str(CARD),
                 'MPB_RUNTIME_ROOT': str(H / name / 'generated/Egg'), **THREADS}
            assert all(e[k].startswith('/hdd_10tb/devashri/') for k in ENVK) and e['CUDA_VISIBLE_DEVICES'] == '1'
            return e
        # ---- check
        chk = H / 'DONE_CHK.json'
        if chk.exists():
            ev(f'CHK already done ({chk.read_text().strip()})')
            if not json.loads(chk.read_text())['passed']:
                ev('CHK had FAILED -> no cell runs'); return 1
        else:
            why = run_worker('CHK', jenv('CHK'), job['cwd'], sp, clock)
            if why:
                ev(f'CHK worker ended: {why} -> no cell runs'); return 1
            rc = run_cpu('CHECK', [PY, '-I', 'tools/n27f/check.py'], base, clock)
            durable_write(chk, json.dumps(dict(passed=rc == 0, at=time.strftime('%F %T'))))
            if rc != 0:
                ev('CHECK FAILED -> no cell runs'); run_cpu('TABLE', [PY, '-I', 'tools/n27f/table.py'], base, clock); return 1
        run_cpu('TABLE', [PY, '-I', 'tools/n27f/table.py'], base, clock)
        # ---- cells
        K = dict(c1=6.0, c2=6.0, c3=4.0, c4=4.0, c5=4.0, c6=8.0, c7=8.0, c8=8.0)
        for name in CELLS:
            done = H / f'DONE_{name}.json'
            if done.exists():
                ev(f'{name} already DONE; skipped'); continue
            for attempt in range(3):
                why = run_worker(name, jenv(name), job['cwd'], sp, clock)
                full = complete(name, K[name], 50)
                ev(f'{name} attempt {attempt}: worker {why or "ok"}; complete={full}')
                if full or why:
                    break
            run_cpu('TABLE', [PY, '-I', 'tools/n27f/table.py'], base, clock)
            if full:
                durable_write(done, json.dumps(dict(status='complete', used_s=clock.s, at=time.strftime('%F %T'))))
                continue
            ev(f'{name} NOT complete ({why or "incomplete after 3 runs"}) -> driver stops here; missing seeds listed in PART1.md')
            return 1
        ev('all cells done')
        return 0
    finally:
        stop([sp])
        clock.stop()
        ev(f'server stopped; card time used {clock.s / 3600:.3f} h')
        ev('N27F driver END')


def _term(signum, frame):
    raise SystemExit(128 + signum)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term)
    try:
        sys.exit(main())
    finally:
        stop([p for p in STATE['started'] if p is not None and 'blackbox' not in ' '.join(map(str, p.args))])
