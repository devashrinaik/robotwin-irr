"""N26-F Part 0: stop N26-D scorer lane 2 (tools/n26d/score.py 2, scoring Strawberry_OFF20) and its solves.
Our pids only: uid, cmdline and start time checked. The lane's own SIGTERM handler kills its batch's process group;
febio4 solves run in their own sessions, so each captured febio4 descendant still alive afterwards gets SIGTERM by pid.
Then: N26-D claim Strawberry_OFF20 marked 'stopped: solves do not finish in 45 min' (the brief); the remaining N26-D queue
items are marked 'deferred to N26-F' so N26-D lane 1 (left running, Strawberry_OFF3) finds nothing to take after
Strawberry_OFF3 and ends on its own (FLAG in results/n26f/NOTES.md). Nothing is deleted. Log: results/n26f/stops.log.
usage: python3 tools/n26f/stop_off20.py"""
import json, os, signal, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); LOG = MPB / 'results/n26f/stops.log'
CL = MPB / 'results/n26d/assessment/claims'
LANE = 283770


def ev(m):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}"
    print(line, flush=True)
    with LOG.open('a') as f:
        f.write(line + '\n')


def info(pid):
    p = Path(f'/proc/{pid}')
    try:
        st = (p / 'stat').read_text().rsplit(')', 1)[1].split()
        return dict(uid=p.stat().st_uid, ppid=int(st[1]), start=int(st[19]),
                    cmd=(p / 'cmdline').read_bytes().replace(b'\0', b' ').decode(errors='replace').strip())
    except (FileNotFoundError, ProcessLookupError):
        return None


def desc(pid):
    out = []
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            i = info(int(p.name))
            if i and i['ppid'] == pid:
                out.append(int(p.name)); out += desc(int(p.name))
    return out


L = info(LANE)
assert L and L['uid'] == os.getuid() and 'tools/n26d/score.py 2' in L['cmd'], f'lane pid {LANE} not ours / not lane 2: {L}'
tail = (MPB / 'results/n26d/score_2.out').read_text().splitlines()[-1]
assert 'Strawberry_OFF20' in tail, tail
D = {q: info(q) for q in desc(LANE)}
D = {q: i for q, i in D.items() if i and i['uid'] == os.getuid()}
feb = {q: i for q, i in D.items() if 'febio4' in i['cmd']}
ev(f'Part 0: lane pid {LANE} = "{L["cmd"]}" (uid ok); descendants {len(D)}, febio4 solves {len(feb)}: {sorted(feb)}')
os.kill(LANE, signal.SIGTERM); ev(f'SIGTERM -> pid {LANE} (tools/n26d/score.py 2)')
t = time.time()
while info(LANE) and time.time() - t < 120:
    time.sleep(1)
ev(f'pid {LANE} ' + ('exited' if not info(LANE) else 'STILL ALIVE after 120 s'))
time.sleep(3)
for q, i in sorted(D.items()):
    j = info(q)
    if j and j['start'] == i['start'] and j['uid'] == os.getuid():
        os.kill(q, signal.SIGTERM); ev(f'SIGTERM -> pid {q} ({i["cmd"][:60]}) still alive after the lane exited')
time.sleep(5)
left = [q for q, i in D.items() if (j := info(q)) and j['start'] == i['start']]
ev(f'descendants still alive after 5 s: {left}')
for q in left:
    os.kill(q, signal.SIGKILL); ev(f'SIGKILL -> pid {q}')
# claims
def mark(label, state):
    c = CL / label; c.mkdir(exist_ok=True)
    old = (c / 'state').read_text() if (c / 'state').exists() else None
    (c / 'state').write_text(json.dumps(dict(lane='n26f', pid=0, state=state, t=time.ctime(), previous=old)))
    ev(f'N26-D claim {label}: state -> "{state}" (was {old})')
mark('Strawberry_OFF20', 'stopped: solves do not finish in 45 min')
for lab in ('Potato_LAD2', 'Egg_m6_OFF3', 'Egg_m6_LAD2', 'Egg_m6_LADX', 'Egg_m3_LAD2', 'Egg_m3_LADX', 'Strawberry_LAD2C2',
            'Strawberry_LAD2', 'Egg_LAD3'):
    mark(lab, 'deferred to N26-F (results/n26f/assessment)')
ev('Part 0 stop END')
