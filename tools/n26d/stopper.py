"""N26-D Part 0b/0c stopper (approved by the user): watches two logs every 0.2 s and SIGTERMs, by pid, exactly two of
our processes when they have finished their current arm:
  - T25-D's queue (tools/t25d/score.py, pid given) right after 'Potato_OFF3 ARM_DONE' appears in
    results/t25d/score_events.log (before it starts another arm);
  - N26-C's scorer lane A (tools/n26c/score.py A, pid given) right after '[A] Egg_OFF3 ARM_DONE' appears in
    results/n26c/score_events.log (before it starts Egg OFF-LADDER).
Each pid is checked to be ours and to run the expected command before the signal. If the target already started a new
arm's batch, that batch's process group is stopped by the target's own SIGTERM handler (kill_all of its CUR).
Log: results/n26d/stops.log.  usage: python3 tools/n26d/stopper.py T25D_PID LANEA_PID"""
import os, signal, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); LOG = MPB / 'results/n26d/stops.log'
T = [dict(pid=int(sys.argv[1]), cmd='tools/t25d/score.py', log=MPB / 'results/t25d/score_events.log', key='Potato_OFF3 ARM_DONE'),
     dict(pid=int(sys.argv[2]), cmd='tools/n26c/score.py A', log=MPB / 'results/n26c/score_events.log', key='[A] Egg_OFF3 ARM_DONE')]


def ev(m):
    with LOG.open('a') as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}\n")


def ours(pid, cmd):
    try:
        return os.stat(f'/proc/{pid}').st_uid == os.getuid() and cmd in Path(f'/proc/{pid}/cmdline').read_bytes().replace(b'\0', b' ').decode()
    except FileNotFoundError:
        return False


ev(f'stopper START watching {[(t["pid"], t["key"]) for t in T]}')
for t in T:
    t['done'] = False
    t['off'] = t['log'].stat().st_size if t['log'].exists() else 0
while not all(t['done'] for t in T):
    for t in T:
        if t['done']:
            continue
        if not ours(t['pid'], t['cmd']):
            ev(f"pid {t['pid']} ({t['cmd']}) no longer running before its key line; nothing sent"); t['done'] = True; continue
        with t['log'].open() as f:
            f.seek(t['off']); new = f.read()
        if t['key'] in new:
            os.kill(t['pid'], signal.SIGTERM)
            ev(f"SIGTERM -> pid {t['pid']} ({t['cmd']}) after '{t['key']}'")
            for _ in range(300):
                if not ours(t['pid'], t['cmd']):
                    break
                time.sleep(0.1)
            tail = t['log'].read_text()[t['off']:].splitlines()[-4:]
            ev(f"pid {t['pid']} {'exited' if not ours(t['pid'], t['cmd']) else 'STILL ALIVE after 30 s'}; its last log lines: {tail}")
            t['done'] = True
    time.sleep(0.2)
ev('stopper END')
