# N27-F PART 1 — the egg under plain fixed grip limits at hidden weights (W arm only)

Written 2026-11-27 08:51:13; card time used 0.45 h of 3 h. pi05_libero frozen, Egg, stored offset (−20, 0) mm, F2 fork points seeds 0–49, hidden mass × K set at the fork (inertia scaled, N26-D Mass). Fixed cap from the fork to the end; the first-lift check only observes. Code tools/n27f (runner = tools/n27a/n27b_runner.py copied: cap and mass per cell, W only); data /hdd_10tb/devashri/mpb_n27f. Readings and choices: results/n27f/NOTES.md. Not scored for damage.

Check (x 6, 3.0 N, seeds 0–4 vs saved N26-D x 6 OFF3, every traj and steps array): **FAILED** (strict) — /ssd_4TB/devashri/mpb/results/n26d/p1_Egg_m6/OFF3 vs /hdd_10tb/devashri/mpb_n27f/CHK/x6/W: identical 0, different 5, missing 0; the only differing array on every seed is the recorder's tcp_q.

**Check PASSED under the amendment** — Amendment, 27 Nov: the recorder's tcp_q may differ by up to 1e-6 (float32 rounding of a recorded quaternion); every other array must be identical. On that rule the check passed on all 5 seeds. (largest tcp_q difference 2.4e-07).

## Cells

Columns: episodes that count; success; first lift held (of first lifts reached; observe-only check); lifted then lost; never lifted; other; highest sustained (0.2 s) two-pad squeeze, N: median [quartiles]; highest; episodes with sustained squeeze above 3.0 / 3.5 / 4.0 N; steps used (median [IQR]).

| cell | episodes | success | first lift held | lifted then lost | never lifted | other | sustained squeeze, N | > 3.0 / 3.5 / 4.0 N | steps used |
|---|---|---|---|---|---|---|---|---|---|
| x 1, 2 N (saved: N26-F C3 OFF2) | 50 of 50 | 35 | – (not logged) | 3 | 7 | 5 | 1.99 [1.91, 1.99]; highest 2.01 | 0 / 0 / 0 | 308 [275, 600] (n 50) |
| x 1, 3 N (saved: T25-D OFF3) | 50 of 50 | 35 | – (not logged) | 3 | 9 | 3 | 2.95 [2.73, 2.99]; highest 3.00 | 3 / 0 / 0 | 274 [254, 600] (n 50) |
| x 4, 2 N (saved: N26-G B OFF2, 19 interim seeds) | 19 of 19 | 0 | – (not logged) | 0 | 19 | 0 | 0.00 [0.00, 0.00]; highest 0.84 | 0 / 0 / 0 | 600 [600, 600] (n 19) |
| x 4, 3 N (saved: N26-G B OFF3, 19 interim seeds) | 19 of 19 | 11 | – (not logged) | 2 | 6 | 0 | 2.93 [1.94, 2.98]; highest 3.00 | 0 / 0 / 0 | 438 [316, 600] (n 19) |
| x 4, stock force (saved: N26-G B OFF20, 19 interim seeds) | 19 of 19 | 12 | – (not logged) | 3 | 3 | 1 | 18.82 [8.68, 19.72]; highest 19.96 | 14 / 14 / 14 | 294 [236, 600] (n 19) |
| **c3: x 4, 3.5 N** (incomplete) | 0 of 50 | | | | | | | | | |
| **c4: x 4, 4 N** (incomplete) | 0 of 50 | | | | | | | | | |
| **c5: x 4, 3 N** (incomplete) | 0 of 50 | | | | | | | | | |
| x 6, 3 N (saved: N26-D OFF3) | 50 of 50 | 0 | – (not logged) | 0 | 50 | 0 | 0.00 [0.00, 1.53]; highest 2.68 | 0 / 0 / 0 | 600 [600, 600] (n 50) |
| x 6, stock force (saved: N26-D OFF20) | 50 of 50 | 33 | – (not logged) | 5 | 10 | 2 | 19.02 [15.99, 19.77]; highest 19.97 | 39 / 39 / 38 | 325 [242, 600] (n 50) |
| **c1: x 6, 3.5 N** | 50 of 50 | 0 | 9 of 50 reached | 17 | 33 | 0 | 2.24 [0.27, 3.32]; highest 3.53 | 19 / 3 / 0 | 600 [600, 600] (n 50) |
| **c2: x 6, 4 N** (incomplete) | 0 of 50 | | | | | | | | | |
| **c6: x 8, 4 N** (incomplete) | 0 of 50 | | | | | | | | | |
| **c7: x 8, 3.5 N** (incomplete) | 0 of 50 | | | | | | | | | |
| **c8: x 8, 3 N** (incomplete) | 0 of 50 | | | | | | | | | |

Saved rows are from earlier runs on the same fork seeds (x 1 rows: seeds 0–49 of the saved 100); labelled saved, not rerun here. "Stock force" = the offset arm at the stock 20 N cap (OFF20).

## Paired differences between limits at the same mass (success, paired by seed; bootstrap 95 %, 10 000, seed 0)

| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |
|---|---|---|---|---|---|
| Egg | x6 4 N − x6 3.5 N | 0 | – | – | – |
| Egg | x6 3.5 N − x6 3 N (saved) | 50 | 0 vs 0 | +0.00 [+0.00, +0.00] | 0 / 0 |
| Egg | x6 4 N − x6 3 N (saved) | 0 | – | – | – |
| Egg | x6 4 N − x6 stock (saved) | 0 | – | – | – |
| Egg | x4 3.5 N − x4 3 N | 0 | – | – | – |
| Egg | x4 4 N − x4 3 N | 0 | – | – | – |
| Egg | x4 4 N − x4 3.5 N | 0 | – | – | – |
| Egg | x4 3 N − x4 3 N (saved, 19) | 0 | – | – | – |
| Egg | x8 3.5 N − x8 3 N | 0 | – | – | – |
| Egg | x8 4 N − x8 3 N | 0 | – | – | – |
| Egg | x8 4 N − x8 3.5 N | 0 | – | – | – |

A cell marked incomplete is paired on the seeds it has so far.

## Readings (registered in results/n27f/NOTES.md before cell 1; point estimates decide)

- **W-A** (x 6: 3.5 N or 4.0 N succeeds in ≥ 20 of 50): **NOT YET** (c1 50 of 50, c2 0 of 50)
- **W-B** (x 4: 3.5 N ≥ 3.0 N − 3): **NOT YET** (c3 0 of 50, c5 0 of 50)
- **W-C** (x 8: no limit up to 4.0 N > 5 of 50): **NOT YET** (c6 0, c7 0, c8 0 of 50)

## Missing

- c2 (x 6, 4 N): seeds 0–49 (50)
- c3 (x 4, 3.5 N): seeds 0–49 (50)
- c4 (x 4, 4 N): seeds 0–49 (50)
- c5 (x 4, 3 N): seeds 0–49 (50)
- c6 (x 8, 4 N): seeds 0–49 (50)
- c7 (x 8, 3.5 N): seeds 0–49 (50)
- c8 (x 8, 3 N): seeds 0–49 (50)

(table built in 7 s)
