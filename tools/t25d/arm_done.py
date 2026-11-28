"""T25-D: = tools/t25c/arm_done.py copied (not edited); paths results/t25d.
T25-C: = tools/m25g/arm_done.py copied (not edited); paths results/t25c; on checks passed it writes
results/t25c/assessment/<QUEUE LABEL>.PASSED (argv[4]) before the scratch deletion.
M25-G: = tools/m25e/arm_done.py copied (M25-E's not edited); its results/m25e and tools/m25e paths changed to m25g.
M25-C = tools/n25c/arm_done.py copied (not edited); M25-C: usage arm_done.py LABEL JSONL_DIR ARM [--no-delete];
assessment results/m25g/assessment/<LABEL>, CSV there, deletions results/m25g/deletions.log; expected episodes = the
rollout records of ARM in JSONL_DIR (not 100). N25-C docstring follows.
N25-C Part 1 = tools/f5/arm_done.py copied (F5's not edited); N25-C: rollouts results/n25c/p1/w*.jsonl,
assessment results/n25c/p1_assessment/<ARM>, CSV there, deletions results/n25c/deletions.log; the F5 readings code is kept but inert (F5 arm names only).
JOB F5 scoring, after each scored arm (= tools/f4/arm_done.py copied; F5: paths results/f5, registered kind raw_verdict
for every arm, readings R-2 / R-3 / R-9). Original docstring:
F4 Amendment 3, after each scored arm: check it, write <ARM>_episodes.csv, print its row and the readings it decides,
then (only if every check passes) delete that arm's solver scratch and log what was deleted.

Checks: summary.json present, 100 episodes, errors == 0, no error_*.json files, success equals the rollout records,
every grasp in the summary has its verdict_<..>.json in the cache (by grasp id) and the per-episode CSV was written
with 100 rows.
Solver scratch = in each cache/<id>/case/ directory, the files NOT listed in that entry's artifacts.json (raw CalculiX
outputs: case.rout, case.dat, case.frd, case.12d, case.solver.log, case.cvg, case.sta, ...). Kept: everything listed in
artifacts.json (inputs, case.json, result.json, geometry.npz), and all files outside case/ (verdict, curve, grasp,
provenance, artifacts).
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/f4/arm_done.py ARM [--no-delete]
exit 0 = checks passed (and scratch deleted unless --no-delete); 1 = a check failed (nothing deleted).
"""
import csv, json, math, os, sys, time
from collections import Counter
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
F2, F4 = MPB / 'results/f2', MPB / 'results/t25d'           # M25-C; M25-E; M25-G; T25-C; T25-D
OUTNAME = {}
KIND = lambda a: 'raw_verdict'                     # F5: every arm is capped (as F2 FC3 / F4 TP, FC)
Z = 1.959964


def fr(k, n):
    if not n:
        return '0/0'
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return f'{k}/{n} = {p:.3f} [{max(0, c - h):.3f}, {min(1, c + h):.3f}]'


def main(arm, jdir, rarm, delete=True):                       # M25-C
    from maniphysics.assessment.pipeline import aggregate
    A = F4 / 'assessment' / arm                                    # M25-C
    log = F4 / 'deletions.log'
    S = {}
    for f in sorted(Path(jdir).glob('w*.jsonl')):                    # M25-C
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == rarm:        # M25-C
                S[r['seed']] = int(r['success'])
    fails = []
    sp = A / 'summary.json'
    if not sp.exists():
        print(f'{arm}: summary.json missing'); return 1
    summ = json.loads(sp.read_text())
    eps = summ['episodes']
    if len(eps) != len(S):                                         # M25-C
        fails.append(f'{len(eps)} episodes')
    if summ.get('errors', 0) != 0:
        fails.append(f"errors={summ.get('errors')}")
    errf = sorted(A.glob('error_*.json'))
    if errf:
        fails.append(f'{len(errf)} error_*.json files')
    have = {p.parent.name: p for p in A.glob('cache/*/verdict_*.json')}
    ids = {json.loads(p.read_text())['id'] for p in A.glob('cache/*/verdict_*.json')}
    rows = []
    for e in eps:
        seed = int(Path(e['trajectory']).name.split('_ep')[1][:4])
        gr = e.get('grasp_results', [])
        miss = [g['id'] for g in gr if g['id'] not in ids]
        if miss:
            fails.append(f'seed {seed}: {len(miss)} grasp(s) without a verdict file')
        cov = not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0

        def v(key):
            return aggregate([dict(verdict=g[key]) for g in gr], task_success=e['task_success'],
                             coverage_complete=cov)['preservation']
        if int(bool(e['task_success'])) != S.get(seed, -1):
            fails.append(f'seed {seed}: success mismatch')
        rows.append(dict(seed=seed, success=S.get(seed), scored_grasp=int(len(gr) > 0), n_grasps=len(gr),
                         verdict=v(KIND(arm)), verdict_coupled=v('verdict'), verdict_raw=v('raw_verdict'),
                         load_N=';'.join(f"{g['observed_force_N']:.3f}" for g in gr),
                         grasp_verdicts=';'.join(f"{g[KIND(arm)]['status']}:{g[KIND(arm)].get('reason')}" for g in gr),
                         coverage=';'.join(e['coverage_reasons'])))
    rows.sort(key=lambda r: r['seed'])
    out_csv = F4 / 'assessment' / f'{arm}_episodes.csv'            # M25-C
    with open(out_csv, 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    if sum(1 for _ in open(out_csv)) != len(S) + 1:                 # M25-C
        fails.append('CSV rows != episodes')
    sg = [r for r in rows if r['scored_grasp']]
    c = Counter(r['verdict'] for r in sg)
    ss = sum(bool(r['success']) and r['verdict'] == 'safe' for r in rows)
    kc = sum(r['verdict_coupled'] == 'safe' for r in sg)
    pr = c['safe'] / len(sg) if sg else float('nan')
    print(f"## {arm} scored ({KIND(arm)}) - {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"scored grasps {len(sg)} | safe / damaged / unknown {c['safe']} / {c['damaged']} / {c['unknown']} | "
          f"PR {fr(c['safe'], len(sg))} | success-AND-safe {fr(ss, len(rows))} | coupled PR beside {fr(kc, len(sg))}")
    def other(a):                                                  # F5: PR of an arm already scored (from its CSV)
        p = F4 / 'assessment' / f'{a}_episodes.csv'
        if not p.exists():
            return None
        R = [r for r in csv.DictReader(open(p)) if r['scored_grasp'] == '1']
        return sum(r['verdict'] == 'safe' for r in R) / len(R) if R else float('nan')
    SS_FC3 = 31                                                       # F2 FC3 success-AND-safe, raw (registered)
    dec = {'RCM': [('R-2 part', 'PR(RCM) >= 0.80', pr >= .8), ('R-3', f'S&S(RCM) >= S&S(FC3) = {SS_FC3}', ss >= SS_FC3)],
           'RC1': [('R-2 part', 'PR(RC1) >= 0.80', pr >= .8)]}
    if arm == 'RC5X' and other('RC1') is not None:
        dec['RC5X'] = [('R-9', f'PR(RC5X) >= PR(RC1) = {other("RC1"):.3f}', pr >= other('RC1'))]
    for g, txt, ok in dec.get(arm, []):
        print(f'- {g}: {txt} -> {"HELD" if ok else "NOT HELD"} (PR {pr:.3f}, S&S {ss})')
    if fails:
        print(f'CHECKS FAILED for {arm}: ' + '; '.join(fails[:10]) + ' -> nothing deleted'); return 1
    print(f'checks passed: {len(S)} episodes, errors 0, no error files, every grasp has a verdict file, success matches, '
          f'CSV {out_csv.name} written')
    if PASS_LABEL:                                                 # T25-C
        (F4 / 'assessment' / f'{PASS_LABEL}.PASSED').write_text(f'{arm} {time.ctime()}\n')
    if not delete:
        return 0
    n_files, n_bytes = 0, 0
    for art in A.glob('cache/*/artifacts.json'):
        keep = set(json.loads(art.read_text()))
        case = art.parent / 'case'
        if not case.is_dir():
            continue
        for p in case.iterdir():
            if p.is_file() and f'case/{p.name}' not in keep:
                n_bytes += p.stat().st_size; n_files += 1
                os.remove(p)
    line = (f"{time.strftime('%Y-%m-%d %H:%M:%S')} {arm}: deleted solver scratch (case/ files not in artifacts.json) "
            f"under {A.relative_to(MPB)}/cache: {n_files} files, {n_bytes / 1e9:.2f} GB")
    with log.open('a') as f:
        f.write(line + '\n')
    print(line)
    return 0


PASS_LABEL = None
if __name__ == '__main__':
    PASS_LABEL = sys.argv[4] if len(sys.argv) > 4 and not sys.argv[4].startswith('--') else None
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3], '--no-delete' not in sys.argv))
