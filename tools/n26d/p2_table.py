"""N26-D Part 2 table (CPU, read only) -> stdout (PART2.md) and results/n26d/p2_episodes.csv.
Egg LAD3 (results/n26d/p2_Egg) beside OFF3 (T25-D), LAD2 (N26-C), REC (F2); Strawberry LAD2C2, LAD2 (results/n26d/
p2_Strawberry) beside REC, OFF3, OFF20 (N26-C Part 1). M-1 as registered in results/n26d/NOTES.md."""
from collections import Counter
from tabd import MPB, rows, census, outcomes, paired, write_csv, med
import tab

N = MPB / 'results/n26d'; NC = MPB / 'results/n26c'


def ladder_lines(obj, L):
    if not L:
        return
    print(f'{obj}: holding level (first that held) {dict(sorted(Counter(str(r["hold_level"]) for r in L).items()))}; carrying cap '
          f'{dict(sorted(Counter(str(r["margin"]) for r in L).items()))}; test lifts per episode {dict(sorted(Counter(r["tests"] for r in L).items()))}; '
          f'routine runs per episode {dict(sorted(Counter(r["attempts"] for r in L).items()))}; reopened without two-pad contact '
          f'{sum(r["reopen_no_contact"] for r in L)}× in {sum(1 for r in L if r["reopen_no_contact"])} episodes; refused {sum(r["refused"] for r in L)}; '
          f'time added {med([r["wrapper_steps"] * 0.05 for r in L], 2)} s')
    for r in L:
        if r['refused']:
            print(f"  - refused seed {r['seed']}: pads sensed at the end of the last test {r['refusal_pads']} N, gap {r['refusal_gap_mm']:.1f} mm")
    print()


def main():
    t = (N / 'p2/launch.log').read_text() if (N / 'p2/launch.log').exists() else ''
    ended, cap = ' p2 END ' in t, 'STOP: rollout cap' in t
    print("# N26-D Part 2 — Strawberry ladders, and the Egg's carrying margin (LAD3)\n")
    print(f"Part 2 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'rollout cap reached (partial)' if cap else 'no cap stop'}.\n")
    S100 = range(100)
    A = {'REC': rows('Egg', 'REC', MPB / 'results/f2/full/REC', S100, MPB / 'results/f2/full'),
         'OFF3': rows('Egg', 'OFF3', MPB / 'results/t25d/p1_Egg/OFF3', S100, MPB / 'results/t25d/p1_Egg'),
         'LAD2': rows('Egg', 'LAD2', NC / 'p2_Egg/LAD2', S100, NC / 'p2_Egg'),
         'LAD3': rows('Egg', 'LAD3', N / 'p2_Egg/LAD3', S100, N / 'p2_Egg')}
    print('### Egg (F2\'s 100 fork points)\n')
    census('Egg', A, ['REC', 'OFF3', 'LAD2', 'LAD3'], {'*': 100})
    outcomes('Egg', A, ['OFF3', 'LAD2', 'LAD3'])
    ladder_lines('Egg LAD3', list(A['LAD3'].values()))
    P = paired('Egg', A, [('LAD3', 'OFF3'), ('LAD3', 'LAD2'), ('LAD3', 'REC')])
    S50 = range(50)
    B = {'REC': tab.arm_rows('Strawberry', 'REC', NC / 'p1_Strawberry/REC', S50, recs_(NC / 'p1_Strawberry', 'REC'))}
    for a in ('OFF3', 'OFF20'):
        B[a] = tab.arm_rows('Strawberry', a, NC / f'p1_Strawberry/{a}', S50, recs_(NC / 'p1_Strawberry', a))
    for a in ('LAD2C2', 'LAD2'):
        B[a] = tab.arm_rows('Strawberry', a, N / f'p2_Strawberry/{a}', S50, recs_(N / 'p2_Strawberry', a))
    print('### Strawberry (N26-C\'s fork points, seeds 0–49; no bar)\n')
    census('Strawberry', B, ['REC', 'OFF3', 'OFF20', 'LAD2C2', 'LAD2'], {'*': 50})
    for a in ('LAD2C2', 'LAD2'):
        ladder_lines(f'Strawberry {a}', list(B[a].values()))
    paired('Strawberry', B, [('LAD2C2', 'OFF3'), ('LAD2', 'OFF3'), ('LAD2C2', 'LAD2'), ('LAD2', 'OFF20')])
    print('## Reading (registered in NOTES.md before any policy run)')
    sx, sy, n = P.get(('LAD3', 'OFF3'), (0, 0, 0))
    nref = sum(r['refused'] for r in A['LAD3'].values())
    h = n > 0 and sx >= sy - 0.05 * n and nref <= 10
    print(f"- **M-1** (Egg LAD3 ≥ OFF3 − 0.05 × n AND refused ≤ 10): LAD3 {sx} vs OFF3 {sy} on {n} paired seeds (bar ≥ {sy - 0.05 * n:.0f}); "
          f"refused {nref} of {len(A['LAD3'])} → **{'HELD' if h else 'NOT HELD'}**{'' if n == 100 else ' (partial seeds)'}")
    print('- Strawberry LAD2C2 and LAD2: reported without a bar.')
    write_csv(N / 'p2_episodes.csv')


def recs_(d, arm):
    return tab.recs(d, arm)


if __name__ == '__main__':
    main()
