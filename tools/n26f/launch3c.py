"""N26-F Part 3 launcher after the Part 2 resume = tools/n26f/launch3b.py copied (not edited); change marked "R:": waits for
  " p2r END " in results/n26f/p2r/launch.log (the resumed Part 2), not Part 2's first log. Copied from: Part 3 launcher, Amendment 1 = tools/n26f/launch3.py copied (not edited); changes marked "A1:": an object also needs
  its distance at the closing command nearest the object (tools/n26f/approach.py, recorder data) <= 60 mm in at least half of
  its 50 stock episodes; at exit (run or skipped) results/n26f/p3/FREE_GPU0 is written so block C may take GPU 0.
  Copied from: tools/n26f/launch.py copied (not edited) and adapted (changes marked "P3:"). Forms: results/n26f/NOTES.md.
  Waits until Part 2's launcher has ended on GPU 0 (' p2 END ' in results/n26f/p2/launch.log). Objects: those on which stock
  pi0 succeeded in at most 25 of 50 among the COMPLETE Part 2 objects (50 REC episodes). Fewer than two -> Part 3 skipped
  (recorded). Calibration object: Walnut if it is among them, else the one with the lowest stock success (ties: Part 2's
  order). 3a: M25-H's SEARCH unchanged on its seeds 0-9 (pi0 fork points results/n26f/p2_<obj>/forkpoints) -> MEMO
  (tools/n26f/memo_pi0.py -> results/n26f/memory_pi0.json). 3b: OFF3P (pi0's stored offset, 3 N) forked at Part 2's fork
  points: the calibration object seeds 10-49, the others 0-49 (Part 2's order). pi0_libero server, GPU 0, port 7882,
  one worker, cap 2.5 h from SERVING. Otherwise as tools/n26f/launch.py.
  usage: source env.sh; python3 tools/n26f/launch3.py p3"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
T = MPB / 'results/n26f'
PORT = {'p2': 7880, 'p4': 7881, 'p3': 7882}                    # P3
CARD = {'p2': 0, 'p4': 1, 'p3': 0}                              # P3
GATE_MIB = 8682 + 2048
SRV_KILL = {'p2': 20000, 'p4': 10024, 'p3': 20000}               # P3
MEM_MIN_GB, DISK_MIN_GB = 16, 20
CAPS = {'p2': 3 * 3600, 'p4': 3 * 3600, 'p3': 2.5 * 3600}        # P3
PART_S, RETRY_S = 6 * 3600, 600
NW = 1
CKPT = {'p2': ('pi0_libero', MPB / 'external/openpi_data/openpi-assets/checkpoints/pi0_libero'),
        'p4': ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')}
CKPT['p3'] = CKPT['p2']                                            # P3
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
            if item == 'MEMO':                                          # P3: pi0's stored offset (M25-H's rule)
                q = subprocess.run(['python3', str(MPB / 'tools/n26f/memo_pi0.py'), CAL[0]], capture_output=True, text=True)
                ev(f'p3 MEMO rc={q.returncode} {q.stdout.strip()[:800]} {q.stderr.strip()[-300:]}')
                if not (T / 'memory_pi0.json').exists():
                    ev('p3 MEMO failed: no memory_pi0.json -> Part 3b not run'); return 1
                continue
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
                cmd = ['nice', '-n', '19', 'ionice', '-c', '3', PY, str(MPB / 'tools/n26f/p3_runner.py'),   # P3
                       '--child', str(k), '--nw', str(NW), '--stage', stage, '--arms', arms, '--task', task, '--mode', mode,
                       '--seeds', ','.join(map(str, seeds)), '--port', str(PORT[part])]   # P3: friction x 1 always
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


CAL = []


def main3():                                                           # P3: wait for Part 2, decide the objects, then main('p3')
    root = T / 'p3'; root.mkdir(parents=True, exist_ok=True)
    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        with (root / 'launch.log').open('a') as f: f.write(line + '\n')
    ev('p3 WAIT for the end of the resumed Part 2 (" p2r END " in results/n26f/p2r/launch.log)')   # R
    while ' p2r END ' not in ((T / 'p2r/launch.log').read_text() if (T / 'p2r/launch.log').exists() else ''):   # R
        time.sleep(60)
    ORDER2 = ('Walnut', 'Potato', 'CherryTomatoW30L40', 'Strawberry', 'Plum', 'Egg')
    st = {}
    for o in ORDER2:
        R = {}
        for f in (T / f'p2_{o}').glob('w*.jsonl'):
            for l in open(f, errors='replace'):
                try:
                    r = json.loads(l)
                except ValueError:
                    continue
                if r.get('kind') == 'episode' and r.get('arm') == 'REC':
                    R[r['seed']] = int(r['success'])
        st[o] = (sum(R.values()), len(R))
    ev(f'p3 Part 2 stock pi0 (successes, episodes): {st}')
    objs = [o for o in ORDER2 if st[o][1] == 50 and st[o][0] <= 25]
    ev(f'p3 objects with stock <= 25 of 50 (complete objects only): {objs}')
    q = subprocess.run([PY, '-B', '-c', 'import sys, json; sys.path[:0] = ["%s", "%s"]; import approach as A; from tab import recs; from pathlib import Path; '
                        'T = Path("%s"); print(json.dumps({o: [m["nearest_close_mm"] for m in A.arm(T / f"p2_{o}/REC", range(50), recs(T / f"p2_{o}", "REC")).values()] for o in sys.argv[1:]}))'
                        % (MPB / 'tools/n26f', MPB / 'tools/n26c', T)] + objs, capture_output=True, text=True,
                       env={**os.environ, 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src')})                   # A1
    near = json.loads(q.stdout.strip().splitlines()[-1]) if q.returncode == 0 else {}
    if q.returncode != 0:
        ev(f'p3 A1 distance computation FAILED rc={q.returncode} {q.stderr[-400:]}')
    dist = {o: sum(1 for x in near.get(o, []) if x is not None and x <= 60) for o in objs}
    ev(f'p3 A1 episodes with nearest-closing distance <= 60 mm (of 50): {dist}')
    objs = [o for o in objs if dist.get(o, 0) >= 25]
    ev(f'p3 A1 objects meeting both rules: {objs}')
    if len(objs) < 2:
        ev(f'p3 SKIPPED: fewer than two objects ({objs}); S-2 cannot hold'); (root / 'SKIPPED').write_text(json.dumps(objs))
        (root / 'FREE_GPU0').write_text(f'Part 3 skipped {time.ctime()}'); return 0
    cal = 'Walnut' if 'Walnut' in objs else min(objs, key=lambda o: (st[o][0], ORDER2.index(o)))
    CAL.append(cal)
    fp = lambda o: 'fp:' + str(T / f'p2_{o}/forkpoints')
    STAGES['p3'] = ([(f'p3_calib_{cal}', cal, fp(cal), list(range(10)), 'SEARCH', 1.0), 'MEMO'] +
                    [(f'p3_{o}', o, fp(o), list(range(10, 50)) if o == cal else list(range(50)), 'OFF3P', 1.0) for o in objs])
    (root / 'PLAN.json').write_text(json.dumps(dict(objects=objs, calibration=cal, stock=st)))
    ev(f'p3 PLAN calibration={cal} stages={[x if isinstance(x, str) else x[0] for x in STAGES["p3"]]}')
    try:
        return main('p3')
    finally:
        (root / 'FREE_GPU0').write_text(f'Part 3 launcher ended {time.ctime()}')        # A1


def _term(signum, frame):
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    assert sys.argv[1] == 'p3'
    sys.exit(main3())
