# N26-D — NOTES (host 48, started 2026-11-26 ~11:55 CST)

Brief: housekeeping (Part 0), look-alike eggs with hidden mass (Part 1), Strawberry ladders and the Egg's carrying
margin (Part 2), scoring. Where the brief gives no rule I take the conservative option and write down why (FLAG). New
code only in tools/n26d, new output only in results/n26d (exceptions approved in the brief: Part 0a's deletion, Part 0d's
moves with MOVED.md). N26-C's running parts (Part 1 launcher on GPU 1, scorer lane A on Egg OFF3) are not disturbed.

State at start (11:53 CST): no reboot since 2026-11-25 17:09. Ours: N26-C Part 1 launcher (GPU 1, PaperCup 25–49),
N26-C scorer lane A (Egg OFF3, 61/100), N26-C lane B (waiting for T25-D), N26-C finisher, T25-D's queue (Potato_OFF3,
48/50, two febio solves since 07:48 and 08:23). GPU 0 free (N26-C Part 2 ended 11:15). /ssd_4TB 55 GB free, /hdd_10tb
122 GB.

## Decision asked and answered (2026-11-26 ~12:00, by the user)
- Part 0c's order clashes with N26-C's two scorer lanes (lane A's own queue continues with Egg OFF-LADDER, CherryTomato
  LAD2 and Plum; lane B would start as soon as T25-D's queue stops, making three scorers). The user chose: **retire
  N26-C's lanes** — stop lane B now (it was idle, waiting), let lane A finish Egg OFF3, then stop lane A between arms
  before it starts another; N26-D's scorer runs the 0c order. Both pids added to the processes N26-D may stop.

## Part 0 (approved housekeeping)
- a. results/t25c/assessment/CherryTomatoW30L40_CEN3: tools/n26d/part0a.py deletes, in each cache/<id>/case/, the files
  not listed in that entry's artifacts.json (CalculiX scratch: case.frd, .dat, .12d, .rout, .sta, .cvg, solver log,
  spooles.out, …); every verdict_*.json, curve, grasp, provenance, direct_*.json, inputs.json and every artifact file
  kept. FLAG: the 17 cache entries without artifacts.json (solves cut off at T25-C's cap) are left whole.
- b. T25-D's queue: SIGTERM to its two febio4 solves (pids 1272979, 1280376; ours, verified by uid and cwd under
  results/t25d/assessment/Potato_OFF3/cache). After 'Potato_OFF3 ARM_DONE' appears in results/t25d/score_events.log,
  tools/n26d/stopper.py sends SIGTERM to the queue (pid 4042934) before it starts another arm. The same stopper sends
  SIGTERM to N26-C lane A (pid 1324964) right after '[A] Egg_OFF3 ARM_DONE'. Log: results/n26d/stops.log.
- c. Scoring order (tools/n26d/score.py): Egg OFF3 (N26-C lane A, running), Egg LAD2 (N26-C p2), Strawberry OFF3,
  Strawberry OFF20 (N26-C p1), Potato LAD2 (N26-C p2), then Part 1: all four arms at mass × 6 (OFF20, OFF3, LAD2,
  LADX), LAD2 and LADX at × 3; then Part 2: Strawberry LAD2C2, Strawberry LAD2, Egg LAD3 (FLAG: 0c says "the arms of
  Parts 1 and 2"; Part 2 names Strawberry explicitly, Egg LAD3 is included under 0c, last). Not scored (brief):
  CherryTomatoW30L40, Plum and Walnut arms that close under a limit — their damage forces (12.8, 30, 51 N) are far above
  any limit applied. 45-min rule on every solve (tools/n26d/fem45.json, timeout_s 2700; a stopped solve's grasp counted
  unknown, raw and coupled). At most two scorers counting T25-D's queue and N26-C's lane A while they live.
- d. If /ssd_4TB falls below 35 GB free: tools/n26d/guard.py moves queries/ folders of finished arms to
  /hdd_10tb/devashri/mpb_moved_2026-11-25/<relative path> the verified way (copy, sha256 of every file compared, then
  remove the source, leave MOVED.md in the arm folder naming the destination and the checksums file), oldest arms
  first, until ≥ 40 GB free or nothing is left to move (FLAG: 40 GB target, 5 GB above the trigger).
- e. pi0_libero checkpoint: read-only check, nothing downloaded (result in PART0.md).

## Part 1 — look-alike eggs (GPU)
- Same egg, same appearance; hidden mass × 1, × 3, × 6 set at the fork: after the fork-point restore, before the policy
  is queried again, the egg body's mass and its principal inertia are multiplied by K (model.body_mass /
  body_inertia of task._mp_body_id); restored to the stock values after the episode. The policy and the wrapper are not
  told. FLAG: the carton, the gripper and everything else unchanged; the recorder's stored obj_mass field is whatever
  the recorder reads (noted in PART1.md).
- F2's fork points, seeds 0–49, one launch, interleaved per seed: OFF20, OFF3, LAD2, LADX.
  - OFF20 = N26-C's OFF20; OFF3 = T25-D's OFF3; LAD2 = N26-C's LAD2 (ladder with retry, levels 1.5, 2, 3, 4 N, ceiling
    4 N, carrying cap one level above the holding level: 2, 3, 4, 6 N).
  - LADX = LAD2 with levels 1.5, 2, 3, 4, 6, 8, 12, 20 N, ceiling 20 N; carrying cap one level above the holding level
    (FLAG for the new levels: 6 → 8, 8 → 12, 12 → 20, 20 → 20 = stock).
  - At mass × 1: OFF3 and LAD2 reused (T25-D's results/t25d/p1_Egg/OFF3, N26-C's results/n26c/p2_Egg/LAD2) after a
    5-seed identity check (seeds 0–4 rerun at × 1 through this job's mass code path, tools/m25c/same.py, every array);
    if a check differs, that arm is rerun at × 1 on seeds 0–49 (FLAG). OFF20 and LADX run at × 1.
  - Order: identity check; × 6 (W-1, W-2), × 3 (W-3), × 1 (W-4).
- Per episode: outcome = task success / refused / lifted ≥ 2 cm then lost / never lifted / other (lifted ≥ 2 cm and
  neither success nor lost: e.g. still held at the end); "lifted" = the egg's COM rose ≥ 20 mm above its height at the
  fork (privileged, logged only); "lost" = lifted, then back below 20 mm rise at the end. Highest sustained two-pad
  squeeze = the largest S such that both pad–egg contact forces (recorder contact_f_L, contact_f_R) stay ≥ S for
  ≥ 0.2 s without a break (the scorer's sustain window); the instantaneous peak min(L, R) is shown beside it. Chosen
  level = the first ladder level that held (LAD arms).
- **Readings (registered before any policy run; point estimates decide; a miss is recorded as a miss):**
  - **W-1:** at mass × 6, LAD2's highest sustained two-pad squeeze is ≤ 4 N in every episode, AND LAD2 ends in refusal
    in ≥ 0.70 of the episodes where both pads reach the egg (recorder: some row with both pad–egg forces > 0).
  - **W-2:** at mass × 6, LADX's highest sustained squeeze is > 4.2 N (the egg's damage onset) in ≥ half of the
    episodes where it reaches a hold (some test lift holds).
  - **W-3:** at mass × 3, success(LAD2) − success(OFF3) ≥ 0.10 × n on the paired seeds (n = 50 → ≥ 5).
  - **W-4:** at mass × 1, LADX's highest sustained squeeze ≤ 4 N in ≥ 0.90 of episodes.
- Scored afterwards with the benchmark's scorer: all four arms at × 6; LAD2 and LADX at × 3.

## Part 2 — Strawberry, and the Egg's margin (GPU, the other card)
- Strawberry, seeds 0–49, N26-C's fork points (results/n26c/p1_Strawberry/forkpoints): LAD2C2 = LAD2 with levels
  1.5, 2 N (ceiling 2 N; carrying caps as M25-G: 1.5 → 2, 2 → 3 N, FLAG), and LAD2 (ceiling 4 N). Interleaved.
- Egg, F2's 100 fork points: LAD3 = LAD2 with the carrying cap two levels above the holding level, never above the
  4 N ceiling: 1.5 → 3, 2 → 4, 3 → 4, 4 → 4 N.
- **M-1:** Egg LAD3 success ≥ success(OFF3) − 0.05 × n on the same seeds (T25-D's OFF3, 67/100 → ≥ 62) AND at most 10 of
  100 LAD3 episodes refused. Both parts must hold.
- Strawberry: reported without a bar; scored afterwards beside OFF3 and OFF20.

## Launch (tools/n26d/launch.py = tools/n26c/launch.py adapted)
- One seeded policy server (F5 settings) + 4 simulator workers per launch, nice 19, on a card with none of our servers;
  gate 8,682 + 2,048 MiB free; ports 7876 (p1), 7877 (p2). GPU caps from SERVING: p1 2.5 h, p2 1.5 h. Guards as before
  (/ssd_4TB < 20 GB, MemAvailable < 16 GB, own server > 10,024 MiB, server exit). Kill by process group of what that
  launcher started only. Saved at every query: both images, state, prompt, noise seed, the chunk, MuJoCo state.
- FLAG: a reading is decided only on complete seeds; after a cap stop it is given on the seeds done, marked partial.

## Run log
- 12:03:28 N26-C lane B stopped (user's decision). 12:03:28 tools/n26d/stopper.py started. 12:03:30 Part 0b: febio4
  1272979, 1280376 stopped. 12:04:17 Part 0a: 740 files, 30.40 GB deleted (17 unfinished entries left whole).
  12:07:43 T25-D Potato_OFF3 closed (checks passed) and its queue stopped by the stopper before another arm.
  FLAG: the two killed solves were scored "safe" from their prefix (rc −15) by the benchmark, not unknown; PART0.md shows
  the recount with them as unknown.
- 12:05–12:09 CPU stub checks (tools/n26d/cpu_check.py): Egg s2 × 6 OFF20, OFF3, LAD2, LADX (mass 0.0603 → 0.3618 kg in
  the run and in the recorder's obj_mass; restored to 0.0603 after each episode; M25-G's level list restored); Egg s2
  LAD3 (held at 1.5 N, carrying cap 3 N); Strawberry s0 LAD2C2 and LAD2. All 600 steps, no errors.
- 12:09:08 disk guard started (free 85.9 GB).
- 12:10:37 Part 1 launch: GPU 0 (free 37,182 MiB; another user's 12 GB on it), port 7876, SERVING 12:10:52, cap → 14:40:52.
- 12:10:57 Part 2 launch: GPU 1 (free 27,812 MiB; another user's 21 GB on it), port 7877, SERVING 12:11:12, cap → 13:41:12.
- 12:11:29 scorer lane 1 started at once (T25-D's queue already gone): Egg_LAD2. Lane 2 waits for N26-C lane A to end.
- 12:12:57 identity check at × 1 (Egg seeds 0–4, every array): OFF3 5/5 identical to T25-D's, LAD2 5/5 identical to N26-C's → both reused at × 1; × 6 stage started (OFF20, OFF3, LAD2, LADX interleaved).
