"""N26-F GPU launcher = tools/n26c/launch.py copied and adapted (N26-C's not edited). Forms: results/n26f/NOTES.md.
  p4 (GPU 1, pi05_libero, port 7881, cap 3 h from SERVING): identity check at friction x 1 (seeds 0-4, every array,
     tools/m25c/same.py): Egg OFF3 vs results/t25d/p1_Egg/OFF3, Egg OFF20 vs results/n26d/p1_Egg_m1/OFF20, Strawberry OFF3 /
     OFF20 vs results/n26c/p1_Strawberry/OFF3 / OFF20 (recorded, not rerun); then friction x 0.5: Egg (F2's fork points,
     = N26-D Part 1's), CherryTomatoW30L40 (M25-C Part 1's fork points, = N26-C Part 2's), Strawberry, Plum (N26-C Part 1's
     fork points), seeds 0-49, OFF3 and OFF20 interleaved per seed; then the same at x 0.25.
  p2 (GPU 0, pi0_libero, port 7880, cap 3 h from the first SERVING): smoke = 5 stock Egg episodes (REC, seeds 0-4, stage
     p2_smoke); then the server is stopped and launched again and Egg seed 0 is run once more (stage p2_smoke2): the
     queried action chunks are compared with the first launch's (recorded); then STOCK (REC, --mode parent, fork points
     saved) seeds 0-49: Walnut, Potato, CherryTomatoW30L40, Strawberry, Plum, Egg.
  One policy server and ONE simulator worker per card (the brief); nice 19, ionice -c 3, 2 threads per process; each
  process in its own session; kill by process group of what this launcher started only. Gate: free >= measured need +
  2,048 MiB (pi05: 8,682 measured; pi0: pi05's 8,682 used until measured, FLAG); checked every 10 min for at most 6 h.
  Guards every 10 s: own server > SRV_KILL MiB (pi05 10,024; pi0 20,000, FLAG), /ssd_4TB < 20 GB, MemAvailable < 16 GB,
  server exit -> stop; cap -> stop, tables from complete cells. Every exit code checked and logged.
  usage: source env.sh; python3 tools/n26f/launch.py p4|p2"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
T = MPB / 'results/n26f'
PORT = {'p2': 7880, 'p4': 7881}
CARD = {'p2': 0, 'p4': 1}
GATE_MIB = 8682 + 2048
SRV_KILL = {'p2': 20000, 'p4': 10024}
MEM_MIN_GB, DISK_MIN_GB = 16, 20
CAPS = {'p2': 3 * 3600, 'p4': 3 * 3600}
PART_S, RETRY_S = 6 * 3600, 600
NW = 1
CKPT = {'p2': ('pi0_libero', MPB / 'external/openpi_data/openpi-assets/checkpoints/pi0_libero'),
        'p4': ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')}
FPE = 'fp:' + str(MPB / 'results/f2/full/forkpoints')
FPF = lambda f: 'fp:' + str(MPB / f'results/m25c/p1_{f}/forkpoints')
FPN = lambda f: 'fp:' + str(MPB / f'results/n26c/p1_{f}/forkpoints')
S50, S5 = list(range(50)), list(range(5))
FP4 = {'Egg': FPE, 'CherryTomatoW30L40': FPF('CherryTomatoW30L40'), 'Strawberry': FPN('Strawberry'), 'Plum': FPN('Plum')}
CHK4 = [('chk_Egg', 'Egg', FPE, S5, 'OFF3,OFF20', 1.0), ('chk_Strawberry', 'Strawberry', FPN('Strawberry'), S5, 'OFF3,OFF20', 1.0)]
REF4 = [('chk_Egg', 'OFF3', 'results/t25d/p1_Egg/OFF3'), ('chk_Egg', 'OFF20', 'results/n26d/p1_Egg_m1/OFF20'),
        ('chk_Strawberry', 'OFF3', 'results/n26c/p1_Strawberry/OFF3'), ('chk_Strawberry', 'OFF20', 'results/n26c/p1_Strawberry/OFF20')]
P4 = CHK4 + ['CHECK4'] + [(f'p4_{o}_f{fr:g}', o, FP4[o], S50, 'OFF3,OFF20', fr)
                         for fr in (0.5, 0.25) for o in ('Egg', 'CherryTomatoW30L40', 'Strawberry', 'Plum')]
P2 = ([('p2_smoke', 'Egg', 'parent', S5, 'REC', 1.0), 'RELAUNCH', ('p2_smoke2', 'Egg', 'parent', [0], 'REC', 1.0), 'CHECK2'] +
      [(f'p2_{o}', o, 'parent', S50, 'REC', 1.0) for o in ('Walnut', 'Potato', 'CherryTomatoW30L40', 'Strawberry', 'Plum', 'Egg')])
STAGES = {'p2': P2, 'p4': P4}
PY = str(MPB / 'envs/libero/bin/python')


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


def table(ev, part):
    k = part[1]
    f = MPB / f'tools/n26f/p{k}_table.py'
    if not f.exists():
        ev(f'{part} TABLE skipped ({f.name} not written yet)'); return
    q = subprocess.run([PY, '-B', str(f)], capture_output=True, text=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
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
    g = CARD[part]
    t_first = time.time()
    while True:
        cards, _ = gpu_state()
        free = cards[g][1] - cards[g][0]
        ok = free >= GATE_MIB and mem_gb() >= MEM_MIN_GB and disk_gb() >= DISK_MIN_GB
        ev(f'{part} preflight card={g} free={free} gate={GATE_MIB} mem={mem_gb():.0f}GB disk={disk_gb():.0f}GB load1={os.getloadavg()[0]:.1f} -> {"GO" if ok else "WAIT"}')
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
            'XLA_FLAGS': '--xla_gpu_deterministic_ops=true', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2'}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): senv.pop(k, None)
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820' and scmd[5] == '--policy.config=pi05_libero'
    cfg, cdir = CKPT[part]
    scmd[1], scmd[3] = str(MPB / 'tools/n26f/serve_policy_seeded.py'), str(PORT[part])
    scmd[5], scmd[6] = f'--policy.config={cfg}', f'--policy.dir={cdir}'
    scmd = ['nice', '-n', '19', 'ionice', '-c', '3'] + scmd
    t0 = time.time()
    state = dict(sp=None, kids=[], peak=0, peak_all=0, deadline=None)

    def start_server():
        (root / 'CARD').write_text(str(g))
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
    result = 0
    try:
        state['sp'] = start_server()
        if state['sp'] is None:
            return 1
        state['deadline'] = time.time() + CAPS[part]
        ev(f'{part} rollout cap at {time.ctime(state["deadline"])}')
        for item in STAGES[part]:
            if item == 'CHECK4':
                for stage, arm, ref in REF4:
                    q = subprocess.run([PY, '-I', str(MPB / 'tools/m25c/same.py'), str(T / stage / arm), str(MPB / ref), '0,1,2,3,4',
                                        str(T / f'{stage}_{arm}_same.csv')], capture_output=True, text=True)
                    ev(f'p4 CHECK {stage} {arm} vs {ref} rc={q.returncode} {q.stdout.strip()[:500]} {q.stderr.strip()[-300:]}')
                    ev(f'p4 DECISION {stage} {arm}: {"x 1 rows reused (5/5 identical)" if q.returncode == 0 else "DIFFERS: x 1 rows shown, marked not verified (FLAG)"}')
                continue
            if item == 'RELAUNCH':
                ev('p2 RELAUNCH: stopping the server for the second launch'); stop([state['sp']])
                state['sp'] = start_server()
                if state['sp'] is None:
                    return 1
                continue
            if item == 'CHECK2':
                q = subprocess.run([PY, '-B', str(MPB / 'tools/n26f/same_chunks.py'), str(T / 'p2_smoke/REC'), str(T / 'p2_smoke2/REC'), '0'],
                                   capture_output=True, text=True)
                ev(f'p2 CHECK two launches Egg seed 0 rc={q.returncode} {q.stdout.strip()[:800]} {q.stderr.strip()[-300:]}')
                ev(f'p2 DECISION: {"two launches identical: launches interchangeable" if q.returncode == 0 else "two launches DIFFER: every arm of a comparison kept in one launch (FLAG)"}')
                (root / 'LAUNCH_SAME').write_text('1' if q.returncode == 0 else '0')
                continue
            stage, task, mode, seeds, arms, fr = item
            sroot = T / stage; sroot.mkdir(parents=True, exist_ok=True)
            jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                    'MPB_RUNTIME_ROOT': str(sroot / f'generated/{task}'), 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2'}
            for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): jenv.pop(k, None)
            kids = []
            ts = time.time()
            for k in range(NW):
                cmd = ['nice', '-n', '19', 'ionice', '-c', '3', PY, str(MPB / 'tools/n26f/n26f_runner.py'),
                       '--child', str(k), '--nw', str(NW), '--stage', stage, '--arms', arms, '--task', task, '--mode', mode,
                       '--seeds', ','.join(map(str, seeds)), '--port', str(PORT[part]), '--friction', str(fr)]
                kids.append(subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(sroot / f'w{k}.log').open('a'),
                                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True))
                ev(f'{stage} worker {k} pid={kids[-1].pid} task={task} seeds={seeds[0]}-{seeds[-1]} arms={arms} friction={fr}')
            state['kids'] = kids
            while any(p.poll() is None for p in kids):
                _, per = gpu_state()
                sp = state['sp']
                s_m = sum(per.get(p, 0) for p in tree(sp.pid)); state['peak'] = max(state['peak'], s_m)
                ours = sum(per.get(p, 0) for q in [sp] + kids for p in tree(q.pid)); state['peak_all'] = max(state['peak_all'], ours)
                why = None
                if time.time() > state['deadline']: why = f'rollout cap {CAPS[part] / 3600:g} h (partial)'
                elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
                elif disk_gb() < DISK_MIN_GB: why = '/ssd_4TB free < 20 GB'
                elif s_m > SRV_KILL[part]: why = f'own server {s_m} MiB'
                elif sp.poll() is not None: why = f'server exited rc={sp.returncode}'
                if why:
                    ev(f'{stage} STOP: {why}'); stop(kids)
                    ev(f'{stage} workers stopped rcs={ {k: p.returncode for k, p in enumerate(kids)} }')
                    return 3 if why.startswith('rollout cap') else 1
                time.sleep(10)
            rcs = {k: p.returncode for k, p in enumerate(kids)}
            ev(f'{stage} workers done rcs={rcs} wall_s={time.time() - ts:.0f} peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')
            if not all(v == 0 for v in rcs.values()):
                result = 1
            with (sroot / 'DONE').open('a') as f:
                f.write(json.dumps(dict(seeds=[seeds[0], seeds[-1]], arms=arms, rcs=rcs, wall_s=round(time.time() - ts))) + '\n')
            if not stage.startswith('chk_'):
                table(ev, part)
        return result
    finally:
        stop(state['kids'] + [state['sp']])
        try: (root / 'CARD').unlink()
        except FileNotFoundError: pass
        ev(f'{part} END wall_s={time.time() - t0:.0f} gpu_h={(time.time() - t0) / 3600:.3f} (one card) '
           f'peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')
        table(ev, part)


def _term(signum, frame):
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    assert sys.argv[1] in ('p2', 'p4')
    sys.exit(main(sys.argv[1]))
