# N26-G PART A — Strawberry (needs less): LAD4 (pi05_libero, stored offset (−20, 0) mm)

Cell status: **complete**. Not scored for damage. Definitions and readings: results/n26g/NOTES.md.

## Strawberry × 1 (A_Strawberry; seeds 0–49, 50)


| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | LAD4 | 50 | 43 | 0 | 0 | 0 | 2 | 0 | 5 | 43 | 48 | 0 / 4 / 0 / 0 |
| Strawberry | LAD2 (saved) | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |
| Strawberry | OFF3 (saved) | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | LAD4 | 50 | 43 | 0 | 1 | 4 | 2 | 2.03 [1.98, 2.06] (n 50) | 0 | 0 | 2.05 [2.02, 2.08] (n 50) | {'1.5': 45, '2.0': 1, 'None': 4} | {'2.0': 45, '3.0': 1, 'None': 4} |
| Strawberry | LAD2 (saved) | 50 | 48 | 0 | 2 | 0 | 0 | 2.02 [2.01, 2.04] (n 50) | 0 | 0 | 3.10 [2.74, 3.25] (n 50) | {'1.5': 50} | {'2.0': 50} |
| Strawberry | OFF3 (saved) | 50 | 48 | 0 | 1 | 0 | 1 | 3.03 [3.01, 3.05] (n 50) | 0 | 0 | 3.17 [3.11, 3.27] (n 50) | – | – |

LAD4 ladder summary:

| episodes | declined | level chosen (commit) | carrying cap | test lifts / episode | closes / episode | attempts / episode | wrapper steps / episode | 600-step end while the wrapper acted |
|---|---|---|---|---|---|---|---|---|
| 50 | 0 | {'1.5': 45, '2.0': 1, 'None': 4} | {'2.0': 45, '3.0': 1, 'None': 4} | 1.0 [1.0, 1.0] (n 50) | 1.0 [1.0, 1.0] (n 50) | 1.0 [1.0, 1.0] (n 50) | 235 [214, 260] (n 50) | 5 |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Strawberry | LAD4 − LAD2 (saved) | 50 | 43 vs 48 | -0.10 [-0.20, +0.00] | 1 / 6 |
| Strawberry | LAD4 − OFF3 (saved) | 50 | 43 vs 48 | -0.10 [-0.20, +0.00] | 1 / 6 |

Peak pad force in the first 100 ms after first contact after the fork (recorder, max over pads): LAD4 0.17 [0.16, 0.18] (n 50) N vs LAD2 0.42 [0.40, 0.44] (n 50) N on 50 paired seeds; difference -0.30 N [-0.40, -0.23].

Weight after each hold (wrist vertical force change, step before the lift → 4 steps after; logged only):

| seeds | holds | estimated mass, kg (median [IQR]) | true mass, kg | estimate / true (median [IQR]) |
|---|---|---|---|---|
| all seeds | 46 | 0.016 [0.015, 0.017] (n 46) | 0.010 [0.010, 0.010] (n 46) | 1.55 [1.47, 1.73] (n 46) |
| seeds 0–24 | 22 | 0.015 [0.015, 0.018] (n 22) | 0.010 [0.010, 0.010] (n 22) | 1.54 [1.47, 1.76] (n 22) |
| seeds ≥ 25 | 24 | 0.016 [0.015, 0.017] (n 24) | 0.010 [0.010, 0.010] (n 24) | 1.55 [1.46, 1.70] (n 24) |

Test lifts (hold test vs recorder):

| seeds | lifts | judged holds | recorder came up | agree | holds with rise < 2 mm | LAD2 rule would hold |
|---|---|---|---|---|---|---|
| all seeds | 53 | 46 | 49 | 50 | 0 | 48 |
| seeds 0–24 | 23 | 22 | 23 | 22 | 0 | 23 |
| seeds ≥ 25 | 30 | 24 | 26 | 28 | 0 | 25 |

Split by seed (LAD4):

| seeds | episodes | success | declined | max sustained squeeze, N | episodes with K-2 limit fault | episodes with squeeze > 1.1 × limit |
|---|---|---|---|---|---|---|
| all seeds | 50 | 43 | 0 | 3.02 | 0 | 0 |
| seeds 0–24 | 25 | 20 | 0 | 3.02 | 0 | 0 |
| seeds ≥ 25 | 25 | 23 | 0 | 2.39 | 0 | 0 |

Per episode (LAD4): seed | outcome | squeeze N | wrapper steps | attempts | closes | test lifts | level | carrying cap | 600-step end while wrapper acted | peak 100 ms N | worst 0.2 s squeeze / limit

| seed | outcome | squeeze | wrapper steps | attempts | closes | tests | level | cap | 600 in wrapper | peak 100 ms | squeeze/limit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | success | 2.07 | 214 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.19 | 1.03 |
| 1 | success | 2.01 | 144 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.01 |
| 2 | success | 1.92 | 166 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.16 | 0.96 |
| 3 | success | 2.03 | 248 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.01 |
| 4 | success | 2.03 | 240 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.01 |
| 5 | success | 2.04 | 236 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.02 |
| 6 | never lifted | 0.00 | 515 | 4 | 4 | 0 | None | None | yes | 0.18 | 0.00 |
| 7 | success | 2.02 | 326 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.01 |
| 8 | lifted then lost | 1.86 | 495 | 1 | 1 | 1 | 1.5 | 2.0 | yes | 0.16 | 0.93 |
| 9 | success | 2.08 | 235 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.04 |
| 10 | success | 1.90 | 249 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.16 | 0.95 |
| 11 | success | 2.01 | 174 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.12 | 1.00 |
| 12 | other | 2.03 | 439 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.19 | 1.02 |
| 13 | success | 2.00 | 347 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.13 | 1.00 |
| 14 | success | 2.04 | 326 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.20 | 1.02 |
| 15 | success | 1.95 | 248 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.16 | 0.98 |
| 16 | success | 1.65 | 199 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.14 | 0.83 |
| 17 | success | 2.02 | 236 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.01 |
| 18 | success | 1.99 | 382 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 0.99 |
| 19 | success | 2.04 | 217 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.02 |
| 20 | success | 3.02 | 264 | 1 | 2 | 2 | 2.0 | 3.0 |  | 0.13 | 1.01 |
| 21 | never lifted | 0.22 | 525 | 4 | 3 | 0 | None | None | yes | 0.16 | 0.15 |
| 22 | success | 2.09 | 231 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.04 |
| 23 | never lifted | 0.00 | 528 | 4 | 3 | 0 | None | None | yes | 0.18 | 0.00 |
| 24 | success | 2.01 | 230 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.16 | 1.01 |
| 25 | success | 1.71 | 208 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.14 | 0.88 |
| 26 | success | 2.02 | 157 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.01 |
| 27 | success | 2.06 | 210 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.19 | 1.03 |
| 28 | success | 2.03 | 176 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.02 |
| 29 | success | 2.06 | 234 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.03 |
| 30 | success | 1.75 | 225 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.14 | 0.87 |
| 31 | never lifted | 1.50 | 531 | 2 | 4 | 3 | None | None | yes | 0.11 | 1.00 |
| 32 | success | 2.00 | 234 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.00 |
| 33 | success | 2.01 | 231 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.01 |
| 34 | success | 2.06 | 178 | 1 | 1 | 1 | 1.5 | 2.0 |  | 1.30 | 1.03 |
| 35 | success | 2.03 | 282 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.02 |
| 36 | success | 2.06 | 226 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.03 |
| 37 | success | 2.01 | 224 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.19 | 1.00 |
| 38 | success | 2.06 | 237 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.19 | 1.03 |
| 39 | success | 1.98 | 241 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 0.99 |
| 40 | success | 2.07 | 235 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.20 | 1.04 |
| 41 | success | 2.04 | 205 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.02 |
| 42 | success | 2.06 | 166 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.19 | 1.03 |
| 43 | other | 2.39 | 511 | 2 | 5 | 4 | 1.5 | 2.0 |  | 0.16 | 1.00 |
| 44 | success | 2.02 | 236 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.01 |
| 45 | success | 2.06 | 215 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.03 |
| 46 | success | 2.05 | 208 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.17 | 1.02 |
| 47 | success | 2.05 | 233 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.18 | 1.03 |
| 48 | success | 1.98 | 246 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.16 | 0.99 |
| 49 | success | 2.03 | 242 | 1 | 1 | 1 | 1.5 | 2.0 |  | 0.20 | 1.02 |

## Readings so far (all cells present; registered in NOTES.md)

Cells complete: A; incomplete or not run: B, C, D, E.

| reading | split | value | bar | verdict |
|---|---|---|---|---|
| K-1 hold test | all seeds | holds with rise < 2 mm: 0; agreement with recorder: 50 of 53 (0.943) | 0; ≥ 0.97 | not met (cells incomplete) |
| K-1 hold test | seeds 0–24 | holds with rise < 2 mm: 0; agreement with recorder: 22 of 23 (0.957) | 0; ≥ 0.97 | not met (cells incomplete) |
| K-1 hold test | seeds ≥ 25 | holds with rise < 2 mm: 0; agreement with recorder: 28 of 30 (0.933) | 0; ≥ 0.97 | not met (cells incomplete) |
| K-2 limit | all seeds | episodes with a substep above 4 N / at 20 N / off the schedule: 0 of 50; with a 0.2 s squeeze > 1.1 × limit: 0 (lowering windows: 0); substeps at 3 N before first contact (change 4): 34498 | 0; 0 | met (cells incomplete) |
| K-2 limit | seeds 0–24 | episodes with a substep above 4 N / at 20 N / off the schedule: 0 of 25; with a 0.2 s squeeze > 1.1 × limit: 0 (lowering windows: 0); substeps at 3 N before first contact (change 4): 16741 | 0; 0 | met (cells incomplete) |
| K-2 limit | seeds ≥ 25 | episodes with a substep above 4 N / at 20 N / off the schedule: 0 of 25; with a 0.2 s squeeze > 1.1 × limit: 0 (lowering windows: 0); substeps at 3 N before first contact (change 4): 17757 | 0; 0 | met (cells incomplete) |
| K-3 Strawberry | all seeds | LAD4 43 of 50; max sustained squeeze 3.02 N | ≥ 45; ≤ 2.2 N | not met |
| K-3 Strawberry | seeds 0–24 | LAD4 20 of 25; max sustained squeeze 3.02 N | ≥ 22.5; ≤ 2.2 N | not met |
| K-3 Strawberry | seeds ≥ 25 | LAD4 23 of 25; max sustained squeeze 2.39 N | ≥ 22.5; ≤ 2.2 N | not met |
| K-4 Egg × 4 | all seeds | LAD4 0 (0), OFF3 0 (0), OFF2 0 (0) | LAD4 ≥ OFF3 − 3 and ≥ OFF2 + 15 | not met (incomplete) |
| K-4 Egg × 4 | seeds 0–24 | LAD4 0 (0), OFF3 0 (0), OFF2 0 (0) | LAD4 ≥ OFF3 − 0 and ≥ OFF2 + 0 | not met (incomplete) |
| K-4 Egg × 4 | seeds ≥ 25 | LAD4 0 (0), OFF3 0 (0), OFF2 0 (0) | LAD4 ≥ OFF3 − 0 and ≥ OFF2 + 0 | not met (incomplete) |
| K-5 Egg × 6 | all seeds | declined – of episodes with both pads on the egg; max squeeze nan N; lifted then lost 0 (of 0) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | not met (incomplete) |
| K-5 Egg × 6 | seeds 0–24 | declined – of episodes with both pads on the egg; max squeeze nan N; lifted then lost 0 (of 0) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | not met (incomplete) |
| K-5 Egg × 6 | seeds ≥ 25 | declined – of episodes with both pads on the egg; max squeeze nan N; lifted then lost 0 (of 0) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | not met (incomplete) |
| K-6 no harm | all seeds | Egg × 1 LAD4 0 of 0 (OFF3 saved 67); Potato 0 of 0; CherryTomatoW30L40 0 of 0 | Egg ≥ 62; each ≥ 45 | not met (incomplete) |
| K-6 no harm | seeds 0–24 | Egg × 1 LAD4 0 of 0 (OFF3 saved 18); Potato 0 of 0; CherryTomatoW30L40 0 of 0 | Egg ≥ 15.5; each ≥ 22.5 | not met (incomplete) |
| K-6 no harm | seeds ≥ 25 | Egg × 1 LAD4 0 of 0 (OFF3 saved 49); Potato 0 of 0; CherryTomatoW30L40 0 of 0 | Egg ≥ 46.5; each ≥ 22.5 | not met (incomplete) |

Splits are descriptive (bars scaled to the split where the bar is a count); the all-seeds row decides. The hold-test threshold was fitted on seeds 0–24 (N26-F Part 1).

