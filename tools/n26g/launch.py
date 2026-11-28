"""N26-G launcher for pi05_libero on one card = tools/n26f/launch5b.py copied (not edited) and adapted.
  g1 (GPU 1, port 7893) / g0 (GPU 0, port 7894). CARD TRIGGER: starts only when N26-F's block C has finished on that card:
     no process 'tools/n26f/launch5b.py <part>' alive AND results/n26f/<part>/launch.log has a ' <part> END ' line after its
     last ' <part> START server' line. Then the GPU gate: free memory >= measured need (8794 MiB, N26-F peak server+worker)
     + 2048 MiB; polled every 60 s until met (no longer wait for other users).
  Cells (claimed by atomic mkdir under /hdd_10tb/devashri/mpb_n26g/claims/<cell>, so the two cards never run the same
     cell), in the order ID, A, B, C, D, E (ID = identity check of the saved arms on 5 seeds, 20 episodes):
     one worker per card, one launch per cell (cell E: one launch per object, same card), arms interleaved per seed
     (tools/n26g/n26g_runner.py --mass K). GPU cap 3 h per card (this card's worker seconds; at the cap the worker is
     stopped, its cell is incomplete and RELEASED: the other card may resume it once
     (finished episodes kept; never both cards at once), no new cell starts on this card). Tables (tools/n26g/table.py) after every cell.
  Guards: MemAvailable >= 16 GB, /ssd_4TB free >= 20 GB, /hdd_10tb free >= 40 GB, own server <= 10024 MiB, server alive.
  Every process: nice 19, ionice -c 3, 2 threads, HF_HUB_OFFLINE=1, HF_TOKEN/HF_TOKEN_PATH unset, every cache variable on
  /hdd_10tb (tools/n26g/env.sh). Kills only the process groups it started.
  usage: source tools/n26g/env.sh; python3 tools/n26g/launch.py g1|g0 [--dry]"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
H = Path('/hdd_10tb/devashri/mpb_n26g')
RES = MPB / 'results/n26g'
PORT = {'g1': 7893, 'g0': 7894}
CARD = {'g1': 1, 'g0': 0}
NEED_MIB = 8794
GATE_MIB = NEED_MIB + 2048
SRV_KILL = 10024
MEM_MIN_GB, SSD_MIN_GB, HDD_MIN_GB = 16, 20, 40
CAP = 3 * 3600
NW = 1
CKPT = ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')
FPE = 'fp:' + str(MPB / 'results/f2/full/forkpoints')
FPF = lambda f: 'fp:' + str(MPB / f'results/m25c/p1_{f}/forkpoints')
FPN = lambda f: 'fp:' + str(MPB / f'results/n26c/p1_{f}/forkpoints')
S50, S5 = list(range(50)), list(range(5))
CELLS = [
    ('ID', [('ID_Egg_m1', 'Egg', FPE, S5, 'OFF3,LAD2,OFF2', 1.0), ('ID_Egg_m6', 'Egg', FPE, S5, 'OFF20', 6.0)]),
    ('A', [('A_Strawberry', 'Strawberry', FPN('Strawberry'), S50, 'LAD4', 1.0)]),
    ('B', [('B_Egg_m4', 'Egg', FPE, S50, 'LAD4,OFF2,OFF3,OFF20', 4.0)]),
    ('C', [('C_Egg_m6', 'Egg', FPE, S50, 'LAD4,OFF2', 6.0)]),
    ('D', [('D_Egg_m1', 'Egg', FPE, list(range(100)), 'LAD4', 1.0)]),
    ('E', [('E_Potato', 'Potato', FPF('Potato'), S50, 'LAD4', 1.0),
           ('E_CherryTomatoW30L40', 'CherryTomatoW30L40', FPF('CherryTomatoW30L40'), S50, 'LAD4', 1.0),
           ('E_Walnut', 'Walnut', FPF('Walnut'), list(range(10, 50)), 'LAD4', 1.0)]),
]
PY = str(MPB / 'envs/libero/bin/python')
ENVK = ('HF_HOME', 'HF_HUB_CACHE', 'TRANSFORMERS_CACHE', 'XDG_CACHE_HOME', 'TMPDIR', 'CUDA_CACHE_PATH', 'MPB_RUNTIME_ROOT')


def mem_gb():
    return int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 2**20
def ssd_gb():
    return shutil.disk_usage('/ssd_4TB').free / 2**30
def hdd_gb():
    return shutil.disk_usage('/hdd_10tb').free / 2**30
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


def launch5b_alive(part):
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                a = (p / 'cmdline').read_bytes().split(b'\0')
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            a = [x.decode(errors='replace') for x in a if x]
            if any(x.endswith('tools/n26f/launch5b.py') for x in a) and part in a:
                return int(p.name)
    return None


def blockc_ended(part):
    f = MPB / f'results/n26f/{part}/launch.log'
    if not f.exists():
        return False, 'no log'
    L = f.read_text(errors='replace').splitlines()
    s = max((i for i, l in enumerate(L) if f' {part} START server' in l), default=-1)
    e = max((i for i, l in enumerate(L) if f' {part} END ' in l), default=-1)
    return (s >= 0 and e > s), (L[e] if e >= 0 else 'no END')


def table(ev, tag):
    q = subprocess.run([PY, '-B', str(MPB / 'tools/n26g/table.py')], capture_output=True, text=True,
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, cwd=str(MPB))
    ev(f'{tag} TABLE rc={q.returncode} {q.stdout.strip()[-300:]} {q.stderr.strip()[-400:]}')


def claim(cell):
    (H / 'claims').mkdir(parents=True, exist_ok=True)
    try:
        (H / 'claims' / cell).mkdir(); return True
    except FileExistsError:
        return False


def main(part, dry):
    root = H / part; root.mkdir(parents=True, exist_ok=True)

    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        for p in (root / 'launch.log', H / 'launch.log'):
            with p.open('a') as f: f.write((f'[{part}] ' if p == H / 'launch.log' else '') + line + '\n')
    bad = [k for k in ENVK if not os.environ.get(k, '').startswith('/hdd_10tb/devashri/')]
    if bad or os.environ.get('HF_HUB_OFFLINE') != '1' or 'HF_TOKEN' in os.environ or 'HF_TOKEN_PATH' in os.environ:
        ev(f'{part} NOT STARTED: env check failed {bad} (source tools/n26g/env.sh first)'); return 2
    g = CARD[part]
    ev(f'{part} WAIT for N26-F block C to finish on GPU {g} (launch5b {part} exited and END after the last START server)')
    while True:
        pid = launch5b_alive(part); ended, why = blockc_ended(part)
        if pid is None and ended:
            break
        if dry:
            ev(f'{part} DRY trigger state: launch5b pid={pid} ended={ended} last={why[:120]}'); return 0
        time.sleep(60)
    ev(f'{part} TRIGGER: launch5b {part} not running; {why[:200]}')
    while True:
        cards, _ = gpu_state()
        free = cards[g][1] - cards[g][0]
        ok = free >= GATE_MIB and mem_gb() >= MEM_MIN_GB and ssd_gb() >= SSD_MIN_GB and hdd_gb() >= HDD_MIN_GB
        ev(f'{part} preflight card={g} free={free} gate={GATE_MIB} mem={mem_gb():.0f}GB ssd={ssd_gb():.0f}GB hdd={hdd_gb():.0f}GB '
           f'load1={os.getloadavg()[0]:.1f} -> {"GO" if ok else "WAIT"}')
        if ok: break
        time.sleep(60)
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    base = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    base['HF_HUB_OFFLINE'] = '1'
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'XLA_PYTHON_CLIENT_PREALLOCATE': 'false', 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55',
            'XLA_FLAGS': '--xla_gpu_deterministic_ops=true', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2',
            'MPB_RUNTIME_ROOT': str(H / f'runtime/server_{part}')}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): senv.pop(k, None)
    assert all(senv[k].startswith('/hdd_10tb/devashri/') for k in ENVK), {k: senv[k] for k in ENVK}
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820' and scmd[5] == '--policy.config=pi05_libero'
    cfg, cdir = CKPT
    scmd[1], scmd[3] = str(MPB / 'tools/n26f/serve_policy_seeded.py'), str(PORT[part])
    scmd[5], scmd[6] = f'--policy.config={cfg}', f'--policy.dir={cdir}'
    scmd = ['nice', '-n', '19', 'ionice', '-c', '3'] + scmd
    t0 = time.time()
    state = dict(sp=None, kids=[], peak=0, peak_all=0, used=0.0)
    uf = H / f'used_{part}.json'
    if uf.exists():
        state['used'] = json.loads(uf.read_text())['s']

    def start_server():
        ev(f'{part} START server gpu={g} port={PORT[part]} cmd={scmd}')
        sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(root / 'server.log').open('a'),
                              stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        ts = time.time()
        while True:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex(('127.0.0.1', PORT[part])) == 0: break
            if sp.poll() is not None:
                ev(f'{part} FAILED server rc={sp.returncode}'); return None
            if time.time() - ts > 900:
                ev(f'{part} server not serving after 900 s'); stop([sp]); return None
            time.sleep(5)
        ev(f'{part} SERVING after {time.time() - ts:.0f} s pid={sp.pid}')
        return sp

    def run_stage(item):
        stage, task, mode, seeds, arms, x = item
        sroot = H / stage; sroot.mkdir(parents=True, exist_ok=True)
        jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                'MPB_RUNTIME_ROOT': str(sroot / f'generated/{task}'), 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2'}
        for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): jenv.pop(k, None)
        assert all(jenv[k].startswith('/hdd_10tb/devashri/') for k in ENVK), {k: jenv[k] for k in ENVK}
        cmd = ['nice', '-n', '19', 'ionice', '-c', '3', PY, str(MPB / 'tools/n26g/n26g_runner.py'), '--child', '0', '--nw', str(NW),
               '--stage', stage, '--arms', arms, '--task', task, '--mode', mode, '--seeds', ','.join(map(str, seeds)),
               '--port', str(PORT[part]), '--mass', str(x)]
        kid = subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(sroot / 'w0.log').open('a'),
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        state['kids'] = [kid]
        ev(f'{stage} worker 0 pid={kid.pid} task={task} seeds={seeds[0]}-{seeds[-1]} ({len(seeds)}) arms={arms} mass={x} cmd={cmd}')
        ts = last = time.time()
        while kid.poll() is None:
            _, per = gpu_state()
            sp = state['sp']
            s_m = sum(per.get(p, 0) for p in tree(sp.pid)); state['peak'] = max(state['peak'], s_m)
            ours = sum(per.get(p, 0) for q in (sp, kid) for p in tree(q.pid)); state['peak_all'] = max(state['peak_all'], ours)
            now = time.time()
            state['used'] += now - last; last = now
            tmp = H / f'used_{part}.json.tmp'; tmp.write_text(json.dumps(dict(s=state['used']))); tmp.replace(uf)
            why = None
            if state['used'] >= CAP: why = 'GPU cap 3 h on this card (cell incomplete)'
            elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
            elif ssd_gb() < SSD_MIN_GB: why = '/ssd_4TB free < 20 GB'
            elif hdd_gb() < HDD_MIN_GB: why = '/hdd_10tb free < 40 GB'
            elif s_m > SRV_KILL: why = f'own server {s_m} MiB'
            elif sp.poll() is not None: why = f'server exited rc={sp.returncode}'
            if why:
                ev(f'{stage} STOP: {why}'); stop([kid])
                ev(f'{stage} worker stopped rc={kid.returncode}')
                return why
            time.sleep(10)
        ev(f'{stage} worker done rc={kid.returncode} wall_s={time.time() - ts:.0f} peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')
        with (sroot / 'DONE').open('a') as f:
            f.write(json.dumps(dict(seeds=[seeds[0], seeds[-1]], arms=arms, rc=kid.returncode, wall_s=round(time.time() - ts), card=g)) + '\n')
        return None
    result = 0
    try:
        state['sp'] = start_server()
        if state['sp'] is None:
            return 1
        while True:
            if state['used'] >= CAP:
                ev(f'{part} GPU cap reached on this card ({state["used"] / 3600:.2f} h); no new cell'); result = 3; break
            item = next((c for c in CELLS if not (H / 'claims' / c[0]).exists()
                         or ((H / 'claims' / c[0] / 'RELEASED').exists() and not (H / 'claims' / c[0] / 'TAKEN').exists())), None)
            if item is None:
                ev(f'{part} no cell left'); break
            if (H / 'claims' / item[0] / 'RELEASED').exists():           # stopped on the other card (its cap): resume here
                try:
                    (H / 'claims' / item[0] / 'TAKEN').mkdir()
                except FileExistsError:
                    continue
                ev(f'{part} TAKE OVER cell {item[0]} (released by the other card; finished episodes are kept, the rest run here)')
            elif not claim(item[0]):
                continue
            ev(f'{part} CLAIM cell {item[0]} (this card used {state["used"] / 3600:.2f} h)')
            why = None
            for st in item[1]:
                why = run_stage(st)
                if why:
                    break
            if not why:
                (H / 'claims' / item[0] / 'COMPLETE').write_text(time.strftime('%Y-%m-%d %H:%M:%S'))
            else:
                (H / 'claims' / item[0] / f'RELEASED_{part}').write_text(why)
                if not (H / 'claims' / item[0] / 'TAKEN').exists():
                    (H / 'claims' / item[0] / 'RELEASED').write_text(f'{part}: {why}')
            table(ev, part)
            if why:
                result = 3 if 'cap' in why else 1; break
        return result
    finally:
        stop(state['kids'] + [state['sp']])
        ev(f'{part} END wall_s={time.time() - t0:.0f} used_this_card_h={state["used"] / 3600:.3f} '
           f'peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')
        table(ev, part)


def _term(signum, frame):
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    assert sys.argv[1] in ('g1', 'g0')
    sys.exit(main(sys.argv[1], '--dry' in sys.argv[2:]))
