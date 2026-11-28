"""T25-C Part 3 launcher: tools/m25g/window_map.py unchanged, 8 single-thread workers at nice 19 (EGL on GPU 0),
variants m1_f1, m3_f1, m6_f1, m1_f0.5, states results/t25c/p3_states.json, output results/t25c/p3. Records every exit code
in results/t25c/p3/launch.log. Restart: a worker skips nothing itself, so this launcher passes only states whose 32
records are not all present (per worker file). usage: python3 tools/t25c/p3_launch.py"""
import json, os, subprocess, time
from pathlib import Path
M = Path('/ssd_4TB/devashri/mpb'); OUT = M / 'results/t25c/p3'; OUT.mkdir(parents=True, exist_ok=True)
VAR = 'm1_f1,m3_f1,m6_f1,m1_f0.5'; NW = 8
def ev(m):
    l = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}"; print(l, flush=True); (OUT / 'launch.log').open('a').write(l + '\n')
have = {}
for f in OUT.glob('w*.jsonl'):
    for l in open(f, errors='replace'):
        try: r = json.loads(l)
        except ValueError: continue
        have.setdefault(r['seed'], set()).add((r['variant'], r['level_N']))
S = [s for s in json.loads((M / 'results/t25c/p3_states.json').read_text()) if len(have.get(s['seed'], ())) < 32]
if len(S) < len(json.loads((M / 'results/t25c/p3_states.json').read_text())):
    ev(f'restart: {len(S)} states still to run (partly done states rerun whole; duplicates are dropped by the table, latest kept)')
(OUT / 'todo_states.json').write_text(json.dumps(S))
kids = []
for k in range(NW):
    env = {**os.environ, 'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}
    cmd = [str(M / 'tools/t25c/cpurun.sh'), str(M / 'tools/m25g/window_map.py'), '--child', str(k), '--nw', str(NW),
           '--states', str(OUT / 'todo_states.json'), '--out', str(OUT), '--variants', VAR]
    kids.append(subprocess.Popen(cmd, env={**env, 'THREADS': '1', 'GPU': '0', 'RTROOT': str(OUT / 'generated')}, stdout=(OUT / f'w{k}.log').open('a'),
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True))
    ev(f'worker {k} pid={kids[-1].pid} states={[s["seed"] for i, s in enumerate(S) if i % NW == k]}')
rcs = {k: p.wait() for k, p in enumerate(kids)}
ev(f'END rcs={rcs}')
