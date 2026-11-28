"""N26-G: put Strawberry_LAD4, Egg_m4_LAD4, Egg_m4_OFF3 at the front of N26-F's scoring queue (tools/n26f/score2.py reads
results/n26f/score_front.json at every scan; coordinator's instruction 20:07) once each item EXISTS = its cell is complete
(claims/<cell>/COMPLETE: all seeds written). Writes the file atomically, only adding items; exits when all three are in.
Starts no scorer. usage: python3 tools/n26g/front.py"""
import json, os, time
from pathlib import Path
H = Path('/hdd_10tb/devashri/mpb_n26g'); MPB = Path('/ssd_4TB/devashri/mpb')
FF = MPB / 'results/n26f/score_front.json'; AD = str(MPB / 'results/n26g/assessment')
ITEMS = [('A', dict(label='Strawberry_LAD4', traj=str(H / 'A_Strawberry/LAD4/traj'), jdir=str(H / 'A_Strawberry'), arm='LAD4', obj='Strawberry', adir=AD)),
         ('B', dict(label='Egg_m4_LAD4', traj=str(H / 'B_Egg_m4/LAD4/traj'), jdir=str(H / 'B_Egg_m4'), arm='LAD4', obj='Egg', adir=AD)),
         ('B', dict(label='Egg_m4_OFF3', traj=str(H / 'B_Egg_m4/OFF3/traj'), jdir=str(H / 'B_Egg_m4'), arm='OFF3', obj='Egg', adir=AD))]


def log(m):
    with open(H / 'front.log', 'a') as f: f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + m + '\n')


while True:
    cur = json.loads(FF.read_text()) if FF.exists() else []
    have = {d['label'] for d in cur}
    new = [d for c, d in ITEMS if (H / 'claims' / c / 'COMPLETE').exists() and d['label'] not in have]
    if new:
        mine = [d for _, d in ITEMS if d['label'] in have or d in new]
        others = [d for d in cur if d['label'] not in {x['label'] for _, x in ITEMS}]
        tmp = FF.with_name(f'score_front.json.tmp{os.getpid()}'); tmp.write_text(json.dumps(mine + others, indent=1)); tmp.replace(FF)
        log('wrote score_front.json: ' + ', '.join(d['label'] for d in mine + others))
    if all(d['label'] in {x['label'] for x in (json.loads(FF.read_text()) if FF.exists() else [])} for _, d in ITEMS):
        log('all three items queued; exit'); break
    time.sleep(120)
