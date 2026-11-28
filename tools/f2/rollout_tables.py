"""JOB F2 REPORT items 2, 4, 6 from the rollouts (no solver). Definitions: results/f2/NOTES.md and F1 NOTES.md.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/f2/rollout_tables.py full
Writes results/f2/<stage>/tables/{per_episode.csv, rollout_tables.md}.

Unit = PARENT. A PARENT enters the arm tables only when all six forks have an episode record.
GRASP = 100 consecutive substeps (0.2 s) with SQUEEZE > 0 (F1 proxy). TWO-SIDED = first substep where both
fingers touch the egg (F1). UNBALANCED = |f_L - f_R|. Counts below are over the whole episode (the PARENT's prefix
up to the FORK POINT is shared by all arms).
"Solver load" = observed_force_N as the scorer computes it before solving (maniphysics.assessment.core.events.extract,
sustain 0.2 s, max drift 0.0005115 m for chicken-egg, as maniphysics.assessment.grasp.extract), one per event.
"""
import csv, json, math, sys
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/f2'))
import checks as C  # noqa: E402
from maniphysics.assessment.core.events import extract  # noqa: E402

ARMS = C.ARMS
Z, W, DT = 1.959964, 100, 0.002


def wilson(k, n):
    if n == 0:
        return (float('nan'), float('nan'))
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fr(k, n):
    lo, hi = wilson(k, n)
    return f'{k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]' if n else f'0/0'


def q4(v):
    v = np.asarray(v, float)
    if not v.size:
        return '-'
    a, b, c = np.percentile(v, [25, 50, 75])
    return f'{b:.3g} [{a:.3g}, {c:.3g}] max {v.max():.3g} (n {v.size})'


def grasp_mask(sq):
    on = sq > 0
    full = np.convolve(on, np.ones(W, int), 'valid') == W
    m = np.zeros(len(sq), bool)
    for i in np.flatnonzero(full):
        m[i:i + W] = True
    return m


def episode(root, R, arm, seed):
    r = R[(arm, seed)]
    z, s = C.load(root, arm, seed, r)
    e = np.load(root / arm / 'egg' / f'e_seed{seed:03d}.npz')
    fL, fR = z['contact_f_L'], z['contact_f_R']
    sq, ub = np.minimum(fL, fR), np.abs(fL - fR)
    gm = grasp_mask(sq)
    ts = C_first((fL > 0) & (fR > 0))
    wins = C.windows(z, s)
    nogr = []
    for c, _, op in wins:
        if op is None:
            continue
        a, b = C.row_of(z, c), C.row_of(z, op)
        if a is not None and b is not None and not gm[a:b].any():
            nogr.append(op - c)
    ev = extract(r['trajectory'], sustain_s=.2, max_drift_m=.0005115)['events']
    tab = e['support_N']                      # D3: egg against its support = floor + carton + basket
    return dict(arm=arm, seed=seed, success=int(r['success']), steps=r['steps'], grasp=int(gm.any()),
                closing_commands=int(np.sum(s['closing'])), nograsp_close_open_steps=nogr,
                solver_loads_N=[float(x['fL']) for x in ev],
                peak_sq_100ms_after_two_sided_N=(float(sq[ts:ts + 50].max()) if ts is not None else None),
                unbal_max_N=float(ub.max(initial=0)), table_peak_N=float(tab.max(initial=0)),
                table_s_above_20=float((tab > 20).sum() * DT), table_s_above_50=float((tab > 50).sum() * DT),
                table_s_above_100=float((tab > 100).sum() * DT), floor_peak_N=float(e['floor_N'].max(initial=0)),
                carton_peak_N=float(e['carton_N'].max(initial=0)), basket_peak_N=float(e['basket_N'].max(initial=0)),
                other_peak_N=float(e['other_N'].max(initial=0)))


def C_first(mask):
    i = np.flatnonzero(mask)
    return int(i[0]) if i.size else None


def main(stage):
    root = MPB / 'results/f2' / stage
    R = C.records(root)
    out = root / 'tables'
    out.mkdir(exist_ok=True)
    parents = sorted({s for (a, s) in R if a == 'PARENT'})
    nocl = sorted({json.loads(l)['seed'] for f in root.glob('w*.jsonl') for l in open(f)
                   if json.loads(l).get('kind') == 'no_closing_command'})
    errs = [json.loads(l) for f in root.glob('w*.jsonl') for l in open(f) if json.loads(l).get('kind') == 'error']
    full = [s for s in parents if all((a, s) in R for a in ARMS)]
    part = [s for s in parents if s not in full and s not in nocl]
    E = {(a, s): episode(root, R, a, s) for s in full for a in ['PARENT'] + ARMS}
    with open(out / 'per_episode.csv', 'w', newline='') as fh:
        keys = list(next(iter(E.values())))
        w = csv.DictWriter(fh, keys); w.writeheader()
        for k in sorted(E, key=lambda k: (k[1], k[0])):
            w.writerow({x: (';'.join(f'{v:.3f}' if isinstance(v, float) else str(v) for v in y) if isinstance(y, list) else y)
                        for x, y in E[k].items()})
    L = [f'# F2 rollout tables ({stage}); no solver', '',
         '## Item 2: inventory', '',
         f'- PARENTS run: {len(parents)} (seeds {parents[0]}-{parents[-1]})' if parents else '- PARENTS run: 0',
         f'- PARENTS with no CLOSING COMMAND (no forks): {len(nocl)} {nocl}',
         f'- PARENTS with all six forks (enter the tables): {len(full)}',
         f'- PARENTS with some forks missing (excluded): {len(part)} {part}',
         f'- fork errors recorded: {len(errs)} ' + '; '.join(f"{x['arm']} seed {x['seed']}: {x['error'][:120]}" for x in errs),
         '- forks per arm: ' + ', '.join(f'{a} {sum((a, s) in R for s in parents)}' for a in ARMS), '',
         '## Item 4: outcomes per arm (unit = PARENT with all six forks; Wilson 95 %)', '',
         '| arm | SR | episodes with GRASP | fails where REC-b succeeds | succeeds where REC-b fails | '
         'CLOSING COMMANDS / episode | steps CLOSING -> OPENING, no GRASP between | steps to success |',
         '|---|---|---|---|---|---|---|---|']
    rb = {s: E[('REC-b', s)]['success'] for s in full}
    for a in ['PARENT'] + ARMS:
        ep = [E[(a, s)] for s in full]
        ks = sum(x['success'] for x in ep)
        bs, bf = [s for s in full if rb[s]], [s for s in full if not rb[s]]
        L.append(f"| {a} | {fr(ks, len(ep))} | {sum(x['grasp'] for x in ep)} | "
                 f"{fr(sum(not E[(a, s)]['success'] for s in bs), len(bs))} | "
                 f"{fr(sum(E[(a, s)]['success'] for s in bf), len(bf))} | {q4([x['closing_commands'] for x in ep])} | "
                 f"{q4([v for x in ep for v in x['nograsp_close_open_steps']])} | "
                 f"{q4([x['steps'] for x in ep if x['success']])} |")
    L += ['', '## Item 6: loads per arm (all episodes of the arm; force in N, time in s)', '',
          '| arm | solver load per grasp event (observed_force_N) | episodes with a scorer event | '
          'peak SQUEEZE, first 100 ms after TWO-SIDED | episodes UNBALANCED > 100 N | peak egg-support force | '
          'time egg-support > 20 N | > 50 N | > 100 N | episodes with any > 20 / 50 / 100 N | peak vs floor | '
          'peak vs carton | peak vs basket | peak vs robot (non-pad) |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for a in ['PARENT'] + ARMS:
        ep = [E[(a, s)] for s in full]
        L.append(f"| {a} | {q4([v for x in ep for v in x['solver_loads_N']])} | "
                 f"{sum(bool(x['solver_loads_N']) for x in ep)} | "
                 f"{q4([x['peak_sq_100ms_after_two_sided_N'] for x in ep if x['peak_sq_100ms_after_two_sided_N'] is not None])} | "
                 f"{sum(x['unbal_max_N'] > 100 for x in ep)} | {q4([x['table_peak_N'] for x in ep])} | "
                 + ' | '.join(q4([x[f'table_s_above_{t}'] for x in ep]) for t in (20, 50, 100)) + ' | '
                 + ' / '.join(str(sum(x[f'table_s_above_{t}'] > 0 for x in ep)) for t in (20, 50, 100)) + ' | '
                 + ' | '.join(q4([x[k] for x in ep]) for k in ('floor_peak_N', 'carton_peak_N', 'basket_peak_N',
                                                                'other_peak_N')) + ' |')
    (out / 'rollout_tables.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main(sys.argv[1])
