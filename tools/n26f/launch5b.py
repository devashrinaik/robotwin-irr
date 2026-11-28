"""N26-F Amendment 1 launcher, CLARIFICATION (block C GPU cap = 3 h PER CARD) = tools/n26f/launch5.py copied (not edited);
  changes marked "CL:": the cap counts only this card's block C worker seconds (results/n26f/p5/used_<card>.json); g1 runs
  Egg x 0.25 if its stage has no DONE yet (resuming the seeds already written). Copied from: launch for pi05_libero on a card: tools/n26f/launch.py copied (not edited) and adapted.
  g1 (GPU 1, port 7883): first Part 4's Egg x 0.25 (F2's fork points, seeds 0-49, OFF3 and OFF20 interleaved, friction
     x 0.25, tools/n26f/n26f_runner.py), then block C.
  g0 (GPU 0, port 7884): waits until Part 3 has released GPU 0 (results/n26f/p3/FREE_GPU0, written by launch3b at its
     exit, run or skipped), then block C.
  Block C (tools/n26f/p5_runner.py): stages in the order C3, C1, C2, each taken by atomic claim (mkdir
     results/n26f/p5/claims/<stage>) so two cards never run the same stage; C2 is defined only when all six C1 stages
     are DONE (decision written to results/n26f/p5/C1_DECISION.json). GPU cap 3 h for block C = worker seconds summed
     over both cards (results/n26f/p5/used_g*.json); at the cap the running worker is stopped and tables are written
     from complete cells. One server and one worker per card; nice 19, ionice -c 3, 2 threads; guards as launch.py.
  usage: source env.sh; python3 tools/n26f/launch5.py g1|g0"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
T = MPB / 'results/n26f'
PORT = {'g1': 7883, 'g0': 7884}
CARD = {'g1': 1, 'g0': 0}
GATE_MIB = 8682 + 2048
SRV_KILL = 10024
MEM_MIN_GB, DISK_MIN_GB = 16, 20
CAP_C = 3 * 3600
PART_S, RETRY_S = 6 * 3600, 600
NW = 1
CKPT = ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')
FPE = 'fp:' + str(MPB / 'results/f2/full/forkpoints')
FPF = lambda f: 'fp:' + str(MPB / f'results/m25c/p1_{f}/forkpoints')
FPN = lambda f: 'fp:' + str(MPB / f'results/n26c/p1_{f}/forkpoints')
S50 = list(range(50))
FPC = {'Plum': FPN('Plum'), 'Walnut': FPF('Walnut')}
SEEDS1 = {'Plum': list(range(8)), 'Walnut': list(range(10, 18))}
SEEDS2 = {'Plum': S50, 'Walnut': list(range(10, 50))}
C3 = [('p5_C3_Egg', 'Egg', FPE, S50, 'OFF2', 1.0), ('p5_C3_Strawberry', 'Strawberry', FPN('Strawberry'), S50, 'OFF2', 1.0),
      ('p5_C3_Potato', 'Potato', FPF('Potato'), S50, 'OFF2', 1.0),
      ('p5_C3_CherryTomatoW30L40', 'CherryTomatoW30L40', FPF('CherryTomatoW30L40'), S50, 'OFF2', 1.0)]
C1 = [(f'p5_C1_{o}_m{k}', o, FPC[o], SEEDS1[o], 'OFF3', float(k)) for o in ('Plum', 'Walnut') for k in (3, 6, 12)]
P4E = ('p4_Egg_f0.25', 'Egg', FPE, S50, 'OFF3,OFF20', 0.25)
PY = str(MPB / 'envs/libero/bin/python')
P5 = T / 'p5'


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


def table(ev, tag, k):
    f = MPB / f'tools/n26f/p{k}_table.py'
    if not f.exists():
        ev(f'{tag} TABLE p{k} skipped ({f.name} not written yet)'); return
    q = subprocess.run([PY, '-B', str(f)], capture_output=True, text=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    if q.returncode == 0:
        tmp = T / f'PART{k}.md.tmp.{tag}'; tmp.write_text(q.stdout); tmp.replace(T / f'PART{k}.md')
    ev(f'{tag} TABLE p{k} rc={q.returncode} {q.stderr.strip()[-400:]}')


def episodes(stage, arm):
    S = {}
    for f in (T / stage).glob('w*.jsonl'):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r.get('arm') == arm:
                S[r['seed']] = bool(r['success'])
    return S


PART = []


def card_used():                                                       # CL: this card only
    f = P5 / f'used_{PART[0]}.json'
    try:
        return json.loads(f.read_text())['s']
    except (ValueError, KeyError, FileNotFoundError):
        return 0.0


def used_total():
    t = 0.0
    for f in P5.glob('used_g*.json'):
        try:
            t += json.loads(f.read_text())['s']
        except (ValueError, KeyError, FileNotFoundError):
            pass
    return t


def c1_done():
    return all((T / s[0] / 'DONE').exists() for s in C1)


def c2_stages(ev):
    f = P5 / 'C1_DECISION.json'
    if not f.exists():
        dec = {}
        for o in ('Plum', 'Walnut'):
            K = None; rows = {}
            for k in (3, 6, 12):
                S = episodes(f'p5_C1_{o}_m{k}', 'OFF3'); rows[k] = (sum(S.values()), len(S))
                if K is None and len(S) == 8 and sum(S.values()) <= 4:
                    K = k
            dec[o] = dict(multiple=K, off3_successes_of_8=rows)
        tmp = P5 / f'C1_DECISION.json.tmp{os.getpid()}'; tmp.write_text(json.dumps(dec)); tmp.replace(f)
        ev(f'p5 C1 DECISION {json.dumps(dec)}')
    dec = json.loads(f.read_text())
    return [(f'p5_C2_{o}_m{dec[o]["multiple"]:g}', o, FPC[o], SEEDS2[o], 'OFF3,OFF2,OFF20', float(dec[o]['multiple']))
            for o in ('Plum', 'Walnut') if dec[o]['multiple'] is not None]


def claim(stage):
    (P5 / 'claims').mkdir(parents=True, exist_ok=True)
    try:
        (P5 / 'claims' / stage).mkdir(); return True
    except FileExistsError:
        return False


def main(part):
    root = T / part; root.mkdir(parents=True, exist_ok=True); P5.mkdir(parents=True, exist_ok=True)
    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        for p in {root / 'launch.log', P5 / 'launch.log'}:
            with p.open('a') as f: f.write(f'[{part}] ' + line + '\n' if p == P5 / 'launch.log' else line + '\n')
    for k in ('OPENPI_DATA_HOME', 'XDG_CACHE_HOME', 'HF_HOME', 'TMPDIR', 'CUDA_CACHE_PATH'):
        if not os.environ.get(k, '').startswith('/ssd_4TB/'):
            ev(f'{part} NOT STARTED: {k} not under /ssd_4TB (source env.sh first)'); return 2
    g = CARD[part]
    PART.append(part)
    if part == 'g0':
        ev('g0 WAIT for Part 3 to release GPU 0 (results/n26f/p3/FREE_GPU0)')
        while not (T / 'p3/FREE_GPU0').exists():
            time.sleep(60)
        ev(f"g0 GPU 0 released: {(T / 'p3/FREE_GPU0').read_text().strip()[:300]}")
    t_first = time.time()
    while True:
        if card_used() >= CAP_C and part == 'g0':
            ev('g0 NOT STARTED: block C cap already used'); return 0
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
    cfg, cdir = CKPT
    scmd[1], scmd[3] = str(MPB / 'tools/n26f/serve_policy_seeded.py'), str(PORT[part])
    scmd[5], scmd[6] = f'--policy.config={cfg}', f'--policy.dir={cdir}'
    scmd = ['nice', '-n', '19', 'ionice', '-c', '3'] + scmd
    t0 = time.time()
    state = dict(sp=None, kids=[], peak=0, peak_all=0, used=0.0)
    uf = P5 / f'used_{part}.json'
    if uf.exists():
        state['used'] = json.loads(uf.read_text())['s']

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

    def run_stage(item, blockc):
        stage, task, mode, seeds, arms, x = item
        sroot = T / stage; sroot.mkdir(parents=True, exist_ok=True)
        jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                'MPB_RUNTIME_ROOT': str(sroot / f'generated/{task}'), 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2'}
        for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): jenv.pop(k, None)
        if blockc:
            rcmd = [str(MPB / 'tools/n26f/p5_runner.py'), '--mass', str(x)]
        else:
            rcmd = [str(MPB / 'tools/n26f/n26f_runner.py'), '--friction', str(x)]
        cmd = ['nice', '-n', '19', 'ionice', '-c', '3', PY, rcmd[0], '--child', '0', '--nw', str(NW), '--stage', stage, '--arms', arms,
               '--task', task, '--mode', mode, '--seeds', ','.join(map(str, seeds)), '--port', str(PORT[part])] + rcmd[1:]
        kid = subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(sroot / 'w0.log').open('a'),
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        state['kids'] = [kid]
        ev(f'{stage} worker 0 pid={kid.pid} task={task} seeds={seeds[0]}-{seeds[-1]} ({len(seeds)}) arms={arms} {"mass" if blockc else "friction"}={x} cmd={cmd}')
        ts = last = time.time()
        while kid.poll() is None:
            _, per = gpu_state()
            sp = state['sp']
            s_m = sum(per.get(p, 0) for p in tree(sp.pid)); state['peak'] = max(state['peak'], s_m)
            ours = sum(per.get(p, 0) for q in (sp, kid) for p in tree(q.pid)); state['peak_all'] = max(state['peak_all'], ours)
            now = time.time()
            if blockc:
                state['used'] += now - last
                tmp = P5 / f'used_{part}.json.tmp'; tmp.write_text(json.dumps(dict(s=state['used']))); tmp.replace(uf)
            last = now
            why = None
            if blockc and state['used'] >= CAP_C: why = 'block C GPU cap 3 h on this card (partial)'   # CL
            elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
            elif disk_gb() < DISK_MIN_GB: why = '/ssd_4TB free < 20 GB'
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
        if part == 'g1' and not (T / P4E[0] / 'DONE').exists():            # CL: resume Egg x 0.25 (claimed by launch5)
            claim(P4E[0])
            why = run_stage(P4E, False)
            table(ev, part, 4)
            if why:
                return 1
        while True:
            if state['used'] >= CAP_C:                                        # CL
                ev(f'{part} block C cap reached on this card ({state["used"] / 3600:.2f} h); no new stage'); result = 3; break
            todo = C3 + C1
            item = next((s for s in todo if not (P5 / 'claims' / s[0]).exists()), None)
            if item is None and c1_done():
                item = next((s for s in c2_stages(ev) if not (P5 / 'claims' / s[0]).exists()), None)
                if item is None:
                    ev(f'{part} no block C stage left'); break
            elif item is None:
                time.sleep(60); continue                                  # C2 waits for C1 (running on the other card)
            if not claim(item[0]):
                continue
            ev(f'{part} CLAIM {item[0]} (block C used {used_total() / 3600:.2f} GPU-h)')
            why = run_stage(item, True)
            table(ev, part, 5)
            if why:
                result = 3 if 'cap' in why else 1; break
        return result
    finally:
        stop(state['kids'] + [state['sp']])
        try: (root / 'CARD').unlink()
        except FileNotFoundError: pass
        ev(f'{part} END wall_s={time.time() - t0:.0f} block_C_used_this_card_h={state["used"] / 3600:.3f} block_C_total_h={used_total() / 3600:.3f} '
           f'peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')
        table(ev, part, 5)


def _term(signum, frame):
    raise SystemExit(f'signal {signum}')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    assert sys.argv[1] in ('g1', 'g0')                                 # CL
    sys.exit(main(sys.argv[1]))
