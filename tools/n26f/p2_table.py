"""N26-F Part 2 table (CPU, read only) -> stdout (PART2.md) and results/n26f/p2_episodes.csv.
Stock pi0_libero (REC arm, M25-C's Episode unchanged) seeds 0-49 on Walnut, Potato, CherryTomatoW30L40, Strawberry, Plum,
Egg; recorder census as N26-C Part 1 (tools/n26c/tab.py, unchanged); PRIVILEGED object COM - pad-geom midpoint at the first
closing command (the sent gripper command crossing to close, logged by tools/n26f/n26f_runner.py before that step) with
pi05's value beside it (pi05: priv_before of the OFF3 arm forked at pi05's first closing command = pi05's own first closing
command; T25-D OFF3 for Walnut (seeds 10-49), Potato, CherryTomatoW30L40, Egg (F2's fork points, seeds 0-49); N26-C OFF3 for
Strawberry, Plum), and pi05's stock success (REC: M25-C Part 1, N26-C Part 1, F2 seeds 0-49). S-1 as registered."""
import json, sys
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26c'))
from tab import recs, med, census, arm_rows, write_csv  # noqa: E402  (unchanged)
sys.path.insert(0, str(MPB / 'tools/n26f')); import approach as AP  # noqa: E402
F = MPB / 'results/n26f'
OBJ = ('Walnut', 'Potato', 'CherryTomatoW30L40', 'Strawberry', 'Plum', 'Egg')
SMALL = OBJ[:5]
PI05_REC = {'Walnut': 'results/m25c/p1_Walnut', 'Potato': 'results/m25c/p1_Potato', 'CherryTomatoW30L40': 'results/m25c/p1_CherryTomatoW30L40',
            'Strawberry': 'results/n26c/p1_Strawberry', 'Plum': 'results/n26c/p1_Plum', 'Egg': 'results/f2/full'}
PI05_OFF = {'Walnut': 'results/t25d/p1_Walnut', 'Potato': 'results/t25d/p1_Potato', 'CherryTomatoW30L40': 'results/t25d/p1_CherryTomatoW30L40',
            'Strawberry': 'results/n26c/p1_Strawberry', 'Plum': 'results/n26c/p1_Plum', 'Egg': 'results/t25d/p1_Egg'}


def pv(P, k):
    return med([p[k] for p in P])


def main():
    t = (F / 'p2/launch.log').read_text() if (F / 'p2/launch.log').exists() else ''
    ended, cap = ' p2 END ' in t, 'STOP: rollout cap' in t
    print('# N26-F Part 2 — the second policy on this benchmark, stock (pi0_libero, GPU 0)\n')
    dl = (F / 'pi0_download.md').read_text().splitlines() if (F / 'pi0_download.md').exists() else []
    print('**2a.** ' + (dl[4] if len(dl) > 4 else 'download record missing') + ' — gs://openpi-assets/checkpoints/pi0_libero, anonymous, '
          'openpi.shared.download.maybe_download → external/openpi_data/openpi-assets/checkpoints/pi0_libero. Listing: results/n26f/pi0_download.md.\n')
    if (F / 'pi0_download.md').exists():
        print('\n'.join(l for l in dl if l.startswith('|')) + '\n')
    ser = [l for l in t.splitlines() if 'SERVING' in l or 'DECISION' in l or 'CHECK' in l]
    print('**2b.** Served with openpi\'s pi0_libero config through tools/n26f/serve_policy_seeded.py (= tools/f2/serve_policy_seeded.py with '
          'noise shape (50, 32) for pi0; same settings as pi05_libero: XLA deterministic ops, mem fraction 0.55, offline); one worker; replan every 5 steps as for pi05.\n')
    for l in ser:
        print(f'- {l}')
    sm = recs(F / 'p2_smoke', 'REC')
    nerr = sum(1 for f in (F / 'p2_smoke').glob('w*.jsonl') for l in open(f) if '"kind": "error"' in l)
    print(f"\nSmoke: {len(sm)} stock Egg episodes (seeds 0–4), errors {nerr}, "
          f"successes {sum(r['success'] for r in sm.values())}, steps {[r['steps'] for r in sm.values()]}.\n")
    print(f"Part 2 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'GPU cap 3 h reached: objects below 50 episodes are partial' if cap else 'no cap stop'}.\n")
    print('### STOCK (REC) census\n')
    A, B = {}, {}
    for o in OBJ:
        d = F / f'p2_{o}'
        A[o] = arm_rows(o, 'REC', d / 'REC', range(50), recs(d, 'REC')) if (d / 'REC').exists() else {}
        B[o] = arm_rows(o, 'REC', MPB / PI05_REC[o] / 'REC', range(50), recs(MPB / PI05_REC[o], 'REC'))
    census('pi0', {o: A[o] for o in OBJ}, list(OBJ), {'*': 50})
    print('Beside it, pi05_libero stock (REC) on the same seeds 0–49:\n')
    census('pi05', {o: B[o] for o in OBJ}, list(OBJ), {'*': 50})
    print('### Approach (Amendment 1): from the recorder\'s saved arrays, distance = |object position − gripper TCP site| (mm)\n')
    print('Closing commands per episode = the runner\'s own closing flag (sent gripper command crossing to close). Closest = the '
          'smallest distance in the episode. Nearest closing = the distance at the closing command issued nearest the object. '
          'Check of the measure against pi05\'s live pad-midpoint distance at its first closing command (T25-D OFF3 priv_before, '
          'n 50 each): recorder distance larger by a median 2.1 mm (Potato) and 2.7 mm (CherryTomatoW30L40), max 6.2 mm. '
          'Episodes with no closing command have no nearest-closing value and count as not ≤ 60 mm.\n')
    print('| object | policy | episodes | closing commands / episode | closest, mm | nearest closing, mm | first closing, mm | episodes nearest closing ≤ 60 mm | success |')
    print('|---|---|---|---|---|---|---|---|---|')
    gate = {}
    for o in OBJ:
        for lab, d in (('pi0', F / f'p2_{o}'), ('pi05', MPB / PI05_REC[o])):
            R = recs(d, 'REC')
            Mx = AP.arm(d / 'REC', range(50), R) if (d / 'REC').exists() else {}
            if not Mx:
                print(f'| {o} | {lab} | 0 | | | | | | |'); continue
            q = lambda v: (f"{np.median(v):.0f} [{np.percentile(v, 25):.0f}, {np.percentile(v, 75):.0f}]") if len(v) else '–'
            nc = [m['nearest_close_mm'] for m in Mx.values()]
            le = sum(1 for x in nc if x is not None and x <= 60)
            if lab == 'pi0':
                gate[o] = (le, len(Mx))
            print(f"| {o} | {lab} | {len(Mx)} | {q([m['n_close'] for m in Mx.values()])} | {q([m['closest_mm'] for m in Mx.values()])} | "
                  f"{q([x for x in nc if x is not None])} | {q([m['first_close_mm'] for m in Mx.values() if m['first_close_mm'] is not None])} | {le} | "
                  f"{sum(R[sd]['success'] for sd in Mx)}/{len(Mx)} |")
    print('\nPart 3 gate (Amendment 1): nearest-closing distance ≤ 60 mm in at least half of the episodes — pi0: ' +
          ', '.join(f"{o} {a}/{b}{' (partial)' if b < 50 else ''} → {'meets' if a >= 25 else 'misses'}" for o, (a, b) in gate.items()) + '.\n')
    print('WITHDRAWN: the "privileged object COM − pad midpoint at the first closing command" column of the earlier versions of this '
          'table (and the 18:50 interim "pi0 closes ~399 mm away") read a stale simulator copy (logger bug, NOTES.md CORRECTION 19:25). '
          'Wrist force rows of Walnut and Potato are invalid for the same reason; stages from CherryTomatoW30L40 on log the live simulator.\n')
    print('## Reading (registered in NOTES.md before 2c)\n')
    lo = [o for o in SMALL if len(A[o]) and sum(r['success'] for r in A[o].values()) <= 12]
    part = [o for o in SMALL if len(A[o]) < 50]
    print(f"- **S-1** (stock pi0 ≤ 12 of 50 on ≥ 3 of the 5 small objects): " +
          ', '.join(f"{o} {sum(r['success'] for r in A[o].values())}/{len(A[o])}" for o in SMALL) +
          f" → {len(lo)} of 5 at ≤ 12 → **{'HELD' if len(lo) >= 3 else 'NOT HELD'}**" + (f" (partial: {', '.join(part)} below 50)" if part else ''))
    write_csv(F / 'p2_episodes.csv')


if __name__ == '__main__':
    main()
