"""M25-C Part 2 tables. (a) Egg FC2, FC2W, FC2S (results/m25c/p2a) with F4's FC2 beside; (b) Yakult, PortionCup:
REC and FC3 = last night's (results/n25c/p4_<Task>) unless results/m25c/p2b_<Task>/FC3 exists (rerun), FC3W, FC3S.
Per arm: episodes, success, time to a stable grasp (fork -> scorer's first eligible event), last-held classes,
recorder flags. Readings X-1, X-2 on paired seeds. FC2 identity vs F4 (tools/m25c/same.py).
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python -B tools/m25c/p2_table.py -> stdout, results/m25c/p2_episodes.csv"""
import csv, json, subprocess, sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25c')
from stage import analyze, FLAGS
from launches import second, cont_start
from maniphysics.assessment.grasp import CONTACT_DRIFT_M
MPB = Path('/ssd_4TB/devashri/mpb'); M = MPB / 'results/m25c'; N = MPB / 'results/n25c'
OBJ = {'Yakult': 'yakult-bottle', 'PortionCup': 'portion-cup-1oz-pp'}
CLASSES = ('hand moving up (left early)', 'slipping in a closed grip', 'released', 'other', 'never held')
BAR = {'Yakult': 4, 'PortionCup': 7}


def recs(d, arm):
    out = {}
    for f in sorted(Path(d).glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == arm:
                out[r['seed']] = r
    return out


def one(a):
    task, label, r, drift = a
    return dict(task=task, arm=label, seed=r['seed'], steps=r['steps'], fork_t=r['fork_t'], trajectory=r['trajectory'],
                **analyze(r['trajectory'], fork_t=r['fork_t'], drift=drift))


def main():
    S = {('Egg', 'F4 FC2'): recs(MPB / 'results/f4/full', 'FC2')}
    for a in ('FC2', 'FC2W', 'FC2S'):
        S[('Egg', a)] = recs(M / 'p2a', a)
    rerun = {}
    for t in OBJ:
        S[(t, 'REC')] = recs(N / f'p4_{t}', 'REC')
        rr = recs(M / f'p2b_{t}', 'FC3')
        rerun[t] = bool(rr)
        S[(t, 'FC3')] = rr if rr else recs(N / f'p4_{t}', 'FC3')
        for a in ('FC3W', 'FC3S'):
            S[(t, a)] = recs(M / f'p2b_{t}', a)
    jobs = [(t, a, r, 0.0005115 if t == 'Egg' else CONTACT_DRIFT_M[OBJ[t]]) for (t, a), d in S.items() for r in d.values()]
    with Pool(12) as p:
        rows = p.map(one, jobs)
    # complete seeds only for this part's own arms (Egg FC2/FC2W/FC2S; containers FC3W/FC3S)
    OWN = {'Egg': {'FC2', 'FC2W', 'FC2S'}, **{t: {'FC3W', 'FC3S'} for t in OBJ}}
    have = {}
    for r in rows:
        if r['arm'] in OWN[r['task']]:
            have.setdefault((r['task'], r['seed']), set()).add(r['arm'])
    dropped = sorted(k for k, v in have.items() if v != OWN[k[0]])
    rows = [r for r in rows if r['arm'] not in OWN[r['task']] or have[(r['task'], r['seed'])] == OWN[r['task']]]
    sec = second([r for r in rows if r['arm'] in OWN[r['task']]], 'p2', 'task')
    with open(M / 'p2_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    E = {(r['task'], r['arm'], r['seed']): r for r in rows}

    def q(v):
        v = [float(x) for x in v if x != '']
        return f'{np.median(v):.2f} [{np.percentile(v, 25):.2f}, {np.percentile(v, 75):.2f}] (n {len(v)})' if v else '-'
    L = ['| task | arm | episodes | success | stable grasp after the fork (episodes) | time to stable grasp, s: median [IQR] | '
         + ' | '.join(f'last held: {c}' for c in CLASSES) + ' | ' + ' | '.join(FLAGS) + ' |',
         '|---|---|---|---|---|---|' + '---|' * (len(CLASSES) + len(FLAGS))]
    for (t, a) in S:
        R = [r for r in rows if r['task'] == t and r['arm'] == a]
        if not R:
            continue
        n = len(R); c = Counter(r['last_held'] for r in R)
        lab = a + (' (last night)' if t in OBJ and (a == 'REC' or (a == 'FC3' and not rerun[t])) else '')
        L.append(f"| {t} | {lab} | {n} | {sum(r['success'] for r in R)}/{n} | {sum(r['t_stable_s'] != '' for r in R)} | "
                 f"{q([r['t_stable_s'] for r in R])} | " + ' | '.join(str(c[k]) for k in CLASSES) + ' | '
                 + ' | '.join(str(sum(r[k] for r in R)) for k in FLAGS) + ' |')

    def paired(t, a, b):
        seeds = sorted(s for (tt, aa, s) in E if tt == t and aa == a and (t, b, s) in E)
        x = sum(E[(t, a, s)]['success'] for s in seeds); y = sum(E[(t, b, s)]['success'] for s in seeds)
        return seeds, x, y
    L += ['', '| task | arm | vs | paired seeds | successes arm | successes vs | difference | arm only | vs only |', '|---|---|---|---|---|---|---|---|---|']
    x1 = []
    for a in ('FC2W', 'FC2S'):
        sd, x, y = paired('Egg', a, 'FC2')
        if sd:
            ao = sum(E[('Egg', a, s)]['success'] and not E[('Egg', 'FC2', s)]['success'] for s in sd)
            bo = sum(E[('Egg', 'FC2', s)]['success'] and not E[('Egg', a, s)]['success'] for s in sd)
            L.append(f'| Egg | {a} | FC2 | {len(sd)} | {x} | {y} | {(x - y) / len(sd):+.2f} | {ao} | {bo} |')
            if (x - y) >= 0.15 * len(sd):
                x1.append((a, x, y, len(sd)))
    sd, x, y = paired('Egg', 'FC2', 'F4 FC2')
    if sd:
        L.append(f'| Egg | FC2 | F4 FC2 | {len(sd)} | {x} | {y} | {(x - y) / len(sd):+.2f} | - | - |')
    x2 = []
    for t in OBJ:
        for a in ('FC3W', 'FC3S'):
            for b in ('FC3', 'REC'):
                sd, x, y = paired(t, a, b)
                if sd:
                    L.append(f'| {t} | {a} | {b} | {len(sd)} | {x} | {y} | {(x - y) / len(sd):+.2f} | - | - |')
            n = len([1 for (tt, aa, s) in E if tt == t and aa == a])
            k = sum(E[(tt, aa, s)]['success'] for (tt, aa, s) in E if tt == t and aa == a)
            if n and k >= BAR[t]:
                x2.append((t, a, k, n))
    # FC2 identity vs F4
    ids = sorted(S[('Egg', 'FC2')])
    if ids:
        p = subprocess.run([str(MPB / 'envs/libero/bin/python'), '-I', str(MPB / 'tools/m25c/same.py'), str(M / 'p2a/FC2'),
                            str(MPB / 'results/f4/full/FC2'), ','.join(map(str, ids)), str(M / 'p2a/fc2_same_f4.csv')],
                           capture_output=True, text=True)
        L += ['', f'FC2 here vs F4 FC2 (every recorder and steps array, exact): {p.stdout.strip().splitlines()[0] if p.stdout else p.stderr[-300:]}']
    L += ['', 'Complete seeds (all of this part\'s arms present): ' + ', '.join(f"{t} {len([k for k, v in have.items() if k[0] == t and v == OWN[t]])}" for t in OWN) + '.',
          f"Incomplete seeds left out: {dropped or 'none'}.",
          'Launches: ' + ('two (first launch, then a continuation started ' + __import__('time').strftime('%H:%M:%S', __import__('time').localtime(cont_start('p2'))) + '); seeds from the second launch: '
                          + ('; '.join(f'{t}: {v}' for t, v in sec.items()) or 'none') if cont_start('p2') else 'one') + '.']
    L += ['', f"FC3 on the containers: {', '.join(f'{t} ' + ('rerun (a 5-seed check failed)' if rerun[t] else 'last night') for t in OBJ)}.",
          '', f"- **X-1** FC2W or FC2S succeeds >= 0.15 more often than FC2 (paired): {x1 or 'none'} -> **{'HELD' if x1 else 'NOT HELD'}**",
          f"- **X-2** Yakult FC3W/FC3S >= 4 of 50 or PortionCup FC3W/FC3S >= 7 of 50: {x2 or 'none'} -> **{'HELD' if x2 else 'NOT HELD'}**"]
    print('\n'.join(L))
    (M / 'p2_X.json').write_text(json.dumps(dict(x1=x1, x2=x2)))


if __name__ == '__main__':
    main()
