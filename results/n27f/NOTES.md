# N27-F — NOTES (host 48, written 2026-11-27 ~08:20 CST, before the check and before cell 1)

Brief: the egg under plain fixed grip limits at hidden weights. One arm (W), one card (GPU 1), no wrapper routine, no
ladder, no re-grasp, no solver. pi05_libero frozen; Egg; stored offset (−20, 0) mm; F2 fork points seeds 0–49
(results/f2/full/forkpoints, as N26-G cell B); hidden mass × K set at the fork with inertia scaled (N26-D Mass, via
tools/n27a/n27a_runner.py's ARM, unchanged). Data /hdd_10tb/devashri/mpb_n27f (pointer: results/n27f/DATA_POINTER.txt).

## Readings (registered here BEFORE cell 1; point estimates decide; a miss is recorded as a miss)

- **W-A:** at mass × 6, a fixed limit of 3.5 N (c1) or of 4.0 N (c2) succeeds in at least 20 of 50.
- **W-B:** at mass × 4, the 3.5 N limit (c3) succeeds at least as often as the 3.0 N limit (c5) minus 3.
- **W-C:** at mass × 8, no limit up to 4.0 N (c6 4.0, c7 3.5, c8 3.0) succeeds in more than 5 of 50.
- A reading is judged only when all its cells are complete (50 of 50 episodes that count); otherwise NOT YET.

## Cells (run order = the brief's), 50 episodes each

c1 × 6 3.5 N; c2 × 6 4.0 N; c3 × 4 3.5 N; c4 × 4 4.0 N; c5 × 4 3.0 N; c6 × 8 4.0 N; c7 × 8 3.5 N; c8 × 8 3.0 N.
Check first (stage CHK): × 6, 3.0 N, seeds 0–4 must be array-identical (tools/m25c/same.py: every array of traj and
steps) to the saved N26-D Egg × 6 OFF3 episodes (results/n26d/p1_Egg_m6/OFF3). Not passed → no cell runs.

## Code (new files only, tools/n27f)

- n27f_runner.py = tools/n27a/n27b_runner.py **COPIED**, because that runner takes neither the cap nor the mass as an
  argument (both come from its imported BLOCKS table). Changed, and only these: (1) data root → /hdd_10tb/devashri/mpb_n27f;
  (2) the blocks → N27-F's cells (cap, mass; seeds 0–49) plus CHK; (3) W only — N27-B's runner runs S and R after a failed
  first lift, the brief says one arm, so `need` is W alone. FLAG: (3) is a third change beyond "cap and mass"; it is
  required by "one arm only". The W arm (class ARM of tools/n27a/n27a_runner.py: T25-D Offset with a fixed cap, plus the
  observe-only first-lift check) and the durable writes / resume rule are N27-B's, unchanged.
- blackbox.py = tools/n27a/blackbox.py copied; only the output path changed (→ /hdd_10tb/devashri/mpb_n27f/blackbox.tsv).
- n27f_drive.py = driver adapted from tools/n27a/n27b_drive.py (one server, GPU 1, port 7897; CHK then c1..c8; table after
  every cell; 3 h cap). env.sh = tools/n27a/env.sh copied with caches under /hdd_10tb/devashri/mpb_n27f/cache.
- check.py (the identity check), table.py (results/n27f/PART1.md).

## Choices where the brief gives no rule (conservative option, and why)

- FLAG card time = the policy server's lifetime on GPU 1 (start to stop, incl. the check, the CPU tables and the
  completeness checks between cells), summed over restarts in used.json. Counts more than the worker's time alone, so the
  cap can only come earlier, never later.
- FLAG the check's 5 episodes count against the 3 h (as N27-A did); they are not part of any cell.
- FLAG a cell is "complete" only when all 50 seeds have a row and all nine files that load (the runner's resume rule);
  the table uses only such episodes.
- FLAG a cell whose worker ends normally but leaves a seed incomplete (an episode error) is run again (resume) at most
  twice; if still incomplete the driver stops rather than move to the next cell (no seed is dropped to save time).
- FLAG "first lift held" = the observe-only first-lift check's verdict (holds), shown as held of first lifts reached.
- FLAG "steps used" = the episode's control steps (row field steps), median [IQR].
- FLAG saved rows: Egg × 1 at 2 N = N26-F C3 OFF2 (results/n26f/p5_C3_Egg), at 3 N = T25-D OFF3 (results/t25d/p1_Egg),
  both on seeds 0–49 of their 100 (the same F2 forks as here); Egg × 4 at 2 N / 3 N / stock = N26-G cell B OFF2 / OFF3 /
  OFF20 on the 19 interim seeds (0–3, 5–19; results/n26g/PARTB_interim.md); Egg × 6 at 3 N / stock = N26-D OFF3 / OFF20
  (results/n26d/p1_Egg_m6). "Stock force" = the offset arm at the stock 20 N cap (OFF20). Their "first lift held" is not
  logged (those runs had no first-lift check).
- FLAG paired differences: between the new cells at the same mass, and each new × 6 / × 4 cell against the saved 3 N
  (and × 6 stock) arm at that mass, on the seeds both have.

## Run log
- 08:17 launched tools/n27f/launch.sh (driver, then black box, server GPU 1 port 7897, CHK, c1..c8).
- 08:17:12 driver pid 49874, black box 49881, server 49933 (GPU 1, port 7897, SERVING 08:17:49), CHK worker 50688; nice 19 confirmed on each (ps in /hdd_10tb/devashri/mpb_n27f/launch_n27f/launch.log). GPU 0 untouched.
- 08:20:23 CHK done (5 episodes, rc 0). 08:20:24 CHECK FAILED (tools/m25c/same.py): 0 of 5 identical. On every seed the ONLY differing array is the recorder's tcp_q (gripper-site quaternion, float32): 5 to 1,616 of 15,000 rows per seed, first from row 1,625-5,849, largest difference 2.4e-07 (1-2 float32 steps; no sign flips, no NaN). All 27 other recorder arrays (object pose, pad forces, contacts, ...) and every steps array (executed actions, ...) are bit-identical on all 5 seeds.
- Per the registered rule (check must reproduce exactly) no cell ran. 08:20:26 table written (no cells); 08:20:27 server stopped, card time 0.053 h; driver END. Nothing of ours running. Whether this check counts as passed is the operator's decision; the driver was not restarted.

## Amendment, 27 Nov (approved by the user)

Amendment, 27 Nov: the recorder's tcp_q may differ by up to 1e-6 (float32 rounding of a recorded quaternion); every other array must be identical. On that rule the check passed on all 5 seeds.
- Applied: largest tcp_q difference 2.4e-07 (seed 0 and 3); all 27 other recorder arrays and every steps array identical on seeds 0–4. Strict result kept as /hdd_10tb/devashri/mpb_n27f/DONE_CHK_strict.json (passed: false); new DONE_CHK.json (passed: true, with this note). CHECK_RESULT.json (strict) left as it was.
- c0 (× 1, 2 N, FC2W's wait on the offset arm) NOT RUN, by the user's decision (08:2x): the offset arm already contains FC2W's wait. On every closing command it makes the offset move, then closes with the arm held still until both fingers have moved >= 1 mm and stopped (< 0.1 mm per step) or 100 steps (FC2W's rule and constants). FC2W's window (from the closing command, at most 100 steps) therefore covers only wrapper steps, so adding it changes no action; c0 would be identical to the saved 2 N row. W-D is not registered. Order now: c1 to c8.
- 08:27 relaunched tools/n27f/launch.sh for c1–c8 (check counted as passed under the amendment; card time carried over 0.053 h).
