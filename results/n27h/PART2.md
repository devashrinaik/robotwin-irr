# N27-H2 PART 2 — the episodes' squeeze against the egg's saved RAW damage limits

Written 2026-11-27 16:44:57. Processor only; nothing rerun, the simulator not imported (tools/n27h/damage_est.py).

**Estimate from the limits of other grasps; these episodes were not scored for damage.**

- s = each episode's highest sustained (0.2 s) two-pad squeeze, N per finger (tools/n27f/table.py metrics → tools/n26d/tabd.py egg_metrics, unchanged; the same column as results/n27f/PART1.md).
- Limits: every Egg record of results/n27d/records.csv, RAW limit, n = 3277 saved egg grasps (kinds: {'bracketed': 3013, 'path_dependent': 139, 'right_censored': 125}; force convention: {'per_finger': 3277}).
- Status at force s (N27-D C3 rule, tools/n27d/n27d.py status, logic copied): SAFE if s < lower end of a direct bracketed limit, or s ≤ the force a direct right-censored solve reached undamaged; DAMAGING if s ≥ the upper end (bracketed or left-censored, direct); UNRESOLVED otherwise (filled-in, path-dependent, failed records always UNRESOLVED).
- Check against N27-D PART C (Egg RAW, all records): at 3.5 / 4.0 / 5.0 N this gives SAFE 87.0 / 62.0 / 8.0 %, DAMAGING 0.0 / 0.0 / 9.2 % (PART C: SAFE 87.0 / 62.0 / 8.0 %, DAMAGING 0.0 / 0.0 / 9.2 %, n 3277).

## Share of saved egg grasps by status at each episode's s

Median over episodes, and the worst episode (the one with the highest s, i.e. the largest DAMAGING share, ties broken by the smallest SAFE share, then the highest s). Shares in % of the saved egg grasps.

| arm | episodes | s, N: median [quartiles]; highest | SAFE median / worst | UNRESOLVED median / worst | DAMAGING median / worst |
|---|---|---|---|---|---|
| N27-F c1: x 6, 3.5 N — all | 50 | 2.24 [0.27, 3.32]; 3.53 | 91.9 / 85.9 | 8.1 / 14.1 | 0.0 / 0.0 (seed 33, s 3.53 N) |
| N27-F c1: x 6, 3.5 N — succeeded | 0 | – | – | – | – |
| N27-F c2: x 6, 4.0 N (43 of 50 seeds run) — all | 43 | 3.91 [2.99, 3.97]; 3.98 | 66.7 / 63.0 | 33.3 / 37.0 | 0.0 / 0.0 (seed 12, s 3.98 N) |
| N27-F c2: x 6, 4.0 N (43 of 50 seeds run) — succeeded | 25 | 3.96 [3.92, 3.97]; 3.98 | 64.0 / 63.0 | 36.0 / 37.0 | 0.0 / 0.0 (seed 12, s 3.98 N) |
| saved x 6, stock force (N26-D OFF20) — all | 50 | 19.02 [15.99, 19.77]; 19.97 | 0.0 / 0.0 | 8.1 / 8.1 | 91.9 / 91.9 (seed 44, s 19.97 N) |
| saved x 6, stock force (N26-D OFF20) — succeeded | 33 | 19.65 [18.84, 19.82]; 19.97 | 0.0 / 0.0 | 8.1 / 8.1 | 91.9 / 91.9 (seed 44, s 19.97 N) |

The medians of the three shares are taken separately, so they need not add to 100 %. The worst column is one episode, so its three shares do add to 100 %.

Simulator / GPU modules loaded: none. (built in 11 s)
