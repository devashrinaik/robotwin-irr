# N27-D PART A — what the limits are (saved verdicts; nothing re-solved)

RAW = the per-jaw reaction at damage (raw_threshold); COUPLED = RAW + (kp / 2) x closure (threshold). "Direct" = computed by the solver for this grasp; "filled-in" = neighbor_median from the five nearest grasps. Code: tools/n27d/n27d.py; records: results/n27d/records.csv; choices: results/n27d/NOTES.md.

Records (one per distinct grasp): 3786 (Egg 3277, Strawberry 110, Potato 352, CherryTomatoW30L40 47); episodes: Egg 1159, Strawberry 37, Potato 148, CherryTomatoW30L40 18.

Left out, by reason:

- CherryTomatoW30L40: cache verdict (direct) referenced by no direct_/episode_ file (no episode identity): 25
- CherryTomatoW30L40: repeat of a grasp (same episode, same points), same solver configuration: 2
- Egg: cache verdict (direct) referenced by no direct_/episode_ file (no episode identity): 49
- Egg: repeat of a grasp (same episode, same points), same solver configuration: 25
- Potato: cache verdict (direct) referenced by no direct_/episode_ file (no episode identity): 6
- Strawberry: cache verdict (direct) referenced by no direct_/episode_ file (no episode identity): 71


## A1. Counts by kind and by direct / filled-in

| object | limit | kind | direct | filled-in |
|---|---|---|---|---|
| Egg | RAW | bracketed | 3013 | 0 |
| Egg | RAW | path_dependent | 139 | 0 |
| Egg | RAW | right_censored | 125 | 0 |
| Egg | COUPLED | bracketed | 878 | 0 |
| Egg | COUPLED | path_dependent | 127 | 0 |
| Egg | COUPLED | right_censored | 2272 | 0 |
| Strawberry | RAW | bracketed | 107 | 0 |
| Strawberry | RAW | right_censored | 3 | 0 |
| Strawberry | COUPLED | bracketed | 62 | 0 |
| Strawberry | COUPLED | right_censored | 48 | 0 |
| Potato | RAW | bracketed | 333 | 0 |
| Potato | RAW | right_censored | 19 | 0 |
| Potato | COUPLED | bracketed | 127 | 0 |
| Potato | COUPLED | right_censored | 225 | 0 |
| CherryTomatoW30L40 | RAW | bracketed | 4 | 0 |
| CherryTomatoW30L40 | RAW | path_dependent | 12 | 0 |
| CherryTomatoW30L40 | RAW | right_censored | 31 | 0 |
| CherryTomatoW30L40 | COUPLED | right_censored | 47 | 0 |

## A2. Lower ends of direct bracketed limits (N)

| object | limit | n (episodes) | lowest | 5th pct | median | width median | width 90th pct |
|---|---|---|---|---|---|---|---|
| Egg | RAW | 3013 (1141) | 2.83 | 3.48 | 4.25 | 1.49 | 1.63 |
| Egg | COUPLED | 878 (307) | 3.07 | 3.55 | 4.29 | 1.50 | 1.64 |
| Strawberry | RAW | 107 (37) | 2.50 | 2.59 | 2.87 | 0.12 | 0.13 |
| Strawberry | COUPLED | 62 (33) | 3.75 | 3.83 | 4.03 | 0.14 | 0.15 |
| Potato | RAW | 333 (144) | 2.75 | 3.00 | 3.18 | 0.48 | 0.59 |
| Potato | COUPLED | 127 (45) | 4.12 | 4.21 | 4.48 | 0.60 | 0.68 |
| CherryTomatoW30L40 | RAW | 4 (4) | 8.75 | 9.56 | 14.74 | 0.33 | 0.40 |
| CherryTomatoW30L40 | COUPLED | 0 | – | – | – | – | – |

## A3. COUPLED minus RAW, against 500 N/m x total compression at damage

Grasps where both are direct bracketed. The lower ends are taken at the last undamaged state and the compression at the damage state, so (COUPLED − RAW) lower should sit a little below 500 x compression; the upper ends are both at the damage state and should agree exactly. 95 % intervals: bootstrap over episodes of the median difference.

| object | n | median (C − R) lower, N | median 500 x compression, N | median of the two's difference [95 %] | median (C − R) upper − 500 x compression, N | force_convention values |
|---|---|---|---|---|---|---|
| Egg | 874 | 0.0748 | 0.0888 | -0.0140 [-0.0140, -0.0140] | +0.00e+00 | per_finger |
| Strawberry | 62 | 1.2773 | 1.3073 | -0.0300 [-0.0300, -0.0300] | +0.00e+00 | per_finger |
| Potato | 127 | 1.2100 | 1.3300 | -0.1200 [-0.1200, -0.1200] | +0.00e+00 | per_finger |
| CherryTomatoW30L40 | 0 | – | – | – | – | per_finger |

## A4. Direct bracketed limits by gripper setting (lower end, N)

Difference = this setting's median minus the 20 N setting's median (bootstrap over episodes, each setting resampled on its own).

| object | force limit N | gain kp N/m | RAW n | RAW median | RAW − 20 N [95 %] | COUPLED n | COUPLED median | COUPLED − 20 N [95 %] |
|---|---|---|---|---|---|---|---|---|
| Egg | 2.0 | 1000 | 330 | 4.24 | -0.00 [-0.10, +0.10] | 0 | – | – |
| Egg | 2.3 | 1000 | 23 | 4.54 | +0.30 [-0.04, +0.46] | 0 | – | – |
| Egg | 3.0 | 1000 | 1614 | 4.26 | +0.02 [-0.08, +0.09] | 0 | – | – |
| Egg | 4.0 | 1000 | 132 | 4.22 | -0.03 [-0.18, +0.16] | 0 | – | – |
| Egg | 6.0 | 1000 | 110 | 4.28 | +0.04 [-0.16, +0.22] | 71 | 4.08 | -0.25 [-0.42, -0.11] |
| Egg | 20.0 | 1000 | 804 | 4.24 | – | 807 | 4.32 | – |
| Strawberry | 2.0 | 1000 | 5 | 2.83 | -0.18 [-0.20, -0.03] | 0 | – | – |
| Strawberry | 3.0 | 1000 | 89 | 2.85 | -0.16 [-0.23, -0.02] | 49 | 3.99 | -0.27 [-0.32, -0.17] |
| Strawberry | 20.0 | 1000 | 13 | 3.01 | – | 13 | 4.26 | – |
| Potato | 2.0 | 1000 | 7 | 3.15 | -0.12 [-0.26, +0.91] | 0 | – | – |
| Potato | 3.0 | 1000 | 199 | 3.15 | -0.12 [-0.20, +0.06] | 0 | – | – |
| Potato | 20.0 | 1000 | 127 | 3.27 | – | 127 | 4.48 | – |
| CherryTomatoW30L40 | 3.0 | 1000 | 4 | 14.74 | – | 0 | – | – |

## A5. Is a capped grasp saturated? Share with observed force >= 0.95 x force limit

| object | force limit N | grasps | observed >= 0.95 x limit | share | median observed / limit |
|---|---|---|---|---|---|
| Egg | 2 | 350 | 204 | 58.3 % | 0.964 |
| Egg | 2.3 | 25 | 8 | 32.0 % | 0.907 |
| Egg | 3 | 1741 | 1080 | 62.0 % | 0.974 |
| Egg | 4 | 157 | 50 | 31.8 % | 0.925 |
| Egg | 6 | 127 | 71 | 55.9 % | 0.956 |
| Egg | 20 | 877 | 207 | 23.6 % | 0.809 |
| Strawberry | 2 | 5 | 5 | 100.0 % | 1.005 |
| Strawberry | 3 | 92 | 82 | 89.1 % | 0.998 |
| Strawberry | 20 | 13 | 0 | 0.0 % | 0.499 |
| Potato | 2 | 7 | 7 | 100.0 % | 0.980 |
| Potato | 3 | 216 | 194 | 89.8 % | 0.981 |
| Potato | 20 | 129 | 0 | 0.0 % | 0.758 |
| CherryTomatoW30L40 | 3 | 47 | 47 | 100.0 % | 1.000 |

## A6. Saved verdicts per arm: RAW beside COUPLED (safe / damaged / unknown)

| object | arm | grasps | RAW safe / damaged / unknown | COUPLED safe / damaged / unknown |
|---|---|---|---|---|
| Egg | f1 ESC/ | 25 | 23 / 0 / 2 | 10 / 0 / 15 |
| Egg | f1 W40/ | 95 | 86 / 0 / 9 | 86 / 0 / 9 |
| Egg | f2 FC3/ | 120 | 112 / 0 / 8 | 21 / 0 / 99 |
| Egg | f2 FC3W/ | 101 | 95 / 0 / 6 | 20 / 0 / 81 |
| Egg | f2 HOLD/ | 75 | 59 / 7 / 9 | 59 / 7 / 9 |
| Egg | f2 REC-b/ | 181 | 1 / 163 / 17 | 1 / 164 / 16 |
| Egg | f2 REC/ | 156 | 0 / 144 / 12 | 0 / 145 / 11 |
| Egg | f2 W40/ | 91 | 85 / 0 / 6 | 85 / 0 / 6 |
| Egg | f4 FC2/ | 24 | 21 / 0 / 3 | 5 / 0 / 19 |
| Egg | f4 FC4/ | 127 | 89 / 0 / 38 | 24 / 0 / 103 |
| Egg | f4 FC6/ | 119 | 2 / 50 / 67 | 4 / 44 / 71 |
| Egg | f4 TP34/ | 163 | 0 / 152 / 11 | 0 / 0 / 163 |
| Egg | f4 TP40/ | 181 | 32 / 131 / 18 | 10 / 0 / 171 |
| Egg | f4 TP46_r2/ | 130 | 124 / 0 / 6 | 22 / 0 / 108 |
| Egg | f4 W34/ | 141 | 59 / 23 / 59 | 61 / 18 / 62 |
| Egg | f5 FC2+LATCH/ | 11 | 9 / 0 / 2 | 1 / 0 / 10 |
| Egg | f5 RC1/ | 112 | 102 / 3 / 7 | 18 / 0 / 94 |
| Egg | f5 RC5X/ | 124 | 118 / 0 / 6 | 20 / 0 / 104 |
| Egg | f5 RCM+HS/ | 110 | 100 / 0 / 10 | 14 / 0 / 96 |
| Egg | f5 RCM+HS2/ | 100 | 89 / 1 / 10 | 17 / 0 / 83 |
| Egg | f5 RCM+LATCH/ | 116 | 104 / 0 / 12 | 14 / 0 / 102 |
| Egg | f5 RCM+PAUSE/ | 112 | 102 / 0 / 10 | 13 / 0 / 99 |
| Egg | f5 RCM/ | 114 | 103 / 0 / 11 | 22 / 0 / 92 |
| Egg | m25c FC2W/ | 76 | 68 / 0 / 8 | 8 / 0 / 68 |
| Egg | n26c Egg_OFF3/ | 174 | 162 / 0 / 12 | 18 / 0 / 156 |
| Egg | n26d Egg_LAD2/ | 166 | 151 / 0 / 15 | 21 / 0 / 145 |
| Egg | n26d Egg_m6_OFF20/ | 138 | 0 / 128 / 10 | 0 / 129 / 9 |
| Egg | n26f Egg_LAD3/ | 70 | 70 / 0 / 0 | 13 / 0 / 57 |
| Egg | n26f Egg_m6_LAD2/ | 111 | 93 / 13 / 5 | 51 / 3 / 57 |
| Egg | n26f Egg_m6_OFF3/ | 14 | 13 / 0 / 1 | 9 / 0 / 5 |
| Strawberry | n26d Strawberry_OFF20/ | 13 | 0 / 13 / 0 | 0 / 13 / 0 |
| Strawberry | n26d Strawberry_OFF3/ | 92 | 37 / 43 / 12 | 50 / 0 / 42 |
| Strawberry | n26f Strawberry_LAD2/ | 5 | 5 / 0 / 0 | 2 / 0 / 3 |
| Potato | m25e Potato_CEN20/ | 129 | 1 / 126 / 2 | 1 / 126 / 2 |
| Potato | n26d Potato_LAD2/ | 7 | 7 / 0 / 0 | 7 / 0 / 0 |
| Potato | t25c Potato_CEN3/ | 93 | 92 / 0 / 1 | 62 / 0 / 31 |
| Potato | t25d Potato_OFF3/ | 123 | 109 / 0 / 14 | 109 / 0 / 14 |
| CherryTomatoW30L40 | t25c CherryTomatoW30L40_CEN3/ | 47 | 35 / 0 / 12 | 24 / 0 / 23 |
