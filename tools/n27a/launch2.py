"""N27-A Part 2 launcher = tools/n26g/launch.py copied (not edited) and adapted. One policy server + one worker per card.
  I  : GPU 0, port 7895. First the checks (CHK2: W at 2 N vs N26-F C3's saved OFF2; CHK3: W at 3 N vs T25-D's saved OFF3;
       Egg x 1 seeds 0-4; S and R where W has a failed first lift), compared by tools/n27a/check2.py; if any check fails
       the launcher stops (Block II waits for the check result and stops too). Then Block I (cap 2 N, next 3 N:
       Egg x 1 seeds 0-99 and x 4 seeds 0-49, alternated).
  II : GPU 1, port 7896, after Part 1: waits until no 'tools/n26g/launch.py g1' process is alive and N26-G's g1 launch.log has
       an END line after its last START server line; and until the checks passed. Then Block II (cap 3 N, next 4 N, x 1 0-99).
  Caps (worker seconds, persisted in /hdd_10tb/devashri/mpb_n27a/used_<block>.json, so a rerun after a reboot resumes the
  clock): I 3 h (checks included, FLAG), II 2 h. At the cap the worker is stopped; tables come from complete seeds.
  GPU gate: free >= 8794 MiB (measured N26-F/N26-G server + worker peak) + 2048 MiB. Guards: MemAvailable >= 16 GB,
  /ssd_4TB >= 20 GB, /hdd_10tb >= 40 GB, own server <= 10024 MiB, server alive. nice 19, ionice -c 3, 2 threads,
  HF_HUB_OFFLINE=1, HF_TOKEN / HF_TOKEN_PATH unset, every cache on /hdd_10tb (tools/n27a/env.sh). Kills only what it started.
  Resume after a reboot: run the same command again; finished episodes are kept (runner reads <block>/w0.jsonl).
  usage: source tools/n27a/env.sh; python3 tools/n27a/launch2.py I|II"""
import json, os, signal, socket, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
H = Path('/hdd_10tb/devashri/mpb_n27a')
CARD = {'I': 0, 'II': 1}
PORT = {'I': 7895, 'II': 7896}
CAPS = {'I': 3 * 3600, 'II': 2 * 3600}
NEED_MIB = 8794
GATE_MIB = NEED_MIB + 2048
SRV_KILL = 10024
MEM_MIN_GB, SSD_MIN_GB, HDD_MIN_GB = 16, 20, 40
CKPT = ('pi05_libero', MPB / 'external/checkpoints/openpi/pi05_libero')
PY = str(MPB / 'envs/libero/bin/python')
ENVK = ('HF_HOME', 'HF_HUB_CACHE', 'TRANSFORMERS_CACHE', 'XDG_CACHE_HOME', 'TMPDIR', 'CUDA_CACHE_PATH', 'MPB_RUNTIME_ROOT')
CHECK = H / 'CHECK_RESULT.json'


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


def tree(pid):
    out = [pid]
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                st = (p / 'stat').read_text().rsplit(')', 1)[1].split()
                if int(st[1]) in out:
                    out.append(int(p.name))
            except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
                pass
    return out


def stop(procs):
    for p in procs:
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)                     # its own session = process group we started
            except ProcessLookupError:
                pass
    t = time.time()
    while time.time() - t < 20 and any(p is not None and p.poll() is None for p in procs):
        time.sleep(1)
    for p in procs:
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def n26g_g1_alive():
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                a = [x.decode(errors='replace') for x in (p / 'cmdline').read_bytes().split(b'\0') if x]
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            if any(x.endswith('tools/n26g/launch.py') for x in a) and 'g1' in a:
                return int(p.name)
    return None


def n26g_g1_ended():
    L = Path('/hdd_10tb/devashri/mpb_n26g/g1/launch.log').read_text(errors='replace').splitlines()
    s = max((i for i, l in enumerate(L) if ' g1 START server' in l), default=-1)
    e = max((i for i, l in enumerate(L) if ' g1 END ' in l), default=-1)
    return s >= 0 and e > s


def main(block):
    root = H / f'launch_{block}'; root.mkdir(parents=True, exist_ok=True)

    def ev(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True)
        for p in (root / 'launch.log', H / 'launch.log'):
            with p.open('a') as f:
                f.write((f'[{block}] ' if p == H / 'launch.log' else '') + line + '\n')
    bad = [k for k in ENVK if not os.environ.get(k, '').startswith('/hdd_10tb/devashri/')]
    if bad or os.environ.get('HF_HUB_OFFLINE') != '1' or 'HF_TOKEN' in os.environ or 'HF_TOKEN_PATH' in os.environ:
        ev(f'{block} NOT STARTED: env check failed {bad} (source tools/n27a/env.sh first)'); return 2
    g = CARD[block]
    if block == 'II':
        ev('II WAIT for Part 1 (N26-G g1 launcher) to end and for the checks')
        while True:
            if n26g_g1_alive() is None and n26g_g1_ended() and CHECK.exists():
                break
            time.sleep(60)
        c = json.loads(CHECK.read_text())
        if not c.get('passed'):
            ev(f'II NOT STARTED: checks did not pass ({c.get("why")})'); return 1
        ev('II TRIGGER: Part 1 ended, checks passed')
    while True:
        cards, _ = gpu_state()
        free = cards[g][1] - cards[g][0]
        ok = free >= GATE_MIB and mem_gb() >= MEM_MIN_GB and ssd_gb() >= SSD_MIN_GB and hdd_gb() >= HDD_MIN_GB
        ev(f'{block} preflight card={g} free={free} gate={GATE_MIB} mem={mem_gb():.0f}GB ssd={ssd_gb():.0f}GB hdd={hdd_gb():.0f}GB '
           f'load1={os.getloadavg()[0]:.1f} -> {"GO" if ok else "WAIT"}')
        if ok:
            break
        time.sleep(60)
    tpl = json.loads((MPB / 'results/census_mpb/pi05/run/Egg/launch.json').read_text())
    srv, job = tpl['server'], tpl['jobs'][0]
    base = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH')}
    base['HF_HUB_OFFLINE'] = '1'
    senv = {**base, **srv['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
            'XLA_PYTHON_CLIENT_PREALLOCATE': 'false', 'XLA_PYTHON_CLIENT_MEM_FRACTION': '0.55',
            'XLA_FLAGS': '--xla_gpu_deterministic_ops=true', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2',
            'MPB_RUNTIME_ROOT': str(H / f'runtime/server_{block}')}
    for k in ('HF_TOKEN', 'HF_TOKEN_PATH'):
        senv.pop(k, None)
    assert all(senv[k].startswith('/hdd_10tb/devashri/') for k in ENVK), [k for k in ENVK if not senv[k].startswith('/hdd_10tb/devashri/')]
    scmd = list(srv['command'])
    assert scmd[1].endswith('scripts/serve_policy.py') and scmd[3] == '7820' and scmd[5] == '--policy.config=pi05_libero'
    cfg, cdir = CKPT
    scmd[1], scmd[3] = str(MPB / 'tools/n26f/serve_policy_seeded.py'), str(PORT[block])
    scmd[5], scmd[6] = f'--policy.config={cfg}', f'--policy.dir={cdir}'
    scmd = ['nice', '-n', '19', 'ionice', '-c', '3'] + scmd
    t0 = time.time()
    uf = H / f'used_{block}.json'
    state = dict(sp=None, kids=[], peak=0, peak_all=0, used=json.loads(uf.read_text())['s'] if uf.exists() else 0.0)

    def start_server():
        ev(f'{block} START server gpu={g} port={PORT[block]} cmd={scmd}')
        sp = subprocess.Popen(scmd, cwd=srv['cwd'], env=senv, stdout=(root / 'server.log').open('a'),
                              stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        ts = time.time()
        while True:
            with socket.socket() as s:
                s.settimeout(1)
                if s.connect_ex(('127.0.0.1', PORT[block])) == 0:
                    break
            if sp.poll() is not None:
                ev(f'{block} FAILED server rc={sp.returncode}'); return None
            if time.time() - ts > 900:
                ev(f'{block} server not serving after 900 s'); stop([sp]); return None
            time.sleep(5)
        ev(f'{block} SERVING after {time.time() - ts:.0f} s pid={sp.pid}')
        return sp

    def run_stage(stage):
        jenv = {**base, **job['env'], 'CUDA_VISIBLE_DEVICES': str(g), 'MUJOCO_EGL_DEVICE_ID': str(g),
                'MPB_RUNTIME_ROOT': str(H / stage / 'generated/Egg'), 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2'}
        for k in ('HF_TOKEN', 'HF_TOKEN_PATH'):
            jenv.pop(k, None)
        assert all(jenv[k].startswith('/hdd_10tb/devashri/') for k in ENVK)
        (H / stage).mkdir(parents=True, exist_ok=True)
        cmd = ['nice', '-n', '19', 'ionice', '-c', '3', PY, str(MPB / 'tools/n27a/n27a_runner.py'), '--block', stage, '--port', str(PORT[block])]
        kid = subprocess.Popen(cmd, cwd=job['cwd'], env=jenv, stdout=(H / stage / 'w0.log').open('a'),
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        state['kids'] = [kid]
        ev(f'{stage} worker pid={kid.pid} cmd={cmd}')
        ts = last = time.time()
        while kid.poll() is None:
            _, per = gpu_state()
            sp = state['sp']
            s_m = sum(per.get(p, 0) for p in tree(sp.pid)); state['peak'] = max(state['peak'], s_m)
            ours = sum(per.get(p, 0) for q in (sp, kid) for p in tree(q.pid)); state['peak_all'] = max(state['peak_all'], ours)
            now = time.time(); state['used'] += now - last; last = now
            tmp = H / f'used_{block}.json.tmp'; tmp.write_text(json.dumps(dict(s=state['used']))); tmp.replace(uf)
            why = None
            if state['used'] >= CAPS[block]: why = f'GPU cap {CAPS[block] / 3600:g} h (block incomplete)'
            elif mem_gb() < MEM_MIN_GB: why = 'MemAvailable < 16 GB'
            elif ssd_gb() < SSD_MIN_GB: why = '/ssd_4TB free < 20 GB'
            elif hdd_gb() < HDD_MIN_GB: why = '/hdd_10tb free < 40 GB'
            elif s_m > SRV_KILL: why = f'own server {s_m} MiB'
            elif sp.poll() is not None: why = f'server exited rc={sp.returncode}'
            if why:
                ev(f'{stage} STOP: {why}'); stop([kid]); ev(f'{stage} worker stopped rc={kid.returncode}')
                return why
            time.sleep(10)
        ev(f'{stage} worker done rc={kid.returncode} wall_s={time.time() - ts:.0f} peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')
        return None if kid.returncode == 0 else f'worker rc={kid.returncode}'
    try:
        state['sp'] = start_server()
        if state['sp'] is None:
            return 1
        if block == 'I' and not (CHECK.exists() and json.loads(CHECK.read_text()).get('passed')):
            for stg in ('CHK2', 'CHK3'):
                why = run_stage(stg)
                if why:
                    CHECK.write_text(json.dumps(dict(passed=False, why=f'{stg}: {why}'))); return 1
            q = subprocess.run([PY, '-I', str(MPB / 'tools/n27a/check2.py')], capture_output=True, text=True, cwd=str(MPB))
            ev(f'CHECK rc={q.returncode} {q.stdout.strip()[-600:]} {q.stderr.strip()[-400:]}')
            if q.returncode != 0:
                if not CHECK.exists():
                    CHECK.write_text(json.dumps(dict(passed=False, why='check2.py failed')))
                return 1
        why = run_stage(block)
        return 0 if not why else 3
    finally:
        stop(state['kids'] + [state['sp']])
        ev(f'{block} END wall_s={time.time() - t0:.0f} used_h={state["used"] / 3600:.3f} '
           f'peak_server_MiB={state["peak"]} peak_ours_MiB={state["peak_all"]}')


def _term(signum, frame):
    raise SystemExit(128 + signum)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, _term)
    sys.exit(main(sys.argv[1]))
