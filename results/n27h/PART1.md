# N27-H1 PART 1 — N27-F cell c2 (Egg, x 6, 4.0 N) counted from the files on disk

Written 2026-11-27 16:18:37. N27-F was cut off by a machine reset (boot 2026-11-27 09:09:45; last c2 row 09:06:33). Nothing was rerun: no GPU, no policy, no solver, the simulator not imported. Counted with tools/n27f/table.py's own functions, unchanged (tools/n27h/count_c2.py imports them): an episode counts only if its row exists and all nine of its files exist and load (the runner's resume rule); outcome and sustained squeeze from tools/n26d/tabd.py egg_metrics on the saved trajectory arrays; paired differences from tools/n26c/tab.py paired (bootstrap 10 000, seed 0). Data /hdd_10tb/devashri/mpb_n27f/c2 (no c2_redo rows).

c2 rows on disk: 43 (seeds 0–42); episodes that count: 43.

## Cells (same columns as results/n27f/PART1.md)

| cell | episodes | success | first lift held | lifted then lost | never lifted | other | sustained squeeze, N | > 3.0 / 3.5 / 4.0 N | steps used |
|---|---|---|---|---|---|---|---|---|---|
| x 6, 3 N (saved: N26-D OFF3) | 50 of 50 | 0 | – (not logged) | 0 | 50 | 0 | 0.00 [0.00, 1.53]; highest 2.68 | 0 / 0 / 0 | 600 [600, 600] (n 50) |
| x 6, stock force (saved: N26-D OFF20) | 50 of 50 | 33 | – (not logged) | 5 | 10 | 2 | 19.02 [15.99, 19.77]; highest 19.97 | 39 / 39 / 38 | 325 [242, 600] (n 50) |
| **c1: x 6, 3.5 N** | 50 of 50 | 0 | 9 of 50 reached | 17 | 33 | 0 | 2.24 [0.27, 3.32]; highest 3.53 | 19 / 3 / 0 | 600 [600, 600] (n 50) |
| **c2: x 6, 4 N** (incomplete: 43 of 50 seeds run) | 43 of 50 | 25 | 17 of 43 reached | 2 | 16 | 0 | 3.91 [2.99, 3.97]; highest 3.98 | 32 / 31 / 0 | 462 [292, 600] (n 43) |

## Paired differences (success, paired by seed on the seeds both have; bootstrap 95 %, 10 000, seed 0)

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Egg | x6 4 N − x6 3.5 N | 43 | 25 vs 0 | +0.58 [+0.44, +0.72] | 25 / 0 |
| Egg | x6 4 N − x6 3 N (saved) | 43 | 25 vs 0 | +0.58 [+0.44, +0.72] | 25 / 0 |
| Egg | x6 4 N − x6 stock (saved) | 43 | 25 vs 28 | -0.07 [-0.19, +0.02] | 1 / 4 |

c2 is paired on its 43 counted seeds only.

## Reading W-A (at x 6, a limit of 3.5 N or 4.0 N succeeds in at least 20 of 50)

- c1 (3.5 N): 0 of 50 (complete). c2 (4.0 N): 25 of 43 counted (7 seeds not run).
- **bar met with 43 of 50 seeds run** (c2 25 successes). c2 is not complete; seeds 43–49 were never run.

Simulator / GPU modules loaded by this count: none. (built in 18 s)
