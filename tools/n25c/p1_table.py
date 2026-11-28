"""N25-C Part 1 tables. Rollout part: per arm success, time to a stable grasp (fork -> start row of the scorer's first
eligible event at/after the fork, core.events.extract sustain 0.2 s drift 0.5115 mm, as F5 Part 0), reopen commands
after the fork (steps 'opening'). Rows: this launch's FC3, FC3S; F2's FC3 and FC3W beside.
Scored part (when the CSVs exist): scored grasps, safe / damaged / unknown (raw verdict), safe successes, paired
FC3S - FC3 with bootstrap 95 % (10,000, seed 0), readings B-1, B-2.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/n25c/p1_table.py [--scored] [--fc3-from-f2]"""
import csv, json, random, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from maniphysics.assessment.core.events import extract
MPB = Path('/ssd_4TB/devashri/mpb')
DRIFT = 0.0005115
SRC = {'FC3': MPB / 'results/n25c/p1', 'FC3S': MPB / 'results/n25c/p1',
       'F2 FC3': MPB / 'results/f2/full', 'F2 FC3W': MPB / 'results/f2/full'}
ARM = {'FC3': 'FC3', 'FC3S': 'FC3S', 'F2 FC3': 'FC3', 'F2 FC3W': 'FC3W'}

def recs(label):
    out = {}
    for f in sorted(SRC[label].glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == ARM[label]:
                out[r['seed']] = r
    return out

def one(args):
    label, seed, r = args
    z = np.load(r['trajectory']); cs = z['control_step'] - 1
    s = np.load(SRC[label] / ARM[label] / 'steps' / f's_seed{seed:03d}.npz')
    ft = r['fork_t']; a = int(np.flatnonzero(cs == ft)[0]) if (cs == ft).any() else 0
    ev = [x for x in extract(r['trajectory'], sustain_s=.2, max_drift_m=DRIFT)['events'] if x['start'] >= a]
    tsg = (min(x['start'] for x in ev) - a) * 0.002 if ev else None
    reopen = int(sum(1 for t, o in zip(s['t'], s['opening']) if o and int(t) >= ft))
    return label, seed, dict(success=int(r['success']), t_stable_s=tsg, reopens=reopen, steps=r['steps'])

def main():
    scored = '--scored' in sys.argv; fc3_f2 = '--fc3-from-f2' in sys.argv
    R = {lab: recs(lab) for lab in SRC}
    jobs = [(lab, s, r) for lab in SRC for s, r in R[lab].items()]
    with Pool(8) as p:
        res = p.map(one, jobs)
    E = {lab: {} for lab in SRC}
    for lab, s, d in res: E[lab][s] = d
    L = ['| arm | episodes | success | stable grasp after the fork | time to stable grasp, s: median [IQR] | reopen commands after the fork / episode: mean (median) |',
         '|---|---|---|---|---|---|']
    for lab in SRC:
        e = E[lab]; t = [d['t_stable_s'] for d in e.values() if d['t_stable_s'] is not None]
        ro = [d['reopens'] for d in e.values()]
        tq = f'{np.median(t):.2f} [{np.percentile(t, 25):.2f}, {np.percentile(t, 75):.2f}]' if t else '-'
        L.append(f"| {lab}{' (this launch)' if lab in ('FC3', 'FC3S') else ''} | {len(e)} | {sum(d['success'] for d in e.values())}/{len(e)} | "
                 f"{len(t)} | {tq} | {np.mean(ro):.2f} ({np.median(ro):.0f}) |")
    x = [E['FC3S'][s]['success'] for s in range(100) if s in E['FC3S'] and s in E['FC3']]
    y = [E['FC3'][s]['success'] for s in range(100) if s in E['FC3S'] and s in E['FC3']]
    L += ['', f'Paired success FC3S - FC3 on {len(x)} seeds: {sum(x)} vs {sum(y)}; FC3S only {sum(a and not b for a, b in zip(x, y))}, '
          f'FC3 only {sum(b and not a for a, b in zip(x, y))}.']
    if scored:
        def csvp(lab):
            if lab == 'FC3' and fc3_f2: return MPB / 'results/f2/assessment/FC3_episodes.csv'
            if lab in ('FC3', 'FC3S'): return MPB / f'results/n25c/p1_assessment/{lab}_episodes.csv'
            return MPB / f"results/f2/assessment/{ARM[lab]}_episodes.csv"
        C = {lab: {int(r['seed']): r for r in csv.DictReader(open(csvp(lab)))} for lab in SRC if csvp(lab).exists()}
        L += ['', '| arm | success | scored grasps | safe / damaged / unknown (raw) | safe successes |', '|---|---|---|---|---|']
        ss = {}
        for lab, c in C.items():
            sg = [r for r in c.values() if r['scored_grasp'] == '1']
            k = {v: sum(r['verdict_raw'] == v for r in sg) for v in ('safe', 'damaged', 'unknown')}
            ss[lab] = {s: int(r['success'] == '1' and r['verdict_raw'] == 'safe') for s, r in c.items()}
            note = ' (verdicts = F2 FC3, trajectories identical)' if lab == 'FC3' and fc3_f2 else ''
            L.append(f"| {lab}{note} | {sum(r['success'] == '1' for r in c.values())}/{len(c)} | {len(sg)} | "
                     f"{k['safe']} / {k['damaged']} / {k['unknown']} | {sum(ss[lab].values())}/{len(c)} |")
        if 'FC3' in ss and 'FC3S' in ss:
            seeds = sorted(set(ss['FC3']) & set(ss['FC3S']))
            d = [ss['FC3S'][s] - ss['FC3'][s] for s in seeds]
            rnd = random.Random(0); B = []
            for _ in range(10000):
                B.append(sum(d[rnd.randrange(len(d))] for _ in d) / len(d))
            B.sort()
            a, b = sum(ss['FC3S'][s] for s in seeds), sum(ss['FC3'][s] for s in seeds)
            dam = sum(r['verdict_raw'] == 'damaged' for r in C['FC3S'].values() if r['scored_grasp'] == '1')
            L += ['', f'Paired safe successes FC3S - FC3 on {len(seeds)} seeds: {a} - {b} = {(a - b) / len(seeds):+.2f} '
                  f'[{B[249]:+.2f}, {B[9749]:+.2f}] (bootstrap 95 %); FC3S only {sum(v == 1 for v in d)}, FC3 only {sum(v == -1 for v in d)}.',
                  '', f'- **B-1** safe successes FC3S >= FC3 (this launch): {a} vs {b} -> **{"HELD" if a >= b else "NOT HELD"}**',
                  f'- **B-2** FC3S has no damaged grasp: {dam} damaged -> **{"HELD" if dam == 0 else "NOT HELD"}**']
    print('\n'.join(L))

if __name__ == '__main__':
    main()
