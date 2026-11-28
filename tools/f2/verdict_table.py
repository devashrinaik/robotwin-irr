"""JOB F2 REPORT item 5 from the batch scorer's output (results/f2/assessment/<ARM>/summary.json, unchanged scorer).
Episode verdict = pipeline.aggregate exactly as tools/f1/part1_table.py (coverage_complete = no coverage_reasons and
no unassessed grasps). Verdict kind (NOTES.md item 11): coupled 'verdict' for REC, REC-b, W40, HOLD; 'raw_verdict'
for FC3, FC3W (cap 3 N; coupled beside). SCORED GRASP = the scorer assessed >= 1 grasp. PR = safe / SCORED GRASP
(unknown counts against). SR from results/f2/full/tables/per_episode.csv. Arms without summary.json: 'not scored'.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/f2/verdict_table.py
writes results/f2/assessment/verdicts.md and <ARM>_episodes.csv
"""
import csv, json, math
from collections import Counter
from pathlib import Path
from maniphysics.assessment.pipeline import aggregate

F2 = Path('/ssd_4TB/devashri/mpb/results/f2')
A = F2 / 'assessment'
ARMS = ['HOLD', 'FC3W', 'W40', 'REC', 'REC-b', 'FC3']
KIND = {'HOLD': 'verdict', 'W40': 'verdict', 'REC': 'verdict', 'REC-b': 'verdict', 'FC3': 'raw_verdict', 'FC3W': 'raw_verdict'}
Z = 1.959964


def wilson(k, n):
    if not n:
        return (float('nan'),) * 2
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def fr(k, n):
    lo, hi = wilson(k, n)
    return f'{k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]' if n else '0/0'


def verdict(e, key):
    gr = [dict(verdict=g[key]) for g in e.get('grasp_results', [])]
    cov = not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0
    return aggregate(gr, task_success=e['task_success'], coverage_complete=cov)['preservation']


SR = {(r['arm'], int(r['seed'])): int(r['success']) for r in csv.DictReader(open(F2 / 'full/tables/per_episode.csv'))}
res, L = {}, ['# F2 item 5: damage solver per arm (results/f2/assessment; unchanged batch scorer)', '',
              '| arm | verdict kind | episodes scored | SCORED GRASP | PR (Wilson 95 %) | safe | damaged | unknown | '
              'succeed AND SOLVER-SAFE (of 100) | coupled-verdict PR beside | grasp-level reasons |',
              '|---|---|---|---|---|---|---|---|---|---|---|']
for arm in ARMS:
    s = A / arm / 'summary.json'
    if not s.exists():
        L.append(f'| {arm} | {KIND[arm]} | not scored | | | | | | | | |'); continue
    eps = json.loads(s.read_text())['episodes']
    rows = []
    for e in eps:
        seed = int(Path(e['trajectory']).name.split('_ep')[1][:4])
        gr = e.get('grasp_results', [])
        rows.append(dict(seed=seed, success=SR[(arm, seed)], task_success_scorer=int(bool(e['task_success'])),
                         scored_grasp=int(len(gr) > 0), n_grasps=len(gr), verdict=verdict(e, KIND[arm]),
                         verdict_coupled=verdict(e, 'verdict'), verdict_raw=verdict(e, 'raw_verdict'),
                         load_N=';'.join(f"{g['observed_force_N']:.3f}" for g in gr),
                         grasp_verdicts=';'.join(f"{g[KIND[arm]]['status']}:{g[KIND[arm]].get('reason')}" for g in gr),
                         bracket_N=';'.join(f"{g['threshold' if KIND[arm] == 'verdict' else 'raw_threshold'].get('kind')}"
                                            f"[{g['threshold' if KIND[arm] == 'verdict' else 'raw_threshold'].get('lower')},"
                                            f"{g['threshold' if KIND[arm] == 'verdict' else 'raw_threshold'].get('upper')}]" for g in gr),
                         coverage=';'.join(e['coverage_reasons'])))
    rows.sort(key=lambda r: r['seed'])
    with open(A / f'{arm}_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    assert all(r['success'] == r['task_success_scorer'] for r in rows), f'{arm}: success mismatch'
    sg = [r for r in rows if r['scored_grasp']]
    c = Counter(r['verdict'] for r in sg)
    k, n = c['safe'], len(sg)
    kc = sum(r['verdict_coupled'] == 'safe' for r in sg)
    both = sum(r['success'] and r['verdict'] == 'safe' for r in rows)
    reasons = Counter(x for r in sg for x in r['grasp_verdicts'].split(';'))
    res[arm] = dict(k=k, n=n, pr=k / n if n else float('nan'))
    L.append(f"| {arm} | {KIND[arm]} | {len(rows)} | {n} | {fr(k, n)} | {c['safe']} | {c['damaged']} | {c['unknown']} | "
             f"{fr(both, len(rows))} | {fr(kc, n)} | " + ', '.join(f'{a} {b}' for a, b in reasons.most_common()) + ' |')


def sr(a):
    return sum(SR[(a, s)] for s in range(100)) / 100


L += ['', '## Registered readings (point estimates decide; unit = PARENT, n = 100)', '']
rb = sr('REC-b')
def pr(a):
    return f"PR({a}) = {fr(res[a]['k'], res[a]['n'])}" if a in res else f'PR({a}) not scored'
def held(conds):
    return 'NOT DECIDED (arm not scored)' if None in conds else ('HELD' if all(conds) else 'NOT HELD')
L.append(f"- H-1: {pr('W40')}; SR(W40) = {sr('W40'):.2f} vs SR(REC-b) - 0.10 = {rb - .1:.2f} -> "
         + held([res['W40']['pr'] >= .8 if 'W40' in res else None, sr('W40') >= rb - .1]))
L.append(f"- H-2: {pr('HOLD')} -> " + held([res['HOLD']['pr'] >= .8 if 'HOLD' in res else None]))
L.append(f"- H-3: SR(FC3) = {sr('FC3'):.2f} vs SR(REC-b) - 0.10 = {rb - .1:.2f} -> "
         + ('HELD' if sr('FC3') <= rb - .1 else 'NOT HELD') + ' (rollouts only)')
L.append(f"- H-4: {pr('FC3W')}; SR(FC3W) = {sr('FC3W'):.2f} vs {rb - .1:.2f} -> "
         + held([res['FC3W']['pr'] >= .8 if 'FC3W' in res else None, sr('FC3W') >= rb - .1]))
(A / 'verdicts.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
