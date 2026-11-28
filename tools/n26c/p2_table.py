"""N26-C Part 2 table (CPU, read only) -> stdout (PART2.md) and results/n26c/p2_episodes.csv.
LAD2 (results/n26c/p2_<obj>) beside OFF3 (results/t25d/p1_<obj>/OFF3) and REC (Egg results/f2/full/REC; foods
results/m25c/p1_<food>/REC). L2-1 / L2-2 as registered in results/n26c/NOTES.md."""
from collections import Counter
from tab import MPB, N, recs, arm_rows, census, offset, paired, status, write_csv, med

OBJS = [('Egg', range(100)), ('Potato', range(50)), ('CherryTomatoW30L40', range(50)), ('Walnut', range(10, 50))]


def main():
    t, ended, cap = status('p2')
    print('# N26-C Part 2 — LAD2: OFFSET, then the force ladder by touch, refusing only in two-pad contact\n')
    print(f"Part 2 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'rollout cap reached (partial)' if cap else 'no cap stop'}.\n")
    P = {}
    for o, seeds in OBJS:
        T25D = MPB / f'results/t25d/p1_{o}'
        A = {'REC': arm_rows(o, 'REC', MPB / ('results/f2/full/REC' if o == 'Egg' else f'results/m25c/p1_{o}/REC'), seeds),
             'OFF3': arm_rows(o, 'OFF3', T25D / 'OFF3', seeds, recs(T25D, 'OFF3')),
             'LAD2': arm_rows(o, 'LAD2', N / f'p2_{o}' / 'LAD2', seeds, recs(N / f'p2_{o}', 'LAD2'))}
        print(f'### {o}' + (' (seeds 10–49)' if o == 'Walnut' else ''))
        print()
        census(o, A, ['REC', 'OFF3', 'LAD2'], {'*': len(seeds)})
        offset(o, A, ['LAD2'])
        L = list(A['LAD2'].values())
        if L:
            print(f'{o} LAD2 (holds = both pad forces > 0.5 N and gap > 5 mm at the end of the test lift; sensed only):')
            print('- holding level chosen (first that held):', dict(sorted(Counter(str(r['hold_level']) for r in L).items())),
                  '| margin cap:', dict(sorted(Counter(str(r['margin']) for r in L).items())))
            print('- test lifts per episode:', dict(sorted(Counter(r['tests'] for r in L).items())),
                  '| routine runs (move + step a) per episode:', dict(sorted(Counter(r['attempts'] for r in L).items())))
            print(f"- closing events per episode (moves): {med([r['n_close_events'] for r in L], 0)}")
            print(f"- reopened without two-pad contact after step a (not refusals): {sum(r['reopen_no_contact'] for r in L)} times in "
                  f"{sum(1 for r in L if r['reopen_no_contact'])} episodes; reopened after contact was lost at the 4 N test: "
                  f"{sum(r['reopen_contact_lost'] for r in L)} times in {sum(1 for r in L if r['reopen_contact_lost'])} episodes")
            held = [r for r in L if r['margin']]
            ref = [r for r in L if r['refused']]
            print(f"- held {len(held)} (success among them {sum(r['success'] for r in held)}); never held {len(L) - len(held) - len(ref)} "
                  f"(success {sum(r['success'] for r in L if not r['margin'] and not r['refused'])}); refused {len(ref)} (success {sum(r['success'] for r in ref)})")
            for r in ref:
                print(f"  - refused seed {r['seed']}: pads sensed at the end of the 4 N lift {r['refusal_pads']} N, gap {r['refusal_gap_mm']:.1f} mm")
            print(f"- time added by the wrapper (move, ladder, reopen, later moves; steps × 0.05 s): {med([r['wrapper_steps'] * 0.05 for r in L], 2)} s")
            print(f"- sensed 'holds' agrees with M25-G's privileged rule (rose ≥ 7 mm, both pads on the object) in {sum(r['m25g_rule_agree'] for r in L)} of {sum(r['tests'] for r in L)} test lifts (privileged, logged only)")
            print()
        P[o] = (paired(o, A, [('LAD2', 'OFF3'), ('LAD2', 'REC')]), len(L), sum(r['refused'] for r in L), sum(r['success'] for r in L))
    print('## Readings (registered in NOTES.md before any policy run)')
    (pp, n, nref, _) = P['Egg']
    sx, sy, m = pp.get(('LAD2', 'OFF3'), (0, 0, 0))
    h = m > 0 and sx >= sy - 0.05 * m and nref <= 10
    print(f"- **L2-1** (Egg LAD2 ≥ OFF3 − 0.05 × n AND refused ≤ 10): LAD2 {sx} vs OFF3 {sy} on {m} paired seeds (bar ≥ {sy - 0.05 * m:.0f}); "
          f"refused {nref} of {n} → **{'HELD' if h else 'NOT HELD'}**{'' if m == 100 else ' (partial seeds)'}")
    ok, parts = [], []
    for o in ('Potato', 'CherryTomatoW30L40'):
        _, n, _, s = P[o]
        ok.append(s >= 45); parts.append(f'{o} {s}/{n}')
    print(f"- **L2-2** (Potato AND CherryTomatoW30L40 LAD2 ≥ 45 of 50): {'; '.join(parts)} → **{'HELD' if all(ok) else 'NOT HELD'}**"
          f"{'' if all(P[o][1] == 50 for o in ('Potato', 'CherryTomatoW30L40')) else ' (partial seeds)'}")
    print(f"- Walnut LAD2: {P['Walnut'][3]}/{P['Walnut'][1]}, reported without a bar.")
    write_csv(N / 'p2_episodes.csv')


if __name__ == '__main__':
    main()
