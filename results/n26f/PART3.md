# N26-F Part 3 — the second policy with its own offset (pi0_libero, GPU 0, after Part 2)

Part 3 launcher: ended; no cap stop.

Objects (complete Part 2 objects with stock pi0 ≤ 25 of 50): Walnut (3/50), Potato (7/50), CherryTomatoW30L40 (7/50), Strawberry (3/50), Plum (15/50). Calibration object: **Walnut**.

## 3a. Calibration (M25-H's SEARCH unchanged, pi0's fork points, seeds 0–9)

| seed | accepted offset (along, across) mm | tries | search failed | wrapper steps | success |
|---|---|---|---|---|---|
| 0 | None | 17 | True | 2533 | False |
| 1 | [0, 0] | 1 | False | 75 | True |
| 2 | None | 17 | True | 2173 | False |
| 3 | None | 17 | True | 1923 | False |
| 4 | [-30, 0] | 13 | False | 1443 | True |
| 5 | None | 17 | True | 1980 | False |
| 6 | None | 17 | True | 2158 | False |
| 7 | None | 17 | True | 1943 | False |
| 8 | [-10, 0] | 3 | False | 348 | False |
| 9 | None | 17 | True | 1961 | False |

**pi0's stored offset: (-10, 0) mm** (along, across; 3 accepted of 10 episodes; seeds without a fork point: none) — **pi05's: (−20, 0) mm** (results/m25h/p1/memory.json, Walnut).

## 3b. OFF3 with pi0's own stored offset vs STOCK (paired seeds)

### Walnut (seeds 10–49)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walnut | STOCK | 40 | 2 | 14 | 0 | 0 | 12 | 11 | 1 | 2 | 3 | 0 / 1 / 0 / 0 |
| Walnut | OFF3 (pi0 offset) | 37 (of 40; partial) | 11 | 14 | 0 | 0 | 6 | 3 | 3 | 11 | 14 | 0 / 5 / 0 / 0 |

Note: "partial" above is not a cap stop. 3 seed(s) have no Part 2 fork point (stock pi0 never sent a closing command), so there is no OFF3 episode to fork: seeds [10, 20, 22]. They are in STOCK's row, not in the paired rows.

| object | arm | closing events per episode | closings that end with both pads in contact (sensed; LAD2: wrapper closes after the ladder) | move steps, first closing | move residual, first closing, mm | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |
|---|---|---|---|---|---|---|---|
| Walnut | OFF3 (pi0 offset) | 4 [3, 5] (n 37) | 15/128 | 42 [41, 43] (n 37) | 0.9 [0.8, 1.0] (n 37) | -92.4 [-136.7, -40.9] (n 37) / 1.8 [-26.9, 36.8] (n 37) / -2.3 [-19.1, -1.3] (n 37) / 103.6 [51.6, 146.0] (n 37) | -92.2 [-134.6, -37.2] (n 37) / 11.8 [-16.3, 51.3] (n 37) / -2.9 [-14.2, -2.2] (n 37) / 103.4 [50.1, 147.8] (n 37) |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Walnut | OFF3 (pi0 offset) − STOCK | 37 | 11 vs 2 | +0.24 [+0.11, +0.38] | 9 / 0 |

### Potato (seeds 0–49)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Potato | STOCK | 50 | 7 | 5 | 0 | 0 | 11 | 23 | 4 | 7 | 11 | 0 / 9 / 0 / 0 |
| Potato | OFF3 (pi0 offset) | 49 (of 50; partial) | 34 | 5 | 1 | 0 | 0 | 7 | 2 | 34 | 36 | 0 / 14 / 0 / 0 |

Note: "partial" above is not a cap stop. 1 seed(s) have no Part 2 fork point (stock pi0 never sent a closing command), so there is no OFF3 episode to fork: seeds [45]. They are in STOCK's row, not in the paired rows.

| object | arm | closing events per episode | closings that end with both pads in contact (sensed; LAD2: wrapper closes after the ladder) | move steps, first closing | move residual, first closing, mm | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |
|---|---|---|---|---|---|---|---|
| Potato | OFF3 (pi0 offset) | 2 [1, 3] (n 49) | 44/116 | 42 [41, 43] (n 49) | 0.9 [0.8, 1.0] (n 49) | -31.2 [-99.7, -17.0] (n 49) / -11.2 [-21.9, 15.0] (n 49) / 5.4 [-3.0, 6.3] (n 49) / 43.4 [26.5, 99.9] (n 49) | -31.6 [-98.8, -15.9] (n 49) / -2.2 [-12.5, 25.3] (n 49) / 4.2 [-3.8, 5.2] (n 49) / 46.6 [19.5, 101.2] (n 49) |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Potato | OFF3 (pi0 offset) − STOCK | 49 | 34 vs 7 | +0.55 [+0.39, +0.69] | 29 / 2 |

### CherryTomatoW30L40 (seeds 0–49)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | STOCK | 50 | 7 | 25 | 0 | 1 | 7 | 7 | 3 | 7 | 10 | 0 / 4 / 0 / 0 |
| CherryTomatoW30L40 | OFF3 (pi0 offset) | 47 (of 50; partial) | 6 | 25 | 1 | 0 | 9 | 0 | 6 | 6 | 12 | 0 / 2 / 0 / 0 |

Note: "partial" above is not a cap stop. 3 seed(s) have no Part 2 fork point (stock pi0 never sent a closing command), so there is no OFF3 episode to fork: seeds [15, 18, 20]. They are in STOCK's row, not in the paired rows.

| object | arm | closing events per episode | closings that end with both pads in contact (sensed; LAD2: wrapper closes after the ladder) | move steps, first closing | move residual, first closing, mm | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |
|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF3 (pi0 offset) | 4 [3, 5] (n 47) | 13/172 | 41 [40, 42] (n 47) | 0.9 [0.9, 1.0] (n 47) | -144.1 [-154.1, -133.0] (n 47) / 15.7 [4.3, 32.9] (n 47) / 3.9 [2.6, 4.3] (n 47) / 146.6 [135.2, 157.0] (n 47) | -144.3 [-154.1, -132.7] (n 47) / 25.4 [14.1, 44.0] (n 47) / 3.0 [1.7, 3.6] (n 47) / 148.0 [136.8, 158.8] (n 47) |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF3 (pi0 offset) − STOCK | 47 | 6 vs 7 | -0.02 [-0.17, +0.13] | 6 / 7 |

### Strawberry (seeds 0–49)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | STOCK | 50 | 3 | 18 | 0 | 2 | 19 | 7 | 1 | 3 | 4 | 0 / 1 / 0 / 0 |
| Strawberry | OFF3 (pi0 offset) | 43 (of 50; partial) | 14 | 10 | 1 | 0 | 8 | 4 | 6 | 14 | 20 | 0 / 6 / 0 / 0 |

Note: "partial" above is not a cap stop. 7 seed(s) have no Part 2 fork point (stock pi0 never sent a closing command), so there is no OFF3 episode to fork: seeds [13, 29, 31, 32, 45, 46, 47]. They are in STOCK's row, not in the paired rows.

| object | arm | closing events per episode | closings that end with both pads in contact (sensed; LAD2: wrapper closes after the ladder) | move steps, first closing | move residual, first closing, mm | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |
|---|---|---|---|---|---|---|---|
| Strawberry | OFF3 (pi0 offset) | 3 [2, 4] (n 43) | 20/114 | 42 [41, 44] (n 43) | 0.9 [0.8, 1.0] (n 43) | -75.0 [-121.4, -18.8] (n 43) / -14.9 [-28.0, 11.9] (n 43) / 7.2 [5.9, 7.7] (n 43) / 86.8 [33.4, 138.8] (n 43) | -73.3 [-121.2, -15.5] (n 43) / -4.4 [-17.1, 23.4] (n 43) / 6.0 [4.3, 6.7] (n 43) / 80.5 [25.6, 141.9] (n 43) |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Strawberry | OFF3 (pi0 offset) − STOCK | 43 | 14 vs 3 | +0.26 [+0.12, +0.40] | 12 / 1 |

### Plum (seeds 0–49)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum | STOCK | 50 | 15 | 7 | 0 | 0 | 5 | 14 | 9 | 15 | 24 | 0 / 17 / 0 / 0 |
| Plum | OFF3 (pi0 offset) | 47 (of 50; partial) | 33 | 6 | 0 | 0 | 0 | 3 | 5 | 33 | 38 | 0 / 10 / 0 / 0 |

Note: "partial" above is not a cap stop. 3 seed(s) have no Part 2 fork point (stock pi0 never sent a closing command), so there is no OFF3 episode to fork: seeds [22, 29, 30]. They are in STOCK's row, not in the paired rows.

| object | arm | closing events per episode | closings that end with both pads in contact (sensed; LAD2: wrapper closes after the ladder) | move steps, first closing | move residual, first closing, mm | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |
|---|---|---|---|---|---|---|---|
| Plum | OFF3 (pi0 offset) | 2 [2, 4] (n 47) | 50/117 | 42 [41, 66] (n 47) | 0.9 [0.9, 1.2] (n 47) | -52.5 [-122.3, -17.4] (n 47) / 11.5 [-1.6, 22.9] (n 47) / -3.5 [-23.1, 8.1] (n 47) / 60.9 [27.8, 127.6] (n 47) | -46.0 [-121.5, -17.3] (n 47) / 22.0 [8.9, 33.9] (n 47) / -4.2 [-22.0, 6.7] (n 47) / 57.8 [29.1, 130.2] (n 47) |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Plum | OFF3 (pi0 offset) − STOCK | 47 | 33 vs 15 | +0.38 [+0.19, +0.55] | 22 / 4 |

## Reading (registered in NOTES.md before 3a)

- **S-2** (on ≥ 3 objects, OFF3 ≥ 0.30 × n more successes than STOCK): 2 of 5 objects → **NOT HELD**
  - Walnut: OFF3 11 vs STOCK 2 on 37 paired seeds (+9; bar 11.1) (37 of 40 seeds have a fork point) → misses
  - Potato: OFF3 34 vs STOCK 7 on 49 paired seeds (+27; bar 14.7) (49 of 50 seeds have a fork point) → meets
  - CherryTomatoW30L40: OFF3 6 vs STOCK 7 on 47 paired seeds (-1; bar 14.1) (47 of 50 seeds have a fork point) → misses
  - Strawberry: OFF3 14 vs STOCK 3 on 43 paired seeds (+11; bar 12.9) (43 of 50 seeds have a fork point) → misses
  - Plum: OFF3 33 vs STOCK 15 on 47 paired seeds (+18; bar 14.1) (47 of 50 seeds have a fork point) → meets
