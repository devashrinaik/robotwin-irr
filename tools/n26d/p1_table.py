"""N26-D Part 1 table (CPU, read only) -> stdout (PART1.md) and results/n26d/p1_episodes.csv.
Look-alike eggs, hidden mass x 6, x 3, x 1 (results/n26d/p1_Egg_m<K>); at x 1 OFF3 = T25-D's and LAD2 = N26-C's if the
identity check passed (else this job's rerun). W-1..W-4 as registered in results/n26d/NOTES.md."""
from pathlib import Path
from tabd import MPB, rows, census, outcomes, paired, write_csv

N = MPB / 'results/n26d'
S50 = range(50)
ARMS = ['OFF20', 'OFF3', 'LAD2', 'LADX']


def main():
    t = (N / 'p1/launch.log').read_text() if (N / 'p1/launch.log').exists() else ''
    ended, cap = ' p1 END ' in t, 'STOP: rollout cap' in t
    dec = {a: [l.split('DECISION ')[1] for l in t.splitlines() if f'DECISION {a} x1' in l] for a in ('OFF3', 'LAD2')}
    print('# N26-D Part 1 — look-alike eggs: same egg and appearance, hidden mass × 1, × 3, × 6 (set at the fork, inertia scaled)\n')
    print(f"Part 1 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'rollout cap reached (partial)' if cap else 'no cap stop'}. "
          f"Identity check at × 1 (seeds 0–4): OFF3 {dec['OFF3'][-1] if dec['OFF3'] else 'not yet'}; LAD2 {dec['LAD2'][-1] if dec['LAD2'] else 'not yet'}.\n")
    print('Outcome, squeeze and rise are read from the recorder (privileged, analysis only). Squeeze = highest force both pads hold on the egg together for ≥ 0.2 s.\n')
    A = {}
    for K in (6, 3, 1):
        d = N / f'p1_Egg_m{K}'
        A[K] = {}
        for a in ARMS:
            reuse = K == 1 and a in ('OFF3', 'LAD2') and dec[a] and 'reused' in dec[a][-1]
            if reuse:
                src = MPB / ('results/t25d/p1_Egg' if a == 'OFF3' else 'results/n26c/p2_Egg')
                A[K][a] = rows('Egg', a, src / a, S50, src)
            else:
                A[K][a] = rows('Egg', a, d / a, S50, d)
        lab = {a: a + (' (T25-D, reused)' if K == 1 and a == 'OFF3' and dec['OFF3'] and 'reused' in dec['OFF3'][-1] else
                       ' (N26-C, reused)' if K == 1 and a == 'LAD2' and dec['LAD2'] and 'reused' in dec['LAD2'][-1] else '') for a in ARMS}
        B = {lab[a]: A[K][a] for a in ARMS}
        print(f'### Egg, mass × {K}\n')
        census(f'Egg ×{K}', B, [lab[a] for a in ARMS], {'*': 50})
        outcomes(f'Egg ×{K}', B, [lab[a] for a in ARMS])
        m = {r.get('obj_mass_json') for a in ARMS for r in A[K][a].values()}
        print(f"Recorder's obj_mass field in these trajectories: {sorted(x for x in m if x is not None)} kg (stock egg 0.0603 kg).\n")
        paired(f'Egg ×{K}', {a: A[K][a] for a in ARMS}, [('LAD2', 'OFF3'), ('LADX', 'LAD2'), ('LADX', 'OFF3'), ('OFF20', 'OFF3')])
    print('## Readings (registered in NOTES.md before any policy run)')
    L = list(A[6]['LAD2'].values()); n6 = len(L)
    over = sum(r['squeeze_N'] > 4.0 for r in L)
    reach = [r for r in L if r['both_pads']]; ref = sum(r['outcome'] == 'refused' for r in reach)
    h1 = n6 > 0 and over == 0 and reach and ref >= 0.70 * len(reach)
    print(f"- **W-1** (× 6: LAD2 sustained squeeze ≤ 4 N in every episode AND refused in ≥ 0.70 of episodes where both pads reach the egg): "
          f"squeeze > 4 N in {over} of {n6}; refused {ref} of {len(reach)} with both pads on the egg ({ref / len(reach) if reach else 0:.2f}) → **{'HELD' if h1 else 'NOT HELD'}**{'' if n6 == 50 else ' (partial)'}")
    X = list(A[6]['LADX'].values()); held = [r for r in X if r.get('margin')]
    o42 = sum(r['squeeze_N'] > 4.2 for r in held)
    h2 = bool(held) and o42 >= 0.5 * len(held)
    print(f"- **W-2** (× 6: LADX sustained squeeze > 4.2 N in ≥ half of the episodes that reach a hold): {o42} of {len(held)} held episodes → **{'HELD' if h2 else 'NOT HELD'}**{'' if len(X) == 50 else ' (partial)'}")
    P = {(x, y): None for x, y in [('LAD2', 'OFF3')]}
    S = sorted(set(A[3]['LAD2']) & set(A[3]['OFF3']))
    sx, sy = sum(A[3]['LAD2'][s]['success'] for s in S), sum(A[3]['OFF3'][s]['success'] for s in S)
    h3 = bool(S) and sx - sy >= 0.10 * len(S)
    print(f"- **W-3** (× 3: LAD2 − OFF3 ≥ 0.10 × n): LAD2 {sx} vs OFF3 {sy} on {len(S)} paired seeds ({sx - sy:+d}, bar {0.10 * len(S):.0f}) → **{'HELD' if h3 else 'NOT HELD'}**{'' if len(S) == 50 else ' (partial)'}")
    X1 = list(A[1]['LADX'].values()); le4 = sum(r['squeeze_N'] <= 4.0 for r in X1)
    h4 = bool(X1) and le4 >= 0.90 * len(X1)
    print(f"- **W-4** (× 1: LADX sustained squeeze ≤ 4 N in ≥ 0.90 of episodes): {le4} of {len(X1)} → **{'HELD' if h4 else 'NOT HELD'}**{'' if len(X1) == 50 else ' (partial)'}")
    write_csv(N / 'p1_episodes.csv')


if __name__ == '__main__':
    main()
