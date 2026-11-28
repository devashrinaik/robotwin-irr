# N27-A PART 3 — does finger placement predict the damage limit? (saved verdicts; no simulator, no solver)

Damage limit = coupled threshold, lower end, kind "bracketed" only; placement = the two finger contact points in the object's frame (pairing-independent distance); five folds per object split by episode; k = 10. Code: tools/n27a/p3_placement.py; records: results/n27a/p3_records.csv. Bootstrap 95 % intervals over episodes (10 000, seed 0), paired.

Records kept: 1067 (Egg 878, Potato 127, Strawberry 62).

Left out, by reason:

- CherryTomatoW30L40: coupled threshold right_censored: 47
- CherryTomatoW30L40: duplicate (same episode, same points): 2
- CherryTomatoW30L40: verdict file not referenced by any direct_ file (no episode identity): 25
- Egg: coupled threshold path_dependent: 127
- Egg: coupled threshold right_censored: 2272
- Egg: duplicate (same episode, same points): 25
- Egg: verdict file not referenced by any direct_ file (no episode identity): 49
- Potato: coupled threshold right_censored: 225
- Potato: verdict file not referenced by any direct_ file (no episode identity): 6
- Strawberry: coupled threshold right_censored: 48
- Strawberry: verdict file not referenced by any direct_ file (no episode identity): 71

## Limits per object (N)

| object | grasps | episodes | lowest | 5th percentile | median |
|---|---|---|---|---|---|
| Egg | 878 | 307 | 3.07 | 3.55 | 4.29 |
| Strawberry | 62 | 33 | 3.75 | 3.83 | 4.03 |
| Potato | 127 | 45 | 4.12 | 4.21 | 4.48 |
| CherryTomatoW30L40 | 0 | 0 | – | – | – |

## The three readings (Egg decides; Strawberry and Potato without a verdict)

| object | grasps (episodes) | MAE training median | MAE 10-NN mean [95 %] | cut, % [95 %] | (10-NN median: MAE, cut %) | C-2: 5th-pct budget, mean N | C-2 above true limit | C-3: 10-NN min budget, mean N | C-3 above true limit | C-3 − C-2 budget, mean N [95 %] |
|---|---|---|---|---|---|---|---|---|---|---|
| Egg | 878 (307) | 0.440 | 0.440 [0.408, 0.482] | +0.1 [-4.3, +4.1] | 0.452, -2.7 | 3.55 | 44 of 878 (5.0 %) | 3.63 | 81 of 878 (9.2 %) | +0.08 [+0.06, +0.11] |
| Strawberry | 62 (33) | 0.137 | 0.086 [0.068, 0.103] | +37.4 [+22.9, +49.2] | 0.090, +34.4 | 3.83 | 3 of 62 (4.8 %) | 3.85 | 7 of 62 (11.3 %) | +0.02 [-0.01, +0.04] |
| Potato | 127 (45) | 0.173 | 0.070 [0.046, 0.100] | +59.3 [+46.9, +71.2] | 0.065, +62.4 | 4.20 | 8 of 127 (6.3 %) | 4.36 | 14 of 127 (11.0 %) | +0.16 [+0.13, +0.19] |

## Descriptive only: each object's budget if it were set from the other objects (5th percentile of the other objects' limits)

| object | budget from the others, N | its grasps above that budget? (budget > true limit) |
|---|---|---|
| Egg | 3.88 | 179 of 878 (20.4 %) |
| Strawberry | 3.58 | 0 of 62 (0.0 %) |
| Potato | 3.56 | 0 of 127 (0.0 %) |
| CherryTomatoW30L40 | – | no bracketed coupled limit |

## Readings (registered in NOTES.md before this ran)

- **C-1** (Egg: 10-NN cuts held-out MAE by ≥ 20 % vs the training median): cut +0.1 % → **NOT HELD**
- **C-2** (Egg: 5th-percentile budget above the true limit in ≤ 10 %): 5.0 % → **HELD**
- **C-3** (Egg: 10-NN-min budget above the true limit in ≤ 10 % AND its mean ≥ C-2 budget + 0.3 N): 9.2 %, mean difference +0.08 N → **NOT HELD**
