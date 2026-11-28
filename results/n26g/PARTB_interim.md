# N26-G PART B — Egg × 4 (needs more): LAD4 (pi05_libero, stored offset (−20, 0) mm)

Cell status: **RUNNING or STOPPED (partial rows)**; RELEASED: N27-A Part 1 (2026-11-27 00:44:16): released after the unclean reboot of 2026-11-26 22:49 (not a cap stop); resumed on g. Not scored for damage. Definitions and readings: results/n26g/NOTES.md.

## Egg × 4 (B_Egg_m4; seeds 0–19, 19)


| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | LAD4 | 19 | 2 | 1 | 1 | 0 | 6 | 2 | 7 | 2 | 9 | 0 / 0 / 0 / 0 |
| Egg | OFF2 | 19 | 0 | 0 | 0 | 0 | 3 | 14 | 2 | 0 | 2 | 0 / 0 / 0 / 0 |
| Egg | OFF3 | 19 | 11 | 0 | 1 | 0 | 1 | 2 | 4 | 11 | 15 | 0 / 1 / 0 / 0 |
| Egg | OFF20 | 19 | 12 | 0 | 0 | 0 | 1 | 3 | 3 | 12 | 14 | 0 / 3 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | LAD4 | 19 | 2 | 1 | 0 | 16 | 0 | 0.00 [0.00, 1.59] (n 19) | 0 | 0 | 0.39 [0.00, 4.42] (n 19) | {'3.0': 2, 'None': 17} | {'4.0': 2, 'None': 17} |
| Egg | OFF2 | 19 | 0 | 0 | 0 | 19 | 0 | 0.00 [0.00, 0.00] (n 19) | 0 | 0 | 5.99 [4.00, 6.79] (n 19) | – | – |
| Egg | OFF3 | 19 | 11 | 0 | 2 | 6 | 0 | 2.93 [1.94, 2.98] (n 19) | 0 | 0 | 5.19 [4.84, 5.76] (n 19) | – | – |
| Egg | OFF20 | 19 | 12 | 0 | 3 | 3 | 1 | 18.82 [8.68, 19.72] (n 19) | 14 | 14 | 41.37 [27.55, 47.67] (n 19) | – | – |

LAD4 ladder summary:

| episodes | declined | level chosen (commit) | carrying cap | test lifts / episode | closes / episode | attempts / episode | wrapper steps / episode | 600-step end while the wrapper acted |
|---|---|---|---|---|---|---|---|---|
| 19 | 1 | {'3.0': 2, 'None': 17} | {'4.0': 2, 'None': 17} | 0.0 [0.0, 2.5] (n 19) | 3.0 [3.0, 4.0] (n 19) | 3.0 [2.0, 4.0] (n 19) | 531 [527, 536] (n 19) | 15 |

Declines: no level up to 4 N holds (every level closed in two-pad contact): 1

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Egg | LAD4 − OFF2 | 19 | 2 vs 0 | +0.11 [+0.00, +0.26] | 2 / 0 |
| Egg | LAD4 − OFF3 | 19 | 2 vs 11 | -0.47 [-0.74, -0.21] | 1 / 10 |
| Egg | LAD4 − OFF20 | 19 | 2 vs 12 | -0.53 [-0.74, -0.32] | 0 / 10 |

Peak pad force in the first 100 ms after first contact (LAD4): 4.54 [3.53, 7.92] (n 14) N; no LAD2 shown beside on these seeds (not in this cell, or its identity check has not passed).

Weight after each hold (wrist vertical force change, step before the lift → 4 steps after; logged only):

| seeds | holds | estimated mass, kg (median [IQR]) | true mass, kg | estimate / true (median [IQR]) |
|---|---|---|---|---|
| all seeds | 2 | 0.268 [0.265, 0.271] (n 2) | 0.241 [0.241, 0.241] (n 2) | 1.11 [1.10, 1.12] (n 2) |
| seeds 0–24 | 2 | 0.268 [0.265, 0.271] (n 2) | 0.241 [0.241, 0.241] (n 2) | 1.11 [1.10, 1.12] (n 2) |

Test lifts (hold test vs recorder):

| seeds | lifts | judged holds | recorder came up | agree | holds with rise < 2 mm | LAD2 rule would hold |
|---|---|---|---|---|---|---|
| all seeds | 23 | 2 | 2 | 23 | 0 | 13 |
| seeds 0–24 | 23 | 2 | 2 | 23 | 0 | 13 |
| seeds ≥ 25 | 0 | 0 | 0 | 0 | 0 | 0 |

Split by seed (LAD4):

| seeds | episodes | success | declined | max sustained squeeze, N | episodes with K-2 limit fault | episodes with squeeze > 1.1 × limit |
|---|---|---|---|---|---|---|
| all seeds | 19 | 2 | 1 | 3.83 | 0 | 0 |
| seeds 0–24 | 19 | 2 | 1 | 3.83 | 0 | 0 |
| seeds ≥ 25 | 0 | 0 | 0 | nan | 0 | 0 |

Per episode (LAD4): seed | outcome | squeeze N | wrapper steps | attempts | closes | test lifts | level | carrying cap | 600-step end while wrapper acted | peak 100 ms N | worst 0.2 s squeeze / limit

| seed | outcome | squeeze | wrapper steps | attempts | closes | tests | level | cap | 600 in wrapper | peak 100 ms | squeeze/limit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | never lifted | 0.00 | 536 | 3 | 3 | 0 | None | None | yes | 1.34 | 0.00 |
| 1 | never lifted | 0.00 | 531 | 3 | 2 | 0 | None | None | yes | 3.81 | 0.00 |
| 2 | never lifted | 1.64 | 537 | 2 | 4 | 2 | None | None | yes | 4.39 | 0.89 |
| 3 | refused | 2.60 | 488 | 1 | 4 | 4 | None | None |  | 4.48 | 0.93 |
| 5 | never lifted | 0.00 | 529 | 4 | 3 | 0 | None | None | yes |  | 0.00 |
| 6 | never lifted | 0.00 | 522 | 2 | 2 | 0 | None | None |  | 4.71 | 0.00 |
| 7 | never lifted | 1.55 | 534 | 2 | 5 | 3 | None | None | yes | 8.91 | 0.89 |
| 8 | never lifted | 0.00 | 530 | 4 | 4 | 0 | None | None | yes | 50.40 | 0.00 |
| 9 | success | 3.83 | 411 | 1 | 3 | 3 | 3.0 | 4.0 |  | 10.14 | 0.96 |
| 10 | never lifted | 0.00 | 530 | 4 | 3 | 0 | None | None | yes |  | 0.00 |
| 11 | never lifted | 0.00 | 525 | 5 | 5 | 0 | None | None | yes |  | 0.00 |
| 12 | never lifted | 0.00 | 537 | 3 | 3 | 0 | None | None | yes | 2.20 | 0.00 |
| 13 | never lifted | 1.40 | 535 | 2 | 4 | 3 | None | None | yes | 4.60 | 0.93 |
| 14 | never lifted | 1.23 | 540 | 2 | 3 | 1 | None | None | yes | 1.78 | 0.76 |
| 15 | success | 3.80 | 317 | 1 | 3 | 3 | 3.0 | 4.0 |  | 4.92 | 0.95 |
| 16 | never lifted | 0.00 | 529 | 4 | 3 | 0 | None | None | yes |  | 0.00 |
| 17 | never lifted | 1.86 | 540 | 2 | 3 | 2 | None | None | yes | 3.44 | 0.93 |
| 18 | never lifted | 1.23 | 537 | 3 | 4 | 2 | None | None | yes | 9.24 | 0.74 |
| 19 | never lifted | 0.00 | 534 | 5 | 4 | 0 | None | None | yes |  | 0.00 |

## Readings so far (all cells present; registered in NOTES.md)

Cells complete: A; incomplete or not run: B, C, D, E.

| reading | split | value | bar | verdict |
|---|---|---|---|---|
| K-1 hold test | all seeds | holds with rise < 2 mm: 0; agreement with recorder: 76 of 79 (0.962) | 0; ≥ 0.97 | not met (cells incomplete) |
| K-1 hold test | seeds 0–24 | holds with rise < 2 mm: 0; agreement with recorder: 48 of 49 (0.980) | 0; ≥ 0.97 | met (cells incomplete) |
| K-1 hold test | seeds ≥ 25 | holds with rise < 2 mm: 0; agreement with recorder: 28 of 30 (0.933) | 0; ≥ 0.97 | not met (cells incomplete) |
| K-2 limit | all seeds | episodes with a substep above 4 N / at 20 N / off the schedule: 0 of 72; with a 0.2 s squeeze > 1.1 × limit: 0 (lowering windows: 0); substeps at 3 N before first contact (change 4): 62586 | 0; 0 | met (cells incomplete) |
| K-2 limit | seeds 0–24 | episodes with a substep above 4 N / at 20 N / off the schedule: 0 of 47; with a 0.2 s squeeze > 1.1 × limit: 0 (lowering windows: 0); substeps at 3 N before first contact (change 4): 44829 | 0; 0 | met (cells incomplete) |
| K-2 limit | seeds ≥ 25 | episodes with a substep above 4 N / at 20 N / off the schedule: 0 of 25; with a 0.2 s squeeze > 1.1 × limit: 0 (lowering windows: 0); substeps at 3 N before first contact (change 4): 17757 | 0; 0 | met (cells incomplete) |
| K-3 Strawberry | all seeds | LAD4 43 of 50; max sustained squeeze 3.02 N | ≥ 45; ≤ 2.2 N | not met |
| K-3 Strawberry | seeds 0–24 | LAD4 20 of 25; max sustained squeeze 3.02 N | ≥ 22.5; ≤ 2.2 N | not met |
| K-3 Strawberry | seeds ≥ 25 | LAD4 23 of 25; max sustained squeeze 2.39 N | ≥ 22.5; ≤ 2.2 N | not met |
| K-4 Egg × 4 | all seeds | LAD4 2 (19), OFF3 11 (19), OFF2 0 (19) | LAD4 ≥ OFF3 − 3 and ≥ OFF2 + 15 | not met (incomplete) |
| K-4 Egg × 4 | seeds 0–24 | LAD4 2 (19), OFF3 11 (19), OFF2 0 (19) | LAD4 ≥ OFF3 − 1.14 and ≥ OFF2 + 5.7 | not met (incomplete) |
| K-4 Egg × 4 | seeds ≥ 25 | LAD4 0 (0), OFF3 0 (0), OFF2 0 (0) | LAD4 ≥ OFF3 − 0 and ≥ OFF2 + 0 | not met (incomplete) |
| K-5 Egg × 6 | all seeds | declined 0 of 1 (0.000) of episodes with both pads on the egg; max squeeze 1.65 N; lifted then lost 0 (of 3) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | not met (incomplete) |
| K-5 Egg × 6 | seeds 0–24 | declined 0 of 1 (0.000) of episodes with both pads on the egg; max squeeze 1.65 N; lifted then lost 0 (of 3) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | not met (incomplete) |
| K-5 Egg × 6 | seeds ≥ 25 | declined – of episodes with both pads on the egg; max squeeze nan N; lifted then lost 0 (of 0) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | not met (incomplete) |
| K-6 no harm | all seeds | Egg × 1 LAD4 0 of 0 (OFF3 saved 67); Potato 0 of 0; CherryTomatoW30L40 0 of 0 | Egg ≥ 62; each ≥ 45 | not met (incomplete) |
| K-6 no harm | seeds 0–24 | Egg × 1 LAD4 0 of 0 (OFF3 saved 18); Potato 0 of 0; CherryTomatoW30L40 0 of 0 | Egg ≥ 15.5; each ≥ 22.5 | not met (incomplete) |
| K-6 no harm | seeds ≥ 25 | Egg × 1 LAD4 0 of 0 (OFF3 saved 49); Potato 0 of 0; CherryTomatoW30L40 0 of 0 | Egg ≥ 46.5; each ≥ 22.5 | not met (incomplete) |

Splits are descriptive (bars scaled to the split where the bar is a count); the all-seeds row decides. The hold-test threshold was fitted on seeds 0–24 (N26-F Part 1).


## Interim note (wrapper)

INTERIM: tools/n26g/table.py unedited, run for cell B only, on the seeds where all four arms (LAD4, OFF2, OFF3, OFF20) have a row and every file loads: [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19] (19 of 50). Left out: seed 4 (OFF2 queries/q_seed004.npz does not load), seed 20 (OFF2 files empty after the 01:10 crash; LAD4 seed 20 complete), seeds 21–49 (not run). Readings for other cells are computed by the same code from everything present and are not interim results of this table.
