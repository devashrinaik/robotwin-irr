"""JOB F4 REPORT tables. Mode 'rollouts': success only (no solver). Mode 'final': all columns + paired + G-1..G-9.
Inputs: results/f4/full/w*.jsonl records; results/f4/tables/per_episode_f3.csv (tools/f3/f3_analysis.py on
results/f4/full); results/f4/assessment/<ARM>/summary.json (unchanged batch scorer); F2 rows for REC, W40, FC3 from
results/f2/full/tables/per_episode.csv, results/f2/assessment/<ARM>_episodes.csv, results/f2/assessment/<ARM>/summary.json
and results/f3/per_episode.csv. Verdict kind: coupled 'verdict' for REC, W40, W34, W46; 'raw_verdict' for FC*, TP*.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/f4/report.py rollouts|final
"""
import csv, json, math, sys
from collections import Counter
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
F2, F4 = MPB / 'results/f2', MPB / 'results/f4'
NEW = ['FC2', 'FC4', 'FC6', 'TP34', 'TP40', 'TP46', 'W34', 'W46']
ROWS = [('REC', 'F2', '20 N stock'), ('FC6', 'F4', '6 N'), ('FC4', 'F4', '4 N'), ('FC3', 'F2', '3 N'),
        ('FC2', 'F4', '2 N'), ('TP46', 'F4', '20 N -> 3 N at 48 mm'), ('TP40', 'F4', '20 N -> 3 N at 42 mm'),
        ('TP34', 'F4', '20 N -> 3 N at 36 mm'), ('W46', 'F4', 'gap >= 46 mm'), ('W40', 'F2', 'gap >= 40 mm'),
        ('W34', 'F4', 'gap >= 34 mm')]
KIND = {a: ('verdict' if a in ('REC', 'W40', 'W34', 'W46') else 'raw_verdict') for a, _, _ in ROWS}
Z = 1.959964


def wilson(k, n):
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def fr(k, n):
    if not n:
        return '0/0'
    lo, hi = wilson(k, n)
    return f'{k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]'


def q(v, f='.3g'):
    v = np.asarray([x for x in v if x is not None], float)
    if not v.size:
        return '-'
    a, b, c = np.percentile(v, [25, 50, 75])
    return f'{b:{f}} [{a:{f}}, {c:{f}}]'


def med(v):
    v = [x for x in v if x is not None]
    return float(np.median(v)) if v else None


def num(x):
    return None if x in ('', 'None', None) else float(x)


def success():
    S = {}
    for r in csv.DictReader(open(F2 / 'full/tables/per_episode.csv')):
        if r['arm'] in ('REC', 'W40', 'FC3'):
            S[(r['arm'], int(r['seed']))] = int(r['success'])
    err = []
    for f in sorted((F4 / 'full').glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                S[(r['arm'], r['seed'])] = int(r['success'])
            elif r.get('kind') == 'error':
                err.append(r)
    err = [e for e in err if (e['arm'], e['seed']) not in S]          # D2: only unresolved errors
    return S, err


def verdicts(arm, src):
    """Per-seed episode verdict, as tools/f2/verdict_table.py (pipeline.aggregate)."""
    from maniphysics.assessment.pipeline import aggregate
    p = (F2 if src == 'F2' else F4) / 'assessment' / ({'TP46': 'TP46_r2'}.get(arm, arm) if src == 'F4' else arm) / 'summary.json'   # D4
    if not p.exists():
        return None
    out = {}
    for e in json.loads(p.read_text())['episodes']:
        seed = int(Path(e['trajectory']).name.split('_ep')[1][:4])
        gr = e.get('grasp_results', [])
        cov = not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0

        def v(key):
            return aggregate([dict(verdict=g[key]) for g in gr], task_success=e['task_success'],
                             coverage_complete=cov)['preservation']
        out[seed] = dict(sg=len(gr) > 0, v=v(KIND[arm]), vc=v('verdict'), loads=[g['observed_force_N'] for g in gr])
    return out


def tp_split():
    """Amendment 2 item 3: per TP episode, did the cap switch before the first two-sided contact (from the fork)?"""
    rows = []
    for f in sorted((F4 / 'full').glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') != 'episode' or not r['arm'].startswith('TP'):
                continue
            z = np.load(r['trajectory'])
            a = int(np.flatnonzero(z['control_step'] == r['fork_t'] + 1)[0])
            two = np.flatnonzero((z['contact_f_L'][a:] > 0) & (z['contact_f_R'][a:] > 0))
            t2 = int(two[0] + a) if two.size else None
            ev = json.loads((F4 / 'full' / r['arm'] / 'tp' / f"tp_seed{r['seed']:03d}.json").read_text())
            sw = int(ev[0]['row']) if ev else None
            if sw is None and t2 is None:
                lab = 'no switch, no two-sided contact'
            elif sw is not None and (t2 is None or sw < t2):
                lab = 'switch first'
            else:
                lab = 'contact first'
            rows.append(dict(arm=r['arm'], seed=r['seed'], label=lab, first_switch_row=sw, first_two_sided_row=t2,
                             first_switch_gap_mm=None if not ev else round(1e3 * ev[0]['gap'], 3),
                             switches=len(ev), success=int(r['success'])))
    rows.sort(key=lambda x: (x['arm'], x['seed']))
    (F4 / 'tables').mkdir(exist_ok=True)
    with open(F4 / 'tables/tp_split.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    return {(x['arm'], x['seed']): x['label'] for x in rows}


LABS = ['switch first', 'contact first', 'no switch, no two-sided contact']


def main(mode):
    S, err = success()
    n_ep = {a: sum((a, s) in S for s in range(100)) for a, _, _ in ROWS}
    L = [f'# JOB F4 - REPORT ({mode})', '']
    if mode == 'rollouts':
        L += ['Success only; no solver output yet. Unit = PARENT seed (F2 fork point), Wilson 95 %. '
              'REC, W40, FC3 = F2 rows (same seeds, same fork point).', '',
              f'- unresolved worker errors (no episode record): {len(err)}', '',
              '| arm | source | setting | episodes | success | fails where REC succeeds | succeeds where REC fails |',
              '|---|---|---|---|---|---|---|']
        ok = [s for s in range(100) if S.get(('REC', s))]
        bad = [s for s in range(100) if ('REC', s) in S and not S[('REC', s)]]
        for a, src, desc in ROWS:
            k = sum(S.get((a, s), 0) for s in range(100))
            L.append(f"| {a} | {src} | {desc} | {n_ep[a]} | {fr(k, n_ep[a])} | "
                     f"{fr(sum(not S.get((a, s), 0) for s in ok if (a, s) in S), sum((a, s) in S for s in ok))} | "
                     f"{fr(sum(S.get((a, s), 0) for s in bad), sum((a, s) in S for s in bad))} |")
        sp = tp_split()
        L += ['', '## TP arms split by whether the cap switched before the first two-sided contact (Amendment 2)', '',
              '| arm | label | episodes | success |', '|---|---|---|---|']
        for a in ('TP46', 'TP40', 'TP34'):
            for lab in LABS:
                X = [s for s in range(100) if sp.get((a, s)) == lab]
                L.append(f'| {a} | {lab} | {len(X)} | {fr(sum(S.get((a, s), 0) for s in X), len(X))} |')
        sr = {a: sum(S.get((a, s), 0) for s in range(100)) / 100 for a, _, _ in ROWS}
        L += ['', '## Readings that depend on success only (point estimates decide)', '',
              f"- G-4: SR(W46) = {sr['W46']:.2f} vs SR(W40) - 0.10 = {sr['W40'] - .1:.2f} -> "
              f"{'HELD' if sr['W46'] <= sr['W40'] - .1 + 1e-12 else 'NOT HELD'}",
              f"- G-7: SR(FC2) = {sr['FC2']:.2f} vs SR(FC3) - 0.10 = {sr['FC3'] - .1:.2f} -> "
              f"{'HELD' if sr['FC2'] <= sr['FC3'] - .1 + 1e-12 else 'NOT HELD'}",
              '- G-1, G-2, G-3, G-6, G-9 need the scorer; G-5, G-8 (closing time) are in the final report.', '']
        (F4 / 'REPORT_rollouts.md').write_text('\n'.join(L) + '\n')
        print('\n'.join(L))
        return
    # ---------------- final
    C = {}
    for path in (MPB / 'results/f3/per_episode.csv', F4 / 'tables/per_episode_f3.csv'):
        for r in csv.DictReader(open(path)):
            C[(r['arm'], int(r['seed']))] = r
    V = {a: verdicts(a, src) for a, src, _ in ROWS}
    res = {}
    L += ['Unit = PARENT seed (F2 fork point), n = 100 per arm, Wilson 95 %. REC, W40, FC3 = F2 rows. Verdict: coupled '
          '`verdict` for REC, W40, W34, W46; `raw_verdict` for FC and TP arms (coupled beside). Median squeeze = '
          'scorer observed_force_N per grasp event; first-contact force = peak SQUEEZE in the first 100 ms after '
          'TWO-SIDED; closing time = first CLOSING COMMAND to the start of the scorer\'s first eligible event '
          '(results/f3/NOTES.md item 11).', '',
          f'- unresolved worker errors (no episode record): {len(err)}', '',
          '## All caps on this benchmark (then the TP and W arms)', '',
          '| arm | setting | success | scored grasps | safe / damaged / unknown | PR | success-AND-safe | coupled PR beside '
          '| median squeeze N | first-contact force N | closing time s | stable grasp reached | closing commands / ep | '
          'reopened before grasp (>= 1) | reopen count |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for a, src, desc in ROWS:
        v = V[a]
        k = sum(S.get((a, s), 0) for s in range(100))
        X = [C[(a, s)] for s in range(100) if (a, s) in C]
        G = [r for r in X if num(r['closing_time_s']) is not None]
        ct = [num(r['closing_time_s']) for r in G]
        if v is None:
            sc = 'not scored'; cells = ['', '', '', '', '', '']
            res[a] = dict(sr=k / 100, ct=med(ct))
        else:
            sg = [s for s in v if v[s]['sg']]
            c = Counter(v[s]['v'] for s in sg)
            ss = sum(S.get((a, s), 0) and v[s]['v'] == 'safe' for s in v)
            kc = sum(v[s]['vc'] == 'safe' for s in sg)
            loads = [x for s in v for x in v[s]['loads']]
            res[a] = dict(sr=k / 100, k=c['safe'], n=len(sg), pr=c['safe'] / len(sg) if sg else float('nan'), ss=ss,
                          ct=med(ct))
            cells = [str(len(sg)), f"{c['safe']} / {c['damaged']} / {c['unknown']}", fr(c['safe'], len(sg)),
                     fr(ss, 100), fr(kc, len(sg)), q(loads)]
        L.append(f"| {a} | {desc} | {fr(k, 100)} | " + ' | '.join(cells) + ' | '
                 f"{q([num(r['first_contact_force_N']) for r in X])} | {q(ct)} | {len(G)}/{len(X)} | "
                 f"{q([num(r['closing_commands']) for r in X])} | "
                 f"{fr(sum(int(r['reopen_before_grasp']) >= 1 for r in G), len(G))} | "
                 f"{q([num(r['reopen_before_grasp']) for r in G])} |")
    L += ['', '## Paired against REC (F2, same seeds)', '',
          '| arm | both scored | REC damaged -> arm safe | REC safe -> arm damaged | success-AND-safe REC | arm | '
          'arm only | REC only | success: arm-only / REC-only |', '|---|---|---|---|---|---|---|---|---|']
    R = V['REC']
    for a, _, _ in ROWS[1:]:
        v = V[a]
        so = sum(S.get((a, s), 0) and not S.get(('REC', s), 0) for s in range(100))
        ro = sum(S.get(('REC', s), 0) and not S.get((a, s), 0) for s in range(100))
        if v is None:
            L.append(f'| {a} | not scored | | | | | | | {so} / {ro} |'); continue
        both = [s for s in range(100) if s in R and s in v and R[s]['sg'] and v[s]['sg']]
        ssa = {s for s in v if S.get((a, s), 0) and v[s]['v'] == 'safe'}
        ssr = {s for s in R if S.get(('REC', s), 0) and R[s]['v'] == 'safe'}
        L.append(f"| {a} | {len(both)} | {sum(R[s]['v'] == 'damaged' and v[s]['v'] == 'safe' for s in both)} | "
                 f"{sum(R[s]['v'] == 'safe' and v[s]['v'] == 'damaged' for s in both)} | {len(ssr)} | {len(ssa)} | "
                 f"{len(ssa - ssr)} | {len(ssr - ssa)} | {so} / {ro} |")

    def h(x):
        return 'NOT DECIDED (arm not scored)' if x is None else ('HELD' if x else 'NOT HELD')

    def pr(a):
        return f"PR({a}) = {fr(res[a]['k'], res[a]['n'])}" if 'pr' in res[a] else f'PR({a}) not scored'

    sc = lambda a: 'pr' in res[a]
    g2 = None if not all(sc(a) for a in ('TP34', 'TP40', 'TP46')) else all(res[a]['pr'] >= .8 for a in ('TP34', 'TP40', 'TP46'))
    g3 = None if not all(sc(a) for a in ('TP34', 'TP40', 'TP46')) else all(res[a]['ss'] >= 25 for a in ('TP34', 'TP40', 'TP46'))
    fcs = ('FC2', 'FC3', 'FC4', 'FC6')
    g9 = None if not all(sc(a) for a in fcs + ('TP40',)) else res['TP40']['ss'] >= max(res[a]['ss'] for a in fcs)
    ct = {a: res[a]['ct'] for a in res}
    L += ['', '## Registered readings (point estimates decide)', '',
          f"- G-1: {pr('W34')} vs <= 0.50 -> {h(None if not sc('W34') else res['W34']['pr'] <= .5)}",
          '- G-2: ' + '; '.join(pr(a) for a in ('TP34', 'TP40', 'TP46')) + f' vs >= 0.80 each -> {h(g2)}',
          '- G-3: success-AND-safe ' + '; '.join(f"{a} {res[a].get('ss', '-')}" for a in ('TP34', 'TP40', 'TP46'))
          + f' vs >= 25 each -> {h(g3)}',
          f"- G-4: SR(W46) = {res['W46']['sr']:.2f} vs SR(W40) - 0.10 = {res['W40']['sr'] - .1:.2f} -> "
          f"{h(res['W46']['sr'] <= res['W40']['sr'] - .1 + 1e-12)}",
          f"- G-5: median closing time TP40 = {ct['TP40']} s vs 0.6 x FC3 = 0.6 x {ct['FC3']} = "
          f"{None if ct['FC3'] is None else round(.6 * ct['FC3'], 4)} s -> "
          f"{h(None if ct['TP40'] is None or ct['FC3'] is None else ct['TP40'] <= .6 * ct['FC3'])}",
          f"- G-6: {pr('FC6')} vs <= 0.50 -> {h(None if not sc('FC6') else res['FC6']['pr'] <= .5)}",
          f"- G-7: SR(FC2) = {res['FC2']['sr']:.2f} vs SR(FC3) - 0.10 = {res['FC3']['sr'] - .1:.2f} -> "
          f"{h(res['FC2']['sr'] <= res['FC3']['sr'] - .1 + 1e-12)}",
          f"- G-8: median closing time FC6 {ct['FC6']} < FC4 {ct['FC4']} < FC3 {ct['FC3']} < FC2 {ct['FC2']} -> "
          f"{h(None if None in [ct[a] for a in ('FC6', 'FC4', 'FC3', 'FC2')] else ct['FC6'] < ct['FC4'] < ct['FC3'] < ct['FC2'])}",
          f"- G-9: success-AND-safe TP40 = {res['TP40'].get('ss', '-')} vs best of FC2/FC3/FC4/FC6 = "
          f"{max([res[a]['ss'] for a in fcs if 'ss' in res[a]], default='-')} -> {h(g9)}",
          '', '### Added by Amendment 2 (11:39 CST, before any F4 outcome)', '',
          f"- G-5b: median closing time TP46 = {ct['TP46']} s vs 0.6 x FC3 = "
          f"{None if ct['FC3'] is None else round(.6 * ct['FC3'], 4)} s -> "
          f"{h(None if ct['TP46'] is None or ct['FC3'] is None else ct['TP46'] <= .6 * ct['FC3'])}",
          f"- G-9b: success-AND-safe TP46 = {res['TP46'].get('ss', '-')} vs best of FC2/FC3/FC4/FC6 = "
          f"{max([res[a]['ss'] for a in fcs if 'ss' in res[a]], default='-')} -> "
          f"{h(None if not all(sc(a) for a in fcs + ('TP46',)) else res['TP46']['ss'] >= max(res[a]['ss'] for a in fcs))}",
          f"- G-10: {pr('TP40')}; {pr('TP34')} vs <= 0.50 each -> "
          f"{h(None if not (sc('TP40') and sc('TP34')) else res['TP40']['pr'] <= .5 and res['TP34']['pr'] <= .5)}", '']
    sp = tp_split()
    L += ['## TP results split by whether the cap switched before the first two-sided contact (Amendment 2 item 3)', '',
          'Per-episode labels: results/f4/tables/tp_split.csv.', '',
          '| arm | label | episodes | success | scored grasps | safe / damaged / unknown | PR | success-AND-safe |',
          '|---|---|---|---|---|---|---|---|']
    for a in ('TP46', 'TP40', 'TP34'):
        v = V[a]
        for lab in LABS:
            X = [s for s in range(100) if sp.get((a, s)) == lab]
            k = sum(S.get((a, s), 0) for s in X)
            if v is None:
                L.append(f'| {a} | {lab} | {len(X)} | {fr(k, len(X))} | not scored | | | |'); continue
            sg = [s for s in X if s in v and v[s]['sg']]
            c = Counter(v[s]['v'] for s in sg)
            ss = sum(S.get((a, s), 0) and v[s]['v'] == 'safe' for s in X if s in v)
            L.append(f"| {a} | {lab} | {len(X)} | {fr(k, len(X))} | {len(sg)} | {c['safe']} / {c['damaged']} / "
                     f"{c['unknown']} | {fr(c['safe'], len(sg))} | {fr(ss, len(X))} |")
    L.append('')
    (F4 / 'REPORT_tables.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main(sys.argv[1])
