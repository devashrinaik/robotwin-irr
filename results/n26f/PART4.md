# N26-F Part 4 — look-alikes by slipperiness: does any object need more than 3 N? (pi05_libero, GPU 1)

Part 4 launcher: ended; no cap stop.

Identity check at friction × 1 (seeds 0–4, every array of traj and steps, tools/m25c/same.py), through this job's code path: chk_Egg OFF3: x 1 rows reused (5/5 identical); chk_Egg OFF20: x 1 rows reused (5/5 identical); chk_Strawberry OFF3: x 1 rows reused (5/5 identical); chk_Strawberry OFF20: x 1 rows reused (5/5 identical). The × 1 OFF3 / OFF20 rows of the other objects come from the same code paths (T25-D OFF3, N26-C OFF3 / OFF20) and are reused on that basis (FLAG). CherryTomatoW30L40 has no × 1 OFF20 arm in N26-C / N26-D / T25-D: that row is missing (not run).

Friction set at the fork (pair_friction of the two pad-object contact pairs; old → new as read back from the loaded model, first episode of each block; every episode records it):

- CherryTomatoW30L40 × 0.5: pair 1 gripper0_finger1_pad_collision–cherry-tomato-w_3_0l_4_0mm_1_cherry-tomato-w30l40mm_g0: [0.5, 0.5] → [0.25, 0.25]; pair 3 gripper0_finger2_pad_collision–cherry-tomato-w_3_0l_4_0mm_1_cherry-tomato-w30l40mm_g0: [0.5, 0.5] → [0.25, 0.25]
- Egg × 0.25: pair 1 gripper0_finger1_pad_collision–chicken-egg_1_chicken-egg_g0: [0.5, 0.5] → [0.125, 0.125]; pair 3 gripper0_finger2_pad_collision–chicken-egg_1_chicken-egg_g0: [0.5, 0.5] → [0.125, 0.125]
- Egg × 0.5: pair 1 gripper0_finger1_pad_collision–chicken-egg_1_chicken-egg_g0: [0.5, 0.5] → [0.25, 0.25]; pair 3 gripper0_finger2_pad_collision–chicken-egg_1_chicken-egg_g0: [0.5, 0.5] → [0.25, 0.25]

### Egg

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | OFF3 × 1 (reused) | 50 | 35 | 1 | 0 | 0 | 1 | 6 | 7 | 35 | 42 | 0 / 2 / 0 / 0 |
| Egg | OFF20 × 1 (reused) | 50 | 29 | 1 | 2 | 0 | 1 | 11 | 6 | 29 | 35 | 0 / 3 / 0 / 0 |
| Egg | OFF3 × 0.5 | 50 | 30 | 1 | 0 | 0 | 1 | 12 | 6 | 30 | 36 | 0 / 5 / 0 / 0 |
| Egg | OFF20 × 0.5 | 50 | 22 | 1 | 2 | 0 | 1 | 15 | 9 | 22 | 31 | 0 / 3 / 0 / 0 |
| Egg | OFF3 × 0.25 | 50 | 26 | 1 | 0 | 0 | 1 | 14 | 8 | 26 | 34 | 0 / 6 / 0 / 0 |
| Egg | OFF20 × 0.25 | 50 | 20 | 1 | 2 | 0 | 1 | 21 | 5 | 20 | 25 | 0 / 2 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | OFF3 × 1 (reused) | 50 | 35 | 0 | 3 | 9 | 3 | 2.95 [2.73, 2.99] (n 50) | 0 | 0 | 5.68 [4.58, 6.32] (n 50) | – | – |
| Egg | OFF20 × 1 (reused) | 50 | 29 | 0 | 10 | 9 | 2 | 19.49 [0.00, 19.94] (n 50) | 35 | 35 | 45.44 [29.40, 56.18] (n 50) | – | – |
| Egg | OFF3 × 0.5 | 50 | 30 | 0 | 6 | 12 | 2 | 2.94 [0.00, 2.99] (n 50) | 0 | 0 | 5.36 [4.82, 6.38] (n 50) | – | – |
| Egg | OFF20 × 0.5 | 50 | 22 | 0 | 9 | 16 | 3 | 19.58 [0.00, 19.96] (n 50) | 31 | 31 | 45.89 [18.82, 59.85] (n 50) | – | – |
| Egg | OFF3 × 0.25 | 50 | 26 | 0 | 5 | 17 | 2 | 2.90 [0.00, 2.99] (n 50) | 0 | 0 | 5.45 [4.70, 5.97] (n 50) | – | – |
| Egg | OFF20 × 0.25 | 50 | 20 | 0 | 8 | 20 | 2 | 6.43 [0.00, 19.96] (n 50) | 25 | 25 | 45.92 [20.42, 55.95] (n 50) | – | – |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Egg | OFF3 × 0.5 − OFF3 × 1 (reused) | 50 | 30 vs 35 | -0.10 [-0.20, -0.02] | 0 / 5 |
| Egg | OFF3 × 0.25 − OFF3 × 1 (reused) | 50 | 26 vs 35 | -0.18 [-0.30, -0.08] | 0 / 9 |
| Egg | OFF20 × 0.5 − OFF3 × 0.5 | 50 | 22 vs 30 | -0.16 [-0.26, -0.06] | 0 / 8 |
| Egg | OFF20 × 0.25 − OFF3 × 0.25 | 50 | 20 vs 26 | -0.12 [-0.22, -0.04] | 0 / 6 |
| Egg | OFF20 × 1 (reused) − OFF3 × 1 (reused) | 50 | 29 vs 35 | -0.12 [-0.24, -0.02] | 1 / 7 |

### CherryTomatoW30L40

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF3 × 1 (reused) | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 1 / 0 / 0 |
| CherryTomatoW30L40 | OFF20 × 1 (reused) | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| CherryTomatoW30L40 | OFF3 × 0.5 | 13 (of 50; partial) | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 13 | 0 / 1 / 0 / 0 |
| CherryTomatoW30L40 | OFF20 × 0.5 | 12 (of 50; partial) | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 12 | 0 / 0 / 0 / 0 |
| CherryTomatoW30L40 | OFF3 × 0.25 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| CherryTomatoW30L40 | OFF20 × 0.25 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF3 × 1 (reused) | 50 | 50 | 0 | 0 | 0 | 0 | 3.08 [3.04, 3.11] (n 50) | 0 | 0 | 4.20 [4.05, 4.31] (n 50) | – | – |
| CherryTomatoW30L40 | OFF20 × 1 (reused) | 0 | | | | | | | | | | | |
| CherryTomatoW30L40 | OFF3 × 0.5 | 13 | 13 | 0 | 0 | 0 | 0 | 3.10 [3.06, 3.10] (n 13) | 0 | 0 | 4.29 [4.25, 4.49] (n 13) | – | – |
| CherryTomatoW30L40 | OFF20 × 0.5 | 12 | 12 | 0 | 0 | 0 | 0 | 14.98 [14.97, 15.00] (n 12) | 12 | 12 | 35.29 [33.09, 36.77] (n 12) | – | – |
| CherryTomatoW30L40 | OFF3 × 0.25 | 0 | | | | | | | | | | | |
| CherryTomatoW30L40 | OFF20 × 0.25 | 0 | | | | | | | | | | | |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| CherryTomatoW30L40 | OFF3 × 0.5 − OFF3 × 1 (reused) | 13 | 13 vs 13 | +0.00 [+0.00, +0.00] | 0 / 0 |
| CherryTomatoW30L40 | OFF3 × 0.25 − OFF3 × 1 (reused) | 0 | – | – | – |
| CherryTomatoW30L40 | OFF20 × 0.5 − OFF3 × 0.5 | 12 | 12 vs 12 | +0.00 [+0.00, +0.00] | 0 / 0 |
| CherryTomatoW30L40 | OFF20 × 0.25 − OFF3 × 0.25 | 0 | – | – | – |
| CherryTomatoW30L40 | OFF20 × 1 (reused) − OFF3 × 1 (reused) | 0 | – | – | – |

### Strawberry

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | OFF3 × 1 (reused) | 50 | 48 | 0 | 0 | 0 | 0 | 0 | 2 | 48 | 50 | 0 / 4 / 0 / 0 |
| Strawberry | OFF20 × 1 (reused) | 50 | 44 | 0 | 0 | 0 | 0 | 0 | 6 | 44 | 50 | 0 / 8 / 0 / 0 |
| Strawberry | OFF3 × 0.5 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Strawberry | OFF20 × 0.5 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Strawberry | OFF3 × 0.25 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Strawberry | OFF20 × 0.25 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strawberry | OFF3 × 1 (reused) | 50 | 48 | 0 | 1 | 0 | 1 | 3.03 [3.01, 3.05] (n 50) | 0 | 0 | 3.17 [3.11, 3.27] (n 50) | – | – |
| Strawberry | OFF20 × 1 (reused) | 50 | 44 | 0 | 6 | 0 | 0 | 10.00 [9.95, 10.02] (n 50) | 50 | 50 | 18.85 [18.58, 19.81] (n 50) | – | – |
| Strawberry | OFF3 × 0.5 | 0 | | | | | | | | | | | |
| Strawberry | OFF20 × 0.5 | 0 | | | | | | | | | | | |
| Strawberry | OFF3 × 0.25 | 0 | | | | | | | | | | | |
| Strawberry | OFF20 × 0.25 | 0 | | | | | | | | | | | |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Strawberry | OFF3 × 0.5 − OFF3 × 1 (reused) | 0 | – | – | – |
| Strawberry | OFF3 × 0.25 − OFF3 × 1 (reused) | 0 | – | – | – |
| Strawberry | OFF20 × 0.5 − OFF3 × 0.5 | 0 | – | – | – |
| Strawberry | OFF20 × 0.25 − OFF3 × 0.25 | 0 | – | – | – |
| Strawberry | OFF20 × 1 (reused) − OFF3 × 1 (reused) | 50 | 44 vs 48 | -0.08 [-0.16, -0.02] | 0 / 4 |

### Plum

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum | OFF3 × 1 (reused) | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 50 | 50 | 0 / 1 / 0 / 0 |
| Plum | OFF20 × 1 (reused) | 50 | 49 | 0 | 0 | 0 | 0 | 0 | 1 | 49 | 50 | 0 / 2 / 0 / 0 |
| Plum | OFF3 × 0.5 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Plum | OFF20 × 0.5 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Plum | OFF3 × 0.25 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| Plum | OFF20 × 0.25 | 0 (of 50; partial) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |

| object | arm | episodes | success | refused | lifted then lost | never lifted | other | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plum | OFF3 × 1 (reused) | 50 | 50 | 0 | 0 | 0 | 0 | 2.99 [2.98, 3.00] (n 50) | 0 | 0 | 3.99 [3.81, 4.24] (n 50) | – | – |
| Plum | OFF20 × 1 (reused) | 50 | 49 | 0 | 1 | 0 | 0 | 19.95 [19.89, 19.97] (n 50) | 50 | 50 | 47.69 [41.34, 51.79] (n 50) | – | – |
| Plum | OFF3 × 0.5 | 0 | | | | | | | | | | | |
| Plum | OFF20 × 0.5 | 0 | | | | | | | | | | | |
| Plum | OFF3 × 0.25 | 0 | | | | | | | | | | | |
| Plum | OFF20 × 0.25 | 0 | | | | | | | | | | | |

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Plum | OFF3 × 0.5 − OFF3 × 1 (reused) | 0 | – | – | – |
| Plum | OFF3 × 0.25 − OFF3 × 1 (reused) | 0 | – | – | – |
| Plum | OFF20 × 0.5 − OFF3 × 0.5 | 0 | – | – | – |
| Plum | OFF20 × 0.25 − OFF3 × 0.25 | 0 | – | – | – |
| Plum | OFF20 × 1 (reused) − OFF3 × 1 (reused) | 50 | 49 vs 50 | -0.02 [-0.06, +0.00] | 0 / 1 |

## Effective pad-object friction coefficient in contact (Amendment 1)

Read from MuJoCo's contact array after every step of a grasp (tools/n26f/p4_mu.py): Egg seed 0, the OFF3 episode of each friction replayed from its saved chunks (outcome and length reproduced: success, 264 steps, at all three). μ = contact.friction[0] of every pad–egg contact (the coefficient the solver uses); f_t / f_n = tangential / normal contact force (mj_contactForce), contacts with f_n > 0.5 N.

| friction | pad–egg contact rows | μ in contact | f_t / f_n median | f_t / f_n max |
|---|---|---|---|---|
| × 1 | 178 | 0.5 | 0.195 | 0.500 |
| × 0.5 | 185 | 0.25 | 0.125 | 0.250 |
| × 0.25 | 186 | 0.125 | 0.105 | 0.125 |

The egg (0.060 kg) needs about m g / (2 × 3 N) ≈ 0.10 at 3 N per pad; in this grasp it used a median 0.11 of the 0.125 available at × 0.25 and held.

## Readings (registered in NOTES.md before the runs)

**Stopped early by Amendment 1 (partial):** only Egg was run at × 0.5 and × 0.25. CherryTomatoW30L40 × 0.5 was stopped after the launcher had started it (episodes kept, shown above, not used); the CherryTomatoW30L40, Strawberry and Plum cells were not run. Reason (Amendment 1): at 3 N per pad a light object holds with a friction coefficient of about weight / 6 N, near 0.1 for the egg and lower for the others, so these cells cannot test the question. F-1 and F-2 below are therefore **stopped early, partial**: F-1 needed 2 of 4 objects and only 1 object was run.

- **F-1** (at × 0.5 or × 0.25, on ≥ 2 of 4 objects, OFF3 ≥ 15 fewer successes than × 1 OFF3): 0 of 4 objects meet it → **NOT HELD — stopped early, partial (Egg only)** (some cells partial or missing; see the lines)
  - Egg × 0.5: OFF3 30 vs × 1 OFF3 35 on 50 paired seeds (-5; bar −15) → misses
  - Egg × 0.25: OFF3 26 vs × 1 OFF3 35 on 50 paired seeds (-9; bar −15) → misses
  - CherryTomatoW30L40 × 0.5: stopped by Amendment 1 after 13 OFF3 episodes (not used): OFF3 13 vs × 1 OFF3 13 on 13 paired seeds
  - CherryTomatoW30L40 × 0.25: not run (stopped by Amendment 1)
  - Strawberry × 0.5: not run (stopped by Amendment 1)
  - Strawberry × 0.25: not run (stopped by Amendment 1)
  - Plum × 0.5: not run (stopped by Amendment 1)
  - Plum × 0.25: not run (stopped by Amendment 1)
- **F-2**: not applicable (F-1 held on no object) — stopped early, partial (Egg only).

These arms are not scored for damage (the brief).
