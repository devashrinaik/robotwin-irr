# N27-H3 PART 3 — every saved "lifted then lost" episode: where the object was when the pads let go

Written 2026-11-27 16:50:34. Processor only; nothing rerun, the simulator not imported (tools/n27h/lost_scan.py; per-episode values results/n27h/part3_episodes.csv). PRIVILEGED quantities from the saved recorder arrays (object pose obj_p, velocity obj_v, pad forces contact_f_L / contact_f_R); analysis only.

**Definitions** (full text in the script header):
- Outcome: tools/n26d/tabd.py egg_metrics, unchanged — "lifted then lost" = the object's centre rose ≥ 20 mm above its height at the fork row and was back below 20 mm at the end (the classification every table of these studies uses).
- Height: the table plane is not stored in the arrays, so two readings are given. (a) rise = the object's centre above its height at the fork row (the reference the outcome rule uses; NOT exactly the table plane: e.g. the egg's fork-row centre is at z 0.052-0.053 m, an egg lying on the table at about 0.022 m, and arms that fork after a first lift can fork with the object raised). (b) z = the centre's world height; objects lying on the table end at z 0.011-0.054 m (an egg on its side about 0.022 m, its half-width), so the table plane is near z 0.
- Loss = the first 2 ms row in which both pad forces are 0, after the last row in which the object was held aloft (rise ≥ 20 mm, both pads > 0).
- Squeeze before the loss = the smaller of the two pad forces over the 0.2 s (100 rows) ending just before the loss row: mean over the window, and its minimum; N per finger.
- End: **left the table** if the final centre is below z = -0.05 m (world); otherwise **on the table** (at rest if final speed < 0.01 m/s, else still moving). Lowest final centre over all 213 episodes: see the note under the table.
- Grip limit = the trajectory file's gripper_force_limit, beside the arm folder name (OFFn = fixed n N cap, OFF20 = stock; LAD / REC / SEARCH / OFF3P arms change the force during the episode, so the file's value is their setting at the start or as recorded). Mass multiple from the folder name (m3, m6, x4, …; none = x 1).
- Left out (reproductions or diagnostics of episodes saved elsewhere): identity checks (CHK*, chk_*, ID_*), cpucheck*, smoke, scratch, calib, p4_mu; N27-A outside Block I. A redo stage is counted with its cell.

Episodes read: 2409 (CherryTomato 172, Egg 1293, Plum 271, Potato 149, Strawberry 293, Walnut 231); lifted then lost: 213; unreadable: 0.

## Per object, mass multiple and grip limit (arms with at least one "lifted then lost")

| object | mass | study | arm (folder) | grip limit, N | arm episodes | successes | lifted then lost | rise at loss, mm: median; highest | z at loss, mm: median; highest | end: on table at rest / on table moving / left table | squeeze before loss, N: mean (median; highest) | min in window (median; highest) | not timed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Egg | x 1 | N26-D | p1_Egg_m1/OFF20 | 20 | 50 | 29 | 10 | 214.3; 248.1 | 267.3; 298.4 | 10 / 0 / 0 | 17.01; 18.06 | 0.00; 3.93 | 5 (no two-pad hold above 20 mm) |
| Egg | x 1 | N26-F | p2_Egg/REC | 20 | 25 | 12 | 3 | 200.0; 262.3 | 252.6; 305.3 | 3 / 0 / 0 | 16.47; 16.86 | 0.00; 0.00 | 0 |
| Egg | x 1 | N26-F | p4_Egg_f0.25/OFF20 | 20 | 50 | 20 | 8 | 217.5; 226.9 | 270.2; 280.0 | 8 / 0 / 0 | 18.48; 18.72 | 0.00; 0.00 | 5 (no two-pad hold above 20 mm) |
| Egg | x 1 | N26-F | p4_Egg_f0.25/OFF3 | 3 | 50 | 26 | 5 | 131.7; 177.0 | 184.5; 229.6 | 5 / 0 / 0 | 2.48; 2.71 | 0.47; 0.93 | 3 (no two-pad hold above 20 mm) |
| Egg | x 1 | N26-F | p4_Egg_f0.5/OFF20 | 20 | 50 | 22 | 9 | 210.5; 227.5 | 261.5; 280.5 | 9 / 0 / 0 | 17.85; 18.59 | 0.00; 0.00 | 5 (no two-pad hold above 20 mm) |
| Egg | x 1 | N26-F | p4_Egg_f0.5/OFF3 | 3 | 50 | 30 | 6 | 197.9; 236.1 | 252.1; 289.4 | 6 / 0 / 0 | 2.44; 2.54 | 0.00; 0.00 | 3 (no two-pad hold above 20 mm) |
| Egg | x 1 | N26-F | p5_C3_Egg/OFF2 | 2 | 50 | 35 | 3 | 41.3; 78.1 | 95.0; 131.0 | 3 / 0 / 0 | 1.80; 1.87 | 1.79; 1.85 | 0 |
| Egg | x 1 | N27-A Block I | I/x1/R | 3 | 25 | 7 | 6 | 61.9; 76.1 | 114.6; 127.8 | 6 / 0 / 0 | 2.76; 2.76 | 2.75; 2.75 | 4 (no two-pad hold above 20 mm) |
| Egg | x 1 | N27-A Block I | I/x1/S | 2 | 24 | 3 | 5 | 45.5; 240.3 | 100.8; 293.2 | 5 / 0 / 0 | 1.78; 1.92 | 1.55; 1.91 | 0 |
| Egg | x 1 | N27-A Block I | I/x1/W | 2 | 48 | 33 | 3 | 41.3; 78.1 | 95.0; 131.0 | 3 / 0 / 0 | 1.80; 1.87 | 1.79; 1.85 | 0 |
| Egg | x 3 | N26-D | p1_Egg_m3/OFF20 | 20 | 50 | 31 | 7 | 174.5; 256.3 | 227.4; 309.2 | 7 / 0 / 0 | 16.17; 19.17 | 0.00; 1.10 | 2 (no two-pad hold above 20 mm) |
| Egg | x 3 | N26-D | p1_Egg_m3/OFF3 | 3 | 50 | 33 | 4 | 52.5; 145.2 | 103.9; 197.2 | 4 / 0 / 0 | 2.80; 2.89 | 1.39; 2.77 | 0 |
| Egg | x 4 | N26-G | B_Egg_m4/OFF20 | 20 | 20 | 12 | 4 | 173.4; 193.1 | 226.3; 246.1 | 4 / 0 / 0 | 17.27; 19.64 | 0.39; 1.14 | 0 |
| Egg | x 4 | N26-G | B_Egg_m4/OFF3 | 3 | 20 | 12 | 2 | 112.0; 185.4 | 165.1; 239.6 | 2 / 0 / 0 | 2.61; 2.88 | 0.00; 0.00 | 0 |
| Egg | x 4 | N27-A Block I | I/x4/R | 3 | 47 | 21 | 4 | 45.2; 58.5 | 97.9; 112.7 | 3 / 1 / 0 | 2.79; 2.90 | 1.41; 2.89 | 0 |
| Egg | x 6 | N26-D | p1_Egg_m6/OFF20 | 20 | 50 | 33 | 5 | 124.2; 193.0 | 177.6; 245.9 | 5 / 0 / 0 | 15.80; 18.67 | 0.00; 1.56 | 1 (no two-pad hold above 20 mm) |
| Egg | x 6 | N27-F | c1/x6/W | 3.5 | 50 | 0 | 17 | 41.2; 169.4 | 94.1; 222.2 | 15 / 2 / 0 | 3.28; 3.47 | 0.00; 0.00 | 0 |
| Egg | x 6 | N27-F | c2/x6/W | 4 | 43 | 25 | 2 | 66.9; 89.4 | 118.9; 142.3 | 2 / 0 / 0 | 3.51; 3.65 | 0.00; 0.00 | 0 |
| Strawberry | x 1 | N26-D | p2_Strawberry/LAD2 | 2 | 50 | 48 | 2 | 168.4; 285.1 | 188.0; 304.7 | 1 / 1 / 0 | 1.60; 1.94 | 0.00; 0.00 | 0 |
| Strawberry | x 1 | N26-D | p2_Strawberry/LAD2C2 | 2 | 50 | 48 | 2 | 168.4; 285.1 | 188.0; 304.7 | 1 / 1 / 0 | 1.60; 1.94 | 0.00; 0.00 | 0 |
| Strawberry | x 1 | N26-F | p2_Strawberry/REC | 20 | 50 | 3 | 3 | 104.9; 104.9 | 124.5; 124.5 | 3 / 0 / 0 | 5.93; 5.93 | 0.00; 0.00 | 2 (no two-pad hold above 20 mm) |
| Strawberry | x 1 | N26-F | p3_Strawberry/OFF3P | 3 | 43 | 14 | 4 | 236.1; 259.8 | 255.4; 279.3 | 4 / 0 / 0 | 2.21; 2.31 | 0.00; 0.00 | 1 (no two-pad hold above 20 mm) |
| Strawberry | x 1 | N26-F | p5_C3_Strawberry/OFF2 | 2 | 50 | 48 | 1 | 63.7; 63.7 | 83.3; 83.3 | 1 / 0 / 0 | 1.88; 1.88 | 0.01; 0.01 | 0 |
| Strawberry | x 1 | N26-G | A_Strawberry/LAD4 | 2, 3, 4 | 50 | 43 | 1 | 118.8; 118.8 | 138.4; 138.4 | 0 / 1 / 0 | 1.78; 1.78 | 0.06; 0.06 | 0 |
| Potato | x 1 | N26-F | p2_Potato/REC | 20 | 50 | 7 | 4 | 226.1; 335.2 | 245.3; 354.4 | 4 / 0 / 0 | 11.91; 14.34 | 0.00; 0.00 | 0 |
| Potato | x 1 | N26-F | p3_Potato/OFF3P | 3 | 49 | 34 | 1 | 327.2; 327.2 | 346.4; 346.4 | 1 / 0 / 0 | 1.74; 1.74 | 0.00; 0.00 | 0 |
| CherryTomato | x 1 | N26-F | p2_CherryTomatoW30L40/REC | 20 | 50 | 7 | 3 | 110.0; 331.4 | 129.9; 351.3 | 3 / 0 / 0 | 12.25; 12.39 | 0.00; 2.36 | 0 |
| Plum | x 1 | N26-F | p2_Plum/REC | 20 | 50 | 15 | 7 | 309.9; 351.9 | 327.8; 370.2 | 7 / 0 / 0 | 16.41; 17.27 | 0.00; 5.08 | 0 |
| Plum | x 1 | N26-F | p3_Plum/OFF3P | 3 | 47 | 33 | 1 | 306.8; 306.8 | 327.9; 327.9 | 1 / 0 / 0 | 2.61; 2.61 | 0.00; 0.00 | 0 |
| Plum | x 6 | N26-F | p5_C1_Plum_m6/OFF3 | 3 | 8 | 4 | 4 | 57.5; 89.0 | 78.6; 110.0 | 4 / 0 / 0 | 2.27; 2.88 | 0.00; 0.00 | 0 |
| Plum | x 6 | N26-F | p5_C2_Plum_m6/OFF3 | 3 | 50 | 14 | 32 | 60.4; 272.3 | 81.5; 293.4 | 32 / 0 / 0 | 2.45; 2.93 | 0.00; 0.00 | 0 |
| Walnut | x 1 | N26-F | p2_Walnut/REC | 20 | 50 | 3 | 3 | 313.4; 333.9 | 323.9; 345.4 | 3 / 0 / 0 | 14.59; 15.04 | 0.00; 0.00 | 1 (no two-pad hold above 20 mm) |
| Walnut | x 1 | N26-F | p3_Walnut/OFF3P | 3 | 37 | 11 | 1 | 325.9; 325.9 | 337.5; 337.5 | 1 / 0 / 0 | 2.49; 2.49 | 0.00; 0.00 | 0 |
| Walnut | x 12 | N26-F | p5_C1_Walnut_m12/OFF3 | 3 | 8 | 0 | 8 | 162.0; 273.0 | 173.5; 284.6 | 8 / 0 / 0 | 2.24; 2.38 | 0.00; 0.00 | 0 |
| Walnut | x 12 | N26-F | p5_C2_Walnut_m12/OFF20 | 20 | 40 | 36 | 3 | 275.7; 292.1 | 287.3; 303.6 | 3 / 0 / 0 | 13.43; 13.67 | 0.00; 4.42 | 0 |
| Walnut | x 12 | N26-F | p5_C2_Walnut_m12/OFF3 | 3 | 40 | 5 | 30 | 72.7; 289.5 | 84.3; 301.1 | 29 / 1 / 0 | 2.32; 2.52 | 0.00; 0.00 | 0 |

"not timed" = lifted then lost, but no row where the object was above 20 mm with both pads touching (lifted some other way), or both pads never reached 0; such episodes have no loss height or squeeze but are counted in "end".
Final centre height over all 213 lifted-then-lost episodes: lowest 10.9 mm, median 21.3 mm, highest 54.0 mm (world z).

## Totals by object (all arms above pooled)

| object | lifted then lost | rise at loss, mm: median; highest | z at loss, mm: median; highest | on table at rest / moving / left table | squeeze before loss, N: mean (median; highest) |
|---|---|---|---|---|---|
| Egg | 103 | 62.4; 262.3 | 116.0; 309.2 | 100 / 3 / 0 | 3.30; 19.64 |
| Strawberry | 13 | 174.5; 285.1 | 194.1; 304.7 | 10 / 3 / 0 | 1.91; 5.93 |
| Potato | 5 | 272.7; 335.2 | 291.9; 354.4 | 5 / 0 / 0 | 11.64; 14.34 |
| CherryTomato | 3 | 110.0; 331.4 | 129.9; 351.3 | 3 / 0 / 0 | 12.25; 12.39 |
| Plum | 44 | 74.2; 351.9 | 95.2; 370.2 | 44 / 0 / 0 | 2.68; 17.27 |
| Walnut | 45 | 139.1; 333.9 | 150.7; 345.4 | 44 / 1 / 0 | 2.34; 15.04 |

## Arms read with no "lifted then lost" episode

- Egg x 1 N26-D p1_Egg_m1/LADX (50 episodes, 28 successes)
- Egg x 1 N26-D p2_Egg/LAD3 (100 episodes, 59 successes)
- Egg x 3 N26-D p1_Egg_m3/LAD2 (50 episodes, 26 successes)
- Egg x 3 N26-D p1_Egg_m3/LADX (50 episodes, 26 successes)
- Egg x 4 N26-G B_Egg_m4/LAD4 (21 episodes, 2 successes)
- Egg x 4 N26-G B_Egg_m4/OFF2 (20 episodes, 0 successes)
- Egg x 4 N27-A Block I I/x4/S (47 episodes, 0 successes)
- Egg x 4 N27-A Block I I/x4/W (47 episodes, 0 successes)
- Egg x 6 N26-D p1_Egg_m6/LAD2 (50 episodes, 3 successes)
- Egg x 6 N26-D p1_Egg_m6/LADX (50 episodes, 3 successes)
- Egg x 6 N26-D p1_Egg_m6/OFF3 (50 episodes, 0 successes)
- Egg x 6 N26-G C_Egg_m6/LAD4 (3 episodes, 0 successes)
- Egg x 6 N26-G C_Egg_m6/OFF2 (3 episodes, 0 successes)
- Potato x 1 N26-F p5_C3_Potato/OFF2 (50 episodes, 50 successes)
- CherryTomato x 1 N26-F p3_CherryTomatoW30L40/OFF3P (47 episodes, 6 successes)
- CherryTomato x 1 N26-F p4_CherryTomatoW30L40_f0.5/OFF20 (12 episodes, 12 successes)
- CherryTomato x 1 N26-F p4_CherryTomatoW30L40_f0.5/OFF3 (13 episodes, 13 successes)
- CherryTomato x 1 N26-F p5_C3_CherryTomatoW30L40/OFF2 (50 episodes, 50 successes)
- Plum x 3 N26-F p5_C1_Plum_m3/OFF3 (8 episodes, 8 successes)
- Plum x 6 N26-F p5_C2_Plum_m6/OFF2 (50 episodes, 0 successes)
- Plum x 6 N26-F p5_C2_Plum_m6/OFF20 (50 episodes, 50 successes)
- Plum x 12 N26-F p5_C1_Plum_m12/OFF3 (8 episodes, 0 successes)
- Walnut x 3 N26-F p5_C1_Walnut_m3/OFF3 (8 episodes, 8 successes)
- Walnut x 6 N26-F p5_C1_Walnut_m6/OFF3 (8 episodes, 8 successes)
- Walnut x 12 N26-F p5_C2_Walnut_m12/OFF2 (40 episodes, 0 successes)

Simulator / GPU modules loaded: none. (built in 20 s)
