# N27-D PART C — three questions (RAW decides; COUPLED beside it)

Saved verdicts only. Five folds per object split by episode (the PART 3 procedure on this record table). k = 10. Bootstrap 95 % intervals: 10 000 resamples of episodes, seed 0, paired. Choices: results/n27d/NOTES.md. Code: tools/n27d/n27d.py.

## C1. Near-identical contacts (Egg; distinct-episode pairs of direct bracketed limits)

| limit | tolerance | near pairs | near: median / 90th pct |ΔY| N | random pairs | random: median / 90th pct |ΔY| N | near − random median [95 %] | near / random median |
|---|---|---|---|---|---|---|---|
| RAW | 2 mm, 10° | 313729 | 0.489 / 1.164 | 100000 | 0.514 / 1.221 | -0.025 [-0.039, -0.012] | 0.95 |
| COUPLED | 2 mm, 10° | 26778 | 0.480 / 1.169 | 100000 | 0.502 / 1.213 | -0.022 [-0.051, +0.007] | 0.96 |

## C2. Prediction: held-out mean absolute error, 10-NN mean vs the training median (N)

cut = 1 − MAE(10-NN) / MAE(training median), paired bootstrap over episodes.

| object | limit | targets (episodes) | MAE training median | object-frame: MAE, cut % [95 %] | symmetric: MAE, cut % [95 %] | GAP ONLY: MAE, cut % [95 %] |
|---|---|---|---|---|---|---|
| Egg | RAW | 3013 (1141) | 0.439 | 0.423, +3.6 [+1.6, +5.6] | 0.426, +3.0 [+1.0, +4.9] | 0.444, -1.0 [-2.8, +0.7] |
| Egg | COUPLED | 878 (307) | 0.439 | 0.436, +0.8 [-3.8, +4.9] | 0.431, +1.8 [-1.7, +5.1] | 0.444, -1.1 [-5.3, +2.7] |
| Strawberry | RAW | 107 (37) | 0.184 | 0.103, +44.2 [+28.8, +56.0] | 0.103, +44.0 [+32.0, +55.2] | 0.142, +23.1 [+9.7, +35.2] |
| Strawberry | COUPLED | 62 (33) | 0.140 | 0.086, +39.0 [+24.2, +49.7] | 0.097, +30.8 [+15.0, +42.8] | 0.098, +29.9 [+11.5, +42.9] |
| Potato | RAW | 333 (144) | 0.259 | 0.114, +55.8 [+47.0, +63.1] | 0.117, +54.9 [+44.7, +62.9] | 0.203, +21.4 [+12.9, +29.2] |
| Potato | COUPLED | 127 (45) | 0.177 | 0.073, +58.5 [+47.1, +69.9] | 0.074, +58.1 [+45.4, +70.2] | 0.066, +62.5 [+52.8, +72.3] |

## C3. What a placement rule could add

Status at target force f (every record, censored included): SAFE if f is below the lower end of a direct bracketed limit or at or below the force a censored direct solve reached undamaged; DAMAGING if f is at or above the upper end; UNRESOLVED otherwise (filled-in and path-dependent records are UNRESOLVED).

### Status shares (all records)

| object | limit | f N | n | SAFE | DAMAGING | UNRESOLVED |
|---|---|---|---|---|---|---|
| Egg | RAW | 2.0 | 3277 | 91.9 % | 0.0 % | 8.1 % |
| Egg | RAW | 2.5 | 3277 | 91.9 % | 0.0 % | 8.1 % |
| Egg | RAW | 3.0 | 3277 | 91.9 % | 0.0 % | 8.1 % |
| Egg | RAW | 3.5 | 3277 | 87.0 % | 0.0 % | 13.0 % |
| Egg | RAW | 4.0 | 3277 | 62.0 % | 0.0 % | 38.0 % |
| Egg | RAW | 4.5 | 3277 | 32.1 % | 0.4 % | 67.5 % |
| Egg | RAW | 5.0 | 3277 | 8.0 % | 9.2 % | 82.8 % |
| Egg | COUPLED | 2.0 | 3277 | 80.8 % | 0.0 % | 19.2 % |
| Egg | COUPLED | 2.5 | 3277 | 55.5 % | 0.0 % | 44.5 % |
| Egg | COUPLED | 3.0 | 3277 | 33.5 % | 0.0 % | 66.5 % |
| Egg | COUPLED | 3.5 | 3277 | 28.9 % | 0.0 % | 71.1 % |
| Egg | COUPLED | 4.0 | 3277 | 20.3 % | 0.0 % | 79.7 % |
| Egg | COUPLED | 4.5 | 3277 | 11.3 % | 0.1 % | 88.7 % |
| Egg | COUPLED | 5.0 | 3277 | 3.6 % | 1.6 % | 94.8 % |
| Strawberry | RAW | 2.0 | 110 | 100.0 % | 0.0 % | 0.0 % |
| Strawberry | RAW | 2.5 | 110 | 99.1 % | 0.0 % | 0.9 % |
| Strawberry | RAW | 3.0 | 110 | 32.7 % | 50.9 % | 16.4 % |
| Strawberry | RAW | 3.5 | 110 | 0.9 % | 95.5 % | 3.6 % |
| Strawberry | COUPLED | 2.0 | 110 | 100.0 % | 0.0 % | 0.0 % |
| Strawberry | COUPLED | 2.5 | 110 | 100.0 % | 0.0 % | 0.0 % |
| Strawberry | COUPLED | 3.0 | 110 | 96.4 % | 0.0 % | 3.6 % |
| Strawberry | COUPLED | 3.5 | 110 | 94.5 % | 0.0 % | 5.5 % |
| Potato | RAW | 2.0 | 352 | 97.4 % | 0.0 % | 2.6 % |
| Potato | RAW | 2.5 | 352 | 97.2 % | 0.0 % | 2.8 % |
| Potato | RAW | 3.0 | 352 | 91.8 % | 0.0 % | 8.2 % |
| Potato | RAW | 3.5 | 352 | 17.6 % | 8.2 % | 74.1 % |
| Potato | COUPLED | 2.0 | 352 | 97.4 % | 0.0 % | 2.6 % |
| Potato | COUPLED | 2.5 | 352 | 97.4 % | 0.0 % | 2.6 % |
| Potato | COUPLED | 3.0 | 352 | 96.0 % | 0.0 % | 4.0 % |
| Potato | COUPLED | 3.5 | 352 | 96.0 % | 0.0 % | 4.0 % |

### Rules on held-out grasps (pooled over the five folds)

permitted = share of held-out grasps permitted; DAM / UNRES = share of the permitted that are DAMAGING / UNRESOLVED. Margins m chosen per fold (listed). Δ vs FIXED = permitted share minus FIXED's, paired bootstrap over episodes. Egg mass multiple = f / (m g), m g = 0.5915 N (arithmetic, not a measurement).

| object | limit | f N | egg mass multiple | rule | permitted | DAM among permitted | UNRES among permitted | Δ permitted vs FIXED [95 %] | m per fold |
|---|---|---|---|---|---|---|---|---|---|
| Egg | RAW | 2.0 | 3.38 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | – | all all all all all |
| Egg | RAW | 2.0 | 3.38 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 2.0 | 3.38 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 2.0 | 3.38 | ORACLE | 91.9 % (3013 of 3277) | 0.0 % | 0.0 % | -8.1 [-9.0, -7.1] | – – – – – |
| Egg | RAW | 2.5 | 4.23 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | – | all all all all all |
| Egg | RAW | 2.5 | 4.23 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 2.5 | 4.23 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 2.5 | 4.23 | ORACLE | 91.9 % (3013 of 3277) | 0.0 % | 0.0 % | -8.1 [-9.0, -7.1] | – – – – – |
| Egg | RAW | 3.0 | 5.07 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | – | all all all all all |
| Egg | RAW | 3.0 | 5.07 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 3.0 | 5.07 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 8.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 3.0 | 5.07 | ORACLE | 91.9 % (3010 of 3277) | 0.0 % | 0.0 % | -8.1 [-9.1, -7.2] | – – – – – |
| Egg | RAW | 3.5 | 5.92 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 13.0 % | – | all all all all all |
| Egg | RAW | 3.5 | 5.92 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 13.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 3.5 | 5.92 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 13.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 3.5 | 5.92 | ORACLE | 87.0 % (2850 of 3277) | 0.0 % | 0.0 % | -13.0 [-14.3, -11.8] | – – – – – |
| Egg | RAW | 4.0 | 6.76 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 38.0 % | – | all all all all all |
| Egg | RAW | 4.0 | 6.76 | PLACE | 87.1 % (2854 of 3277) | 0.0 % | 36.2 % | -12.9 [-14.5, -11.4] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 4.0 | 6.76 | GAP | 92.1 % (3019 of 3277) | 0.0 % | 38.1 % | -7.9 [-9.0, -6.8] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 4.0 | 6.76 | ORACLE | 62.0 % (2031 of 3277) | 0.0 % | 0.0 % | -38.0 [-39.8, -36.3] | – – – – – |
| Egg | RAW | 4.5 | 7.61 | FIXED | 100.0 % (3277 of 3277) | 0.4 % | 67.5 % | – | all all all all all |
| Egg | RAW | 4.5 | 7.61 | PLACE | 15.7 % (513 of 3277) | 0.0 % | 56.1 % | -84.3 [-86.2, -82.4] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 4.5 | 7.61 | GAP | 11.7 % (384 of 3277) | 0.3 % | 64.6 % | -88.3 [-89.6, -86.9] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | RAW | 4.5 | 7.61 | ORACLE | 32.1 % (1053 of 3277) | 0.0 % | 0.0 % | -67.9 [-69.6, -66.1] | – – – – – |
| Egg | RAW | 5.0 | 8.45 | FIXED | 0.0 % (0 of 3277) | – % | – % | – | none none none none none |
| Egg | RAW | 5.0 | 8.45 | PLACE | 0.5 % (18 of 3277) | 0.0 % | 66.7 % | +0.5 [+0.2, +1.0] | 0.0 none 0.0 0.0 0.0 |
| Egg | RAW | 5.0 | 8.45 | GAP | 0.3 % (10 of 3277) | 0.0 % | 60.0 % | +0.3 [+0.0, +0.7] | 0.1 none 0.0 0.0 0.0 |
| Egg | RAW | 5.0 | 8.45 | ORACLE | 8.0 % (262 of 3277) | 0.0 % | 0.0 % | +8.0 [+7.0, +9.0] | – – – – – |
| Egg | COUPLED | 2.0 | 3.38 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 19.2 % | – | all all all all all |
| Egg | COUPLED | 2.0 | 3.38 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 19.2 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 2.0 | 3.38 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 19.2 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 2.0 | 3.38 | ORACLE | 80.8 % (2647 of 3277) | 0.0 % | 0.0 % | -19.2 [-21.3, -17.3] | – – – – – |
| Egg | COUPLED | 2.5 | 4.23 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 44.5 % | – | all all all all all |
| Egg | COUPLED | 2.5 | 4.23 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 44.5 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 2.5 | 4.23 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 44.5 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 2.5 | 4.23 | ORACLE | 55.5 % (1820 of 3277) | 0.0 % | 0.0 % | -44.5 [-46.9, -42.0] | – – – – – |
| Egg | COUPLED | 3.0 | 5.07 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 66.5 % | – | all all all all all |
| Egg | COUPLED | 3.0 | 5.07 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 66.5 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 3.0 | 5.07 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 66.5 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 3.0 | 5.07 | ORACLE | 33.5 % (1097 of 3277) | 0.0 % | 0.0 % | -66.5 [-69.5, -63.6] | – – – – – |
| Egg | COUPLED | 3.5 | 5.92 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 71.1 % | – | all all all all all |
| Egg | COUPLED | 3.5 | 5.92 | PLACE | 100.0 % (3277 of 3277) | 0.0 % | 71.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 3.5 | 5.92 | GAP | 100.0 % (3277 of 3277) | 0.0 % | 71.1 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 3.5 | 5.92 | ORACLE | 28.9 % (947 of 3277) | 0.0 % | 0.0 % | -71.1 [-74.0, -68.2] | – – – – – |
| Egg | COUPLED | 4.0 | 6.76 | FIXED | 100.0 % (3277 of 3277) | 0.0 % | 79.7 % | – | all all all all all |
| Egg | COUPLED | 4.0 | 6.76 | PLACE | 95.1 % (3117 of 3277) | 0.0 % | 79.5 % | -4.9 [-6.1, -3.8] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 4.0 | 6.76 | GAP | 97.7 % (3203 of 3277) | 0.0 % | 79.9 % | -2.3 [-2.9, -1.7] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 4.0 | 6.76 | ORACLE | 20.3 % (666 of 3277) | 0.0 % | 0.0 % | -79.7 [-82.0, -77.4] | – – – – – |
| Egg | COUPLED | 4.5 | 7.61 | FIXED | 100.0 % (3277 of 3277) | 0.1 % | 88.7 % | – | all all all all all |
| Egg | COUPLED | 4.5 | 7.61 | PLACE | 18.7 % (613 of 3277) | 0.2 % | 85.5 % | -81.3 [-83.3, -79.2] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 4.5 | 7.61 | GAP | 12.9 % (423 of 3277) | 0.0 % | 83.0 % | -87.1 [-88.7, -85.4] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 4.5 | 7.61 | ORACLE | 11.3 % (369 of 3277) | 0.0 % | 0.0 % | -88.7 [-90.3, -87.1] | – – – – – |
| Egg | COUPLED | 5.0 | 8.45 | FIXED | 0.0 % (0 of 3277) | – % | – % | – | none none none none none |
| Egg | COUPLED | 5.0 | 8.45 | PLACE | 0.9 % (28 of 3277) | 0.0 % | 75.0 % | +0.9 [+0.3, +1.5] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 5.0 | 8.45 | GAP | 1.6 % (54 of 3277) | 0.0 % | 87.0 % | +1.6 [+0.9, +2.4] | 0.0 0.0 0.0 0.0 0.0 |
| Egg | COUPLED | 5.0 | 8.45 | ORACLE | 3.6 % (118 of 3277) | 0.0 % | 0.0 % | +3.6 [+2.9, +4.4] | – – – – – |
| Strawberry | RAW | 2.0 | – | FIXED | 100.0 % (110 of 110) | 0.0 % | 0.0 % | – | all all all all all |
| Strawberry | RAW | 2.0 | – | PLACE | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | RAW | 2.0 | – | GAP | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | RAW | 2.0 | – | ORACLE | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | – – – – – |
| Strawberry | RAW | 2.5 | – | FIXED | 100.0 % (110 of 110) | 0.0 % | 0.9 % | – | all all all all all |
| Strawberry | RAW | 2.5 | – | PLACE | 100.0 % (110 of 110) | 0.0 % | 0.9 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | RAW | 2.5 | – | GAP | 100.0 % (110 of 110) | 0.0 % | 0.9 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | RAW | 2.5 | – | ORACLE | 99.1 % (109 of 110) | 0.0 % | 0.0 % | -0.9 [-2.9, +0.0] | – – – – – |
| Strawberry | RAW | 3.0 | – | FIXED | 0.0 % (0 of 110) | – % | – % | – | none none none none none |
| Strawberry | RAW | 3.0 | – | PLACE | 21.8 % (24 of 110) | 8.3 % | 25.0 % | +21.8 [+12.3, +32.1] | 0.0 0.0 0.1 0.0 none |
| Strawberry | RAW | 3.0 | – | GAP | 0.0 % (0 of 110) | – % | – % | +0.0 [+0.0, +0.0] | none 0.0 none none none |
| Strawberry | RAW | 3.0 | – | ORACLE | 32.7 % (36 of 110) | 0.0 % | 0.0 % | +32.7 [+23.6, +41.2] | – – – – – |
| Strawberry | RAW | 3.5 | – | FIXED | 0.0 % (0 of 110) | – % | – % | – | none none none none none |
| Strawberry | RAW | 3.5 | – | PLACE | 0.0 % (0 of 110) | – % | – % | +0.0 [+0.0, +0.0] | none none none none none |
| Strawberry | RAW | 3.5 | – | GAP | 0.0 % (0 of 110) | – % | – % | +0.0 [+0.0, +0.0] | none none none none none |
| Strawberry | RAW | 3.5 | – | ORACLE | 0.9 % (1 of 110) | 0.0 % | 0.0 % | +0.9 [+0.0, +2.9] | – – – – – |
| Strawberry | COUPLED | 2.0 | – | FIXED | 100.0 % (110 of 110) | 0.0 % | 0.0 % | – | all all all all all |
| Strawberry | COUPLED | 2.0 | – | PLACE | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 2.0 | – | GAP | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 2.0 | – | ORACLE | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | – – – – – |
| Strawberry | COUPLED | 2.5 | – | FIXED | 100.0 % (110 of 110) | 0.0 % | 0.0 % | – | all all all all all |
| Strawberry | COUPLED | 2.5 | – | PLACE | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 2.5 | – | GAP | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 2.5 | – | ORACLE | 100.0 % (110 of 110) | 0.0 % | 0.0 % | +0.0 [+0.0, +0.0] | – – – – – |
| Strawberry | COUPLED | 3.0 | – | FIXED | 100.0 % (110 of 110) | 0.0 % | 3.6 % | – | all all all all all |
| Strawberry | COUPLED | 3.0 | – | PLACE | 100.0 % (110 of 110) | 0.0 % | 3.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 3.0 | – | GAP | 100.0 % (110 of 110) | 0.0 % | 3.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 3.0 | – | ORACLE | 96.4 % (106 of 110) | 0.0 % | 0.0 % | -3.6 [-9.4, +0.0] | – – – – – |
| Strawberry | COUPLED | 3.5 | – | FIXED | 100.0 % (110 of 110) | 0.0 % | 5.5 % | – | all all all all all |
| Strawberry | COUPLED | 3.5 | – | PLACE | 100.0 % (110 of 110) | 0.0 % | 5.5 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 3.5 | – | GAP | 100.0 % (110 of 110) | 0.0 % | 5.5 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Strawberry | COUPLED | 3.5 | – | ORACLE | 94.5 % (104 of 110) | 0.0 % | 0.0 % | -5.5 [-12.9, +0.0] | – – – – – |
| Potato | RAW | 2.0 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 2.6 % | – | all all all all all |
| Potato | RAW | 2.0 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 2.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | RAW | 2.0 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 2.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | RAW | 2.0 | – | ORACLE | 97.4 % (343 of 352) | 0.0 % | 0.0 % | -2.6 [-4.5, -0.9] | – – – – – |
| Potato | RAW | 2.5 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 2.8 % | – | all all all all all |
| Potato | RAW | 2.5 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 2.8 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | RAW | 2.5 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 2.8 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | RAW | 2.5 | – | ORACLE | 97.2 % (342 of 352) | 0.0 % | 0.0 % | -2.8 [-5.0, -1.1] | – – – – – |
| Potato | RAW | 3.0 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 8.2 % | – | all all all all all |
| Potato | RAW | 3.0 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 8.2 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | RAW | 3.0 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 8.2 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | RAW | 3.0 | – | ORACLE | 91.8 % (323 of 352) | 0.0 % | 0.0 % | -8.2 [-11.8, -5.0] | – – – – – |
| Potato | RAW | 3.5 | – | FIXED | 0.0 % (0 of 352) | – % | – % | – | none none none none none |
| Potato | RAW | 3.5 | – | PLACE | 15.1 % (53 of 352) | 3.8 % | 30.2 % | +15.1 [+9.7, +20.9] | 0.0 0.0 0.0 0.5 0.0 |
| Potato | RAW | 3.5 | – | GAP | 22.2 % (78 of 352) | 7.7 % | 52.6 % | +22.2 [+16.2, +28.4] | 0.2 0.0 0.0 0.0 0.0 |
| Potato | RAW | 3.5 | – | ORACLE | 17.6 % (62 of 352) | 0.0 % | 0.0 % | +17.6 [+12.5, +23.0] | – – – – – |
| Potato | COUPLED | 2.0 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 2.6 % | – | all all all all all |
| Potato | COUPLED | 2.0 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 2.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 2.0 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 2.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 2.0 | – | ORACLE | 97.4 % (343 of 352) | 0.0 % | 0.0 % | -2.6 [-4.5, -0.9] | – – – – – |
| Potato | COUPLED | 2.5 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 2.6 % | – | all all all all all |
| Potato | COUPLED | 2.5 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 2.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 2.5 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 2.6 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 2.5 | – | ORACLE | 97.4 % (343 of 352) | 0.0 % | 0.0 % | -2.6 [-4.5, -0.9] | – – – – – |
| Potato | COUPLED | 3.0 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 4.0 % | – | all all all all all |
| Potato | COUPLED | 3.0 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 4.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 3.0 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 4.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 3.0 | – | ORACLE | 96.0 % (338 of 352) | 0.0 % | 0.0 % | -4.0 [-6.7, -1.8] | – – – – – |
| Potato | COUPLED | 3.5 | – | FIXED | 100.0 % (352 of 352) | 0.0 % | 4.0 % | – | all all all all all |
| Potato | COUPLED | 3.5 | – | PLACE | 100.0 % (352 of 352) | 0.0 % | 4.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 3.5 | – | GAP | 100.0 % (352 of 352) | 0.0 % | 4.0 % | +0.0 [+0.0, +0.0] | 0.0 0.0 0.0 0.0 0.0 |
| Potato | COUPLED | 3.5 | – | ORACLE | 96.0 % (338 of 352) | 0.0 % | 0.0 % | -4.0 [-6.7, -1.8] | – – – – – |

## Readings (registered in results/n27d/NOTES.md before Part C was computed)

- **D-1** (Egg, RAW: near-pair median |ΔY| <= half the random-pair median): ratio 0.95 → **NOT HELD**
- **D-2** (Egg, RAW: symmetric features cut held-out MAE by >= 20 %): cut +3.0 % → **NOT HELD**
- **D-3** (Egg, RAW: at some f where FIXED permits nothing, PLACE permits >= 20 % with <= 7.5 % DAMAGING): f 2.0: FIXED 100 %, PLACE 100.0 % permitted, 0.0 % DAM; f 2.5: FIXED 100 %, PLACE 100.0 % permitted, 0.0 % DAM; f 3.0: FIXED 100 %, PLACE 100.0 % permitted, 0.0 % DAM; f 3.5: FIXED 100 %, PLACE 100.0 % permitted, 0.0 % DAM; f 4.0: FIXED 100 %, PLACE 87.1 % permitted, 0.0 % DAM; f 4.5: FIXED 100 %, PLACE 15.7 % permitted, 0.0 % DAM; f 5.0: FIXED 0 %, PLACE 0.5 % permitted, 0.0 % DAM → **NOT HELD**
- **D-4** (Egg, RAW: at some f where FIXED permits nothing, GAP permits >= 20 % with <= 7.5 % DAMAGING): f 2.0: FIXED 100 %, GAP 100.0 % permitted, 0.0 % DAM; f 2.5: FIXED 100 %, GAP 100.0 % permitted, 0.0 % DAM; f 3.0: FIXED 100 %, GAP 100.0 % permitted, 0.0 % DAM; f 3.5: FIXED 100 %, GAP 100.0 % permitted, 0.0 % DAM; f 4.0: FIXED 100 %, GAP 92.1 % permitted, 0.0 % DAM; f 4.5: FIXED 100 %, GAP 11.7 % permitted, 0.3 % DAM; f 5.0: FIXED 0 %, GAP 0.3 % permitted, 0.0 % DAM → **NOT HELD**
