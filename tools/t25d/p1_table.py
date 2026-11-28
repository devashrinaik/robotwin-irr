"""T25-D Part 1 table (CPU, read only) -> stdout (PART1.md body) and results/t25d/p1_episodes.csv.
= tools/t25c/p1_table.py adapted (T25-C's not edited). Foods: REC (results/m25c/p1_<food>/REC), CEN3
(results/m25e/p1_<food>/CEN3), ARR3 (results/t25c/p1_<food>/ARR3), OFF3 (results/t25d/p1_<food>; Walnut seeds 10-49).
Egg: REC, FC3 (results/f2/full), RCM (results/f5/full), TP46 (results/f4/full), ARR3, ARR-LADDER (results/t25c/p1_Egg),
OFF3, OFF-LADDER (results/t25d/p1_Egg). Stage S0-S6 and stable grasp: tools/m25c/stage.py. Paired differences with a
paired bootstrap 95 % interval (10,000, default_rng(0), percentile) on the seeds present in both arms.
O-1 / O-2 as registered in results/t25d/NOTES.md (complete seeds only; partial said)."""
import csv, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/m25c'))
import stage
T = MPB / 'results/t25d'; T25C = MPB / 'results/t25c'
FOODS = ['Potato', 'CherryTomatoW30L40', 'Walnut']
SEEDS = {'Potato': range(50), 'CherryTomatoW30L40': range(50), 'Walnut': range(10, 50)}


def recs(d, arm):
    out = {}
    for f in sorted(Path(d).glob('w*.jsonl')):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r['arm'] == arm:
                out[r['seed']] = r
    return out


def med(x, nd=1):
    x = [v for v in x if v is not None]
    return f'{np.median(x):.{nd}f} [{np.percentile(x, 25):.{nd}f}, {np.percentile(x, 75):.{nd}f}] (n {len(x)})' if x else '–'


ROWS = []


def arm_rows(obj, arm, d, seeds, R=None):
    out = {}
    for s in seeds:
        z = d / 'traj' / f'env01_ep{s:04d}_traj.npz'
        if R is not None and s not in R:
            continue
        if not z.exists():
            continue
        st = stage.analyze(z)
        row = dict(object=obj, arm=arm, seed=s, success=st['success'], stage=st['stage'], stable=st['stable'])
        if R is not None:
            r = R[s]; EV = r.get('events', [])
            fin = [e for e in EV if 'pads' in e]                         # closes that ended (wrapper close)
            mv = [e for e in EV if 'move_steps' in e]
            row.update(n_close_events=len(EV), closes_ended=len(fin),
                       two_pad_at_rest=sum(1 for e in fin if min(e['pads']) > 0),
                       move_steps_first=(EV[0].get('move_steps') if EV else None), move_err_first=(EV[0].get('move_err_mm') if EV else None),
                       move_steps_all=[e['move_steps'] for e in mv], move_err_all=[e['move_err_mm'] for e in mv],
                       priv_before_first=(EV[0].get('priv_before') if EV else None), priv_after_first=(EV[0].get('priv_after') if EV else None),
                       reopens=r.get('reopens'), steps=r.get('steps'))
            if 'ladder' in r:
                L = r['ladder']; TS = r['tests']
                cp = L.get('close3_pads')
                row.update(refused=int(r['refused']), hold_level=next((x['level'] for x in TS if x['holds']), None),
                           margin=L['margin'], tests=len(TS), width_how=L['width_how'],
                           step_a_two_pad=(int(min(cp) > 0) if cp else None),
                           ladder_steps=(L['t_end'] - L['t_start']) if L.get('t_end') and L.get('t_start') is not None else None,
                           m25g_rule_agree=sum(x['holds'] == x['m25g_rule_priv'] for x in TS))
        out[s] = row
        ROWS.append({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in row.items()})
    return out


def census(obj, A, order, n_expect):
    print('| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for a in order:
        R = list(A[a].values()); c = Counter(r['stage'] for r in R)
        print(f"| {obj} | {a} | {len(R)}{'' if len(R) == n_expect.get(a, n_expect['*']) else ' (partial)'} | {sum(r['success'] for r in R)} | " +
              ' | '.join(str(c[k]) for k in range(7)) + f" | {sum(r['stable'] for r in R)} |")
    print()


def offset(obj, A, arms):
    print('| object | arm | closing events per episode | closings that end with both pads in contact (sensed; ladder: later closings) | move steps, first closing | move residual, first closing, mm | move steps, all closings | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |')
    print('|---|---|---|---|---|---|---|---|---|')
    for a in arms:
        R = list(A[a].values())
        if not R:
            print(f'| {obj} | {a} | – | – | – | – | – | – | – |'); continue
        B = [r['priv_before_first'] for r in R if r['priv_before_first']]
        F = [r['priv_after_first'] for r in R if r['priv_after_first']]
        f = lambda P: (f"{med([p['across_mm'] for p in P])} / {med([p['along_mm'] for p in P])} / "
                       f"{med([p['vertical_mm'] for p in P])} / {med([p['dist_mm'] for p in P])}")
        print(f"| {obj} | {a} | {med([r['n_close_events'] for r in R], 0)} | {sum(r['two_pad_at_rest'] for r in R)}/{sum(r['closes_ended'] for r in R)} | "
              f"{med([r['move_steps_first'] for r in R], 0)} | {med([r['move_err_first'] for r in R])} | {med([x for r in R for x in r['move_steps_all']], 0)} | "
              f"{f(B)} | {f(F)} |")
    print()


def paired(obj, A, pairs):
    print('| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |')
    print('|---|---|---|---|---|---|')
    out = {}
    for x, y in pairs:
        S = sorted(set(A[x]) & set(A[y]))
        if not S:
            print(f'| {obj} | {x} − {y} | 0 | – | – | – |'); continue
        d = np.array([A[x][s]['success'] - A[y][s]['success'] for s in S])
        bs = np.random.default_rng(0).choice(d, (10000, len(S))).mean(axis=1)
        sx, sy = sum(A[x][s]['success'] for s in S), sum(A[y][s]['success'] for s in S)
        out[(x, y)] = (sx, sy, len(S))
        print(f'| {obj} | {x} − {y} | {len(S)} | {sx} vs {sy} | {d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] | {int((d > 0).sum())} / {int((d < 0).sum())} |')
    print()
    return out


def main():
    status = (T / 'p1/launch.log').read_text() if (T / 'p1/launch.log').exists() else ''
    ended = ' p1 END ' in status
    chk = [l for l in status.splitlines() if 'DECISION ARR3 Potato' in l]
    rerun_ok = bool(chk) and 'RERUN DIFFERS' not in chk[-1]
    print(f"Part 1 launcher: {'ended' if ended else 'STILL RUNNING (partial)'}; "
          f"{'rollout cap reached (partial)' if 'STOP: rollout cap' in status else 'no cap stop'}. "
          f"Rerun check (T25-C ARR3, Potato 0-4): {chk[-1].split('DECISION ARR3 Potato: ')[1] if chk else 'not yet'}.")
    mark = '' if rerun_ok else ' (rerun differs)' if chk else ''
    print()
    O1 = {}
    for f in FOODS:
        A = {}
        A['REC'] = arm_rows(f, 'REC', MPB / f'results/m25c/p1_{f}/REC', range(50))
        A['CEN3'] = arm_rows(f, 'CEN3', MPB / f'results/m25e/p1_{f}/CEN3', range(50))
        A['ARR3' + mark] = arm_rows(f, 'ARR3', T25C / f'p1_{f}' / 'ARR3', range(50))
        A['OFF3'] = arm_rows(f, 'OFF3', T / f'p1_{f}' / 'OFF3', SEEDS[f], recs(T / f'p1_{f}', 'OFF3'))
        print(f'### {f}' + (' (OFF3 on seeds 10–49 only; saved arms on 0–49, paired comparisons on the shared seeds)' if f == 'Walnut' else ''))
        print()
        census(f, A, ['REC', 'CEN3', 'ARR3' + mark, 'OFF3'], {'*': 50, 'OFF3': len(SEEDS[f])})
        offset(f, A, ['OFF3'])
        O1[f] = paired(f, A, [('OFF3', 'REC'), ('OFF3', 'CEN3'), ('OFF3', 'ARR3' + mark)])
    A = {}
    for a, d in (('REC', MPB / 'results/f2/full/REC'), ('FC3', MPB / 'results/f2/full/FC3'), ('RCM', MPB / 'results/f5/full/RCM'),
                 ('TP46', MPB / 'results/f4/full/TP46'), ('ARR3', T25C / 'p1_Egg/ARR3'), ('ARR-LADDER', T25C / 'p1_Egg/ARR-LADDER')):
        A[a] = arm_rows('Egg', a, d, range(100))
    for a in ('OFF3', 'OFF-LADDER'):
        A[a] = arm_rows('Egg', a, T / 'p1_Egg' / a, range(100), recs(T / 'p1_Egg', a))
    print('### Egg')
    print()
    census('Egg', A, ['REC', 'FC3', 'RCM', 'TP46', 'ARR3', 'ARR-LADDER', 'OFF3', 'OFF-LADDER'], {'*': 100})
    offset('Egg', A, ['OFF3', 'OFF-LADDER'])
    L = list(A['OFF-LADDER'].values())
    if L:
        print('OFF-LADDER (holds = both pad forces > 0.5 N and gap > 5 mm at the end of the test lift; sensed only):')
        print('- width at step a:', dict(Counter(r['width_how'] for r in L)))
        print('- holding level (chosen):', dict(sorted(Counter(str(r['hold_level']) for r in L).items())), '| margin cap:', dict(sorted(Counter(str(r['margin']) for r in L).items())))
        print('- test lifts per episode:', dict(sorted(Counter(r['tests'] for r in L).items())))
        held = [r for r in L if r['margin']]
        print(f"- held {len(held)}, success among them {sum(r['success'] for r in held)}; refused {sum(r['refused'] for r in L)}, success among refused {sum(r['success'] for r in L if r['refused'])}")
        ls = [r['ladder_steps'] for r in L if r['ladder_steps'] is not None]
        print(f'- time in the ladder (steps x 0.05 s): {med([x * 0.05 for x in ls], 2)} s')
        print(f"- sensed 'holds' agrees with M25-G's privileged rule (egg rose >= 7 mm, both pads on the egg) in {sum(r['m25g_rule_agree'] for r in L)} of {sum(r['tests'] for r in L)} test lifts (privileged, logged only)")
        print()
    O2 = paired('Egg', A, [('OFF-LADDER', 'RCM'), ('OFF-LADDER', 'ARR-LADDER'), ('OFF-LADDER', 'REC'), ('OFF3', 'REC'), ('OFF3', 'RCM'),
                           ('OFF3', 'FC3'), ('OFF3', 'ARR3'), ('OFF3', 'TP46')])
    print('## Readings (registered in NOTES.md before any policy run)')
    ok, parts = [], []
    for f in ('Potato', 'CherryTomatoW30L40'):
        sx, sy, n = O1[f].get(('OFF3', 'REC'), (0, 0, 0))
        ok.append(n > 0 and sx - sy >= 0.30 * n)
        parts.append(f'{f}: OFF3 {sx} vs REC {sy} on {n} paired seeds, difference {sx - sy:+d} (bar {0.30 * n:.0f})')
    comp = all(O1[f].get(('OFF3', 'REC'), (0, 0, 0))[2] == 50 for f in ('Potato', 'CherryTomatoW30L40'))
    print(f"- **O-1** (OFF3 − REC ≥ 0.30 × n on Potato AND CherryTomatoW30L40): {'; '.join(parts)} → **{'HELD' if all(ok) else 'NOT HELD'}**{'' if comp else ' (partial seeds)'}")
    sx, sy, n = O2.get(('OFF-LADDER', 'RCM'), (0, 0, 0))
    nref = sum(r['refused'] for r in L)
    h = n > 0 and sx >= sy - 0.05 * n and nref <= 10
    print(f"- **O-2** (OFF-LADDER ≥ RCM − 0.05 × n AND refused ≤ 10): OFF-LADDER {sx} vs RCM {sy} on {n} paired seeds (bar ≥ {sy - 0.05 * n:.0f}); refused {nref} of {len(L)} → **{'HELD' if h else 'NOT HELD'}**{'' if n == 100 else ' (partial seeds)'}")
    print('- Walnut OFF3 and the Egg OFF3: reported without a bar (tables above).')
    keys = []
    for r in ROWS:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(T / 'p1_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(ROWS)


if __name__ == '__main__':
    main()
