# N26-D Part 2 — Strawberry ladders, and the Egg's carrying margin (LAD3)

Part 2 launcher: ended; no cap stop.

### Egg (F2's 100 fork points)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | REC | 100 | 41 | 4 | 4 | 0 | 11 | 34 | 6 | 41 | 38 | 0 / 3 / 0 / 0 |
| Egg | OFF3 | 100 | 67 | 1 | 0 | 0 | 8 | 13 | 11 | 67 | 78 | 0 / 2 / 0 / 0 |
| Egg | LAD2 | 100 | 58 | 4 | 6 | 0 | 19 | 5 | 8 | 58 | 66 | 0 / 0 / 0 / 0 |
| Egg | LAD3 | 100 | 59 | 4 | 6 | 0 | 19 | 5 | 7 | 59 | 66 | 0 / 0 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | OFF3 | 100 | 67 | 0 | 8 | 20 | 5 | 2.94 [2.38, 2.99] (n 100) | 0 | 0 | 5.43 [4.59, 6.26] (n 100) | – | – |
| Egg | LAD2 | 100 | 58 | 0 | 1 | 40 | 1 | 1.93 [0.00, 1.99] (n 100) | 0 | 0 | 4.95 [0.00, 6.02] (n 100) | {'1.5': 61, 'None': 39} | {'2.0': 61, 'None': 39} |
| Egg | LAD3 | 100 | 59 | 0 | 0 | 40 | 1 | 2.89 [0.00, 2.99] (n 100) | 0 | 0 | 4.97 [0.00, 6.03] (n 100) | {'1.5': 61, 'None': 39} | {'3.0': 61, 'None': 39} |

Egg LAD3: holding level (first that held) {'1.5': 61, 'None': 39}; carrying cap {'3.0': 61, 'None': 39}; test lifts per episode {0: 33, 1: 61, 2: 1, 4: 4, 5: 1}; routine runs per episode {1: 51, 2: 10, 3: 8, 4: 18, 5: 13}; reopened without two-pad contact 141× in 48 episodes; refused 0; time added 15.38 [8.25, 26.31] (n 100) s

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Egg | LAD3 − OFF3 | 100 | 59 vs 67 | -0.08 [-0.15, -0.01] | 2 / 10 |
| Egg | LAD3 − LAD2 | 100 | 59 vs 58 | +0.01 [+0.00, +0.03] | 1 / 0 |
| Egg | LAD3 − REC | 100 | 59 vs 41 | +0.18 [+0.02, +0.34] | 44 / 26 |

### Strawberry (N26-C's fork points, seeds 0–49; no bar)

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | REC | 50 | 0 | 0 | 18 | 25 | 7 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Strawberry | OFF3 | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |
| Strawberry | OFF20 | 50 | 44 | 0 | 0 | 0 | 0 | 0 | 6 | 44 | 50 | 0 / 8 / 0 / 0 |
| Strawberry | LAD2C2 | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |
| Strawberry | LAD2 | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |

Strawberry LAD2C2: holding level (first that held) {'1.5': 50}; carrying cap {'2.0': 50}; test lifts per episode {1: 50}; routine runs per episode {1: 50}; reopened without two-pad contact 0× in 0 episodes; refused 0; time added 9.10 [8.91, 9.25] (n 50) s

Strawberry LAD2: holding level (first that held) {'1.5': 50}; carrying cap {'2.0': 50}; test lifts per episode {1: 50}; routine runs per episode {1: 50}; reopened without two-pad contact 0× in 0 episodes; refused 0; time added 9.10 [8.91, 9.25] (n 50) s

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Strawberry | LAD2C2 − OFF3 | 50 | 48 vs 48 | +0.00 [-0.06, +0.06] | 1 / 1 |
| Strawberry | LAD2 − OFF3 | 50 | 48 vs 48 | +0.00 [-0.06, +0.06] | 1 / 1 |
| Strawberry | LAD2C2 − LAD2 | 50 | 48 vs 48 | +0.00 [+0.00, +0.00] | 0 / 0 |
| Strawberry | LAD2 − OFF20 | 50 | 48 vs 44 | +0.08 [+0.00, +0.18] | 5 / 1 |

## Reading (registered in NOTES.md before any policy run)
- **M-1** (Egg LAD3 ≥ OFF3 − 0.05 × n AND refused ≤ 10): LAD3 59 vs OFF3 67 on 100 paired seeds (bar ≥ 62); refused 0 of 100 → **NOT HELD**
- Strawberry LAD2C2 and LAD2: reported without a bar.
