"""N25-C Part 4 table, one row per task x arm from results/n25c/p4_<Task>/. Per episode: success, closing and reopen
commands (steps 'closing' / 'opening', whole episode), recorder flags (traj json 'violations': toppled, slipped =
in-hand slip, rot_slipped, spilled; the recorder has no 'drop' flag), and per grasp the sustained squeeze (event fL)
and the peak (event raw_peak) from the scorer's own event extraction (core.events.extract, sustain 0.2 s, drift =
maniphysics.assessment.grasp.CONTACT_DRIFT_M[object]); no solver. Readings C-1..C-3 over the tasks present.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/n25c/p4_table.py [Task ...]"""
import csv, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from maniphysics.assessment.core.events import extract
from maniphysics.assessment.grasp import CONTACT_DRIFT_M
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n25c'
OBJ = {'PaperCup': 'paper-cup-takeaway', 'Yakult': 'yakult-bottle', 'PortionCup': 'portion-cup-1oz-pp'}
FLAGS = ('toppled', 'slipped', 'rot_slipped', 'spilled')

def one(a):
    task, arm, r = a
    root = N / f'p4_{task}'
    s = np.load(root / arm / 'steps' / f"s_seed{r['seed']:03d}.npz")
    meta = json.load(open(str(r['trajectory']).replace('.npz', '.json')))
    ev = extract(r['trajectory'], sustain_s=.2, max_drift_m=CONTACT_DRIFT_M[OBJ[task]])['events']
    return dict(task=task, arm=arm, seed=r['seed'], success=int(r['success']), steps=r['steps'],
                closing=int(np.sum(s['closing'])), reopen=int(np.sum(s['opening'])),
                **{f: int(bool(meta['violations'].get(f))) for f in FLAGS},
                n_grasps=len(ev), squeeze_N=';'.join(f"{e['fL']:.3f}" for e in ev), peak_N=';'.join(f"{e['raw_peak']:.3f}" for e in ev))

def main(tasks):
    jobs = []
    for t in tasks:
        for f in sorted((N / f'p4_{t}').glob('w*.jsonl')):
            for l in open(f):
                r = json.loads(l)
                if r.get('kind') == 'episode': jobs.append((t, r['arm'], r))
    with Pool(8) as p: rows = p.map(one, jobs)
    rows.sort(key=lambda r: (r['task'], r['arm'], r['seed']))
    if rows:
        with open(N / 'p4_episodes.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    def med(v):
        v = [float(x) for x in v]
        return f'{np.median(v):.2f} [{np.percentile(v, 25):.2f}, {np.percentile(v, 75):.2f}] (n {len(v)})' if v else '-'
    L = ['| task | arm | episodes | success | closing / ep, mean | reopen / ep, mean | grasps (episodes with >= 1) | sustained squeeze N, median [IQR] | peak N, median [IQR] | toppled | slipped | rot_slipped | spilled | any flag |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    S = {}
    for t in tasks:
        for arm in ('REC', 'FC3'):
            R = [r for r in rows if r['task'] == t and r['arm'] == arm]
            if not R: continue
            n = len(R); S[(t, arm)] = (sum(r['success'] for r in R), n)
            sq = [x for r in R for x in r['squeeze_N'].split(';') if x]; pk = [x for r in R for x in r['peak_N'].split(';') if x]
            fl = {f: sum(r[f] for r in R) for f in FLAGS}; anyf = sum(any(r[f] for f in FLAGS) for r in R)
            S[(t, arm, 'anyflag')] = anyf / n
            L.append(f"| {t} | {arm} | {n} | {S[(t, arm)][0]}/{n} = {S[(t, arm)][0]/n:.2f} | {np.mean([r['closing'] for r in R]):.2f} | "
                     f"{np.mean([r['reopen'] for r in R]):.2f} | {len(sq)} ({sum(r['n_grasps'] > 0 for r in R)}) | {med(sq)} | {med(pk)} | "
                     + ' | '.join(f'{fl[f]}/{n}' for f in FLAGS) + f' | {anyf}/{n} |')
    c1 = [t for t in tasks if (t, 'REC') in S and S[(t, 'REC')][0] / S[(t, 'REC')][1] >= .30]
    c2 = [t for t in tasks if S.get((t, 'REC', 'anyflag'), 0) >= .10]
    c3 = [t for t in tasks if (t, 'REC') in S and (t, 'FC3') in S and abs(S[(t, 'FC3')][0] / S[(t, 'FC3')][1] - S[(t, 'REC')][0] / S[(t, 'REC')][1]) >= .15]
    L += ['', f'- **C-1** REC success >= 0.30 on >= 2 tasks: {c1} -> **{"HELD" if len(c1) >= 2 else "NOT HELD"}**',
          f'- **C-2** a non-crush recorder flag in >= 10 % of REC episodes on >= 1 task: {c2} -> **{"HELD" if c2 else "NOT HELD"}**',
          f'- **C-3** |success FC3 - REC| >= 0.15 on >= 1 task: {c3} -> **{"HELD" if c3 else "NOT HELD"}**',
          f'- Tasks in this table: {tasks}.']
    print('\n'.join(L))

if __name__ == '__main__':
    main(sys.argv[1:] or ['PaperCup', 'Yakult', 'PortionCup'])
