"""T25-C launcher = tools/m25h/launch.py copied (M25-H's not edited); changes marked "T25-C:".
  p1: checks (CEN3 Potato 0-4; Egg FC3 + RCM 0-4) compared with saved arms (tools/m25c/same.py), then foods 0-24
      (ARR20,ARR3), Egg 0-49 (ARR3,ARR-LADDER), foods 25-49, Egg 50-99. Port 7872; GPU cap 2.5 h from SERVING. Card: more
      free memory among cards with none of our servers (any serve_policy_seeded.py of this user). A failed check is
      recorded, not rerun (results/t25c/NOTES.md).
  usage: source env.sh; python3 tools/t25c/launch.py p1
M25-H launcher = tools/m25g/launch.py copied (M25-G's not edited); changes marked "M25-H:".
  p1: CEN3 checks (seeds 0-4 x 3 foods), SEARCH seeds 0-9 x 3 foods, memory.json, then per food SEARCH,MEMORY seeds
      10-29, then 30-49 (+ CEN3 0-49 if a check failed). Port 7871; GPU cap 2.5 h from SERVING. Card: more free memory
      among cards running none of our servers (results/m25g/p2/CARD and any serve_policy_seeded.py of this user excluded).
  usage: source env.sh; python3 tools/m25h/launch.py p1
M25-G docstring follows.
M25-G launcher = tools/m25e/launch.py copied (M25-E's not edited); changes marked "M25-G:".
  p2: Part 2, Egg, F2 fork points. First a 5-seed RCM rerun (results/m25g/p2chk/RCM, seeds 0-4), compared array by
      array with F5's RCM (results/f5/full/RCM) by tools/m25c/same.py. Then LADDER seeds 0-99 (+ RCM 0-99 if the check
      failed), stage results/m25g/p2. Port 7870; GPU cap 1.5 h from SERVING. Card: the one with more free memory AMONG
      cards that run none of our servers (results/m25h/p1/CARD and any serve_policy_seeded.py of this user excluded).
  usage: source env.sh; python3 tools/m25g/launch.py p2
M25-E docstring follows.
M25-E launcher = tools/m25d/launch.py copied (M25-D's not edited); changes marked "M25-E:".
  p1: Part 1, Potato / Walnut / CherryTomatoW30L40, arms CEN20,CEN3 forked from M25-C Part 1's REC fork points
      (results/m25c/p1_<food>/forkpoints), interleaved per seed; seeds in halves (0-24 x 3 foods, then 25-49).
      Port 7869; GPU cap 2 h from SERVING. Card: the one with more free memory AMONG cards that run none of our
      servers (excluded: results/m25d/p3/CARD, and any GPU with a serve_policy_seeded.py process of this user).
  usage: source env.sh; python3 tools/m25e/launch.py p1
M25-D docstring follows.
M25-D launcher = tools/m25c/launch.py copied (M25-C's not edited); changes marked "M25-D:".
  p3: Part 3, PaperCup, Yakult, PortionCup, arms W20,CARE forked from last night's REC fork points
      (results/n25c/p4_<Task>/forkpoints), interleaved per seed; seeds in halves (0-24 x 3 containers, then 25-49 x 3)
      so that a cap leaves a balanced partial table. Port 7868; GPU cap 2 h from SERVING; card = more free memory;
      gate 8,682 + 2,048 MiB at launch (retried every 10 min for at most 6 h). No continuation, no checks.
  usage: source env.sh; python3 tools/m25d/launch.py p3
M25-C docstring follows.
M25-C launcher = tools/n25c/launch.py copied (N25-C's not edited); changes marked "M25-C:".
  p1: Part 1, Potato / CherryTomatoW30L40 / Walnut, --mode parent, arms FC3,FC3W,FC3S; seeds in halves (0-24 x 3 foods,
      then 25-49 x 3 foods); port 7866; cap 2.5 h from SERVING.
  p2: Part 2, 5-seed FC3 checks (Yakult, PortionCup; fork points of results/n25c/p4_<Task>), then Egg FC2,FC2W,FC2S from
      F2's fork points (0-49), Yakult / PortionCup FC3W,FC3S (0-24; + FC3 if a check failed), Egg 50-99, the containers
      25-49; port 7867; cap 2 h from SERVING.
  A part never takes the card the other part's server is on (results/m25c/<other>/CARD while it runs).
  Gate retried every 10 min for at most 6 h.
  Amendment (2026-11-25 10:57): python3 launch.py PART --cont BUDGET_S = continuation launch after the first launch
  stopped at its cap: deadline = server start + BUDGET_S (the amended cap minus the first launch's GPU time); no new seed
  is started after deadline - margin (margin = 1.25 x the longest whole-seed wall time recorded so far in the part);
  stages whose every (arm, seed) is done are skipped; Part 2 skips the checks (decision of the first launch kept).
N25-C docstring follows.
N25-C launcher (tools/f5/launch.py copied and adapted; F5's file is not edited).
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
usage: source env.sh; python3 tools/m25c/launch.py p1|p2"""
import json, os, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
PORT = {'p1': 7872}                                              # T25-C
GATE_MIB = 8682 + 2048
SRV_KILL, MEM_MIN_GB, DISK_MIN_GB = 10024, 16, 20
CAPS = {'p1': 2.5 * 3600}                                        # T25-C
PART_S, RETRY_S = 6 * 3600, 600                                   # M25-C: gate retried up to 6 h
R25 = MPB / 'results/n25c'
FOODS = ('Potato', 'CherryTomatoW30L40', 'Walnut')
FOODS_E = ('Potato', 'Walnut', 'CherryTomatoW30L40')            # M25-E: brief order
H1, H2 = list(range(25)), list(range(25, 50))
CONT = ('PaperCup', 'Yakult', 'PortionCup')                     # M25-D
EGGFP = 'fp:' + str(MPB / 'results/f2/full/forkpoints')
def jobs(part, fc3_rerun=False):                                     # M25-C: (stage, task, seeds, mode, arms)
    if part == 'p1':                                                  # M25-E
        return [(f'p1_{f}', f, h, f'fp:{MPB}/results/m25c/p1_{f}/forkpoints', 'CEN20,CEN3') for h in (H1, H2) for f in FOODS_E]
    if part == 'p1':
        return [(f'p1_{f}', f, h, 'parent', 'FC3,FC3W,FC3S') for h in (H1, H2) for f in FOODS]
    ba = ('FC3,' if fc3_rerun else '') + 'FC3W,FC3S'
    cont = lambda h: [(f'p2b_{c}', c, h, f'fp:{R25}/p4_{c}/forkpoints', ba) for c in CONT]
    return ([('p2a', 'Egg', list(range(50)), EGGFP, 'FC2,FC2W,FC2S')] + cont(H1) +
            [('p2a', 'Egg', list(range(50, 100)), EGGFP, 'FC2,FC2W,FC2S')] + cont(H2))
CHECKS = [(f'p2chk_{c}', c, list(range(5)), f'fp:{R25}/p4_{c}/forkpoints', 'FC3') for c in CONT]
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

def main(part, cont=None):                                          # M25-C amendment: cont = budget s
    root = MPB / 'results/t25c' / part; root.mkdir(parents=True, exist_ok=True)   # M25-H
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
        taken = our_server_cards()                                      # M25-E: no card with one of our servers
        cand = {i: f for i, f in free.items() if i not in taken}
        g = max(cand, key=cand.get) if cand else None
        ok = g is not None and free[g] >= GATE_MIB and mem_gb() >= MEM_MIN_GB and disk_gb() >= DISK_MIN_GB
        ev(f'{part} preflight cards(used,total)={cards} free={free} taken_by_other_part={taken} gate={GATE_MIB} pick={g} mem={mem_gb():.0f}GB '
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
    (root / 'CARD').write_text(str(g))                                  # M25-C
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
        stop_new = 0.0
        if cont is not None:                                              # M25-C amendment
            deadline = t0 + cont
            stop_new = deadline - 1.25 * seed_wall(part)
            ev(f'{part} CONTINUATION budget_s={cont:.0f} deadline={time.ctime(deadline)} no new seed after {time.ctime(stop_new)} '
               f'(longest whole seed so far {seed_wall(part):.0f} s)')
        ev(f'{part} SERVING after {t_srv - t0:.0f} s; rollout cap at {time.ctime(deadline)}')
        FPF = lambda f: str(MPB / f'results/m25c/p1_{f}/forkpoints')                  # T25-C
        FPE = str(MPB / 'results/f2/full/forkpoints')
        todo = [('chk_Potato', 'Potato', FPF('Potato'), list(range(5)), 'CEN3'), ('chk_Egg', 'Egg', FPE, list(range(5)), 'FC3,RCM'), 'DECIDE']
        if cont is not None:                                              # M25-C amendment
            assert part == 'p1' or 'DECISION: FC3 = last nights' in (MPB / 'results/m25c/p2/launch.log').read_text()
            todo = [j for j in (jobs(part) if part == 'p2' else todo) if not all_done(j)]
            ev(f'{part} CONTINUATION stages to run: {[(j[0], j[2][0], j[2][-1]) for j in todo]}')
        while todo:
            item = todo.pop(0)
            if item == 'DECIDE':                                          # T25-C: record the checks; no rerun
                for a, b, lab in ((f'chk_Potato/CEN3', 'results/m25e/p1_Potato/CEN3', 'CEN3 Potato'),
                                  ('chk_Egg/FC3', 'results/f2/full/FC3', 'FC3 Egg'), ('chk_Egg/RCM', 'results/f5/full/RCM', 'RCM Egg')):
                    q = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-I', str(MPB / 'tools/m25c/same.py'),
                                        str(MPB / 'results/t25c' / a), str(MPB / b), '0,1,2,3,4',
                                        str(MPB / 'results/t25c' / (a.replace('/', '_') + '_same.csv'))], capture_output=True, text=True)
                    ev(f'p1 CHECK {lab} rc={q.returncode} {q.stdout.strip()[:600]} {q.stderr.strip()[-300:]}')
                    ev(f'p1 DECISION {lab}: {"saved arm = rerun (5/5 identical)" if q.returncode == 0 else "RERUN DIFFERS: saved arm shown, marked (no rerun, FLAG)"}')
                H1_, H2_ = list(range(25)), list(range(25, 50))
                todo = ([(f'p1_{f}', f, FPF(f), H1_, 'ARR20,ARR3') for f in FOODS_E] + [('p1_Egg', 'Egg', FPE, list(range(50)), 'ARR3,ARR-LADDER')] +
                        [(f'p1_{f}', f, FPF(f), H2_, 'ARR20,ARR3') for f in FOODS_E] + [('p1_Egg', 'Egg', FPE, list(range(50, 100)), 'ARR3,ARR-LADDER')])
                continue
            stage, task, fpdir, seeds, arms = item                        # T25-C
            sroot = MPB / 'results/t25c' / stage; sroot.mkdir(parents=True, exist_ok=True)   # M25-H
            jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                    'MPB_RUNTIME_ROOT': str(sroot / f'generated/{task}')}
            for k in ('HF_TOKEN', 'HF_TOKEN_PATH'): jenv.pop(k, None)
            kids = []
            ts = time.time()
            for k in range(NW):
                cmd = ['nice', '-n', '19', str(MPB / 'envs/libero/bin/python'), str(MPB / 'tools/t25c/t25c_runner.py'),   # T25-C
                       '--child', str(k), '--nw', str(NW), '--stage', stage, '--arms', arms, '--task', task, '--fp', fpdir,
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
            with (sroot / 'DONE').open('a') as f:                       # M25-C: one line per half
                f.write(json.dumps(dict(seeds=[seeds[0], seeds[-1]], arms=arms, rcs=rcs, wall_s=round(time.time() - ts))) + '\n')
        return result
    finally:
        stop(kids + [sp])
        try: (root / 'CARD').unlink()                                   # M25-C
        except FileNotFoundError: pass
        ev(f'{part} END wall_s={time.time() - t0:.0f} gpu_h={(time.time() - t0) / 3600:.3f} (one card) '
           f'peak_server_MiB={peak} peak_ours_MiB={peak_all}')

def our_server_cards():                                                 # M25-E
    out = set()
    # T25-C: only live processes count (M25-H's results/m25h/p1/CARD is a leftover of the 17:09 reboot)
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
    return out

def done_set(stage):                                                    # M25-C amendment
    d = {}
    for f in (MPB / 'results/m25h' / stage).glob('w*.jsonl'):   # M25-H
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                d[(r['arm'], r['seed'])] = r['wall_s']
    return d

def all_done(j):
    stage, task, seeds, mode, arms = j
    d = done_set(stage); need = arms.split(',') + (['REC'] if mode == 'parent' else [])
    return all((a, s) in d for a in need for s in seeds)

def seed_wall(part):
    best = 0.0
    for stage in {j[0] for j in jobs(part)}:
        d = done_set(stage); per = {}
        for (a, s), w in d.items(): per[s] = per.get(s, 0) + w
        best = max([best] + list(per.values()))
    return best

def _term(signum, frame):
    raise SystemExit(f'signal {signum}')

if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term); signal.signal(signal.SIGHUP, _term)
    assert sys.argv[1] == 'p1'                                          # T25-C
    sys.exit(main('p1'))
