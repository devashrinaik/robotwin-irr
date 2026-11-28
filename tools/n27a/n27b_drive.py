"""N27-B driver: restart N27-A lighter, ONE AT A TIME (tools/n27a/launch2.py copied, not edited, and adapted).
  Never more than one policy server and one worker of ours on the whole machine; never both cards at once.
  Order (N27-B 3b; Part 0, Part 3 and Part 4 are FINISHED and are not rerun):
    1. Part 2 Block I   GPU 0, port 7895, tools/n27a/n27b_runner.py --block I   (cap 3 h, clock in used_I.json)
    2. Part 1 cells B, C GPU 1, port 7893, tools/n26g/n26g_runner.py UNEDITED, one invocation per seed
       (cap: N26-G's 3 h on card 1 = 3 h - used_g1.json (read only) - used_P1.json)
    3. Part 2 Block II  GPU 1, port 7896, tools/n27a/n27b_runner.py --block II  (cap 2 h, used_II.json)
  Each phase ends with its table (if the table script exists) and a DONE_<phase>.json; a rerun skips DONE phases.
  Part 1 resume / durability (runner unedited): per seed and arm, 'ok' = a row in some w*.jsonl of the stage (NUL
  tolerant) and every file of that arm and seed exists and loads; arms not ok anywhere run together in the first stage
  (B_Egg_m4, B_Egg_m4_redo, _redo2, ...) where none of them has any file, so old files are never overwritten. Each
  invocation uses a fresh worker log w<100+seed>.jsonl (child = 100+seed, nw = child+1, the seed repeated nw times:
  seeds[child::nw] = [seed]; the runner's own means), so no row is ever appended after a NUL tail. After each
  invocation every new file of the stage is fsync'ed.
  Every process: nice 19, ionice -c 3, 2 threads (OMP / MKL / OPENBLAS / NUMEXPR; server also XLA CPU eigen off,
  intra_op 2, TF intra/inter 2); after each launch the ps line of every process of ours is logged and nice 19 checked,
  a process tree not at nice 19 is stopped and reported. Black box (tools/n27a/blackbox.py) starts first and watches
  this pid. Guards as N27-A: MemAvailable >= 16 GB, /ssd_4TB >= 20 GB, /hdd_10tb >= 40 GB, own server <= 10024 MiB.
  usage: source tools/n27a/env.sh; setsid nice -n 19 ionice -c 3 python3 tools/n27a/n27b_drive.py"""
import json, os, signal, socket, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
H = Path('/hdd_10tb/devashri/mpb_n27a')
HG = Path('/hdd_10tb/devashri/mpb_n26g')
L = H / 'launch_n27b'
NEED_MIB = 8794
GATE_MIB = NEED_MIB + 2048
SRV_KILL = 10024
MEM_MIN_GB, SSD_MIN_GB, HDD_MIN_GB = 16, 20, 40
CKPT = ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')
PY = str(MPB / 'envs/libero/bin/python')
ENVK = ('HF_HOME', 'HF_HUB_CACHE', 'TRANSFORMERS_CACHE', 'XDG_CACHE_HOME', 'TMPDIR', 'CUDA_CACHE_PATH', 'MPB_RUNTIME_ROOT')
NICE = ['nice', '-n', '19', 'ionice', '-c', '3']
THREADS = {'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'OPENBLAS_NUM_THREADS': '2', 'NUMEXPR_NUM_THREADS': '2'}
SRV_THREADS = {**THREADS, 'TF_NUM_INTRAOP_THREADS': '2', 'TF_NUM_INTEROP_THREADS': '2',
               'XLA_FLAGS': '--xla_gpu_deterministic_ops=true --xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=2'}
FPDIR = MPB / 'results/f2/full/forkpoints'
P1_CELLS = [('B', 'B_Egg_m4', 4.0, ['LAD4', 'OFF2', 'OFF3', 'OFF20']), ('C', 'C_Egg_m6', 6.0, ['LAD4', 'OFF2'])]
P1_FILES = ['egg/e_seed{s:03d}.npz', 'queries/q_seed{s:03d}.json', 'queries/q_seed{s:03d}.npz', 'sense/x_seed{s:03d}.npz',
            'steps/s_seed{s:03d}.npz', 'sub/c_seed{s:03d}.npz', 'traj/env01_ep{s:04d}_traj.json', 'traj/env01_ep{s:04d}_traj.npz']
P1_LAD = ['tp/tp_seed{s:03d}.json', 'tp/tp_seed{s:03d}.npz']
PHASES = [dict(name='I', card=0, port=7895, kind='n27b', cap=3 * 3600, used=H / 'used_I.json', table='tools/n27a/table2b.py'),
          dict(name='P1', card=1, port=7893, kind='n26g', cap=3 * 3600, used=H / 'used_P1.json', table='tools/n27a/n26g_table_b.py'),
          dict(name='II', card=1, port=7896, kind='n27b', cap=2 * 3600, used=H / 'used_II.json', table='tools/n27a/table2b.py')]


def durable_write(p, text):
    tmp = p.with_name(p.name + '.tmp')
    with open(tmp, 'w') as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)
    fd = os.open(str(p.parent), os.O_RDONLY); os.fsync(fd); os.close(fd)


def ev(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    for p, pre in ((L / 'launch.log', ''), (H / 'launch.log', '[N27B] ')):
        with p.open('a') as f:
            f.write(pre + line + '\n'); f.flush(); os.fsync(f.fileno())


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
    """(pid, ppid, nice, cmdline) of every process of ours."""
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


def job_procs_alive():
    """policy servers / runners of ours that this driver did not start (one-at-a-time check)."""
    mine = set()
    for s in STATE['started']:
        mine |= set(tree(s.pid))
    return [(q, c) for q, _, _, c in procs() if q not in mine and
            any(k in c for k in ('serve_policy', 'n26g_runner.py', 'n27a_runner.py', 'n27b_runner.py', 'launch2.py',
                                 'tools/n26g/launch.py', 'p4_lm.py', 'p3_placement.py'))]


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
    """log ps of every process of ours; True iff every process in p's tree is at nice 19."""
    time.sleep(3)
    P = procs()
    t = tree(p.pid, P)
    r = subprocess.run(['ps', '-o', 'pid,ni,cls,nlwp,pcpu,rss,cmd', '-u', str(os.getuid())], capture_output=True, text=True).stdout
    keep = [l for l in r.splitlines() if l.lstrip().startswith('PID') or any(k in l for k in
            ('serve_policy', 'runner.py', 'n27b_drive', 'blackbox.py'))]
    ev(f'{what} ps after launch:\n    ' + '\n    '.join(x[:260] for x in keep))
    # the tree's own processes (nice and ionice wrappers exec, so the leaf carries the command)
    bad = [(q, n, c[:120]) for q, _, n, c in P if q in t and n != 19]
    if bad:
        ev(f'{what} NOT AT NICE 19: {bad} -> stopping it'); return False
    ev(f'{what} nice 19 confirmed on {len(t)} process(es): {t}')
    return True


STATE = dict(started=[])


def base_env():
    b = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    b['HF_HUB_OFFLINE'] = '1'
    return b


def start_server(ph, tpl, base):
    srv = tpl['server']
    g = ph['card']
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'XLA_PYTHON_CLIENT_PREALLOCATE': 'false', 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55',
            **SRV_THREADS, 'MPB_RUNTIME_ROOT': str(H / f'runtime/server_n27b_{ph["name"]}')}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'):
        senv.pop(k, None)
    assert all(senv[k].startswith('/hdd_10tb/devashri/') for k in ENVK)
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820' and scmd[5] == '--policy.config=pi05_libero'
    cfg, cdir = CKPT
    scmd[1], scmd[3] = str(MPB / 'tools/n26f/serve_policy_seeded.py'), str(ph['port'])
    scmd[5], scmd[6] = f'--policy.config={cfg}', f'--policy.dir={cdir}'
    scmd = NICE + scmd
    ev(f'{ph["name"]} START server gpu={g} port={ph["port"]} cmd={scmd}')
    sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(L / f'server_{ph["name"]}.log').open('a'),
                          stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    STATE['started'].append(sp)
    if not check_nice(sp, f'{ph["name"]} server'):
        stop([sp]); return None
    ts = time.time()
    while True:
        with socket.socket() as s:
            s.settimeout(1)
            if s.connect_ex(('127.0.0.1', ph['port'])) == 0:
                break
        if sp.poll() is not None:
            ev(f'{ph["name"]} FAILED server rc={sp.returncode}'); return None
        if time.time() - ts > 900:
            ev(f'{ph["name"]} server not serving after 900 s'); stop([sp]); return None
        time.sleep(5)
    ev(f'{ph["name"]} SERVING after {time.time() - ts:.0f} s pid={sp.pid}')
    return sp


def run_worker(ph, cmd, jenv, cwd, logf, sp, used, cap, cap_base=0.0):
    """start one worker, watch it; returns (why_stopped or None, rc)."""
    kid = subprocess.Popen(NICE + cmd, cwd=cwd, env=jenv, stdout=open(logf, 'a'), stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, start_new_session=True)
    STATE['started'].append(kid)
    ev(f'{ph["name"]} worker pid={kid.pid} cmd={NICE + cmd}')
    if not check_nice(kid, f'{ph["name"]} worker'):
        stop([kid]); return 'worker not at nice 19', None
    last = time.time(); peak = 0
    while kid.poll() is None:
        _, per = gpu_state()
        s_m = sum(per.get(p, 0) for p in tree(sp.pid)); peak = max(peak, s_m)
        now = time.time(); used['s'] += now - last; last = now
        durable_write(ph['used'], json.dumps(dict(s=used['s'])))
        why = None
        if cap_base + used['s'] >= cap: why = f'GPU cap {cap / 3600:g} h (part incomplete)'
        elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
        elif ssd_gb() < SSD_MIN_GB: why = '/ssd_4TB free < 20 GB'
        elif hdd_gb() < HDD_MIN_GB: why = '/hdd_10tb free < 40 GB'
        elif s_m > SRV_KILL: why = f'own server {s_m} MiB'
        elif sp.poll() is not None: why = f'server exited rc={sp.returncode}'
        if why:
            ev(f'{ph["name"]} STOP: {why}'); stop([kid]); ev(f'{ph["name"]} worker stopped rc={kid.returncode}')
            return why, kid.returncode
        time.sleep(10)
    now = time.time(); used['s'] += now - last
    durable_write(ph['used'], json.dumps(dict(s=used['s'])))
    ev(f'{ph["name"]} worker done rc={kid.returncode} peak_server_MiB={peak} used_h={used["s"] / 3600:.3f}')
    return (None if kid.returncode == 0 else f'worker rc={kid.returncode}'), kid.returncode


# ---------- Part 1 (N26-G) bookkeeping ----------
def p1_rows(stage):
    out = set()
    for f in sorted((HG / stage).glob('w*.jsonl')):
        for l in f.read_bytes().replace(b'\0', b'').decode(errors='replace').splitlines():
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode':
                out.add((r.get('arm'), r['seed']))
    return out


def p1_files(stage, arm, s):
    pats = P1_FILES + (P1_LAD if arm.startswith('LAD') else [])
    return [HG / stage / arm / p.format(s=s) for p in pats]


def loads(p):
    import numpy as np
    try:
        if p.stat().st_size == 0:
            return False
        if p.suffix == '.npz':
            with np.load(p, allow_pickle=True) as z:
                for k in z.files:
                    z[k]
        elif p.suffix == '.json':
            json.loads(p.read_text())
        return True
    except Exception:
        return False


def p1_state(stage, arm, s, rowsets):
    fs = p1_files(stage, arm, s)
    have = [p for p in fs if p.exists()]
    row = (arm, s) in rowsets.setdefault(stage, p1_rows(stage))
    if row and len(have) == len(fs) and all(loads(p) for p in fs):
        return 'ok'
    return 'clean' if not row and not have else 'bad'


def fsync_new(root, since):
    n = 0
    dirs = set()
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                if os.lstat(p).st_mtime >= since - 2:
                    fd = os.open(p, os.O_RDONLY); os.fsync(fd); os.close(fd); n += 1; dirs.add(dp)
            except OSError:
                pass
    for d in dirs:
        try:
            fd = os.open(d, os.O_RDONLY); os.fsync(fd); os.close(fd)
        except OSError:
            pass
    return n


def phase(ph, tpl, base):
    name, g = ph['name'], ph['card']
    done = H / f'DONE_N27B_{name}.json'
    if done.exists():
        ev(f'{name} already DONE ({done.read_text().strip()}); skipped'); return
    used = dict(s=json.loads(ph['used'].read_text())['s'] if ph['used'].exists() else 0.0)
    cap_base = json.loads((HG / 'used_g1.json').read_text())['s'] if name == 'P1' else 0.0
    if cap_base + used['s'] >= ph['cap']:
        durable_write(done, json.dumps(dict(status='cap', used_s=used['s'], cap_base_s=cap_base))); ev(f'{name} at cap before start'); return
    while True:
        other = job_procs_alive()
        cards, per = gpu_state()
        free = cards[g][1] - cards[g][0]
        ok = not other and free >= GATE_MIB and mem_gb() >= MEM_MIN_GB and ssd_gb() >= SSD_MIN_GB and hdd_gb() >= HDD_MIN_GB
        ev(f'{name} preflight card={g} free={free} gate={GATE_MIB} mem={mem_gb():.0f}GB ssd={ssd_gb():.0f}GB hdd={hdd_gb():.0f}GB '
           f'load1={os.getloadavg()[0]:.1f} other_job_procs={other[:3]} -> {"GO" if ok else "WAIT"}')
        if ok:
            break
        time.sleep(60)
    job = tpl['jobs'][0]
    sp = None
    status = 'error'
    try:
        sp = start_server(ph, tpl, base)
        if sp is None:
            return
        if ph['kind'] == 'n27b':
            jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                    'MPB_RUNTIME_ROOT': str(H / name / 'generated/Egg'), **THREADS}
            assert all(jenv[k].startswith('/hdd_10tb/devashri/') for k in ENVK)
            why, rc = run_worker(ph, [PY, str(MPB / 'tools/n27a/n27b_runner.py'), '--block', name, '--port', str(ph['port'])],
                                 jenv, job['cwd'], H / name / 'w1.log', sp, used, ph['cap'])
            status = 'complete' if why is None else ('cap' if why.startswith('GPU cap') else 'error')
            ev(f'{name} phase end: {status} ({why})')
        else:
            status = 'complete'
            for cell, stage0, mass, arms in P1_CELLS:
                stages = [stage0] + [stage0 + '_redo' + ('' if i == 1 else str(i)) for i in range(1, 6)]
                for s in range(50):
                    rs = {}
                    need = [a for a in arms if not any(p1_state(st, a, s, rs) == 'ok' for st in stages)]
                    if not need:
                        continue
                    tgt = next(st for st in stages if all(p1_state(st, a, s, rs) == 'clean' for a in need))
                    if not (FPDIR / f'fp_seed{s:03d}.pkl').exists():
                        ev(f'P1 {cell} seed {s}: no fork point; skipped'); continue
                    child = 100 + s
                    jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                            'MPB_RUNTIME_ROOT': str(HG / tgt / 'generated/Egg'), **THREADS}
                    assert all(jenv[k].startswith('/hdd_10tb/devashri/') for k in ENVK)
                    (HG / tgt).mkdir(parents=True, exist_ok=True)
                    cmd = [PY, str(MPB / 'tools/n26g/n26g_runner.py'), '--child', str(child), '--nw', str(child + 1),
                           '--stage', tgt, '--arms', ','.join(need), '--task', 'Egg', '--mode', f'fp:{FPDIR}',
                           '--seeds', ','.join([str(s)] * (child + 1)), '--port', str(ph['port']), '--mass', str(mass)]
                    ev(f'P1 cell {cell} seed {s}: arms {need} -> stage {tgt}' + (' (REDO: this seed has files that do not load '
                       'or files without a row in the earlier stage)' if tgt != stage0 else ''))
                    t0 = time.time()
                    why, rc = run_worker(ph, cmd, jenv, job['cwd'], HG / tgt / f'w{child}.log', sp, used, ph['cap'], cap_base)
                    n = fsync_new(HG / tgt, t0)
                    ev(f'P1 cell {cell} seed {s}: fsynced {n} files')
                    if why:
                        status = 'cap' if why.startswith('GPU cap') else 'error'
                        break
                if status != 'complete':
                    break
            ev(f'P1 phase end: {status}')
    finally:
        stop([sp])
        ev(f'{name} server stopped')
    if status in ('complete', 'cap'):
        tb = MPB / ph['table']
        if tb.exists():
            q = subprocess.run(NICE + [PY, str(tb)] + ([name] if ph['kind'] == 'n27b' else []), capture_output=True, text=True,
                               cwd=str(MPB), env={**base, **THREADS})
            ev(f'{name} TABLE rc={q.returncode} {q.stdout.strip()[-300:]} {q.stderr.strip()[-600:]}')
        else:
            ev(f'{name} TABLE script {ph["table"]} not present; table to be written by hand')
        durable_write(done, json.dumps(dict(status=status, used_s=used['s'], cap_base_s=cap_base, at=time.strftime('%F %T'))))


def main():
    L.mkdir(parents=True, exist_ok=True)
    bad = [k for k in ENVK if not os.environ.get(k, '').startswith('/hdd_10tb/devashri/')]
    if bad or os.environ.get('HF_HUB_OFFLINE') != '1' or 'HF_TOKEN' in os.environ or 'HF_TOKEN_PATH' in os.environ:
        ev(f'N27B NOT STARTED: env check failed {bad} (source tools/n27a/env.sh first)'); return 2
    if os.getpriority(os.PRIO_PROCESS, 0) != 19:
        ev('N27B NOT STARTED: driver not at nice 19'); return 2
    base = base_env()
    bb = subprocess.Popen(NICE + [sys.executable, str(MPB / 'tools/n27a/blackbox.py'), '--watch', str(os.getpid())],
                          stdout=(L / 'blackbox.out').open('a'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                          start_new_session=True, env={**base, **THREADS})
    STATE['started'].append(bb)
    ev(f'N27B driver pid={os.getpid()} black box pid={bb.pid}')
    check_nice(bb, 'black box')
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    for ph in PHASES:
        try:
            phase(ph, tpl, base)
        except Exception as ex:
            import traceback
            ev(f'{ph["name"]} DRIVER ERROR {ex!r} {traceback.format_exc()[-800:]}')
    ev('N27B driver END')
    return 0


def _term(signum, frame):
    raise SystemExit(128 + signum)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term)
    try:
        sys.exit(main())
    finally:
        stop([p for p in STATE['started'] if p is not None and 'blackbox' not in ' '.join(map(str, p.args))])
