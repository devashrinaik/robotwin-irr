"""N26-F Part 3 table (CPU, read only) -> stdout (PART3.md) and results/n26f/p3_episodes.csv.
pi0 with its own stored offset: 3a calibration (M25-H's SEARCH on pi0's fork points, seeds 0-9 of the calibration object ->
results/n26f/memory_pi0.json), 3b OFF3P vs STOCK (Part 2's REC) on the paired seeds. S-2 as registered."""
import json, sys
from collections import Counter
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26c'))
from tab import recs, med, census, arm_rows, paired, offset, write_csv  # noqa: E402  (unchanged)
F = MPB / 'results/n26f'


def main():
    t = (F / 'p3/launch.log').read_text() if (F / 'p3/launch.log').exists() else ''
    print('# N26-F Part 3 — the second policy with its own offset (pi0_libero, GPU 0, after Part 2)\n')
    if (F / 'p3/SKIPPED').exists():
        st = [l for l in t.splitlines() if 'Part 2 stock pi0' in l or 'objects with stock' in l or 'SKIPPED' in l]
        print('**Part 3 skipped**: fewer than two complete Part 2 objects with stock pi0 ≤ 25 of 50.\n')
        print('\n'.join(f'- {l}' for l in st))
        print('\n## Reading\n\n- **S-2**: NOT HELD (Part 3 skipped; no object has an OFF3 arm).')
        return
    if not (F / 'p3/PLAN.json').exists():
        print('Part 3 has not started (waiting for Part 2 to end).'); return
    P = json.loads((F / 'p3/PLAN.json').read_text())
    ended, cap = ' p3 END ' in t, 'STOP: rollout cap' in t
    print(f"Part 3 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'GPU cap 2.5 h reached: cells below their seed count are partial' if cap else 'no cap stop'}.\n")
    objs = ', '.join(o + ' (' + str(P['stock'][o][0]) + '/50)' for o in P['objects'])
    print(f"Objects (complete Part 2 objects with stock pi0 ≤ 25 of 50): {objs}. "
          f"Calibration object: **{P['calibration']}**.\n")
    cal = P['calibration']
    print('## 3a. Calibration (M25-H\'s SEARCH unchanged, pi0\'s fork points, seeds 0–9)\n')
    S = recs(F / f'p3_calib_{cal}', 'SEARCH')
    print('| seed | accepted offset (along, across) mm | tries | search failed | wrapper steps | success |')
    print('|---|---|---|---|---|---|')
    for s in sorted(S):
        r = S[s]; sr = r['search']
        print(f"| {s} | {sr['accepted']} | {len(sr['tries'])} | {sr['failed']} | {r.get('wrapper_steps')} | {r['success']} |")
    if (F / 'memory_pi0.json').exists():
        M = json.loads((F / 'memory_pi0.json').read_text())
        print(f"\n**pi0's stored offset: ({M['offset_mm'][0]:g}, {M['offset_mm'][1]:g}) mm** (along, across; {M['n_accepted']} accepted of "
              f"{len(M['seeds'])} episodes; seeds without a fork point: {M['seeds_without_fork_point'] or 'none'}) — **pi05's: (−20, 0) mm** "
              f"(results/m25h/p1/memory.json, Walnut).\n")
    else:
        print('\nmemory_pi0.json not written yet.\n')
    print('## 3b. OFF3 with pi0\'s own stored offset vs STOCK (paired seeds)\n')
    res = {}
    for o in P['objects']:
        seeds = range(10, 50) if o == cal else range(50)
        d = F / f'p3_{o}'
        A = {'STOCK': arm_rows(o, 'REC', F / f'p2_{o}' / 'REC', seeds, recs(F / f'p2_{o}', 'REC')),
             'OFF3 (pi0 offset)': arm_rows(o, 'OFF3P', d / 'OFF3P', seeds, recs(d, 'OFF3P')) if (d / 'OFF3P').exists() else {}}
        print(f'### {o} (seeds {seeds[0]}–{seeds[-1]})\n')
        census(o, A, ['STOCK', 'OFF3 (pi0 offset)'], {'*': len(seeds)})
        nf = sorted(r['seed'] for f in sorted(d.glob('w*.jsonl')) for r in map(json.loads, f.read_text().splitlines()) if r.get('kind') == 'no_fork_point' and r['seed'] in seeds) if d.exists() else []
        if nf:
            print(f"Note: \"partial\" above is not a cap stop. {len(nf)} seed(s) have no Part 2 fork point (stock pi0 never sent a closing command), so there is no OFF3 episode to fork: seeds {nf}. They are in STOCK's row, not in the paired rows.\n")
        offset(o, A, ['OFF3 (pi0 offset)'])
        res[o] = (paired(o, A, [('OFF3 (pi0 offset)', 'STOCK')]).get(('OFF3 (pi0 offset)', 'STOCK')), len(seeds), len(A['OFF3 (pi0 offset)']))
    print('## Reading (registered in NOTES.md before 3a)\n')
    hit, lines = [], []
    for o, (p, n, k) in res.items():
        if p is None:
            lines.append(f'  - {o}: no OFF3 episodes (cap)'); continue
        sx, sy, m = p
        ok = sx - sy >= 0.30 * m
        lines.append(f"  - {o}: OFF3 {sx} vs STOCK {sy} on {m} paired seeds ({sx - sy:+d}; bar {0.30 * m:.1f}){'' if k == n else f' ({k} of {n} seeds have a fork point)'} → {'meets' if ok else 'misses'}")
        hit += [o] if ok else []
    print(f"- **S-2** (on ≥ 3 objects, OFF3 ≥ 0.30 × n more successes than STOCK): {len(hit)} of {len(res)} objects → **{'HELD' if len(hit) >= 3 else 'NOT HELD'}**")
    print('\n'.join(lines))
    write_csv(F / 'p3_episodes.csv')


if __name__ == '__main__':
    main()
