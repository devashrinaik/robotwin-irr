"""N26-C Part 1 table (CPU, read only) -> stdout (PART1.md) and results/n26c/p1_episodes.csv.
Strawberry, Plum: REC, OFF3, OFF20 (results/n26c/p1_<Task>). PaperCup, Yakult, PortionCup: REC (results/n25c/p4_<Task>/REC),
OFF3, OFF20 (results/n26c/p1_<Task>). R-1 as registered in results/n26c/NOTES.md."""
from tab import MPB, N, recs, arm_rows, census, offset, paired, status, write_csv

OBJS = ['Strawberry', 'Plum', 'PaperCup', 'Yakult', 'PortionCup']


def main():
    t, ended, cap = status('p1')
    chk = [l for l in t.splitlines() if 'DECISION OFF3 Potato' in l]
    print('# N26-C Part 1 — the stored Walnut offset (−20, 0) mm on five more objects: OFF3 and OFF20 (one launch)\n')
    print(f"Part 1 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'rollout cap reached (partial)' if cap else 'no cap stop'}. "
          f"Rerun check (T25-D OFF3, Potato 0-2): {chk[-1].split('DECISION OFF3 Potato: ')[1] if chk else 'not yet'}.\n")
    hits, parts = 0, []
    for o in OBJS:
        d = N / f'p1_{o}'
        A = {}
        if o in ('Strawberry', 'Plum'):
            A['REC'] = arm_rows(o, 'REC', d / 'REC', range(50), recs(d, 'REC'))
            nc = len([1 for f in d.glob('w*.jsonl') for l in open(f, errors='replace') if '"no_closing_command"' in l])
        else:
            A['REC'] = arm_rows(o, 'REC', MPB / f'results/n25c/p4_{o}/REC', range(50)); nc = 0
        for a in ('OFF3', 'OFF20'):
            A[a] = arm_rows(o, a, d / a, range(50), recs(d, a))
        print(f'### {o}' + (f' (REC from N25-C Part 4)' if o not in ('Strawberry', 'Plum') else f' (REC run here; seeds without a closing command, no fork: {nc})'))
        print()
        census(o, A, ['REC', 'OFF3', 'OFF20'], {'*': 50})
        offset(o, A, ['OFF3', 'OFF20'])
        P = paired(o, A, [('OFF3', 'REC'), ('OFF20', 'REC'), ('OFF20', 'OFF3')])
        best = []
        for a in ('OFF3', 'OFF20'):
            sx, sy, n = P.get((a, 'REC'), (0, 0, 0))
            best.append((n > 0 and sx - sy >= 0.30 * n, f'{a} {sx} vs REC {sy} on {n} ({sx - sy:+d}, bar {0.30 * n:.0f})'))
        h = any(b[0] for b in best)
        hits += h
        parts.append(f"{o}: {'; '.join(b[1] for b in best)} → {'meets' if h else 'misses'}")
    print('## Reading (registered in NOTES.md before any policy run)')
    print(f"- **R-1** (on ≥ 2 of 5 objects, OFF3 or OFF20 − REC ≥ 0.30 × n): {hits} of 5 objects meet it → **{'HELD' if hits >= 2 else 'NOT HELD'}**"
          f"{'' if ended and not cap else ' (partial: Part 1 not ended or capped)'}")
    for p in parts:
        print(f'  - {p}')
    write_csv(N / 'p1_episodes.csv')


if __name__ == '__main__':
    main()
