"""JOB F1 Part 1 table + Part 2e. Reads results/f1/assessment/<cand>/summary.json (batch scorer, unchanged) or, if the
batch was stopped before writing it, the per-episode episode_*.json files (flagged partial). Episode verdict =
pipeline.aggregate exactly as src/pocg2_a3_fem_report.py (coupled for W40; raw for ESC, coupled ESC beside).
Run in the fem env with PYTHONPATH=ManiPhysicsBench/src. Writes results/f1/part1/{<cand>_episodes.csv, part1.md}.
"""
import csv, json, math
from collections import Counter
from pathlib import Path
from maniphysics.assessment.pipeline import aggregate

MPB = Path('/ssd_4TB/devashri/mpb')
F1 = MPB / 'results/f1'
OUT = F1 / 'part1'
Z = 1.959964
KIND = {'W40': 'verdict', 'ESC': 'raw_verdict'}


def wilson(k, n):
    if n == 0:
        return (float('nan'), float('nan'))
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(cand):
    d = F1 / 'assessment' / cand
    s = d / 'summary.json'
    if s.exists():
        return json.loads(s.read_text())['episodes'], False
    eps = [json.loads(p.read_text()) for p in sorted(d.glob('episode_*.json'))]
    return eps, True


def verdict(e, key):
    gr = [dict(verdict=g[key]) for g in e.get('grasp_results', [])]
    cov = not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0
    return aggregate(gr, task_success=e['task_success'], coverage_complete=cov)['preservation']


def main(cands=('W40', 'ESC')):
    OUT.mkdir(parents=True, exist_ok=True)
    prox = {(r['cand'], int(r['seed'])): r for r in csv.DictReader(open(MPB / 'results/pocg2/a3/proxy/per_episode.csv'))}
    p2 = {(r['arm'], int(r['seed'])): r for r in csv.DictReader(open(F1 / 'part2/per_episode.csv'))}
    L = ['# Part 1: damage solver on W40 and ESC (results/f1/assessment; rules in results/f1/NOTES.md)', '']
    for cand in cands:
        if not (F1 / 'assessment' / cand).exists():
            L += [f'## {cand}: not run', '']; continue
        eps, partial = load(cand)
        rows = []
        for e in eps:
            seed = int(Path(e['trajectory']).name.split('_ep')[1][:4])
            gr = e.get('grasp_results', [])
            px, pp = prox[(cand, seed)], p2[(cand, seed)]
            row = dict(seed=seed, scored_grasp=int(len(gr) > 0), n_grasps=len(gr),
                       verdict=verdict(e, KIND[cand]), verdict_coupled=verdict(e, 'verdict'),
                       verdict_raw=verdict(e, 'raw_verdict'),
                       load_N=';'.join(f"{g['observed_force_N']:.3f}" for g in gr),
                       grasp_verdicts=';'.join(f"{g[KIND[cand]]['status']}:{g[KIND[cand]].get('reason')}" for g in gr),
                       bracket_N=';'.join(f"{g['threshold'].get('kind')}[{g['threshold'].get('lower')},{g['threshold'].get('upper')}]" for g in gr),
                       raw_bracket_N=';'.join(f"{g['raw_threshold'].get('kind')}[{g['raw_threshold'].get('lower')},{g['raw_threshold'].get('upper')}]" for g in gr),
                       coverage=';'.join(e['coverage_reasons']), proxy_safe=int(px['proxy_safe']),
                       proxy_grasp=int(px['grasp']), success=int(px['success']),
                       unbal_gt100=int(float(pp['d_unbal_max_N']) > 100))
            rows.append(row)
        rows.sort(key=lambda r: r['seed'])
        with open(OUT / f'{cand}_episodes.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
        sg = [r for r in rows if r['scored_grasp']]
        n, k = len(sg), sum(r['verdict'] == 'safe' for r in sg)
        lo, hi = wilson(k, n)
        share = k / n if n else float('nan')
        reading = 'F-1' if cand == 'W40' else 'F-2'
        held = 'HELD' if n and share >= 0.80 else 'NOT HELD'
        L += [f'## {cand} ({KIND[cand]}{"; PARTIAL: scorer stopped, episode files only" if partial else ""})', '',
              f'- Episodes with a scorer record: {len(rows)} of 100. SCORED GRASPS: {n}. Proxy-grasp episodes: '
              f'{sum(r["proxy_grasp"] for r in rows)}.',
              f'- **{reading}: SOLVER-SAFE {k}/{n} = {share:.3f} (Wilson 95 % {lo:.3f}–{hi:.3f}); threshold 0.80 → {held}.**',
              f'- Among SCORED GRASPS: ' + ', '.join(f'{s} {c}' for s, c in Counter(r['verdict'] for r in sg).items()),
              f'- Coupled episode verdicts among SCORED GRASPS: ' + ', '.join(f'{s} {c}' for s, c in Counter(r['verdict_coupled'] for r in sg).items()),
              f'- Raw episode verdicts among SCORED GRASPS: ' + ', '.join(f'{s} {c}' for s, c in Counter(r['verdict_raw'] for r in sg).items()),
              f'- Grasp-level reasons ({KIND[cand]}): ' + ', '.join(f'{s} {c}' for s, c in Counter(
                  x for r in sg for x in r['grasp_verdicts'].split(';')).items()), '',
              '### 2e: SOLVER verdict × PROXY verdict × UNBALANCED > 100 N (SCORED GRASPS)', '',
              '| solver | proxy-safe | unbal > 100 N | episodes |', '|---|---|---|---|']
        for key, c in sorted(Counter((r['verdict'], r['proxy_safe'], r['unbal_gt100']) for r in sg).items()):
            L.append(f'| {key[0]} | {"yes" if key[1] else "no"} | {"yes" if key[2] else "no"} | {c} |')
        L += ['', '### Per episode (SCORED GRASPS; all 100 rows in the CSV)', '',
              '| seed | verdict | grasps | load N (observed_force_N) | bracket used (kind[lower, upper], N) | grasp verdicts | proxy-safe | proxy grasp | success |',
              '|---|---|---|---|---|---|---|---|---|']
        for r in sg:
            br = r['bracket_N'] if cand == 'W40' else r['raw_bracket_N']
            L.append(f"| {r['seed']} | {r['verdict']} | {r['n_grasps']} | {r['load_N']} | {br} | {r['grasp_verdicts']} "
                     f"| {r['proxy_safe']} | {r['proxy_grasp']} | {r['success']} |")
        L.append('')
    (OUT / ('part1.md' if len(cands) == 2 else f'part1_{"_".join(cands)}.md')).write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    import sys; main(tuple(sys.argv[1:]) or ('W40', 'ESC'))
