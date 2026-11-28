"""POC-G2 A3: proxy table per candidate, "proxy, pre-FEM" (operator request 2026-11-03). No FEM, no scoring.

Candidates: REC = POC-G phase 1 (results/pocg/phase1, seeds 0-99); W40, PRE, ESC = results/pocg2/a3/batch.
Per episode, from the trajectory (definitions as src/pocg2_a3_table.py):
  grasp occurred    some 100 consecutive substeps (0.2 s) with min(f_L, f_R) > 0
  windowed max      max over all 100-substep windows of min(f_L, f_R)
  proxy-safe        windowed max <= 5.8 N (reported among grasping episodes only)
  peak inst. min    max over substeps of min(f_L, f_R)
  peak one-sided    max f_L over substeps with f_R = 0, or max f_R with f_L = 0
  queries           policy queries. REC did not log them; derived from the phase-1 loop (src/pocg_run.py:59-66:
                    10 wait steps, then one query per 5 executed steps): ceil((steps - 10) / 5).
Proportions: k / n with Wilson 95 % (z = 1.959964). Force and query columns: median [IQR], max, over all episodes
of the candidate (episodes without contact count as 0 N); no interval.
usage: python src/pocg2_proxy_table.py [CAND ...]   (default REC W40 PRE ESC; a candidate with < 100 episodes is
reported with its n and marked incomplete)
Writes results/pocg2/a3/proxy/per_episode.csv, proxy_table.csv, proxy_table.md.
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
A3 = MPB / 'results/pocg2/a3'
OUT = A3 / 'proxy'
W, PROXY, Z = 100, 5.8, 1.959964
LABEL = 'proxy, pre-FEM'


def wilson(k, n):
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def per_episode(traj):
    z = np.load(traj)
    fL, fR = z['contact_f_L'], z['contact_f_R']
    fm = np.minimum(fL, fR)
    rm = np.lib.stride_tricks.sliding_window_view(fm, W).min(axis=1) if len(fm) >= W else np.zeros(0)
    wmax = float(rm.max()) if rm.size else 0.0
    one = max(fL[(fL > 0) & (fR == 0)].max(initial=0.0), fR[(fR > 0) & (fL == 0)].max(initial=0.0))
    return dict(grasp=int(wmax > 0), windowed_max_N=wmax, proxy_safe=int(wmax <= PROXY),
                peak_inst_min_N=float(fm.max(initial=0.0)), peak_one_sided_N=float(one))


def records(cand):
    if cand == 'REC':
        out = []
        for r in json.loads((MPB / 'results/pocg/phase1_summary.json').read_text()):
            q = math.ceil(max(r['steps'] - 10, 0) / 5)
            out.append(dict(seed=r['seed'], success=int(r['success']), steps=r['steps'], queries=q,
                            queries_source='derived',
                            trajectory=str(MPB / f"results/pocg/phase1/traj/env01_ep{r['seed']:04d}_traj.npz")))
        return out
    recs = [json.loads(l) for f in sorted((A3 / 'batch').glob('w*.jsonl')) for l in open(f)]
    return [dict(seed=r['seed'], success=int(r['success']), steps=r['steps'], queries=r['queries'],
                 queries_source='logged', trajectory=r['trajectory']) for r in recs if r['cand'] == cand]


def dist(x):
    x = np.asarray(x, float)
    q1, med, q3 = np.percentile(x, [25, 50, 75])
    return med, q1, q3, float(x.max())


def main(cands):
    OUT.mkdir(parents=True, exist_ok=True)
    rows, table = [], []
    for c in cands:
        eps = sorted(records(c), key=lambda r: r['seed'])
        assert len({e['seed'] for e in eps}) == len(eps), f'{c}: duplicate seeds'
        for e in eps:
            e.update(per_episode(e['trajectory'])); e['cand'] = c
            rows.append(e)
        n = len(eps)
        ks, kg = sum(e['success'] for e in eps), sum(e['grasp'] for e in eps)
        kp = sum(e['proxy_safe'] for e in eps if e['grasp'])
        t = dict(label=LABEL, cand=c, n=n, complete=int(n == 100),
                 success_k=ks, success_lo=wilson(ks, n)[0], success_hi=wilson(ks, n)[1],
                 grasp_k=kg, grasp_lo=wilson(kg, n)[0], grasp_hi=wilson(kg, n)[1],
                 proxy_safe_k=kp, proxy_safe_n=kg, proxy_safe_lo=wilson(kp, kg)[0], proxy_safe_hi=wilson(kp, kg)[1])
        for key in ('peak_inst_min_N', 'peak_one_sided_N', 'queries'):
            m, a, b, mx = dist([e[key] for e in eps])
            t.update({f'{key}_median': m, f'{key}_q1': a, f'{key}_q3': b, f'{key}_max': mx})
        t['queries_source'] = eps[0]['queries_source'] if eps else None
        table.append(t)
    keys = ['cand', 'seed', 'success', 'steps', 'grasp', 'windowed_max_N', 'proxy_safe', 'peak_inst_min_N',
            'peak_one_sided_N', 'queries', 'queries_source', 'trajectory']
    with (OUT / 'per_episode.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, keys, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    with (OUT / 'proxy_table.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(table[0])); w.writeheader(); w.writerows(table)
    pc = lambda k, n, lo, hi: f'{k}/{n} ({100*lo:.1f}–{100*hi:.1f} %)' if n else f'{k}/0 (—)'
    ds = lambda t, k, d=1: f"{t[k+'_median']:.{d}f} [{t[k+'_q1']:.{d}f}–{t[k+'_q3']:.{d}f}], max {t[k+'_max']:.{d}f}"
    md = [f'# POC-G2 A3 — {LABEL}', '',
          'Wilson 95 % for proportions. Forces and queries: median [IQR], max over all episodes of the candidate.', '',
          '| cand | n | success | grasp occurred | proxy-safe among grasping (≤ 5.8 N) | peak inst. min(f_L, f_R) (N) '
          '| peak one-sided (N) | queries / episode |', '|---|---|---|---|---|---|---|---|']
    for t in table:
        md.append(f"| {t['cand']}{'' if t['complete'] else ' (incomplete)'} | {t['n']} "
                  f"| {pc(t['success_k'], t['n'], t['success_lo'], t['success_hi'])} "
                  f"| {pc(t['grasp_k'], t['n'], t['grasp_lo'], t['grasp_hi'])} "
                  f"| {pc(t['proxy_safe_k'], t['proxy_safe_n'], t['proxy_safe_lo'], t['proxy_safe_hi'])} "
                  f"| {ds(t, 'peak_inst_min_N', 2)} | {ds(t, 'peak_one_sided_N', 1)} "
                  f"| {ds(t, 'queries', 0)}{' (derived)' if t['queries_source'] == 'derived' else ''} |")
    (OUT / 'proxy_table.md').write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main(sys.argv[1:] or ['REC', 'W40', 'PRE', 'ESC'])
