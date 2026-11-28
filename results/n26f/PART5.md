# N26-F PART 5 — block C (Amendment 1): hidden weight on sturdy objects, and a fixed 2 N cap (pi05_libero)

Arms: OFF3 = T25-D Offset (3 N from the fork, stored offset (−20, 0) mm); OFF2 = the same with a 2 N cap (CAP3 = 2.0, nothing else changed); OFF20 = N26-C Offset20 (stock 20 N). Hidden mass: body mass and principal inertia × K at the fork (N26-D's Mass mixin, unchanged); the policy and the wrapper are not told. Not scored for damage.

Block C GPU time used: 2.22 h of worker time (cap 3 h per card, the clarification of 19:32; all of it on GPU 1: GPU 0 was held by Part 3 and found no stage left). Launchers: g0, g1.

## C3. OFF2 at normal mass, beside the saved OFF3 and LAD2 rows (same seeds 0–49)

Saved rows: OFF3 = T25-D (Egg on F2's fork points = N26-D Part 1's 50, Potato, CherryTomatoW30L40), N26-C Part 1 (Strawberry); LAD2 = N26-C Part 2 (Egg, Potato, CherryTomatoW30L40), N26-D Part 2 (Strawberry).

### Egg

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | OFF2 | 50 | 35 | 0 | 0 | 0 | 1 | 5 | 9 | 35 | 44 | 0 / 0 / 0 / 0 |
| Egg | OFF3 (saved) | 50 | 35 | 1 | 0 | 0 | 1 | 6 | 7 | 35 | 42 | 0 / 2 / 0 / 0 |
| Egg | LAD2 (saved) | 50 | 28 | 1 | 4 | 0 | 11 | 3 | 3 | 28 | 31 | 0 / 0 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | OFF2 | 50 | 35 | 0 | 3 | 7 | 5 | 1.99 [1.91, 1.99] (n 50) | 0 | 0 | 3.38 [2.97, 3.88] (n 50) | – | – |
| Egg | OFF3 (saved) | 50 | 35 | 0 | 3 | 9 | 3 | 2.95 [2.73, 2.99] (n 50) | 0 | 0 | 5.68 [4.58, 6.32] (n 50) | – | – |
| Egg | LAD2 (saved) | 50 | 28 | 0 | 1 | 21 | 0 | 1.93 [0.00, 1.99] (n 50) | 0 | 0 | 4.65 [0.00, 6.02] (n 50) | {'1.5': 30, 'None': 20} | {'2.0': 30, 'None': 20} |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Egg | OFF2 − LAD2 (saved) | 50 | 35 vs 28 | +0.14 [+0.00, +0.28] | 10 / 3 |
| Egg | OFF2 − OFF3 (saved) | 50 | 35 vs 35 | +0.00 [-0.10, +0.10] | 3 / 3 |

### Strawberry

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | OFF2 | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 3 / 0 / 0 |
| Strawberry | OFF3 (saved) | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |
| Strawberry | LAD2 (saved) | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | OFF2 | 50 | 48 | 0 | 1 | 0 | 1 | 2.03 [2.01, 2.04] (n 50) | 0 | 0 | 2.05 [2.02, 2.07] (n 50) | – | – |
| Strawberry | OFF3 (saved) | 50 | 48 | 0 | 1 | 0 | 1 | 3.03 [3.01, 3.05] (n 50) | 0 | 0 | 3.17 [3.11, 3.27] (n 50) | – | – |
| Strawberry | LAD2 (saved) | 50 | 48 | 0 | 2 | 0 | 0 | 2.02 [2.01, 2.04] (n 50) | 0 | 0 | 3.10 [2.74, 3.25] (n 50) | {'1.5': 50} | {'2.0': 50} |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Strawberry | OFF2 − LAD2 (saved) | 50 | 48 vs 48 | +0.00 [-0.08, +0.08] | 2 / 2 |
| Strawberry | OFF2 − OFF3 (saved) | 50 | 48 vs 48 | +0.00 [-0.08, +0.08] | 2 / 2 |

### Potato

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Potato | OFF2 | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 3 / 0 / 0 |
| Potato | OFF3 (saved) | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 0 / 0 / 0 |
| Potato | LAD2 (saved) | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 1 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Potato | OFF2 | 50 | 50 | 0 | 0 | 0 | 0 | 1.97 [1.95, 1.99] (n 50) | 0 | 0 | 3.05 [2.89, 3.16] (n 50) | – | – |
| Potato | OFF3 (saved) | 50 | 50 | 0 | 0 | 0 | 0 | 2.95 [2.94, 2.98] (n 50) | 0 | 0 | 4.81 [4.74, 4.88] (n 50) | – | – |
| Potato | LAD2 (saved) | 50 | 50 | 0 | 0 | 0 | 0 | 1.98 [1.96, 1.99] (n 50) | 0 | 0 | 4.80 [4.70, 4.86] (n 50) | {'1.5': 50} | {'2.0': 50} |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Potato | OFF2 − LAD2 (saved) | 50 | 50 vs 50 | +0.00 [+0.00, +0.00] | 0 / 0 |
| Potato | OFF2 − OFF3 (saved) | 50 | 50 vs 50 | +0.00 [+0.00, +0.00] | 0 / 0 |

### CherryTomatoW30L40

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF2 | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 1 / 0 / 0 |
| CherryTomatoW30L40 | OFF3 (saved) | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 1 / 0 / 0 |
| CherryTomatoW30L40 | LAD2 (saved) | 50 | 46 | 0 | 1 | 0 | 2 | 0 | 1 | 46 | 47 | 0 / 1 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF2 | 50 | 50 | 0 | 0 | 0 | 0 | 2.05 [2.03, 2.09] (n 50) | 0 | 0 | 2.14 [2.11, 2.17] (n 50) | – | – |
| CherryTomatoW30L40 | OFF3 (saved) | 50 | 50 | 0 | 0 | 0 | 0 | 3.08 [3.04, 3.11] (n 50) | 0 | 0 | 4.20 [4.05, 4.31] (n 50) | – | – |
| CherryTomatoW30L40 | LAD2 (saved) | 50 | 46 | 0 | 0 | 3 | 1 | 2.08 [2.04, 2.11] (n 50) | 0 | 0 | 4.09 [3.86, 4.25] (n 50) | {'1.5': 47, 'None': 3} | {'2.0': 47, 'None': 3} |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF2 − LAD2 (saved) | 50 | 50 vs 46 | +0.08 [+0.02, +0.16] | 4 / 0 |
| CherryTomatoW30L40 | OFF2 − OFF3 (saved) | 50 | 50 vs 50 | +0.00 [+0.00, +0.00] | 0 / 0 |

## C1. Bracket: OFF3 at mass × 3, × 6, × 12 (8 seeds each: Plum 0–7, Walnut 10–17)

| object | × 3 | × 6 | × 12 | chosen multiple (lowest with OFF3 ≤ 4 of 8) |
|---|---|---|---|---|
| Plum | 8 / 8 | 4 / 8 | 0 / 8 | × 6 |
| Walnut | 8 / 8 | 8 / 8 | 0 / 8 | × 12 |
| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum × 3 | OFF3 | 8 | 8 | 0 | 0 | 0 | 0 | 2.98 [2.97, 2.99] (n 8) | 0 | 0 | 3.90 [3.59, 4.13] (n 8) | – | – |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum × 6 | OFF3 | 8 | 4 | 0 | 4 | 0 | 0 | 2.86 [2.68, 2.92] (n 8) | 0 | 0 | 9.59 [6.76, 10.72] (n 8) | – | – |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum × 12 | OFF3 | 8 | 0 | 0 | 0 | 8 | 0 | 0.00 [0.00, 0.00] (n 8) | 0 | 0 | 10.52 [10.23, 11.71] (n 8) | – | – |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walnut × 3 | OFF3 | 8 | 8 | 0 | 0 | 0 | 0 | 3.00 [2.97, 3.02] (n 8) | 0 | 0 | 3.84 [3.78, 3.94] (n 8) | – | – |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walnut × 6 | OFF3 | 8 | 8 | 0 | 0 | 0 | 0 | 2.96 [2.93, 2.98] (n 8) | 0 | 0 | 3.53 [3.46, 3.62] (n 8) | – | – |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walnut × 12 | OFF3 | 8 | 0 | 0 | 8 | 0 | 0 | 2.83 [2.80, 2.89] (n 8) | 0 | 0 | 4.71 [4.34, 5.15] (n 8) | – | – |

## C2. At the chosen multiple: OFF3, OFF2, OFF20 interleaved per seed (Plum 0–49, Walnut 10–49)

### Plum × 6

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum | OFF3 | 50 | 14 | 0 | 0 | 0 | 0 | 2 | 34 | 14 | 48 | 0 / 46 / 0 / 0 |
| Plum | OFF2 | 50 | 0 | 0 | 0 | 0 | 0 | 50 | 0 | 0 | 0 | 0 / 50 / 0 / 0 |
| Plum | OFF20 | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 1 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum | OFF3 | 50 | 14 | 0 | 32 | 2 | 2 | 2.77 [2.52, 2.89] (n 50) | 0 | 0 | 10.13 [6.82, 11.00] (n 50) | – | – |
| Plum | OFF2 | 50 | 0 | 0 | 0 | 50 | 0 | 0.00 [0.00, 0.00] (n 50) | 0 | 0 | 7.70 [7.31, 8.52] (n 50) | – | – |
| Plum | OFF20 | 50 | 50 | 0 | 0 | 0 | 0 | 19.94 [19.86, 19.96] (n 50) | 50 | 50 | 36.78 [30.79, 39.40] (n 50) | – | – |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Plum | OFF20 − OFF3 | 50 | 50 vs 14 | +0.72 [+0.60, +0.84] | 36 / 0 |
| Plum | OFF2 − OFF3 | 50 | 0 vs 14 | -0.28 [-0.40, -0.16] | 0 / 14 |
| Plum | OFF20 − OFF2 | 50 | 50 vs 0 | +1.00 [+1.00, +1.00] | 50 / 0 |

### Walnut × 12

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walnut | OFF3 | 40 | 5 | 0 | 0 | 0 | 0 | 0 | 35 | 5 | 40 | 0 / 40 / 0 / 0 |
| Walnut | OFF2 | 40 | 0 | 0 | 0 | 0 | 0 | 4 | 36 | 0 | 36 | 0 / 40 / 0 / 0 |
| Walnut | OFF20 | 40 | 36 | 0 | 0 | 0 | 0 | 0 | 4 | 36 | 40 | 0 / 9 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walnut | OFF3 | 40 | 5 | 0 | 30 | 3 | 2 | 2.83 [2.71, 2.91] (n 40) | 0 | 0 | 4.58 [3.65, 5.15] (n 40) | – | – |
| Walnut | OFF2 | 40 | 0 | 0 | 0 | 40 | 0 | 1.55 [1.43, 1.68] (n 40) | 0 | 0 | 3.94 [3.61, 4.18] (n 40) | – | – |
| Walnut | OFF20 | 40 | 36 | 0 | 3 | 0 | 1 | 16.11 [15.83, 16.30] (n 40) | 40 | 40 | 33.11 [32.01, 34.47] (n 40) | – | – |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Walnut | OFF20 − OFF3 | 40 | 36 vs 5 | +0.78 [+0.62, +0.90] | 32 / 1 |
| Walnut | OFF2 − OFF3 | 40 | 0 vs 5 | -0.12 [-0.23, -0.03] | 0 / 5 |
| Walnut | OFF20 − OFF2 | 40 | 36 vs 0 | +0.90 [+0.80, +0.97] | 36 / 0 |

## Readings (registered in NOTES.md before C2 and C3)

- **H-1** (on ≥ 1 object in C2, OFF20 ≥ 15 more successes than OFF3): **HELD**
  - Plum: OFF20 50 vs OFF3 14 on 50 paired seeds (+36; bar +15) → meets
  - Walnut: OFF20 36 vs OFF3 5 on 40 paired seeds (+31; bar +15) → meets
- **H-2** (in C3, OFF2 within 3 successes of LAD2 on each of Strawberry, Potato, CherryTomatoW30L40): **NOT HELD**
  - Strawberry: OFF2 48 vs LAD2 48 on 50 paired seeds (+0; within 3?) → meets
  - Potato: OFF2 50 vs LAD2 50 on 50 paired seeds (+0; within 3?) → meets
  - CherryTomatoW30L40: OFF2 50 vs LAD2 46 on 50 paired seeds (+4; within 3?) → misses
