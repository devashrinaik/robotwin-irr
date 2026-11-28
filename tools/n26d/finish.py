"""N26-D finisher (= tools/n26c/finish.py adapted). Every 10 min rewrites results/n26d/PART3.md (tools/n26d/p3_table.py);
when both N26-D launchers have ended and both N26-D scorer lanes have ended, refreshes PART1/2/3.md and writes DONE.md.
usage: envs/libero/bin/python -B tools/n26d/finish.py"""
import os, subprocess, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n26d'
PY = str(MPB / 'envs/libero/bin/python')
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src')}


def table(k):
    q = subprocess.run([PY, '-B', str(MPB / f'tools/n26d/p{k}_table.py')], capture_output=True, text=True, env=ENV,
                       cwd=str(MPB / 'tools/n26d'))
    if q.returncode == 0:
        tmp = N / f'PART{k}.md.tmp'; tmp.write_text(q.stdout); tmp.replace(N / f'PART{k}.md')
    return q.returncode


def ended(part):
    f = N / part / 'launch.log'
    return f.exists() and f' {part} END ' in f.read_text()


def lane_end(l):
    f = N / 'score_events.log'
    return f.exists() and f'[{l}] N26-D SCORING lane {l} END' in f.read_text()


def lane_alive(l):
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                c = (p / 'cmdline').read_bytes().decode(errors='replace')
                if p.stat().st_uid == os.getuid() and 'tools/n26d/score.py' in c and c.rstrip('\0').endswith(l):
                    return True
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                pass
    return False


while True:
    table(3)
    if ended('p1') and ended('p2') and lane_end('1') and lane_end('2'):
        rc = {k: table(k) for k in (1, 2, 3)}
        (N / 'DONE.md').write_text(
            f"# N26-D DONE ({time.strftime('%Y-%m-%d %H:%M:%S')})\n\n"
            f"- Part 0 (housekeeping): results/n26d/PART0.md; stops results/n26d/stops.log; deletions results/n26d/deletions.log; "
            f"moves results/n26d/moves.log.\n"
            f"- Part 1 (look-alike eggs): results/n26d/PART1.md; launcher log results/n26d/p1/launch.log.\n"
            f"- Part 2 (Strawberry ladders, Egg LAD3): results/n26d/PART2.md; launcher log results/n26d/p2/launch.log.\n"
            f"- Scoring: results/n26d/PART3.md; per-arm rows results/n26d/arm_rows.md; log results/n26d/score_events.log.\n"
            f"- Readings, flags, run log: results/n26d/NOTES.md. Table exit codes {rc}.\n")
        break
    time.sleep(600)
