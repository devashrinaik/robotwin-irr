# N26-F Part 1 — why the hold test passed / why the gentle close misses (saved data + replays; CPU, descriptive, no policy, no bar)

Written 2026-11-26 ~19:30 CST by the Part 1 worker. Nothing here judges a registered reading.

## Code, data, what was replayed
- Code (new, tools/n26f): `part1_replay.py` (replay), `part1_jobs.py` + `part1_run.sh` (32 jobs, 4 at once, nice 19, ionice -c 3,
  2 threads, EGL on GPU 1, HF offline), `part1_freeclose.py`, `part1_analyze.py` (1a, 1b), `part1_c.py` + `part1_c2.py` (1c),
  `part1_d.py` (1d), `part1_qcheck.py` (reproduction check). Intermediate output: results/n26f/part1/ (`lifts.csv`, `squeeze.csv`,
  `squeeze_listed.json`, `squeeze_over_carrying.json`, `closes.json`, `qcheck.json`, `freeclose.json`, `rep/<set>_<arm>/r_seedNNN.npz|json`).
- Data (read only): N26-C Part 2 results/n26c/p2_{Egg (0-99), Potato, CherryTomatoW30L40 (0-49), Walnut (10-49)}/LAD2;
  N26-D Part 1 results/n26d/p1_Egg_m6, p1_Egg_m3 (LAD2, LADX), p1_Egg_m1 (LADX); N26-D Part 2 results/n26d/p2_Egg/LAD3 (0-99),
  results/n26d/p2_Strawberry/{LAD2, LAD2C2}; T25-D results/t25d/p1_Egg/OFF3 (0-99). Per episode: w*.jsonl episode record, steps/,
  traj/ (recorder, 25 substeps per control step), tp/ (per-substep force limit), queries/ (saved action chunks; resolved via
  /hdd_10tb/devashri/mpb_moved_2026-11-25 when moved by N26-D's guard), the fork-point pickle.
- Labels (1a) and 1c come from the saved recorder/tp files only. 1b and 1d need signals the recorder did not save (pad-frame
  contact point, force along z, wrist sensor, pad-to-object distance), so every episode was **replayed**: same wrapper class
  (tools/n26d/n26d_runner.py make(), mass × K re-applied by its Mass mixin) started from the saved fork-point pickle, with a stub
  client that returns the saved action chunks in order instead of the policy server. The wrapper therefore takes the same
  decisions, sets the same per-substep limits and produces the same physics; the replay logs extra per-step signals and stops
  6 steps after the last step needed. Nothing big is written (the wrapper's save/finalize are no-ops in the replay process).
- **Reproduction check.** (i) 5 lifts first (c_Egg LAD2 seeds 4, 7, 27, 52, 82; results/n26f/part1/check5): executed actions,
  the recorder's pad forces (contact_f_L/R, same definition) and finger qpos at every replayed step all identical (max |diff| 0.0).
  (ii) All 790 replays: executed action at every step vs steps/ 'exe', finger qpos after every step vs traj grip_qpos (row 25t+24):

| replay set | replays | errors | not identical | max |Δ action| | max |Δ finger qpos| |
|---|---|---|---|---|---|
| c_Egg_LAD2 | 100 | 0 | 0 | 0 | 0 |
| c_Potato_LAD2 | 50 | 0 | 0 | 0 | 0 |
| c_CherryTomatoW30L40_LAD2 | 50 | 0 | 0 | 0 | 0 |
| c_Walnut_LAD2 | 40 | 0 | 0 | 0 | 0 |
| d_m6_LAD2 | 50 | 0 | 0 | 0 | 0 |
| d_m6_LADX | 50 | 0 | 0 | 0 | 0 |
| d_m3_LAD2 | 50 | 0 | 0 | 0 | 0 |
| d_m3_LADX | 50 | 0 | 0 | 0 | 0 |
| d_m1_LADX | 50 | 0 | 0 | 0 | 0 |
| d_Egg_LAD3 | 100 | 0 | 0 | 0 | 0 |
| d_Strawberry_LAD2 | 50 | 0 | 0 | 0 | 0 |
| d_Strawberry_LAD2C2 | 50 | 0 | 0 | 0 | 0 |
| t_Egg_OFF3 | 100 | 0 | 0 | 0 | 0 |

  (For sets replayed with the patched code the recorder-definition pad force was also compared per step: 0.0 everywhere.)
- Free-closing finger speed (part1_freeclose.py, Egg scene, nothing between the pads, arm still): **5.00 mm/s per finger at a 1.5 N
  cap**, 19.98 mm/s at 3 N (gap 78.6 → 2.6 mm in 40 steps at 3 N; the fingers slow from 20 to ~4 mm/s only in the last ~5 mm, at
  the end of travel).

### 1a. Test lifts: CAME UP / STAYED (recorder, privileged label) against the wrapper's sensed "holds"

| source | object | mass × | arm | level N | lifts | sensed holds | CAME UP | STAYED | holds & CAME UP | holds & STAYED | not holds & CAME UP | not holds & STAYED |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N26-C P2 | CherryTomatoW30L40 | 1 | LAD2 | 1.5 | 48 | 47 | 47 | 1 | 47 | 0 | 0 | 1 |
| N26-C P2 | CherryTomatoW30L40 | 1 | LAD2 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| N26-C P2 | CherryTomatoW30L40 | 1 | LAD2 | 3 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| N26-C P2 | CherryTomatoW30L40 | 1 | LAD2 | 4 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| N26-C P2 | Egg | 1 | LAD2 | 1.5 | 68 | 61 | 61 | 7 | 61 | 0 | 0 | 7 |
| N26-C P2 | Egg | 1 | LAD2 | 2 | 6 | 0 | 0 | 6 | 0 | 0 | 0 | 6 |
| N26-C P2 | Egg | 1 | LAD2 | 3 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-C P2 | Egg | 1 | LAD2 | 4 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-C P2 | Potato | 1 | LAD2 | 1.5 | 50 | 50 | 49 | 1 | 49 | 1 | 0 | 0 |
| N26-C P2 | Walnut | 1 | LAD2 | 1.5 | 40 | 38 | 38 | 2 | 38 | 0 | 0 | 2 |
| N26-C P2 | Walnut | 1 | LAD2 | 2 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-C P2 | Walnut | 1 | LAD2 | 3 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-C P2 | Walnut | 1 | LAD2 | 4 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 1.5 | 32 | 29 | 29 | 3 | 29 | 0 | 0 | 3 |
| N26-D P1 | Egg | 1 | LADX | 2 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 3 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 4 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 6 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 8 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 12 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 1 | LADX | 20 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| N26-D P1 | Egg | 3 | LAD2 | 1.5 | 35 | 28 | 0 | 35 | 0 | 28 | 0 | 7 |
| N26-D P1 | Egg | 3 | LAD2 | 2 | 7 | 2 | 2 | 5 | 2 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LAD2 | 3 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LAD2 | 4 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 1.5 | 34 | 27 | 0 | 34 | 0 | 27 | 0 | 7 |
| N26-D P1 | Egg | 3 | LADX | 2 | 7 | 2 | 2 | 5 | 2 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 3 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 4 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 6 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 8 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 12 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 3 | LADX | 20 | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 4 |
| N26-D P1 | Egg | 6 | LAD2 | 1.5 | 37 | 28 | 0 | 37 | 0 | 28 | 0 | 9 |
| N26-D P1 | Egg | 6 | LAD2 | 2 | 7 | 0 | 0 | 7 | 0 | 0 | 0 | 7 |
| N26-D P1 | Egg | 6 | LAD2 | 3 | 7 | 0 | 0 | 7 | 0 | 0 | 0 | 7 |
| N26-D P1 | Egg | 6 | LAD2 | 4 | 7 | 1 | 1 | 6 | 1 | 0 | 0 | 6 |
| N26-D P1 | Egg | 6 | LADX | 1.5 | 34 | 27 | 0 | 34 | 0 | 27 | 0 | 7 |
| N26-D P1 | Egg | 6 | LADX | 2 | 7 | 0 | 0 | 7 | 0 | 0 | 0 | 7 |
| N26-D P1 | Egg | 6 | LADX | 3 | 7 | 0 | 0 | 7 | 0 | 0 | 0 | 7 |
| N26-D P1 | Egg | 6 | LADX | 4 | 7 | 1 | 1 | 6 | 1 | 0 | 0 | 6 |
| N26-D P1 | Egg | 6 | LADX | 6 | 6 | 0 | 1 | 5 | 0 | 0 | 1 | 5 |
| N26-D P1 | Egg | 6 | LADX | 8 | 6 | 0 | 0 | 6 | 0 | 0 | 0 | 6 |
| N26-D P1 | Egg | 6 | LADX | 12 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P1 | Egg | 6 | LADX | 20 | 3 | 0 | 0 | 3 | 0 | 0 | 0 | 3 |
| N26-D P2 | Egg | 1 | LAD3 | 1.5 | 68 | 61 | 61 | 7 | 61 | 0 | 0 | 7 |
| N26-D P2 | Egg | 1 | LAD3 | 2 | 6 | 0 | 0 | 6 | 0 | 0 | 0 | 6 |
| N26-D P2 | Egg | 1 | LAD3 | 3 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P2 | Egg | 1 | LAD3 | 4 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 5 |
| N26-D P2 | Strawberry | 1 | LAD2 | 1.5 | 50 | 50 | 50 | 0 | 50 | 0 | 0 | 0 |
| N26-D P2 | Strawberry | 1 | LAD2C2 | 1.5 | 50 | 50 | 50 | 0 | 50 | 0 | 0 | 0 |

All 716 lifts: holds & CAME UP 391, holds & STAYED 111, not holds & CAME UP 1, not holds & STAYED 213.

**STAYED lifts judged "holds"** (privileged): highest rise during the lift, and what happened (never left the table: highest rise < 2 mm; rose a little: 2–7 mm; rose ≥ 7 mm and slipped back / or lost a pad by the end):

| source | object | mass × | arm | level N | n | highest rise mm, median [IQR] | rise at lift end mm, median [IQR] | never left (< 2 mm) | rose 2–7 mm | rose ≥ 7 mm, then back below 7 or a pad off |
|---|---|---|---|---|---|---|---|---|---|---|
| N26-C P2 | Potato | 1 | LAD2 | 1.5 | 1 | 3.24 [3.24, 3.24] (n 1) | 3.24 [3.24, 3.24] (n 1) | 0 | 1 | 0 |
| N26-D P1 | Egg | 3 | LAD2 | 1.5 | 28 | 0.41 [0.24, 0.63] (n 28) | 0.02 [-0.03, 0.08] (n 28) | 28 | 0 | 0 |
| N26-D P1 | Egg | 3 | LADX | 1.5 | 27 | 0.41 [0.21, 0.59] (n 27) | 0.02 [-0.03, 0.06] (n 27) | 27 | 0 | 0 |
| N26-D P1 | Egg | 6 | LAD2 | 1.5 | 28 | 0.01 [0.01, 0.02] (n 28) | -0.01 [-0.21, 0.00] (n 28) | 28 | 0 | 0 |
| N26-D P1 | Egg | 6 | LADX | 1.5 | 27 | 0.01 [0.01, 0.02] (n 27) | -0.01 [-0.21, 0.01] (n 27) | 27 | 0 | 0 |

### 1b. Candidate signals from the robot's own sensors (replay values; pads = the two pad collision geoms)

Lifts with replay signals: 715 of 716 (missing: 1). Pooled for the threshold after removing duplicates (same object, mass, seed, lift start and identical signals: LAD2C2 = LAD2 on Strawberry; LAD3, LADX at × 1 repeat N26-C LAD2 Egg lifts): **437 distinct lifts** (249 CAME UP, 188 STAYED). Threshold fitted on seeds 0–24 (all objects pooled); errors on 0–24 (fit), 25–49 (test) and 50–99 (Egg 100-seed sets only, extra test).

| candidate | CAME UP median [IQR] | STAYED median [IQR] | threshold (held if …) | errors 0–24: came up called not held / stayed called held | 25–49 | 50–99 |
|---|---|---|---|---|---|---|
| sensed "holds" (the wrapper, for reference) | – | – | sensed holds | 0 / 28 (n 197) | 1 / 29 (n 195) | 0 / 0 (n 45) |
| change in finger gap, start → end of lift (mm) | -0.01 [-0.03, -0.00] (n 249) | -0.47 [-2.48, -0.00] (n 188) | ≥ -0.437 | 0 / 42 (n 197) | 7 / 47 (n 195) | 0 / 4 (n 45) |
| sum of the two pads' force on the object along +z at lift end (N) | 0.18 [0.18, 0.59] (n 249) | 0.00 [0.00, 0.88] (n 188) | ≥ 0.0944 | 0 / 30 (n 197) | 1 / 29 (n 195) | 0 / 0 (n 45) |
| pad force along +z / pad normal force at lift end (mean of 2 pads) | 0.06 [0.06, 0.20] (n 249) | 0.00 [0.00, 0.39] (n 188) | ≥ 0.0165 | 0 / 31 (n 197) | 1 / 29 (n 195) | 0 / 0 (n 45) |
| change in summed pad normal force over the lift (N) | -0.06 [-0.26, -0.00] (n 249) | 0.00 [-0.54, 0.00] (n 188) | ≤ -0.00044 | 22 / 49 (n 197) | 18 / 39 (n 195) | 18 / 5 (n 45) |
| contact-point shift on the pad, pad-frame "up" axis, mean of 2 pads (mm; −99 = no contact at start or end) | -0.04 [-0.04, -0.03] (n 249) | -99.00 [-99.00, -9.21] (n 188) | ≥ -2.78 | 0 / 0 (n 197) | 1 / 0 (n 195) | 0 / 0 (n 45) |
| contact-point shift magnitude on the pad, mean of 2 pads (mm) | 0.07 [0.05, 0.10] (n 248) | 8.82 [7.80, 9.21] (n 60) | ≤ 3.1 | 0 / 0 (n 135) | 1 / 0 (n 142) | 0 / 0 (n 31) |
| change in wrist vertical force (world z, gripper0_force_ee) before lift → 0.2 s after (N) | 0.29 [0.13, 0.79] (n 249) | -0.97 [-1.93, -0.00] (n 188) | ≥ 0.022 | 2 / 5 (n 197) | 11 / 2 (n 195) | 1 / 1 (n 45) |

CAME UP lifts, |Δ wrist Fz| / g / true mass (logged only): 1.24 [0.88, 1.48] (n 249); by mass × ×1: 1.26 [0.85, 1.49] (n 245); ×3: 1.00 [1.00, 1.01] (n 2); ×6: 1.03 [1.01, 1.05] (n 2).
STAYED lifts, same quantity (for contrast): 0.45 [0.00, 0.97] (n 188).

Per object (distinct lifts), Δ wrist Fz N, CAME UP vs STAYED: CherryTomatoW30L40 ×1: 0.17 [0.13, 0.24] (n 47) vs -0.04 [-0.09, 0.00] (n 4); Egg ×1: 0.80 [0.75, 0.86] (n 61) vs -0.00 [-0.77, 0.00] (n 31); Egg ×3: 1.78 [1.77, 1.80] (n 2) vs -1.59 [-1.99, 0.00] (n 69); Egg ×6: 3.64 [3.57, 3.71] (n 2) vs -1.60 [-2.22, -0.01] (n 75); Potato ×1: 0.74 [0.56, 0.98] (n 49) vs 0.97 [0.97, 0.97] (n 1); Strawberry ×1: 0.12 [0.09, 0.15] (n 50) vs –; Walnut ×1: 0.11 [0.03, 0.24] (n 38) vs 0.00 [-0.36, 0.01] (n 8)

Reading of 1a/1b (descriptive): at × 1 every sensed "holds" lift CAME UP (Egg 61/61, Potato 49/50, CherryTomato 47/47, Walnut 38/38,
Strawberry 50/50; the one Potato STAYED-holds rose 3.2 mm). At × 3 and × 6 the wrapper judged 28 + 28 (LAD2) and 27 + 27 (LADX)
1.5 N lifts "holds" while the egg **never left the table** (highest rise 0.41 mm at × 3, 0.01 mm at × 6): the sensed rule (both pads
> HOLD_F and gap > HOLD_GAP at the lift end) is met by an egg squeezed in place. Of the robot-sensor candidates, the pad-frame
contact-point shift (CAME UP ~0.05 mm, STAYED ~9 mm or contact lost) and the wrist vertical-force change (× 3 / × 6 STAYED ≈ −1.6 N vs
CAME UP +1.8 / +3.6 N) separate the classes on the held-out seeds; the wrist signal is small for the light objects (Strawberry
0.12 N, Walnut 0.11 N), where its errors come from. "Force along z" at the lift end does no better than the wrapper's own rule.

### 1c. Sustained two-pad squeeze against the closing-force limit

Sustained squeeze = over 100 consecutive substeps (0.2 s), the minimum of min(contact_f_L, contact_f_R) (recorder, all finger geoms
× object). Limit in force = the tp/ file's per-substep cap (cap1, cap2), written by the wrapper's own hook; **it is present for every
substep from the fork in all 690 episodes** (no gap in the record).

**(i) Against the limit in force at that moment**

### 1c. Sustained two-pad squeeze against the closing-force limit in force

Episodes checked: 690 (all LAD2 / LADX / LAD3 / LAD2C2 episodes of the 1a sets). The limit is in tp/ for every substep from the fork (cap1, cap2). Exceedance tolerance 0.05 N.

| source | object | mass × | arm | episodes | sustained squeeze > limit in force (episodes) | max excess N | carrying cap(s) | rows with a cap ≥ 20 N (stock) after the fork |
|---|---|---|---|---|---|---|---|---|
| N26-C P2 | Egg | 1 | LAD2 | 100 | 0 | 0.01 | [2.0, None] | 34 episodes with the stock 20 N in force at their best squeeze window |
| N26-C P2 | Potato | 1 | LAD2 | 50 | 0 | 0.00 | [2.0] | 0 episodes with the stock 20 N in force at their best squeeze window |
| N26-C P2 | CherryTomatoW30L40 | 1 | LAD2 | 50 | 36 | 0.14 | [2.0, None] | 3 episodes with the stock 20 N in force at their best squeeze window |
| N26-C P2 | Walnut | 1 | LAD2 | 40 | 25 | 2.75 | [2.0, None] | 1 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P1 | Egg | 6 | LAD2 | 50 | 15 | 1.26 | [2.0, 6.0, None] | 18 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P1 | Egg | 6 | LADX | 50 | 15 | 3.29 | [2.0, 6.0, None] | 18 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P1 | Egg | 3 | LAD2 | 50 | 14 | 3.39 | [2.0, 3.0, None] | 16 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P1 | Egg | 3 | LADX | 50 | 13 | 3.39 | [2.0, 3.0, None] | 16 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P1 | Egg | 1 | LADX | 50 | 0 | 0.01 | [2.0, None] | 19 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P2 | Egg | 1 | LAD3 | 100 | 0 | 0.01 | [3.0, None] | 34 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P2 | Strawberry | 1 | LAD2 | 50 | 38 | 0.14 | [2.0] | 0 episodes with the stock 20 N in force at their best squeeze window |
| N26-D P2 | Strawberry | 1 | LAD2C2 | 50 | 38 | 0.14 | [2.0] | 0 episodes with the stock 20 N in force at their best squeeze window |

Where it is exceeded and why (full per-episode list: results/n26f/part1/squeeze_listed.json, 196 episodes):
- Small excesses (0.05–0.14 N; CherryTomato 36, Walnut 24 in 'done'; Strawberry 74 in 'settle'): the squeeze sits 2–7 % over a
  2 N (or 1.5 N) limit while the actuator force is exactly at the limit (|pd_force| max = cap). Each pad's summed contact normal is
  ~5–10° off the pad-to-pad line, and the recorder's sum includes the finger-body contacts, so the normal sum slightly exceeds the
  actuator's along-axis force. In 'settle' (Strawberry) the cap has just dropped from 3 N to 1.5 N and the squeeze decays over a
  few tenths of a second.
- Larger excesses (0.3–3.4 N; 40 windows, all in phase 'lower', all × 3 / × 6 Egg plus Walnut seed 16): after a failed test lift the
  hand is lowered while the egg is still squeezed and resting on the table; the normal sum rises to 2.1–11.3 N at a 1.5–8 N limit,
  with contact normals up to 60–78° off the closing axis (e.g. × 3 seed 7: 6.4 N at 3 N, 61°; Walnut 16: 4.75 N at 2 N, 75–78°).
  The actuator still delivers only the cap; the excess is carried by contacts whose normals are not along the closing direction,
  i.e. reacted by the arm/table, not by the finger actuator (consistent with the angles; not separately proven).

**(ii) Against the CARRYING cap after the ladder chose a hold** (part1_c2.py; > 0.05 N)

| source | object | mass × | arm | episodes | with a hold (carrying cap set) | squeeze > carrying cap after the hold | of which the limit in force was above the carrying cap (latch released / not re-engaged) |
|---|---|---|---|---|---|---|---|
| N26-C P2 | Egg | 1 | LAD2 | 100 | 61 | 0 | 0 |
| N26-C P2 | Potato | 1 | LAD2 | 50 | 50 | 0 | 0 |
| N26-C P2 | CherryTomatoW30L40 | 1 | LAD2 | 50 | 47 | 36 | 0 |
| N26-C P2 | Walnut | 1 | LAD2 | 40 | 38 | 24 | 0 |
| N26-D P1 | Egg | 6 | LAD2 | 50 | 29 | 2 | 2 |
| N26-D P1 | Egg | 6 | LADX | 50 | 28 | 2 | 2 |
| N26-D P1 | Egg | 3 | LAD2 | 50 | 30 | 0 | 0 |
| N26-D P1 | Egg | 3 | LADX | 50 | 29 | 0 | 0 |
| N26-D P1 | Egg | 1 | LADX | 50 | 29 | 0 | 0 |
| N26-D P2 | Egg | 1 | LAD3 | 100 | 61 | 0 | 0 |
| N26-D P2 | Strawberry | 1 | LAD2 | 50 | 50 | 7 | 0 |
| N26-D P2 | Strawberry | 1 | LAD2C2 | 50 | 50 | 7 | 0 |

| source | object ×mass | arm | seed | success | carrying cap N | step | sustained squeeze N | limit in force N | latched | G mm (width + 4) | finger gap mm | latch events after the hold |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 2 | True | 2 | 314 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 4 | True | 2 | 313 | 2.1 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 5 | True | 2 | 312 | 2.08 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 6 | True | 2 | 309 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 7 | True | 2 | 314 | 2.08 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 8 | True | 2 | 264 | 2.09 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 9 | True | 2 | 305 | 2.1 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 11 | True | 2 | 311 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 12 | True | 2 | 307 | 2.1 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 14 | True | 2 | 310 | 2.09 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 15 | True | 2 | 313 | 2.05 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 16 | True | 2 | 318 | 2.05 | 2 | 1 | 34.6 (width 30.6) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 18 | True | 2 | 310 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 19 | True | 2 | 306 | 2.06 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 20 | True | 2 | 281 | 2.06 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 23 | True | 2 | 306 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 24 | True | 2 | 309 | 2.06 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 25 | True | 2 | 271 | 2.05 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 28 | True | 2 | 265 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 30 | True | 2 | 300 | 2.12 | 2 | 1 | 34.5 (width 30.5) | 30.5 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 31 | True | 2 | 438 | 2.14 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 34 | True | 2 | 307 | 2.13 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 35 | True | 2 | 268 | 2.12 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 36 | True | 2 | 309 | 2.1 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 37 | True | 2 | 307 | 2.08 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 38 | True | 2 | 313 | 2.12 | 2 | 1 | 34.5 (width 30.5) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 39 | True | 2 | 308 | 2.11 | 2 | 1 | 34.6 (width 30.6) | 30.7 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 40 | True | 2 | 309 | 2.1 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 41 | True | 2 | 311 | 2.11 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 42 | True | 2 | 314 | 2.12 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 44 | True | 2 | 269 | 2.11 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 45 | True | 2 | 306 | 2.05 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 46 | True | 2 | 312 | 2.12 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 47 | True | 2 | 316 | 2.07 | 2 | 1 | 34.6 (width 30.6) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 48 | True | 2 | 312 | 2.1 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | CherryTomatoW30L40 ×1 | LAD2 | 49 | True | 2 | 306 | 2.09 | 2 | 1 | 34.5 (width 30.5) | 30.6 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 10 | True | 2 | 319 | 2.09 | 2 | 1 | 37.5 (width 33.5) | 33.5 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 11 | True | 2 | 325 | 2.09 | 2 | 1 | 37.5 (width 33.5) | 33.4 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 12 | True | 2 | 314 | 2.16 | 2 | 1 | 37.4 (width 33.4) | 33.4 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 15 | True | 2 | 311 | 2.06 | 2 | 1 | 37.5 (width 33.5) | 33.4 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 17 | True | 2 | 326 | 2.11 | 2 | 1 | 36.6 (width 32.6) | 32.3 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 19 | True | 2 | 318 | 2.1 | 2 | 1 | 37.5 (width 33.5) | 33.4 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 21 | True | 2 | 312 | 2.1 | 2 | 1 | 37.5 (width 33.5) | 33.5 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 23 | True | 2 | 454 | 2.19 | 2 | 1 | 35.9 (width 31.9) | 32.9 | 1 |
| N26-C P2 | Walnut ×1 | LAD2 | 24 | True | 2 | 316 | 2.07 | 2 | 1 | 37.5 (width 33.5) | 33.4 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 25 | True | 2 | 316 | 2.17 | 2 | 1 | 37.5 (width 33.5) | 33.2 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 27 | True | 2 | 316 | 2.1 | 2 | 1 | 37.4 (width 33.4) | 33.2 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 32 | True | 2 | 316 | 2.06 | 2 | 1 | 37.5 (width 33.5) | 33.5 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 33 | True | 2 | 326 | 2.24 | 2 | 1 | 36.4 (width 32.4) | 32.1 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 34 | True | 2 | 314 | 2.08 | 2 | 1 | 37.3 (width 33.3) | 33.0 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 36 | True | 2 | 317 | 2.17 | 2 | 1 | 37.2 (width 33.2) | 32.9 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 37 | True | 2 | 315 | 2.1 | 2 | 1 | 37.3 (width 33.3) | 33.2 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 39 | True | 2 | 317 | 2.18 | 2 | 1 | 37.4 (width 33.4) | 33.1 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 41 | True | 2 | 323 | 2.07 | 2 | 1 | 37.0 (width 33.0) | 32.8 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 42 | True | 2 | 318 | 2.13 | 2 | 1 | 37.3 (width 33.3) | 33.0 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 44 | True | 2 | 321 | 2.14 | 2 | 1 | 37.0 (width 33.0) | 32.7 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 45 | True | 2 | 313 | 2.06 | 2 | 1 | 37.5 (width 33.5) | 33.5 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 46 | True | 2 | 320 | 2.16 | 2 | 1 | 37.4 (width 33.4) | 33.2 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 47 | True | 2 | 312 | 2.06 | 2 | 1 | 37.6 (width 33.6) | 33.6 | 0 |
| N26-C P2 | Walnut ×1 | LAD2 | 48 | True | 2 | 316 | 2.1 | 2 | 1 | 37.3 (width 33.3) | 33.1 | 0 |
| N26-D P1 | Egg ×6 | LAD2 | 1 | True | 2 | 508 | 19.25 | 20 | 0 | 41.5 (width 37.5) | 44.8 | 0 |
| N26-D P1 | Egg ×6 | LAD2 | 13 | True | 2 | 319 | 19.92 | 20 | 0 | 42.6 (width 38.6) | 45.5 | 0 |
| N26-D P1 | Egg ×6 | LADX | 1 | True | 2 | 508 | 19.25 | 20 | 0 | 41.5 (width 37.5) | 44.8 | 0 |
| N26-D P1 | Egg ×6 | LADX | 13 | True | 2 | 319 | 19.92 | 20 | 0 | 42.6 (width 38.6) | 45.5 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 0 | True | 2 | 250 | 2.08 | 2 | 1 | 25.0 (width 21.0) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 29 | True | 2 | 318 | 2.07 | 2 | 1 | 24.7 (width 20.7) | 20.7 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 32 | True | 2 | 253 | 2.05 | 2 | 1 | 24.7 (width 20.7) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 34 | True | 2 | 246 | 2.06 | 2 | 1 | 24.8 (width 20.8) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 42 | True | 2 | 268 | 2.05 | 2 | 1 | 24.7 (width 20.7) | 20.7 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 45 | True | 2 | 248 | 2.07 | 2 | 1 | 24.7 (width 20.7) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2 | 46 | True | 2 | 250 | 2.06 | 2 | 1 | 24.9 (width 20.9) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 0 | True | 2 | 250 | 2.08 | 2 | 1 | 25.0 (width 21.0) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 29 | True | 2 | 318 | 2.07 | 2 | 1 | 24.7 (width 20.7) | 20.7 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 32 | True | 2 | 253 | 2.05 | 2 | 1 | 24.7 (width 20.7) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 34 | True | 2 | 246 | 2.06 | 2 | 1 | 24.8 (width 20.8) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 42 | True | 2 | 268 | 2.05 | 2 | 1 | 24.7 (width 20.7) | 20.7 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 45 | True | 2 | 248 | 2.07 | 2 | 1 | 24.7 (width 20.7) | 20.8 | 0 |
| N26-D P2 | Strawberry ×1 | LAD2C2 | 46 | True | 2 | 250 | 2.06 | 2 | 1 | 24.9 (width 20.9) | 20.8 | 0 |

**The three × 6 episodes that ended lifted** (final egg height ≥ 20 mm above the fork height): seeds 1 (+50 mm), 6 (+71 mm), 13
(+30 mm), identical in LAD2 and LADX (the arms differ only above 4 N).
- Seeds 1 and 13: the 1.5 N test was judged "holds" with the egg not lifted (carrying cap 2 N). The policy then opened; the RCM
  un-latch on opening resets the limit to the stock **20 N**. At the policy's next close the latch is supposed to set the carrying
  cap again when the gap reaches G = (two-pad width at step a) + 4 mm = 41.5 / 42.6 mm, but the fingers stopped on the egg at
  44.8 / 45.5 mm (the egg's two-pad width at step a had been measured at 37.5 / 38.6 mm, i.e. the step-a close ended narrower than
  the egg), so the gap never reached G, the latch never fired, and the egg was carried with **19.25 / 19.92 N** sustained squeeze
  under the 20 N stock limit (steps 314–520 / 242–387).
- Seed 6: level 4 N held (egg up 7.8 mm), carrying cap 6 N; the egg was lifted at the 6 N cap in force (sustained 5.98 N, within the
  limit; latch re-engaged after a reopen at step 497).
- So the limit was "not in force" (stock 20 N instead of the carrying cap) only after the un-latch on opening, when the latch gap G
  was not reached at the next close: 2 episodes per × 6 arm, 0 elsewhere in this table.

### 1d. Gentle closes that ended without two-pad contact (Egg)

Free-closing finger speed (Egg scene, nothing between the pads, arm still, gripper +1): **5.00 mm/s per finger at a 1.5 N cap** (19.98 mm/s at 3 N, the cap of the gentle close itself). Threshold for FINGERS STILL CLOSING: 10 % of the 1.5 N value = 0.50 mm/s (mean of the two fingers over the last step). For reference, the wrappers' rest rule stops a close when both fingers moved < 0.1 mm in a step (2 mm/s). Classes applied in the order of the table.

**LAD2, step a (3 N) closes without two-pad contact** — 141 closes (of 141 in the records; without replay data: 0)

| class | n | gap mm | finger speed mm/s | sensed contact (both / pad 1 only / pad 2 only / none) | pad 1 – egg distance mm | pad 2 – egg distance mm | egg moved mm | egg COM off the pad-to-pad line mm |
|---|---|---|---|---|---|---|---|---|
| FINGERS STILL CLOSING | 130 | 2.14 [2.11, 71.81] (n 130) | 1.15 [0.96, 1.24] (n 130) | 0 / 10 / 38 / 82 | 27.63 [11.49, 32.53] (n 130) | 33.56 [15.81, 40.18] (n 130) | 0.56 [0.24, 2.33] (n 130) | 54.71 [40.96, 64.82] (n 130) |
| PUSHED | 0 | – | – | 0 / 0 / 0 / 0 | – | – | – | – |
| EGG NOT BETWEEN THE PADS | 10 | 67.95 [67.50, 72.57] (n 10) | 0.38 [0.31, 0.43] (n 10) | 0 / 5 / 5 / 0 | 29.76 [26.69, 32.60] (n 10) | 34.39 [29.50, 35.82] (n 10) | 0.51 [0.28, 0.61] (n 10) | 56.07 [50.61, 56.77] (n 10) |
| OTHER | 1 | 75.69 [75.69, 75.69] (n 1) | 0.36 [0.36, 0.36] (n 1) | 0 / 0 / 1 / 0 | 21.64 [21.64, 21.64] (n 1) | 10.85 [10.85, 10.85] (n 1) | 1.28 [1.28, 1.28] (n 1) | 21.26 [21.26, 21.26] (n 1) |
Regardless of the order: egg NOT between the pads (COM rule) in 132 of 141; finger gap < 10 mm (closed on nothing) in 73 (of which egg not between: 73); egg moved > 3 mm in 25; speed > 0.50 mm/s in 130, of which with gap ≥ 10 mm: 57. Egg COM off the pad-to-pad line, split: vertical (COM minus line, + = above) 8.06 [-0.46, 24.34] (n 141), horizontal 47.74 [40.12, 62.22] (n 141); gap < 10 mm: vertical 0.38 [-3.30, 7.45] (n 73), horizontal 59.47 [40.40, 83.26] (n 73); gap ≥ 10 mm: vertical 24.19 [9.94, 29.90] (n 68), horizontal 46.50 [39.85, 48.73] (n 68).


Episodes: 48; closes per episode {5: 4, 3: 16, 1: 9, 4: 13, 2: 6}. Close length (steps): 43.00 [10.00, 44.00] (n 141). First attempt of the episode (n = 0): 46; later attempts: 95.

OFF3 first close (3 N, after the offset move), same 100 seeds: 100 closes with replay data (missing 0); ended with two-pad contact (wrapper's sensed pads at the end) in 53; without in 47.

**OFF3 first close, those WITHOUT two-pad contact** — 47 closes

| class | n | gap mm | finger speed mm/s | sensed contact (both / pad 1 only / pad 2 only / none) | pad 1 – egg distance mm | pad 2 – egg distance mm | egg moved mm | egg COM off the pad-to-pad line mm |
|---|---|---|---|---|---|---|---|---|
| FINGERS STILL CLOSING | 46 | 2.14 [1.98, 71.67] (n 46) | 1.11 [0.93, 1.20] (n 46) | 0 / 1 / 14 / 31 | 10.97 [1.72, 24.68] (n 46) | 13.99 [3.30, 36.31] (n 46) | 1.68 [0.38, 4.73] (n 46) | 43.13 [37.49, 53.82] (n 46) |
| PUSHED | 0 | – | – | 0 / 0 / 0 / 0 | – | – | – | – |
| EGG NOT BETWEEN THE PADS | 1 | 68.04 [68.04, 68.04] (n 1) | 0.43 [0.43, 0.43] (n 1) | 0 / 0 / 1 / 0 | 32.33 [32.33, 32.33] (n 1) | 15.91 [15.91, 15.91] (n 1) | 0.28 [0.28, 0.28] (n 1) | 45.81 [45.81, 45.81] (n 1) |
| OTHER | 0 | – | – | 0 / 0 / 0 / 0 | – | – | – | – |
Regardless of the order: egg NOT between the pads (COM rule) in 42 of 47; finger gap < 10 mm (closed on nothing) in 26 (of which egg not between: 26); egg moved > 3 mm in 13; speed > 0.50 mm/s in 46, of which with gap ≥ 10 mm: 20. Egg COM off the pad-to-pad line, split: vertical (COM minus line, + = above) 6.62 [-2.84, 26.63] (n 47), horizontal 41.01 [36.68, 46.39] (n 47); gap < 10 mm: vertical -1.90 [-11.96, 6.82] (n 26), horizontal 37.58 [36.58, 44.57] (n 26); gap ≥ 10 mm: vertical 28.47 [10.30, 32.40] (n 21), horizontal 46.54 [36.99, 49.04] (n 21).


**OFF3 first close, all (same classes, for comparison)** — 100 closes

| class | n | gap mm | finger speed mm/s | sensed contact (both / pad 1 only / pad 2 only / none) | pad 1 – egg distance mm | pad 2 – egg distance mm | egg moved mm | egg COM off the pad-to-pad line mm |
|---|---|---|---|---|---|---|---|---|
| FINGERS STILL CLOSING | 60 | 44.87 [2.05, 69.22] (n 60) | 1.02 [0.84, 1.17] (n 60) | 14 / 1 / 14 / 31 | 4.59 [-0.41, 20.85] (n 60) | 6.25 [-0.93, 27.44] (n 60) | 1.90 [0.71, 4.89] (n 60) | 37.89 [16.20, 50.82] (n 60) |
| PUSHED | 24 | 45.64 [45.57, 45.69] (n 24) | 0.20 [0.08, 0.40] (n 24) | 24 / 0 / 0 / 0 | -0.74 [-1.11, -0.44] (n 24) | -0.78 [-1.11, -0.56] (n 24) | 7.09 [4.95, 8.60] (n 24) | 5.76 [4.72, 7.59] (n 24) |
| EGG NOT BETWEEN THE PADS | 1 | 68.04 [68.04, 68.04] (n 1) | 0.43 [0.43, 0.43] (n 1) | 0 / 0 / 1 / 0 | 32.33 [32.33, 32.33] (n 1) | 15.91 [15.91, 15.91] (n 1) | 0.28 [0.28, 0.28] (n 1) | 45.81 [45.81, 45.81] (n 1) |
| OTHER | 15 | 45.50 [44.15, 45.70] (n 15) | 0.18 [0.06, 0.28] (n 15) | 15 / 0 / 0 / 0 | -1.50 [-1.71, -1.03] (n 15) | -1.31 [-1.46, -1.06] (n 15) | 1.78 [0.58, 2.37] (n 15) | 11.75 [7.50, 16.44] (n 15) |
Regardless of the order: egg NOT between the pads (COM rule) in 44 of 100; finger gap < 10 mm (closed on nothing) in 26 (of which egg not between: 26); egg moved > 3 mm in 44; speed > 0.50 mm/s in 60, of which with gap ≥ 10 mm: 34. Egg COM off the pad-to-pad line, split: vertical (COM minus line, + = above) 4.86 [-1.36, 6.36] (n 100), horizontal 15.00 [5.30, 40.11] (n 100); gap < 10 mm: vertical -1.90 [-11.96, 6.82] (n 26), horizontal 37.58 [36.58, 44.57] (n 26); gap ≥ 10 mm: vertical 4.91 [4.42, 5.70] (n 74), horizontal 10.07 [4.31, 19.63] (n 74).

Reading of 1d: in step a of LAD2, the egg was **not between the pads** in 132 of 141 closes (COM ~48 mm horizontally off the
pad-to-pad line); 73 of them closed fully on nothing (gap 2.1 mm, still creeping ~1.2 mm/s at the end of travel; close length 43 steps
median), the other 68 stopped at gap ~68–76 mm with one pad touching something other than the egg (pad-to-egg distance 11–33 mm) and
the fingers still moving ~0.9 mm/s, below the wrapper's rest rule (0.1 mm per step = 2 mm/s). Because the brief's order puts
FINGERS STILL CLOSING first and its threshold (0.5 mm/s) is below the rest rule, most of these land in that class; the order-free
counts are given under each table. OFF3's first close misses two-pad contact in 47 of 100, with the same picture (42 of 47 egg not
between, 26 closed on nothing).

## Part 1 FLAGs
1. Replay method: not raw-action replay but the same wrapper class from the saved fork pickle with a stub client serving the saved
   action chunks (so decisions, per-substep limits and physics are the wrapper's own). Reproduction exact in all 790 replays
   (actions and finger qpos at every step; pad forces where compared).
2. Two pad-force definitions: 1b's pad signals (normal sum, force along z, contact point) use the two pad collision geoms only; the
   recorder's contact_f_L/R (used for 1a's "both pads" and for 1c) sums all finger geoms × object. The first c_Egg replay batch ran
   before the recorder-definition force was added, so its json "pad force diff" compares the two definitions (up to 59 N where the
   finger body touches the egg); finger qpos and actions are identical there (qcheck.json), and check5 confirms the recorder force.
3. 1b pools distinct lifts: LAD2C2 = LAD2 (Strawberry, identical) and LAD3 / LADX at × 1 repeat N26-C's Egg lifts exactly; these are
   dropped as duplicates (key: object, mass, seed, lift start, signals). 437 distinct of 716; the threshold is pooled over objects.
4. N26-D's × 1 LAD2 Egg = N26-C p2_Egg seeds 0-49 (no separate folder); it is counted once under N26-C.
5. Lift runs without a test record (a lift cut by the 600-step episode end) are ignored; tests are matched to complete 26-step lift
   runs. One test lift (× 6 LAD2 seed 29, steps 571-596) has no 1b signals: the "0.2 s after" step is past the episode end.
6. Labels: CAME UP = object rise ≥ 7 mm at the lift end (recorder obj_p, end row vs the row before the lift) AND both recorder pad
   forces > 0 at the end row. "Never left the table" = highest rise < 2 mm; "slipped back" = highest rise ≥ 7 mm but not at the end.
7. 1c: "sustained" = 0.2 s window minimum; the excess explanation for the 'lower' windows rests on the contact-normal angles
   (logged) and is an interpretation. "Three × 6 episodes that ended lifted" = seeds 1, 6, 13 by the ≥ 20 mm final-rise rule.
8. 1d: "egg not between the pads" = egg COM projection on the pad1→pad2 line outside the segment, or its distance from that line
   > 22.8 mm (half the median two-pad width 45.5 mm). Finger speed = mean of the two fingers over the close's last step. The 10 %
   threshold uses the 1.5 N free speed (5.0 mm/s → 0.5 mm/s) as the brief says, while the gentle close itself runs at 3 N (free speed
   20 mm/s); and 0.5 mm/s is below the wrappers' rest rule (2 mm/s), so the brief's class order sends most misses (incl. 73 closed
   on nothing at the end of travel) to FINGERS STILL CLOSING. Order-free counts are printed with each table.
9. OFF3 two-pad contact at the end of the first close is taken from the event's sensed pads (wrapper record).
10. Disk: results/n26f/part1 is 153 MB (rep/ 78 MB replay signals; scratch/ 75 MB = the wrapper's own tp/ and log files written
    by the replays). Nothing deleted (rule); scratch/ can be removed if space is needed. /ssd_4TB had 37 GB free at the end.
