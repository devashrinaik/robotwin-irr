"""N26-F PART5.md (CPU, read only): block C of Amendment 1 — hidden weight on sturdy objects, and a fixed 2 N cap
(pi05_libero, stored offset (-20, 0) mm). Tables as N26-D Part 1 (tools/n26d/tabd.py, unchanged): census, outcome,
sustained two-pad squeeze, paired differences with bootstrap 95 % intervals. H-1, H-2 as registered in NOTES.md.
-> stdout and results/n26f/p5_episodes.csv"""
import json, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26d'))
from tabd import rows, census, outcomes, paired, write_csv, recs  # noqa: E402  (unchanged)
F = MPB / 'results/n26f'; P5 = F / 'p5'
S50 = range(50)
OFF3_SAVED = {'Egg': 'results/t25d/p1_Egg', 'Strawberry': 'results/n26c/p1_Strawberry', 'Potato': 'results/t25d/p1_Potato',
              'CherryTomatoW30L40': 'results/t25d/p1_CherryTomatoW30L40'}
LAD2_SAVED = {'Egg': 'results/n26c/p2_Egg', 'Strawberry': 'results/n26d/p2_Strawberry', 'Potato': 'results/n26c/p2_Potato',
              'CherryTomatoW30L40': 'results/n26c/p2_CherryTomatoW30L40'}
SEEDS1 = {'Plum': range(8), 'Walnut': range(10, 18)}
SEEDS2 = {'Plum': range(50), 'Walnut': range(10, 50)}


def main():
    t = (P5 / 'launch.log').read_text() if (P5 / 'launch.log').exists() else ''
    used = sum(json.loads(f.read_text())['s'] for f in P5.glob('used_g*.json')) if P5.exists() else 0.0
    cap = 'block C GPU cap 3 h' in t or 'block C cap reached' in t
    print('# N26-F PART 5 — block C (Amendment 1): hidden weight on sturdy objects, and a fixed 2 N cap (pi05_libero)\n')
    print('Arms: OFF3 = T25-D Offset (3 N from the fork, stored offset (−20, 0) mm); OFF2 = the same with a 2 N cap (CAP3 = 2.0, nothing else '
          'changed); OFF20 = N26-C Offset20 (stock 20 N). Hidden mass: body mass and principal inertia × K at the fork (N26-D\'s Mass mixin, '
          'unchanged); the policy and the wrapper are not told. Not scored for damage.\n')
    print(f"Block C GPU time used: {used / 3600:.2f} h of worker time (cap 3 h per card, the clarification of 19:32; all of it on GPU 1: GPU 0 was held by Part 3 and found no stage left){'; **cap reached: cells below their seed count are partial**' if cap else ''}. "
          f"Launchers: {', '.join(sorted(set(l.split(']')[0][1:] for l in t.splitlines() if l.startswith('['))))}.\n")
    # C3
    print('## C3. OFF2 at normal mass, beside the saved OFF3 and LAD2 rows (same seeds 0–49)\n')
    print('Saved rows: OFF3 = T25-D (Egg on F2\'s fork points = N26-D Part 1\'s 50, Potato, CherryTomatoW30L40), N26-C Part 1 (Strawberry); '
          'LAD2 = N26-C Part 2 (Egg, Potato, CherryTomatoW30L40), N26-D Part 2 (Strawberry).\n')
    h2 = {}
    for o in ('Egg', 'Strawberry', 'Potato', 'CherryTomatoW30L40'):
        d = F / f'p5_C3_{o}'
        A = {'OFF2': rows(o, 'OFF2', d / 'OFF2', S50, d) if (d / 'OFF2').exists() else {},
             'OFF3 (saved)': rows(o, 'OFF3', MPB / OFF3_SAVED[o] / 'OFF3', S50, MPB / OFF3_SAVED[o], tag='OFF3 (saved)'),
             'LAD2 (saved)': rows(o, 'LAD2', MPB / LAD2_SAVED[o] / 'LAD2', S50, MPB / LAD2_SAVED[o], tag='LAD2 (saved)')}
        print(f'### {o}\n')
        order = ['OFF2', 'OFF3 (saved)', 'LAD2 (saved)']
        census(o, A, order, {'*': 50})
        outcomes(o, A, order)
        P = paired(o, A, [('OFF2', 'LAD2 (saved)'), ('OFF2', 'OFF3 (saved)')])
        h2[o] = (P.get(('OFF2', 'LAD2 (saved)')), len(A['OFF2']))
    # C1
    print('## C1. Bracket: OFF3 at mass × 3, × 6, × 12 (8 seeds each: Plum 0–7, Walnut 10–17)\n')
    print('| object | × 3 | × 6 | × 12 | chosen multiple (lowest with OFF3 ≤ 4 of 8) |')
    print('|---|---|---|---|---|')
    dec = json.loads((P5 / 'C1_DECISION.json').read_text()) if (P5 / 'C1_DECISION.json').exists() else {}
    for o in ('Plum', 'Walnut'):
        cells = []
        for k in (3, 6, 12):
            R = recs(F / f'p5_C1_{o}_m{k}', 'OFF3')
            R = {s: r for s, r in R.items() if s in SEEDS1[o]}
            cells.append(f"{sum(r['success'] for r in R.values())} / {len(R)}" + ('' if len(R) == 8 else ' (partial)'))
        ch = dec.get(o, {}).get('multiple', 'not decided') if dec else 'not decided (C1 incomplete)'
        print(f"| {o} | {' | '.join(cells)} | {'× ' + format(ch, 'g') if isinstance(ch, (int, float)) else ('none up to × 12: object dropped' if ch is None else ch)} |")
    for o in ('Plum', 'Walnut'):
        for k in (3, 6, 12):
            d = F / f'p5_C1_{o}_m{k}'
            if (d / 'OFF3').exists():
                outcomes(f'{o} × {k}', {'OFF3': rows(o, 'OFF3', d / 'OFF3', SEEDS1[o], d)}, ['OFF3'])
    # C2
    print('## C2. At the chosen multiple: OFF3, OFF2, OFF20 interleaved per seed (Plum 0–49, Walnut 10–49)\n')
    h1 = {}
    for o in ('Plum', 'Walnut'):
        k = dec.get(o, {}).get('multiple') if dec else None
        if k is None:
            print(f"### {o}\n\n{'C1 chose no multiple up to × 12: object dropped (said).' if dec else 'C1 not complete: C2 not run.'}\n")
            continue
        d = F / f'p5_C2_{o}_m{k:g}'
        A = {a: (rows(o, a, d / a, SEEDS2[o], d) if (d / a).exists() else {}) for a in ('OFF3', 'OFF2', 'OFF20')}
        print(f'### {o} × {k:g}\n')
        census(o, A, ['OFF3', 'OFF2', 'OFF20'], {'*': len(SEEDS2[o])})
        outcomes(o, A, ['OFF3', 'OFF2', 'OFF20'])
        P = paired(o, A, [('OFF20', 'OFF3'), ('OFF2', 'OFF3'), ('OFF20', 'OFF2')])
        h1[o] = (P.get(('OFF20', 'OFF3')), len(SEEDS2[o]), min(len(A['OFF3']), len(A['OFF20'])))
    print('## Readings (registered in NOTES.md before C2 and C3)\n')
    L1 = []
    ok1 = False
    for o in ('Plum', 'Walnut'):
        if o not in h1:
            L1.append(f'  - {o}: not run (see C1)'); continue
        p, n, k = h1[o]
        if p is None:
            L1.append(f'  - {o}: no paired episodes'); continue
        sx, sy, m = p
        L1.append(f"  - {o}: OFF20 {sx} vs OFF3 {sy} on {m} paired seeds ({sx - sy:+d}; bar +15){'' if m == n else f' (partial: {m} of {n})'} → {'meets' if sx - sy >= 15 else 'misses'}")
        ok1 |= sx - sy >= 15
    print(f"- **H-1** (on ≥ 1 object in C2, OFF20 ≥ 15 more successes than OFF3): **{'HELD' if ok1 else 'NOT HELD'}**")
    print('\n'.join(L1))
    L2, ok2 = [], True
    for o in ('Strawberry', 'Potato', 'CherryTomatoW30L40'):
        p, k = h2[o]
        if p is None:
            L2.append(f'  - {o}: no OFF2 episodes'); ok2 = False; continue
        sx, sy, m = p
        good = abs(sx - sy) <= 3
        ok2 &= good
        L2.append(f"  - {o}: OFF2 {sx} vs LAD2 {sy} on {m} paired seeds ({sx - sy:+d}; within 3?){'' if m == 50 else f' (partial: {m} of 50)'} → {'meets' if good else 'misses'}")
    print(f"- **H-2** (in C3, OFF2 within 3 successes of LAD2 on each of Strawberry, Potato, CherryTomatoW30L40): **{'HELD' if ok2 else 'NOT HELD'}**")
    print('\n'.join(L2))
    write_csv(F / 'p5_episodes.csv')


if __name__ == '__main__':
    main()
