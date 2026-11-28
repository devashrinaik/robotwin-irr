"""M25-D Part 3 table: PaperCup, Yakult, PortionCup; REC (last night, results/n25c/p4_<Task>/REC) beside W20 and CARE
(results/m25d/p3_<Task>). Complete seeds only (both W20 and CARE present). Per arm: episodes, success, stable grasp after
the fork, time to a stable grasp, last-held classes, recorder flags (tools/m25c/stage.py, as M25-C Part 2); CARE window
counts. Paired differences arm - REC in success with a paired bootstrap 95 % interval (10,000 resamples, default_rng(0)).
Reading Z-1 (results/m25d/NOTES.md).
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python -B tools/m25d/p3_table.py -> stdout, results/m25d/p3_episodes.csv"""
import csv, json, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25c')
from stage import analyze, FLAGS
from maniphysics.assessment.grasp import CONTACT_DRIFT_M
MPB = Path('/ssd_4TB/devashri/mpb'); D = MPB / 'results/m25d'; N = MPB / 'results/n25c'
OBJ = {'PaperCup': 'paper-cup-takeaway', 'Yakult': 'yakult-bottle', 'PortionCup': 'portion-cup-1oz-pp'}
CLASSES = ('hand moving up (left early)', 'slipping in a closed grip', 'released', 'other', 'never held')
ARMS = ('W20', 'CARE')


def recs(d, arm):
    out = {}
    for f in sorted(Path(d).glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == arm:
                out[r['seed']] = r
    return out


def one(a):
    task, arm, r = a
    return dict(task=task, arm=arm, seed=r['seed'], steps=r['steps'], fork_t=r['fork_t'],
                care_start_t=r.get('care_start_t', ''), care_ended_by_opening=r.get('care_ended_by_opening', ''),
                **analyze(r['trajectory'], fork_t=r['fork_t'], drift=CONTACT_DRIFT_M[OBJ[task]]))


def boot(x, y, B=10000):
    d = np.asarray(x, float) - np.asarray(y, float); n = len(d)
    g = np.random.default_rng(0); m = d[g.integers(0, n, size=(B, n))].mean(axis=1)
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def main():
    S, complete, partial = {}, {}, {}
    for t in OBJ:
        A = {a: recs(D / f'p3_{t}', a) for a in ARMS}
        rec = recs(N / f'p4_{t}', 'REC')
        complete[t] = sorted(set.intersection(*[set(A[a]) for a in ARMS]) & set(rec))
        partial[t] = sorted((set(A['W20']) | set(A['CARE'])) - set(complete[t]))
        S[(t, 'REC')] = {s: rec[s] for s in complete[t]}
        for a in ARMS:
            S[(t, a)] = {s: A[a][s] for s in complete[t]}
    jobs = [(t, a, r) for (t, a), d in S.items() for r in d.values()]
    with Pool(12) as p:
        rows = p.map(one, jobs)
    with open(D / 'p3_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    E = {(r['task'], r['arm'], r['seed']): r for r in rows}

    def q(v):
        v = [float(x) for x in v if x != '']
        return f'{np.median(v):.2f} [{np.percentile(v, 25):.2f}, {np.percentile(v, 75):.2f}] (n {len(v)})' if v else '-'
    L = ['| task | arm | episodes | success | stable grasp after the fork (episodes) | time to stable grasp, s: median [IQR] | '
         + ' | '.join(f'last held: {c}' for c in CLASSES) + ' | ' + ' | '.join(FLAGS) + ' |',
         '|---|---|---|---|---|---|' + '---|' * (len(CLASSES) + len(FLAGS))]
    for t in OBJ:
        for a in ('REC',) + ARMS:
            R = [r for r in rows if r['task'] == t and r['arm'] == a]
            if not R:
                continue
            n = len(R); c = Counter(r['last_held'] for r in R)
            L.append(f"| {t} | {a + (' (last night)' if a == 'REC' else '')} | {n} | {sum(r['success'] for r in R)}/{n} | "
                     f"{sum(r['t_stable_s'] != '' for r in R)} | {q([r['t_stable_s'] for r in R])} | "
                     + ' | '.join(str(c[k]) for k in CLASSES) + ' | ' + ' | '.join(str(sum(r[k] for r in R)) for k in FLAGS) + ' |')
    L += ['', '| task | arm | vs | paired seeds | successes arm | successes REC | difference | bootstrap 95 % | arm only | REC only | Z-1 bar met (>= +8 of 50 / 0.15 x n) |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    z1 = []
    for t in OBJ:
        sd = complete[t]
        if not sd:
            continue
        y = [E[(t, 'REC', s)]['success'] for s in sd]
        for a in ARMS:
            x = [E[(t, a, s)]['success'] for s in sd]
            m, lo, hi = boot(x, y)
            ao = sum(i and not j for i, j in zip(x, y)); bo = sum(j and not i for i, j in zip(x, y))
            ok = (sum(x) - sum(y)) >= 0.15 * len(sd)
            if ok:
                z1.append((t, a, sum(x), sum(y), len(sd)))
            L.append(f'| {t} | {a} | REC | {len(sd)} | {sum(x)} | {sum(y)} | {m:+.2f} | [{lo:+.2f}, {hi:+.2f}] | {ao} | {bo} | {"yes" if ok else "no"} |')
    L += ['', '| task | CARE episodes | CARE window started | ended by an opening command | still on at the end | window start after the fork, steps: median [IQR] |',
          '|---|---|---|---|---|---|']
    for t in OBJ:
        R = [r for r in rows if r['task'] == t and r['arm'] == 'CARE']
        if not R:
            continue
        st = [r for r in R if r['care_start_t'] not in ('', None)]
        L.append(f"| {t} | {len(R)} | {len(st)} | {sum(bool(r['care_ended_by_opening']) for r in st)} | "
                 f"{sum(not r['care_ended_by_opening'] for r in st)} | {q([r['care_start_t'] - r['fork_t'] for r in st])} |")
    L += ['', 'Complete seeds (W20 and CARE both present): ' + ', '.join(f'{t} {len(complete[t])}' for t in OBJ) + '.',
          f"Seeds with only one arm (left out): {({t: v for t, v in partial.items() if v}) or 'none'}.",
          '', f"- **Z-1** (on >= 1 container, W20 or CARE succeeds >= 0.15 more often than REC, paired): {z1 or 'none'} -> "
          f"**{'HELD' if z1 else 'NOT HELD'}**"]
    print('\n'.join(L))
    (D / 'p3_Z.json').write_text(json.dumps(dict(z1=z1, complete={t: len(v) for t, v in complete.items()})))


if __name__ == '__main__':
    main()
