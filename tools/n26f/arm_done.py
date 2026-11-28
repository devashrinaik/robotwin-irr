"""N26-F: = tools/n26d/arm_done.py copied, paths results/n26f (only change). N26-D: = tools/n26c/arm_done.py copied (not edited) with paths results/n26d. N26-C docstring follows.
N26-C, after each scored arm: = tools/t25d/arm_done.py adapted (T25-D's not edited); changes marked "N26-C:".
Checks (as T25-D): summary.json present, one episode per rollout record of ARM in JSONL_DIR, errors == 0, no
error_*.json, success equals the rollout records, every grasp has its verdict_<..>.json, CSV written.
N26-C: a grasp whose solve was stopped at the 45-min limit (solver_execution returncode 124, or reason 'timeout') is
counted UNKNOWN in both the raw and the coupled verdict (the brief), whatever the benchmark derived from its prefix or
donors; the count is printed. Per arm, raw and coupled: scored grasps; safe / damaged / unknown; successes; successes
with no damaged grasp; successes with every grasp safe (needs >= 1 grasp and complete coverage).
On checks passed: results/n26d/assessment/<LABEL>.PASSED, then solver scratch deletion (case/ files not in
artifacts.json), logged in results/n26d/deletions.log.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/n26c/arm_done.py FOLDER JSONL_DIR ARM LABEL [--no-delete]
"""
import csv, json, os, sys, time
from collections import Counter
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
N = MPB / 'results/n26f'                                          # N26-F
STOPPED = dict(status='unknown', reason='solve_stopped_at_45_min')


def stopped(g):
    x = g.get('solver_execution') or {}
    return x.get('returncode') == 124 or x.get('reason') == 'timeout'


def vk(g, key):
    """N26-C: the grasp's verdict of this kind, with the 45-min rule applied."""
    return STOPPED if stopped(g) else g[key]


def counts(eps, key):
    """eps: [(success, coverage_ok, [grasp dicts])] -> the brief's numbers for one verdict kind."""
    g = [vk(x, key)['status'] for e in eps for x in e[2]]
    nd = sum(1 for e in eps if e[0] and not any(vk(x, key)['status'] == 'damaged' for x in e[2]))
    al = sum(1 for e in eps if e[0] and e[2] and e[1] and all(vk(x, key)['status'] == 'safe' for x in e[2]))
    return dict(grasps=len(g), safe=g.count('safe'), damaged=g.count('damaged'), unknown=g.count('unknown'),
                successes=sum(1 for e in eps if e[0]), no_damaged=nd, all_safe=al)


def main(folder, jdir, rarm, label, delete=True):
    from maniphysics.assessment.pipeline import aggregate
    A = N / 'assessment' / folder
    S = {}
    for f in sorted(Path(jdir).glob('w*.jsonl')):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r['arm'] == rarm:
                S[r['seed']] = int(r['success'])
    fails = []
    sp = A / 'summary.json'
    if not sp.exists():
        print(f'{folder}: summary.json missing'); return 1
    summ = json.loads(sp.read_text())
    eps = summ['episodes']
    if len(eps) != len(S):
        fails.append(f'{len(eps)} episodes vs {len(S)} rollout records')
    if summ.get('errors', 0) != 0:
        fails.append(f"errors={summ.get('errors')}")
    errf = sorted(A.glob('error_*.json'))
    if errf:
        fails.append(f'{len(errf)} error_*.json files')
    ids = {json.loads(p.read_text())['id'] for p in A.glob('cache/*/verdict_*.json')}
    rows, E = [], []
    for e in eps:
        seed = int(Path(e['trajectory']).name.split('_ep')[1][:4])
        gr = e.get('grasp_results', [])
        miss = [g['id'] for g in gr if g['id'] not in ids]
        if miss:
            fails.append(f'seed {seed}: {len(miss)} grasp(s) without a verdict file')
        cov = not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0
        E.append((bool(e['task_success']), cov, gr))

        def v(key):
            return aggregate([dict(verdict=vk(g, key)) for g in gr], task_success=e['task_success'],
                             coverage_complete=cov)['preservation']
        if int(bool(e['task_success'])) != S.get(seed, -1):
            fails.append(f'seed {seed}: success mismatch')
        rows.append(dict(seed=seed, success=S.get(seed), scored_grasp=int(len(gr) > 0), n_grasps=len(gr),
                         verdict_raw=v('raw_verdict'), verdict_coupled=v('verdict'),
                         stopped_45min=sum(stopped(g) for g in gr),
                         load_N=';'.join(f"{g['observed_force_N']:.3f}" for g in gr),
                         grasp_raw=';'.join(f"{vk(g, 'raw_verdict')['status']}:{vk(g, 'raw_verdict').get('reason')}" for g in gr),
                         grasp_coupled=';'.join(f"{vk(g, 'verdict')['status']}:{vk(g, 'verdict').get('reason')}" for g in gr),
                         solve_s=';'.join(f"{(g.get('solver_execution') or {}).get('elapsed_s', float('nan')):.0f}" for g in gr),
                         coverage=';'.join(e['coverage_reasons'])))
    rows.sort(key=lambda r: r['seed'])
    out_csv = N / 'assessment' / f'{folder}_episodes.csv'
    with open(out_csv, 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0]) if rows else ['seed']); w.writeheader(); w.writerows(rows)
    if sum(1 for _ in open(out_csv)) != len(S) + 1:
        fails.append('CSV rows != episodes')
    n_stop = sum(stopped(g) for e in E for g in e[2])
    print(f"## {folder} scored - {time.strftime('%Y-%m-%d %H:%M:%S')}")
    for key, nm in (('raw_verdict', 'raw'), ('verdict', 'coupled')):
        c = counts(E, key)
        print(f"{nm}: scored grasps {c['grasps']} | safe / damaged / unknown {c['safe']} / {c['damaged']} / {c['unknown']} | "
              f"successes {c['successes']} | successes with no damaged grasp {c['no_damaged']} | successes with every grasp safe {c['all_safe']}")
    print(f'solves stopped at 45 min: {n_stop} (counted unknown in both kinds)')
    if fails:
        print(f'CHECKS FAILED for {folder}: ' + '; '.join(fails[:10]) + ' -> nothing deleted'); return 1
    print(f'checks passed: {len(S)} episodes, errors 0, no error files, every grasp has a verdict file, success matches, '
          f'CSV {out_csv.name} written')
    (N / 'assessment' / f'{label}.PASSED').write_text(f'{folder} {time.ctime()}\n')
    if not delete:
        return 0
    n_files, n_bytes = 0, 0
    for art in A.glob('cache/*/artifacts.json'):
        keep = set(json.loads(art.read_text()))
        for sub in ('case', 'febio'):                                   # N26-D: febio/ raw output too (FLAG)
            dd = art.parent / sub
            if not dd.is_dir():
                continue
            for p in dd.rglob('*'):
                if p.is_file() and str(p.relative_to(art.parent)) not in keep:
                    n_bytes += p.stat().st_size; n_files += 1
                    os.remove(p)
    line = (f"{time.strftime('%Y-%m-%d %H:%M:%S')} {folder}: deleted solver scratch (case/ and febio/ files not in artifacts.json) "
            f"under {A.relative_to(MPB)}/cache: {n_files} files, {n_bytes / 1e9:.2f} GB")
    with (N / 'deletions.log').open('a') as f:
        f.write(line + '\n')
    print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], '--no-delete' not in sys.argv))
