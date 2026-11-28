"""N26-C launcher = tools/t25d/launch.py copied and adapted (T25-D's not edited); changes marked "N26-C:". Forms:
results/n26c/NOTES.md.
  p1: rerun check (T25-D's OFF3, Potato seeds 0-2, vs results/t25d/p1_Potato/OFF3, tools/m25c/same.py; recorded, not
      rerun), then Strawberry, Plum (REC first: fork points), PaperCup, Yakult, PortionCup (N25-C P4 fork points) seeds
      0-24 (OFF3, OFF20 interleaved), then 25-49. Port 7874; GPU cap 2.5 h from SERVING.
  p2: LAD2 on Egg 0-49, Potato + CherryTomatoW30L40 0-24, Egg 50-99, foods 25-49, Walnut 10-49. Port 7875; cap 1.5 h.
  Card: more free memory among cards with none of our servers (any live serve_policy_seeded.py of this user, and the
  card named in the other part's results/n26c/<part>/CARD while that part runs). After every finished stage:
  tools/n26c/p<k>_table.py -> results/n26c/PART<k>.md.
  One seeded policy server (tools/f2/serve_policy_seeded.py, F5 settings: XLA_PYTHON_CLIENT_PREALLOCATE=false,
  XLA_PYTHON_CLIENT_MEM_FRACTION=0.55, deterministic XLA ops, offline) + 4 simulator workers, everything nice 19, each in
  its own session. Gate: free >= 8,682 + 2,048 MiB (retried every 10 min, at most 6 h). Guards every 10 s, acting only on
  process groups this launcher started: own server > 10,024 MiB, /ssd_4TB free < 20 GB, MemAvailable < 16 GB, server
  exit -> stop all; rollout cap -> stop all, tables from complete seeds (partial). Every exit code checked and logged.
  usage: source env.sh; python3 tools/n26c/launch.py p1|p2"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
T = MPB / 'results/n26c'                                           # N26-C
PORT = {'p1': 7874, 'p2': 7875}                                    # N26-C
GATE_MIB = 8682 + 2048
SRV_KILL, MEM_MIN_GB, DISK_MIN_GB = 10024, 16, 20
CAPS = {'p1': 2.5 * 3600, 'p2': 1.5 * 3600}                        # N26-C: GPU caps 2.5 h / 1.5 h
PART_S, RETRY_S = 6 * 3600, 600
NW = 4
FPF = lambda f: 'fp:' + str(MPB / f'results/m25c/p1_{f}/forkpoints')
FPC = lambda f: 'fp:' + str(MPB / f'results/n25c/p4_{f}/forkpoints')
FPE = 'fp:' + str(MPB / 'results/f2/full/forkpoints')
H1, H2 = list(range(25)), list(range(25, 50))
P1 = ([(f'p1_{f}', f, 'parent', H, 'REC,OFF3,OFF20') if f in ('Strawberry', 'Plum') else (f'p1_{f}', f, FPC(f), H, 'OFF3,OFF20')
       for H in (H1, H2) for f in ('Strawberry', 'Plum', 'PaperCup', 'Yakult', 'PortionCup')])      # N26-C
P2 = ([('p2_Egg', 'Egg', FPE, list(range(50)), 'LAD2')] +
      [(f'p2_{f}', f, FPF(f), H1, 'LAD2') for f in ('Potato', 'CherryTomatoW30L40')] +
      [('p2_Egg', 'Egg', FPE, list(range(50, 100)), 'LAD2')] +
      [(f'p2_{f}', f, FPF(f), H2, 'LAD2') for f in ('Potato', 'CherryTomatoW30L40')] +
      [('p2_Walnut', 'Walnut', FPF('Walnut'), list(range(10, 50)), 'LAD2')])                       # N26-C
STAGES = {'p1': P1, 'p2': P2}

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

def our_server_cards():
    out = set()
    q = subprocess.run(['nvidia-smi', '--query-compute-apps=gpu_uuid,pid', '--format=csv,noheader'], capture_output=True, text=True).stdout
    u2i = {a.strip(): int(b) for b, a in (l.split(', ') for l in subprocess.run(['nvidia-smi', '--query-gpu=index,uuid', '--format=csv,noheader'],
                                                                                   capture_output=True, text=True).stdout.strip().splitlines())}
    for l in q.strip().splitlines():
        uuid, pid = [x.strip() for x in l.split(',')]
        try:
            st = os.stat(f'/proc/{pid}')
            cmd = Path(f'/proc/{pid}/cmdline').read_bytes().decode(errors='replace')
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if st.st_uid == os.getuid() and 'serve_policy_seeded.py' in cmd:
            out.add(u2i[uuid])
    for c in T.glob('p*/CARD'):                                        # N26-C: the other part's card (race at start)
        try:
            out.add(int(c.read_text().strip()))
        except ValueError:
            pass
    return out

def table(ev, part):                                                   # N26-C: PART<k>.md rewritten after every stage
    k = part[1]
    q = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-B', str(MPB / f'tools/n26c/p{k}_table.py')], capture_output=True, text=True,
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    if q.returncode == 0:
        tmp = T / f'PART{k}.md.tmp'; tmp.write_text(q.stdout); tmp.replace(T / f'PART{k}.md')
    ev(f'{part} TABLE rc={q.returncode} {q.stderr.strip()[-400:]}')

def main(part):
    root = T / part; root.mkdir(parents=True, exist_ok=True)
    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        with (root / 'launch.log').open('a') as f: f.write(line + '\n')
    for k in ('OPENPI_DATA_HOME', 'XDG_CACHE_HOME', 'HF_HOME', 'TMPDIR', 'CUDA_CACHE_PATH'):
        if not os.environ.get(k, '').startswith('/ssd_4TB/'):
            ev(f'{part} NOT STARTED: {k} not under /ssd_4TB (source env.sh first)'); return 2
    t_first = time.time()
    (root / 'CARD').unlink(missing_ok=True)
    while True:
        cards, _ = gpu_state()
        free = {i: tot - used for i, (used, tot) in cards.items()}
        taken = our_server_cards()
        cand = {i: f for i, f in free.items() if i not in taken}
        g = max(cand, key=cand.get) if cand else None
        ok = g is not None and free[g] >= GATE_MIB and mem_gb() >= MEM_MIN_GB and disk_gb() >= DISK_MIN_GB
        ev(f'{part} preflight cards(used,total)={cards} free={free} cards_with_our_server={taken} gate={GATE_MIB} pick={g} mem={mem_gb():.0f}GB '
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
    scmd[1], scmd[3] = str(MPB / 'tools/f2/serve_policy_seeded.py'), str(PORT[part])
    scmd = ['nice', '-n', '19'] + scmd
    t0 = time.time()
    (root / 'CARD').write_text(str(g))
    ev(f'{part} START server gpu={g} port={PORT[part]} cmd={scmd}')
    sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(root / 'server.log').open('a'),
                          stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    kids, peak, peak_all, result = [], 0, 0, 0
    try:
        while True:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex(('127.0.0.1', PORT[part])) == 0: break
            if sp.poll() is not None:
                ev(f'{part} FAILED server rc={sp.returncode}'); return 1
            if time.time() - t0 > 900:
                ev(f'{part} server not serving after 900 s'); return 1
            time.sleep(5)
        t_srv = time.time(); deadline = t_srv + CAPS[part]
        ev(f'{part} SERVING after {t_srv - t0:.0f} s; rollout cap at {time.ctime(deadline)}')
        todo = ([('chk_Potato', 'Potato', FPF('Potato'), [0, 1, 2], 'OFF3'), 'DECIDE'] if part == 'p1' else []) + STAGES[part]   # N26-C
        while todo:
            item = todo.pop(0)
            if item == 'DECIDE':                                          # N26-C: record the check; no rerun
                q = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-I', str(MPB / 'tools/m25c/same.py'),
                                    str(T / 'chk_Potato/OFF3'), str(MPB / 'results/t25d/p1_Potato/OFF3'), '0,1,2',
                                    str(T / 'chk_Potato_OFF3_same.csv')], capture_output=True, text=True)
                ev(f'p1 CHECK OFF3 Potato rc={q.returncode} {q.stdout.strip()[:600]} {q.stderr.strip()[-300:]}')
                ev(f'p1 DECISION OFF3 Potato: {"saved arms = rerun (3/3 identical)" if q.returncode == 0 else "RERUN DIFFERS: recorded (no rerun, FLAG)"}')
                continue
            stage, task, mode, seeds, arms = item
            sroot = T / stage; sroot.mkdir(parents=True, exist_ok=True)
            jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                    'MPB_RUNTIME_ROOT': str(sroot / f'generated/{task}')}
            for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): jenv.pop(k, None)
            kids = []
            ts = time.time()
            for k in range(NW):
                cmd = ['nice', '-n', '19', str(MPB / 'envs/libero/bin/python'), str(MPB / 'tools/n26c/n26c_runner.py'),   # N26-C
                       '--child', str(k), '--nw', str(NW), '--stage', stage, '--arms', arms, '--task', task, '--mode', mode,
                       '--seeds', ','.join(map(str, seeds)), '--port', str(PORT[part])]
                kids.append(subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(sroot / f'w{k}.log').open('a'),
                                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True))
                ev(f'{stage} worker {k} pid={kids[-1].pid} task={task} seeds={seeds[0]}-{seeds[-1]} arms={arms}')
            while any(p.poll() is None for p in kids):
                _, per = gpu_state()
                s_m = sum(per.get(p, 0) for p in tree(sp.pid)); peak = max(peak, s_m)
                ours = sum(per.get(p, 0) for q in [sp] + kids for p in tree(q.pid)); peak_all = max(peak_all, ours)
                why = None
                if time.time() > deadline: why = f'rollout cap {CAPS[part] / 3600:g} h (partial)'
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
            with (sroot / 'DONE').open('a') as f:
                f.write(json.dumps(dict(seeds=[seeds[0], seeds[-1]], arms=arms, rcs=rcs, wall_s=round(time.time() - ts))) + '\n')
            if stage != 'chk_Potato':
                table(ev, part)                                           # N26-C: rows as they finish
        return result
    finally:
        stop(kids + [sp])
        try: (root / 'CARD').unlink()
        except FileNotFoundError: pass
        ev(f'{part} END wall_s={time.time() - t0:.0f} gpu_h={(time.time() - t0) / 3600:.3f} (one card) '
           f'peak_server_MiB={peak} peak_ours_MiB={peak_all}')
        table(ev, part)

def _term(signum, frame):
    raise SystemExit(f'signal {signum}')

if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    assert sys.argv[1] in ('p1', 'p2')
    sys.exit(main(sys.argv[1]))
