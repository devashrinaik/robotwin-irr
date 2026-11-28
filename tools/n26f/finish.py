"""N26-F finisher: every 10 min rewrites results/n26f/PART0.md (tools/n26f/p0_table.py) and, when their table scripts
exist, PART2.md / PART3.md / PART4.md; ends after both N26-F scorer lanes have logged END (final rewrite).
usage: envs/libero/bin/python -B tools/n26f/finish.py"""
import os, subprocess, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); F = MPB / 'results/n26f'
PY = str(MPB / 'envs/libero/bin/python')
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src')}


def table(k):
    s = MPB / f'tools/n26f/p{k}_table.py'
    if not s.exists():
        return None
    q = subprocess.run([PY, '-B', str(s)], capture_output=True, text=True, env=ENV, cwd=str(MPB / 'ManiPhysicsBench'))
    if q.returncode == 0 and q.stdout.strip():
        tmp = F / f'PART{k}.md.tmp'; tmp.write_text(q.stdout); tmp.replace(F / f'PART{k}.md')
    else:
        (F / f'p{k}_table.err').write_text(q.stderr[-3000:])
    return q.returncode


def lane_end(l):
    f = F / 'score_events.log'
    return f.exists() and f'[{l}] N26-F SCORING lane {l} END' in f.read_text()


while True:
    for k in (0,):
        table(k)
    if lane_end('A') and lane_end('B'):
        table(0)
        break
    time.sleep(600)
