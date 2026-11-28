# N27-A PART 2 — what should follow a failed first lift? W (nothing) / S (re-grasp, same cap) / R (re-grasp, next level)

Egg, OFF arm (offset (−20, 0) mm), forks = F2 forkpoints. Block I cap 2 N → next 3 N (x 1 seeds 0–99, x 4 seeds 0–49, alternated); Block II cap 3 N → next 4 N (x 1 seeds 0–99). Code tools/n27a/n27a_runner.py; data /hdd_10tb/devashri/mpb_n27a. Checks: results/n27a/NOTES.md. Differences paired by seed, bootstrap 95 % (10 000, seed 0).

## Failed first lifts

| block | mass | complete seeds | no first lift reached | failed first lift | none / one pad / both pads at rise start | W success (all complete seeds) |
|---|---|---|---|---|---|---|
| I | x1 | 3 of 100 | 0 | 0 | 0 / 0 / 0 | 3 of 3 |
| I | x4 | 2 of 50 | 0 | 2 | 0 / 1 / 1 | 0 of 2 |
| II | x1 | 0 of 100 | 0 | 0 | 0 / 0 / 0 | 0 of 0 |

## Success after a failed first lift (episodes with a failed first lift)

| block | mass | n | W | S | R | S − W | R − W | R − S | S and R both / only S / only R / neither | test lift held S, R | came up (recorder) S, R | lifted then lost W, S, R | steps used W, S, R (mean) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I | x1 | 0 | | | | | | | | | | | |
| I | x4 | 2 | 0 | 0 | 2 | +0.000 [+0.000, +0.000] | +1.000 [+1.000, +1.000] | +1.000 [+1.000, +1.000] | 0 / 0 / 2 / 0 | 0, 2 | 0, 2 | 0, 0, 0 | 600, 600, 434 |
| II | x1 | 0 | | | | | | | | | | | |
| all | pooled | 2 | 0 | 0 | 2 | +0.000 [+0.000, +0.000] | +1.000 [+1.000, +1.000] | +1.000 [+1.000, +1.000] | 0 / 0 / 2 / 0 | 0, 2 | 0, 2 | 0, 0, 0 | 600, 600, 434 |

## Rules: choices and the success of the chosen response

R3 tree (fitted on even seeds, 1 failed lifts): `R`

| rule | chose R (all) | success of choice (all) | held-out (odd seeds): n | chose R | success of choice | agreement with best response |
|---|---|---|---|---|---|---|
| R0 | 0 of 2 | 0 of 2 | 1 | 0 | 0 | 0 of 1 (0 %) |
| R1 | 1 of 2 | 1 of 2 | 1 | 1 | 1 | 1 of 1 (100 %) |
| R2 | 0 of 2 | 0 of 2 | 1 | 0 | 0 | 0 of 1 (0 %) |
| R3 | 2 of 2 | 2 of 2 | 1 | 1 | 1 | 1 of 1 (100 %) |

## Squeeze above the egg's lowest damage limit (3.13 N) — Block II x 1

- W: highest sustained (100 ms) two-pad squeeze above 3.13 N in 0 of 0 episodes (per-step peak of min(L, R) above 3.13 N: 0); median highest sustained nan N
- S: highest sustained (100 ms) two-pad squeeze above 3.13 N in 0 of 0 episodes (per-step peak of min(L, R) above 3.13 N: 0); median highest sustained nan N
- R: highest sustained (100 ms) two-pad squeeze above 3.13 N in 0 of 0 episodes (per-step peak of min(L, R) above 3.13 N: 0); median highest sustained nan N

## Readings (registered in NOTES.md before any run)

- **A-0 (x 1 failed lifts, both blocks: S − W ≥ +0.10)**: no cases → NOT HELD (miss)
- **A-1** (R2 choice − R1 choice ≥ +0.15 where they differ): 1 cases → **too few to judge** (descriptive: -1.000)
- **A-2 (where R2 says R: R − S ≥ +0.15)**: no cases → NOT HELD (miss)
- **A-3 (where R2 says S: S − R ≥ −0.05)**: -1.000 [-1.000, -1.000] (n = 2) → **NOT HELD**

Per block and mass (descriptive):

- I x1: A-1 cases 0 (–); R2 says R 0 (R − S –); R2 says S 0 (S − R –)
- I x4: A-1 cases 1 (-1.000 [-1.000, -1.000]); R2 says R 0 (R − S –); R2 says S 2 (S − R -1.000 [-1.000, -1.000])
- II x1: A-1 cases 0 (–); R2 says R 0 (R − S –); R2 says S 0 (S − R –)

## Missing (not run within the caps or not complete)

- I x1: W not run: seeds 3–99 (97)
- I x4: W not run: seeds 2–49 (48)
- II x1: W not run: seeds 0–99 (100)
