"""M25-D Part 1 table (read-only): per arm, scored grasps; safe / damaged / unknown and safe successes under the raw and
the coupled episode verdict. Source: each arm's <ARM>_episodes.csv (written by that job's arm_done.py from the scorer's
summary.json: verdict_raw / verdict_coupled = pipeline.aggregate over the grasps' raw_verdict / verdict). Scored grasp =
episode with >= 1 eligible grasp. Safe success = task success AND episode verdict safe, over all episodes.
Also tallies the grasp-level coupled verdict reasons and the actuator_limit_N the scorer used (from summary.json).
usage: python3 tools/m25d/verdicts.py -> stdout (markdown)"""
import csv, json
from collections import Counter
from pathlib import Path
R = Path('/ssd_4TB/devashri/mpb/results')
ARMS = [('REC (stock)', 'f2/assessment', 'REC', 'F2', 'coupled'), ('FC6', 'f4/assessment', 'FC6', 'F4', 'raw'),
        ('FC4', 'f4/assessment', 'FC4', 'F4', 'raw'), ('FC3', 'f2/assessment', 'FC3', 'F2', 'raw'),
        ('FC2', 'f4/assessment', 'FC2', 'F4', 'raw'), ('TP46', 'f4/assessment', 'TP46', 'F4', 'raw'),
        ('RC1', 'f5/assessment', 'RC1', 'F5', 'raw'), ('RCM', 'f5/assessment', 'RCM', 'F5', 'raw'),
        ('RC5X', 'f5/assessment', 'RC5X', 'F5', 'raw'), ('FC3S', 'n25c/p1_assessment', 'FC3S', 'N25-C', 'raw'),
        ('FC2W', 'm25c/assessment', 'FC2W', 'M25-C', 'raw')]
L = ['| arm | job | registered | episodes | task success | scored grasps | raw: safe / damaged / unknown | raw: safe successes | '
     'coupled: safe / damaged / unknown | coupled: safe successes |', '|---|---|---|---|---|---|---|---|---|---|']
L2 = ['| arm | grasps | actuator_limit_N used by the scorer | coupled grasp verdicts (status: reason, count) | raw grasp verdicts (status: reason, count) |',
      '|---|---|---|---|---|']
for lab, d, a, job, reg in ARMS:
    rows = list(csv.DictReader(open(R / d / f'{a}_episodes.csv')))
    sg = [r for r in rows if r['scored_grasp'] == '1']
    out = []
    for k in ('verdict_raw', 'verdict_coupled'):
        c = Counter(r[k] for r in sg)
        ss = sum(r['success'] in ('1', 'True') and r[k] == 'safe' for r in rows)
        out += [f"{c['safe']} / {c['damaged']} / {c['unknown']}", f'{ss}/{len(rows)}']
    L.append(f"| {lab} | {job} | {reg} | {len(rows)} | {sum(r['success'] in ('1', 'True') for r in rows)}/{len(rows)} | {len(sg)} | "
             + ' | '.join(out) + ' |')
    sp = R / d / a / 'summary.json'
    if not sp.exists():
        sp = R / d / f'{a}_r2' / 'summary.json'
    if sp.exists():
        S = json.loads(sp.read_text())
        g = [x for e in S['episodes'] for x in e.get('grasp_results', [])]
        cap = Counter(x['threshold'].get('actuator_limit_N') for x in g)
        cv = Counter(f"{x['verdict']['status']}: {x['verdict'].get('reason')}" for x in g)
        rv = Counter(f"{x['raw_verdict']['status']}: {x['raw_verdict'].get('reason')}" for x in g)
        L2.append(f"| {lab} | {len(g)} | {dict(cap)} | " + '; '.join(f'{k} {v}' for k, v in cv.most_common()) + ' | '
                  + '; '.join(f'{k} {v}' for k, v in rv.most_common()) + ' |')
    else:
        L2.append(f'| {lab} | - | summary.json not found | - | - |')
print('\n'.join(L + [''] + L2))
