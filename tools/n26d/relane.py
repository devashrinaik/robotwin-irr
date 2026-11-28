"""N26-D: restart our two scorer lanes so they use the corrected per-event disk estimate (Strawberry 400 -> 75 MB, FLAG).
Lane 2 (pid 2788234) now: SIGTERM (its handler kills its own batch); its claims Potato_LAD2 / Strawberry_OFF3 /
Strawberry_OFF20 reset so a new lane takes them (a new folder *_r2 for Potato_LAD2). Lane 1 (pid 2788235) after its
'[1] Egg_LAD2 ARM_DONE' line (between arms); any claim then in state rc_not_started_disk reset. Our pids only, uid and
cmdline checked. Log: results/n26d/stops.log.  usage: python3 tools/n26d/relane.py"""
import json, os, signal, subprocess, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n26d'; CL = N / 'assessment/claims'
LOG = N / 'stops.log'; EV = N / 'score_events.log'


def ev(m):
    with LOG.open('a') as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} relane: {m}\n")


def ours(pid, lane):
    try:
        c = Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
        return Path(f'/proc/{pid}').stat().st_uid == os.getuid() and b'tools/n26d/score.py' in c and lane.encode() in c
    except FileNotFoundError:
        return False


def stop(pid, lane):
    if not ours(pid, lane):
        ev(f'pid {pid} (lane {lane}) not ours / gone; nothing sent'); return
    os.kill(pid, signal.SIGTERM); ev(f'SIGTERM -> pid {pid} (tools/n26d/score.py {lane})')
    while Path(f'/proc/{pid}').exists():
        time.sleep(1)
    ev(f'pid {pid} exited')


def reset(labels=None):
    for c in CL.iterdir():
        st = c / 'state'
        s = json.loads(st.read_text()) if st.exists() else {}
        if (labels and c.name in labels) or (labels is None and s.get('state') == 'rc_not_started_disk'):
            st.write_text(json.dumps(dict(lane=s.get('lane'), pid=0, state='running', t=time.ctime(), note='reset by relane (was ' + str(s.get('state')) + ')')))
            ev(f'claim {c.name} reset (was {s.get("state")})')


def start(lane):
    p = subprocess.Popen(f'source env.sh && export PYTHONDONTWRITEBYTECODE=1 && exec envs/libero/bin/python -B tools/n26d/score.py {lane} '
                         f'>> results/n26d/score_{lane}.out 2>&1 < /dev/null', shell=True, executable='/bin/bash', cwd=str(MPB), start_new_session=True)
    ev(f'started lane {lane} pid {p.pid}')


stop(2788234, '2')
reset({'Potato_LAD2', 'Strawberry_OFF3', 'Strawberry_OFF20'})
start('2')
off = EV.stat().st_size
while True:
    with EV.open() as f:
        f.seek(off); t = f.read()
    if '[1] Egg_LAD2 ARM_DONE' in t or '[1] Egg_LAD2 rc=' in t and 'ARM_DONE' not in t and False:
        break
    if not ours(2788235, '1'):
        ev('lane 1 gone before Egg_LAD2 ARM_DONE'); break
    time.sleep(0.2)
stop(2788235, '1')
reset(None)
start('1')
ev('END')
