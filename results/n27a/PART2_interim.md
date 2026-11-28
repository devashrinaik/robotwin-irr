# N27-A PART 2 — what should follow a failed first lift? W (nothing) / S (re-grasp, same cap) / R (re-grasp, next level)

Egg, OFF arm (offset (−20, 0) mm), forks = F2 forkpoints. Block I cap 2 N → next 3 N (x 1 seeds 0–99, x 4 seeds 0–49, alternated); Block II cap 3 N → next 4 N (x 1 seeds 0–99). Code tools/n27a/n27a_runner.py; data /hdd_10tb/devashri/mpb_n27a. Checks: results/n27a/NOTES.md. Differences paired by seed, bootstrap 95 % (10 000, seed 0).

## Failed first lifts

| block | mass | complete seeds | no first lift reached | failed first lift | none / one pad / both pads at rise start | W success (all complete seeds) |
|---|---|---|---|---|---|---|
| I | x1 | 48 of 100 | 0 | 24 | 13 / 7 / 4 | 33 of 48 |
| I | x4 | 47 of 50 | 0 | 47 | 11 / 13 / 23 | 0 of 47 |
| II | x1 | 0 of 100 | 0 | 0 | 0 / 0 / 0 | 0 of 0 |

## Success after a failed first lift (episodes with a failed first lift)

| block | mass | n | W | S | R | S − W | R − W | R − S | S and R both / only S / only R / neither | test lift held S, R | came up (recorder) S, R | lifted then lost W, S, R | steps used W, S, R (mean) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I | x1 | 24 | 9 | 3 | 6 | -0.250 [-0.458, -0.042] | -0.125 [-0.375, +0.125] | +0.125 [-0.083, +0.333] | 1 / 2 / 5 / 16 | 1, 1 | 3, 3 | 4, 5, 6 | 556, 581, 567 |
| I | x4 | 47 | 0 | 0 | 21 | +0.000 [+0.000, +0.000] | +0.447 [+0.298, +0.596] | +0.447 [+0.298, +0.596] | 0 / 0 / 21 / 26 | 0, 22 | 0, 23 | 0, 0, 4 | 600, 600, 513 |
| II | x1 | 0 | | | | | | | | | | | |
| all | pooled | 71 | 9 | 3 | 27 | -0.085 [-0.169, -0.014] | +0.254 [+0.113, +0.394] | +0.338 [+0.211, +0.465] | 1 / 2 / 26 / 42 | 1, 23 | 3, 26 | 4, 5, 10 | 585, 594, 531 |

## Rules: choices and the success of the chosen response

R3 tree (fitted on even seeds, 37 failed lifts): `R`

| rule | chose R (all) | success of choice (all) | held-out (odd seeds): n | chose R | success of choice | agreement with best response |
|---|---|---|---|---|---|---|
| R0 | 0 of 71 | 3 of 71 | 34 | 0 | 2 | 21 of 34 (62 %) |
| R1 | 27 of 71 | 16 of 71 | 34 | 18 | 8 | 27 of 34 (79 %) |
| R2 | 0 of 71 | 3 of 71 | 34 | 0 | 2 | 21 of 34 (62 %) |
| R3 | 71 of 71 | 27 of 71 | 34 | 34 | 13 | 32 of 34 (94 %) |

## Squeeze above the egg's lowest damage limit (3.13 N) — Block II x 1

- W: highest sustained (100 ms) two-pad squeeze above 3.13 N in 0 of 0 episodes (per-step peak of min(L, R) above 3.13 N: 0); median highest sustained nan N
- S: highest sustained (100 ms) two-pad squeeze above 3.13 N in 0 of 0 episodes (per-step peak of min(L, R) above 3.13 N: 0); median highest sustained nan N
- R: highest sustained (100 ms) two-pad squeeze above 3.13 N in 0 of 0 episodes (per-step peak of min(L, R) above 3.13 N: 0); median highest sustained nan N

## Readings (registered in NOTES.md before any run)

- **A-0 (x 1 failed lifts, both blocks: S − W ≥ +0.10)**: -0.250 [-0.458, -0.042] (n = 24) → **NOT HELD**
- **A-1 (R2 choice − R1 choice ≥ +0.15 where they differ)**: -0.481 [-0.704, -0.259] (n = 27) → **NOT HELD**
- **A-2 (where R2 says R: R − S ≥ +0.15)**: no cases → NOT HELD (miss)
- **A-3 (where R2 says S: S − R ≥ −0.05)**: -0.338 [-0.465, -0.211] (n = 71) → **NOT HELD**

Per block and mass (descriptive):

- I x1: A-1 cases 4 (+0.000 [-0.750, +0.750]); R2 says R 0 (R − S –); R2 says S 24 (S − R -0.125 [-0.333, +0.083])
- I x4: A-1 cases 23 (-0.565 [-0.783, -0.348]); R2 says R 0 (R − S –); R2 says S 47 (S − R -0.447 [-0.596, -0.298])
- II x1: A-1 cases 0 (–); R2 says R 0 (R − S –); R2 says S 0 (S − R –)

## Missing (not run within the caps or not complete)

- I x1: W not run: seeds 48–99 (52)
- I x4: W not run: seeds 47–49 (3)
- II x1: W not run: seeds 0–99 (100)

## Episodes run again under a _redo stage (N27-B)

- I x1 seed 6 R: from stage I_redo (earlier stage's files for this seed did not load after the 01:13 reboot, or were absent with no row)
- I x4 seed 6 W: from stage I_redo (earlier stage's files for this seed did not load after the 01:13 reboot, or were absent with no row)
- I x4 seed 6 S: from stage I_redo (earlier stage's files for this seed did not load after the 01:13 reboot, or were absent with no row)
- I x4 seed 6 R: from stage I_redo (earlier stage's files for this seed did not load after the 01:13 reboot, or were absent with no row)

Code: tools/n27a/table2.py read through tools/n27a/table2b.py (N27-B); runner tools/n27a/n27b_runner.py from 01:4x on 27 Nov (durable writes), tools/n27a/n27a_runner.py before.
