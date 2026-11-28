"""N26-C finisher (CPU, read only except results/n26c/PART3.md and DONE.md). Every 10 min rewrites PART3.md
(tools/n26c/p3_table.py); when both launchers have ended (p1 END, p2 END) and both scorer lanes have ended (lane A END,
and lane B END or lane B still waiting after lane A ended with T25-D's queue done), it refreshes PART1/2/3.md and writes
DONE.md, then exits.  usage: envs/libero/bin/python -B tools/n26c/finish.py"""
import os, subprocess, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n26c'
PY = str(MPB / 'envs/libero/bin/python')
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(MPB / 'ManiPhysicsBench/src')}


def table(k):
    q = subprocess.run([PY, '-B', str(MPB / f'tools/n26c/p{k}_table.py')], capture_output=True, text=True, env=ENV,
                       cwd=str(MPB / 'tools/n26c'))
    if q.returncode == 0:
        tmp = N / f'PART{k}.md.tmp'; tmp.write_text(q.stdout); tmp.replace(N / f'PART{k}.md')
    return q.returncode


def ended(part):
    f = N / part / 'launch.log'
    return f.exists() and f' {part} END ' in f.read_text()


def lane_end(l):
    f = N / 'score_events.log'
    return f.exists() and f'[{l}] N26-C SCORING lane {l} END' in f.read_text()


def lane_alive(l):
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                c = (p / 'cmdline').read_bytes().decode(errors='replace')
                if p.stat().st_uid == os.getuid() and 'tools/n26c/score.py' in c and c.rstrip('\0').endswith(l):
                    return True
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                pass
    return False


while True:
    table(3)
    if ended('p1') and ended('p2') and lane_end('A') and (lane_end('B') or not lane_alive('B')):
        rc = {k: table(k) for k in (1, 2, 3)}
        (N / 'DONE.md').write_text(
            f"# N26-C DONE ({time.strftime('%Y-%m-%d %H:%M:%S')})\n\n"
            f"- Part 0 (read-only): results/n26c/PART0.md (details: results/n26c/part0_findings.md).\n"
            f"- Part 1 (OFF3, OFF20 on five objects): results/n26c/PART1.md; launcher log results/n26c/p1/launch.log.\n"
            f"- Part 2 (LAD2): results/n26c/PART2.md; launcher log results/n26c/p2/launch.log.\n"
            f"- Part 3 (scoring): results/n26c/PART3.md; per-arm rows results/n26c/arm_rows.md; log results/n26c/score_events.log.\n"
            f"- Readings, flags, run log: results/n26c/NOTES.md. Table exit codes {rc}.\n")
        break
    time.sleep(600)
