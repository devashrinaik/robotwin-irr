# N26-F — NOTES (host 48, started 2026-11-26 18:10 CST)

Brief: scoring order (Part 0), why the hold test passed / why the gentle close misses, from saved data (Part 1), the second
policy pi0_libero stock (Part 2) and with its own offset (Part 3), look-alikes by slipperiness (Part 4). New code only in
tools/n26f, new output only in results/n26f (exceptions below, FLAG). Where the brief gives no rule I take the conservative
option and write down why (FLAG).

State at start (18:10 CST): N26-D scorer lane 1 (pid 2338704, Strawberry_OFF3, 18/50 at 17:52) and lane 2 (pid 283770,
Strawberry_OFF20, 2/50); N26-D finisher, N26-D disk guard, N26-C finisher. No GPU process of ours. GPU 0 36,698 MiB free,
GPU 1 36,823 MiB free (another user's xr1 servers on both). /ssd_4TB 58 GB free, /hdd_10tb 122 GB.

## Readings (registered before the runs they judge; point estimates decide; a miss is recorded as a miss)
- **S-1 (Part 2, before 2c):** stock pi0_libero (REC arm, seeds 0-49) succeeds in at most 12 of 50 on at least 3 of the 5
  small objects (Walnut, Potato, CherryTomatoW30L40, Strawberry, Plum).
- **S-2 (Part 3, before 3a):** on at least 3 objects, OFF3 with pi0's own stored offset has at least 0.30 × n more successes
  than STOCK on the paired seeds (n = paired seeds of that object: 40 for the calibration object (seeds 10-49), else 50).
  FLAG: if Part 3 runs on fewer than 3 objects, S-2 cannot hold and is recorded as a miss.
- **F-1 (Part 4, before the runs):** at friction × 0.5 or × 0.25, on at least 2 of the 4 objects (Egg, CherryTomatoW30L40,
  Strawberry, Plum), OFF3 has at least 15 fewer successes of 50 than the same object's OFF3 at × 1 (paired seeds 0-49).
  × 1 OFF3: Egg = T25-D's results/t25d/p1_Egg/OFF3 on N26-D Part 1's 50 fork points (35/50); CherryTomatoW30L40 = T25-D's
  results/t25d/p1_CherryTomatoW30L40/OFF3 (50/50); Strawberry, Plum = N26-C Part 1 (48/50, 50/50).
- **F-2 (Part 4):** on the objects where F-1 holds (at the friction where it holds; FLAG: if it holds at both, both are
  given and F-2 holds on an object if it holds at either), OFF20 has at least 15 more successes than OFF3 (same object,
  same friction, paired seeds). F-2 is judged only on objects where F-1 holds; if F-1 holds on none, F-2 has nothing to
  judge and is recorded as "not applicable (F-1 held on no object)". FLAG: "on those objects" is read as on every object
  where F-1 holds (F-2 HELD only if it holds on all of them). (This sentence was added at about 18:30, AFTER the × 0.5 Egg
  block had started at 18:28:06 — a few episodes were done — but before any Part 4 result was read. Correction of an
  earlier note that said "before the first × 0.5 episode".)

## Part 0 (CPU) — scoring order
- 18:11:59 N26-D lane 2 (pid 283770, 'tools/n26d/score.py 2', Strawberry_OFF20; uid, cmdline and start time checked) stopped
  with SIGTERM (tools/n26f/stop_off20.py). Its 16 febio4 solves run in their own sessions: those still alive after the lane
  exited got SIGTERM by pid, and the 12 still alive 5 s later SIGKILL. Log: results/n26f/stops.log. What it wrote is kept
  (results/n26d/assessment/Strawberry_OFF20: 2/50 episodes direct, 58 cache entries).
- FLAG (claims written outside results/n26f, data files, not code): N26-D's claim results/n26d/assessment/claims/
  Strawberry_OFF20/state set to "stopped: solves do not finish in 45 min" (the brief's mark; otherwise N26-D lane 1 would
  take the stale claim over after Strawberry_OFF3). N26-D lane 1 runs N26-D's own queue, not this list; to make it end after
  Strawberry_OFF3 without stopping it (the brief: leave it), the remaining N26-D items (Potato_LAD2, Egg_m6_OFF3,
  Egg_m6_LAD2, Egg_m6_LADX, Egg_m3_LAD2, Egg_m3_LADX, Strawberry_LAD2C2, Strawberry_LAD2, Egg_LAD3) were marked
  "deferred to N26-F" in N26-D's claims folder. When lane 1 ends, N26-F lane B starts and takes the next unclaimed item of
  this list: that is "the first lane takes the next unclaimed item of the same list", done by a fresh process on the same
  slot (FLAG). Side effect: N26-D's finisher waits for END lines of both N26-D lanes; lane 2 was stopped (no END line), so
  N26-D's DONE.md will not be written; it keeps refreshing N26-D's PART3.md.
- Not scored now: Egg_m6_LADX and Egg_m3_LADX (not in the brief's list); Strawberry_LAD2C2: its saved executed actions
  equal Strawberry_LAD2's in 50/50 episodes (results/n26d/p2_Strawberry/{LAD2C2,LAD2}/steps 'exe' and 't', exact
  equality; tools/n26f/same_exe.py) -> not scored (the brief).
- tools/n26f/score.py = tools/n26d/score.py copied, changes marked: queue = Strawberry_LAD2, Egg_m6_OFF3, Egg_m6_LAD2,
  Potato_LAD2 (from scratch, new folder results/n26f/assessment/Potato_LAD2), Egg_LAD3, Egg_m3_LAD2; fault fixed: alive(pid)
  returns False for pid <= 0 (os.kill(0, 0) signals our own process group and succeeds, so pid 0 was read as alive).
  Same scorer, runtime tools/n26d/fem45.json (45-min rule; a stopped solve is unknown in both verdicts, tools/n26f/arm_done.py
  = N26-D's with results/n26f paths), throttle, 16 workers, 12 h per lane, disk floor 25 GB. Lanes started 18:14:01 under
  nice 19, ionice -c 3, OMP/MKL 2 threads: lane A started at once (Strawberry_LAD2); lane B waits for N26-D lane 1 to end.
  At most two lanes at any time.
- Solver scratch of an arm deleted only after its checks pass (results/n26f/deletions.log).

## Part 2 (GPU 0) — pi0_libero
- 2a 18:12:52-18:14:42: gs://openpi-assets/checkpoints/pi0_libero downloaded with openpi.shared.download.maybe_download,
  token='anon', into external/openpi_data/openpi-assets/checkpoints/pi0_libero (/ssd_4TB 61.4 GB free at the start, ≥ 45;
  watchdog at 30 GB not triggered). **19 files, 12.014 GB**; listing results/n26f/pi0_download.md.
  FLAG: /usr/bin/gsutil exists and openpi routes openpi-assets through gsutil, which keeps state under ~/.gsutil (/home is
  not allowed); shutil.which('gsutil') was made to return None inside openpi's download module only, so openpi took its own
  documented gcsfs fallback (anonymous). Nothing else downloaded or installed.

## Run log
- 18:10 start; 18:11:59 Part 0 stop; 18:12:52 download start; 18:14:01 scorer lanes A, B; 18:14:42 download done.

## Part 2 (GPU 0) — forms
- Server: tools/n26f/serve_policy_seeded.py = tools/f2/serve_policy_seeded.py copied, only change the seeded noise shape
  (50, 32) for pi0_libero (openpi Pi0Config action_horizon 50, action_dim 32); same settings as pi05_libero (XLA
  deterministic ops, mem fraction 0.55, no preallocation, offline); openpi's pi0_libero config; checkpoint
  external/openpi_data/openpi-assets/checkpoints/pi0_libero. Client unchanged (M25-C's Episode; replan every 5 steps, as
  for pi05 and as openpi's LIBERO example). FLAG: GPU gate uses pi05's measured need (8,682 + 2,048 MiB) until pi0's is
  measured; server guard 20,000 MiB (pi05's 10,024 would not fit an unmeasured model).
- One worker per card (the brief), so episodes run one at a time; the 3 h cap may cut the last object(s) (Egg last).
- Every episode also logs the wrist force sensor 'gripper0_force_ee' / 'gripper0_torque_ee' per step
  (<arm>/wrist/w_seedNNN.npz) and, PRIVILEGED (logged only), the object COM − pad-geom midpoint each time the sent gripper
  command crosses to close (T25-C's priv(); the first one = "first closing command").
- 18:22:52 SERVING; smoke 5 stock Egg episodes (3 successes, no errors); 18:25:56 server stopped and launched again;
  Egg seed 0 rerun: 44/44 queried chunks and every executed action identical to the first launch → launches
  interchangeable. 18:26:52 STOCK started (Walnut first).

## Part 3 (GPU 0, after Part 2) — forms
- tools/n26f/launch3.py (= launch.py copied) waits for Part 2's END, then takes the COMPLETE Part 2 objects with stock pi0
  ≤ 25 of 50 (FLAG: an object cut by Part 2's cap is not used). Fewer than two → skipped. Calibration object: Walnut if
  failing, else the failing object with the lowest stock success (ties: Part 2's order).
- 3a: M25-H's SEARCH arm unchanged (tools/m25h/m25h_runner.py Search: 17 offsets, touch test, 3 N), forked at pi0's own
  fork points (results/n26f/p2_<obj>/forkpoints), seeds 0-9; stored offset = M25-H's rule unchanged (per-axis median of
  accepted offsets; none → (0, 0)) → results/n26f/memory_pi0.json (tools/n26f/memo_pi0.py). FLAG: a seed whose stock pi0
  episode had no closing command has no fork point; it is listed and not replaced.
- 3b: OFF3P = T25-D's Offset with its OFFSET constant set to pi0's stored offset for the episode (3 N from the fork),
  forked at Part 2's fork points; calibration object seeds 10-49, others 0-49. Cap 2.5 h from SERVING.
- 18:32:35 launch3 started, waiting for Part 2.

## Part 4 (GPU 1) — forms and run log
- All four objects have explicit pad-object contact pairs (pair 1, pair 3: finger1/finger2 pad – object collision geom),
  pair friction [0.5, 0.5, 0.05, 0.002, 0.002], condim 4 (tools/n26f/probe_friction.py). Friction × F = pair_friction[0:2]
  × F at the fork (M25-G's way), read back from the loaded model and recorded in every episode, restored afterwards
  (tools/n26f/n26f_runner.py Friction). CPU stub check (Strawberry s0, × 0.25): 0.5 → 0.125 in the model during the run,
  0.5 after.
- FLAG (identity check): the brief asks for an identity check on 5 seeds before reusing the × 1 rows. Done through this
  job's code path at friction × 1, seeds 0-4, for one object per source code path: Egg OFF3 (vs T25-D), Egg OFF20 (vs
  N26-D Part 1 × 1), Strawberry OFF3 and OFF20 (vs N26-C): **all four 5/5 identical** (18:28). CherryTomatoW30L40 OFF3
  (T25-D) and Plum OFF3 / OFF20 (N26-C) are reused on that basis (same code paths). CherryTomatoW30L40 has no × 1 OFF20
  arm anywhere: that row is missing (not run; F-1 uses × 1 OFF3 only).
- One worker per card: at ~10–50 s per episode, the 800 episodes of × 0.5 and × 0.25 cannot all fit in 3 h; the table is
  written from complete cells and the missing ones are named.
- 18:21:46 SERVING (GPU 1); 18:28:06 × 0.5 Egg started.

## AMENDMENT 1 (received ~19:15 CST, after the 18:50 interim) — DEVIATIONS MADE AFTER INTERIM DATA WERE SEEN
Recorded as the amendment requires. Everything else in N26-F stands, including all rules.
- **A (GPU 0, pi0).** Part 2 continues as written. Added to PART2: per object, closing commands per episode, the closest the
  pad midpoint comes to the object's centre, and the distance at the closing command nearest the object (median [IQR]), with
  pi05's beside (tools/n26f/approach.py, from saved recorder data). **Part 3 now runs only for objects where that last
  distance is ≤ 60 mm in at least half of the episodes** (in addition to the original stock ≤ 25 of 50 on a complete
  object). FLAG: the original "fewer than two objects → skip" is kept (the amendment says everything else stands); if no
  object qualifies, Part 3 is skipped and GPU 0 goes to block C. An episode with no closing command counts as not ≤ 60 mm.
  19:16:40 the waiting Part 3 launcher (pid 2693943, had started nothing) was stopped by pid; tools/n26f/launch3b.py
  (= launch3.py copied, selection changed) replaces it.
- **B (GPU 1).** Egg × 0.5 had finished (19:11:35, 50 seeds × 2 arms). The launcher had already started CherryTomatoW30L40
  × 0.5 at 19:11:42; it was stopped at 19:16:34 by SIGTERM to the Part 4 launcher (pid 2672477; it stopped its worker and
  server itself) with 25 CherryTomatoW30L40 × 0.5 episodes written (kept, shown as "stopped by amendment, partial", not
  used for F-1 / F-2). Egg × 0.25 then runs (tools/n26f/launch5.py on GPU 1, before block C). The cells for
  CherryTomatoW30L40, Strawberry and Plum are not run. Reason (the amendment's): at 3 N per pad a light object holds with
  a friction coefficient of about weight / 6 N — near 0.1 for the egg and lower for the others — so these cells cannot
  test the question. **F-1 and F-2 are marked "stopped early, partial"** with the counts so far. Effective pad-object
  friction coefficient in contact at × 1, × 0.5, × 0.25 read from a contact during a grasp (tools/n26f/p4_mu.py).
- **C (new block, pi05_libero, first free card): hidden weight on sturdy objects, and a fixed 2 N cap.** Mass and principal
  inertia × K at the fork (N26-D's Mass mixin, unchanged), offset (-20, 0) mm, T25-D/N26-C code. OFF2 = T25-D's Offset
  with CAP3 = 2.0 for the episode (nothing else changed; as N26-C's OFF20 sets CAP3 = 20).
  C1 bracket: Plum (N26-C Part 1 fork points) seeds 0-7, Walnut (M25-C Part 1 fork points) seeds 10-17 (FLAG: Walnut
  seeds 0-9 are the calibration seeds of pi05's stored offset, so C1 uses the first 8 of C2's seeds 10-49), mass × 3,
  × 6, × 12, OFF3. Multiple = the lowest with OFF3 ≤ 4 of 8; none up to × 12 → object dropped (said).
  C2 at that multiple: OFF3, OFF2, OFF20 interleaved per seed, Plum seeds 0-49, Walnut 10-49.
  C3 OFF2 at normal mass: Egg (F2's fork points = N26-D Part 1's 50), Strawberry (N26-C), Potato, CherryTomatoW30L40
  (M25-C) seeds 0-49; beside saved OFF3 (T25-D Egg / Potato / CherryTomatoW30L40, N26-C Strawberry) and LAD2 (N26-C
  p2 Egg / Potato / CherryTomatoW30L40, N26-D p2 Strawberry).
  Order C3, C1, C2. GPU cap 3 h for block C — FLAG: counted as 3 GPU-hours of worker time summed over the cards that run
  block C (if Part 3 frees GPU 0 or is skipped, GPU 0 joins and takes the next unclaimed block C stage; C2 waits for C1).
  Not scored for damage.
- **Readings for block C (written here before C2 and C3 start; point estimates decide; a miss is recorded as a miss):**
  - **H-1:** on at least one object in C2, OFF20 has at least 15 more successes than OFF3 (paired seeds; of 50 for Plum;
    FLAG: Walnut has 40 paired seeds (10-49), the bar stays 15).
  - **H-2:** in C3, OFF2 is within 3 successes of LAD2 on each of Strawberry, Potato and CherryTomatoW30L40 (|OFF2 − LAD2|
    ≤ 3 on the paired seeds). If held, a fixed 2 N cap matches the ladder on ordinary objects.

## CORRECTION (19:25): the wrist and privileged-distance logs of N26-F so far are invalid
- tools/n26f/n26f_runner.py's Wrist mixin took the simulator data handle before the episode's env.reset / restore;
  robosuite rebuilds the MjSim on reset, so every per-step wrist force / torque / gap row and every priv_sent_close value
  logged so far read a stale copy (constant within an episode). Affected: Part 2 (smoke, Walnut, Potato), Part 4 checks,
  Egg × 0.5, CherryTomatoW30L40 × 0.5 partial, the CPU checks. Not affected: the policy, the wrapper, the recorder (traj),
  steps npz, friction scaling (set on the live model after the restore and read back from it), success counts; the 5/5
  identity checks confirm the runs. **The 18:50 interim statement "pi0 closes ~399 mm from the walnut" was based on the
  stale value and is withdrawn.** Distances are now taken from the recorder's arrays (tools/n26f/approach.py): TCP
  site − object position; checked against pi05's live priv_before at the first closing command: +2.1 mm (Potato) and
  +2.7 mm (CherryTomatoW30L40) median, max |diff| 6.2 mm, n 50 each.
- Fix 19:25 (two lines, logged copy results/n26f/n26f_runner_before_wristfix.py.txt): the live sim is read at every step.
  It applies to every stage started after 19:25 (Part 2 from CherryTomatoW30L40 on, Part 3, Egg × 0.25, block C). FLAG:
  Part 2 Walnut and Potato keep invalid wrist rows (not rerun: the brief's per-step wrist saving is missing for them).

## Part 1 (CPU) — done by a delegated worker (tools/n26f/part1_*; results/n26f/part1, PART1.md); its FLAGs
1. "Replay" = the wrapper re-run from each fork point with a stub serving the saved action chunks (not a raw-action
   replay); all 790 replays (13 sets) reproduce every executed action and finger position exactly (difference 0.0).
2. Two pad-force definitions: 1b's pad signals use the two pad collision geoms only; the recorder (1a, 1c) counts all
   finger geoms.
3. 1b de-duplicates lifts (LAD2C2 = LAD2 on Strawberry; LAD3 / LADX at × 1 repeat N26-C's Egg lifts); N26-D × 1 LAD2 Egg =
   N26-C p2_Egg, counted once.
4. Lifts cut off by the 600-step end have no test record; one lift (× 6 LAD2 seed 29) has no 1b values (0.2 s after it is
   past the end).
5. Definitions chosen: never left the table = max rise < 2 mm; slipped back = rose ≥ 7 mm, not up at the end; not between
   the pads = centre outside the pad-to-pad segment or > 22.8 mm from that line; sustained squeeze = lowest over a 0.2 s
   window.
6. 1d's speed threshold uses the 1.5 N free speed as the brief says, though the gentle close runs at 3 N; OFF3's two-pad
   contact is taken from the wrapper's own record.
7. results/n26f/part1 is 153 MB (75 MB the wrapper's own scratch files of the replays); nothing deleted.
Note: Part 1's wrist-force candidate (1b) was computed by the worker from its replays (live simulator), not from the
invalid N26-F wrist logs.

## Amendment 1 — run log
- 19:21:46 tools/n26f/launch5.py g1 (GPU 1, port 7883, pi05_libero; printed and checked): 19:22:01 SERVING; 19:22:01
  Egg × 0.25 started (seeds 0-49, OFF3 and OFF20 interleaved; the wrist fix in force). Block C follows on GPU 1.
- 19:24:16 tools/n26f/launch3b.py p3 started (waits for Part 2's END; Amendment 1's gate). 19:24:18 launch5.py g0 started
  (waits for results/n26f/p3/FREE_GPU0, then joins block C on GPU 0).
- Block C runner tools/n26f/p5_runner.py, CPU stub check (Plum s0, mass × 6): mass 0.0506 → 0.3038 kg in the run, back to
  0.0506 after; recorder force limit OFF2 2.0 / OFF3 3.0 / OFF20 20.0; CAP3 back to 3.0 after each.
- Wrist fix CPU check (Egg s0, stub): wrist rows now vary (SEARCH 2,515 distinct finger positions; force std 0.8 / 2.0 /
  4.6 N).
- B, effective friction in contact (tools/n26f/p4_mu.py; Egg seed 0's saved OFF3 episode at each friction replayed from its
  saved chunks, each reproducing its saved outcome: success at 264 steps): pad–egg contacts carry μ = 0.5 / 0.25 / 0.125
  at × 1 / × 0.5 / × 0.25 (contact.friction[0], = the pair value set); tangential / normal force ratio over contacts with
  f_n > 0.5 N: median 0.195 / 0.125 / 0.105, max = μ (sliding at the limit at times). A first attempt with a stub that only
  kept the gripper closed touched the egg with the finger bodies (μ 0.5, not the pads) and is not used (its output folders
  deleted as this job's own test output; results/n26f/deletions.log).
- Part 2 at 19:3x: Walnut 50/50 done (3 successes), Potato running. Amendment A's gate from recorder data so far: Walnut
  35/50 ≤ 60 mm (meets), Potato 41/45 (meets so far).

## CLARIFICATION of Amendment 1 (received 2026-11-26 19:32 CST): block C's GPU cap is 3 h PER CARD
- Not 3 GPU-hours summed over both cards (my earlier FLAG reading). Order C3, C1, C2 unchanged. Implemented in
  tools/n26f/launch5b.py (= launch5.py copied; the cap counts only that card's block C worker seconds,
  results/n26f/p5/used_<card>.json). No block C episode had run before the change.

## DISK INCIDENT 19:28-19:35 (an LM-1 job worker, not N26-F code)
- LM-1's model download (tools/lm1/download.py) wrote 16 GB to /ssd_4TB/devashri/cache/hf/hub because the shell profile
  exports HF_HUB_CACHE there; /ssd_4TB fell to 19 GiB. At 19:33:05 N26-F's own guards (free < 20 GB) stopped Part 2
  (launch.py p2: Potato complete at 50/50, CherryTomatoW30L40 not yet started) and GPU 1 (launch5.py g1: Egg × 0.25 at
  ~22 of 100 episodes; the episode in progress was lost and is rerun on resume). Part 2's END line would have started
  Part 3 on GPU 0: launch3b (it had planned Walnut + Potato and was waiting on the disk gate, nothing started) and the
  waiting launch5 g0 were stopped by pid at ~19:33:30; its stale FREE_GPU0 marker renamed FREE_GPU0.stale_1933.
- 19:34 the ssd copy was moved (mv, sizes checked) to /hdd_10tb/devashri/lm1_cache/ssd_copy_moved_1935/; /ssd_4TB back
  to 38-39 GB. N26-D's disk guard did not act (it checks every 5 min; free was back above 35 GB in time).
- 19:35 restarts (each printed and checked): tools/n26f/launch2r.py p2r (= launch.py copied; Part 2 STOCK resumed, the
  runner skips written episodes; cap = 6,587 s = what was left of Part 2's 3 h at the stop; no second smoke / relaunch);
  launch5b.py g1 (resumes Egg × 0.25, then block C, per-card cap); launch3c.py p3 (= launch3b copied; waits for " p2r END ");
  launch5b.py g0 (waits for Part 3 to release GPU 0). FLAG: Part 2 now ends by 21:25 (6,587 s from 19:35:4x SERVING).

## Scoring restart after the disk incident (20:06 CST)
- At 19:32:48–19:32:59 both N26-F scoring lanes stopped on their own 25 GB floor during the 19:28–19:35 disk incident
  (lane A HALT on Strawberry_LAD2 at 2/50 episodes direct; lane B NOT STARTED (disk) on every item, then END). N26-D lane 1
  halted the same way on Strawberry_OFF3 (31/50 direct).
- tools/n26f/score2.py = tools/n26f/score.py copied (not edited), changes marked "S2:": halted / not-started claims are
  taken over; a halted arm resumes in its own folder (the batch scorer reuses <folder>/cache, so solved grasps are not
  solved again; the disk estimate is scaled by the fraction of episodes still to do, FLAG); an arm that fails the disk
  pre-check is deferred 30 min and the lane tries the next item; lane limits kept at the original 12 h (A until Fri 06:14,
  B until Fri 07:32); an optional front-of-queue file results/n26f/score_front.json for N26-G's items (Strawberry_LAD4,
  Egg_m4_LAD4, Egg_m4_OFF3; their output folders under results/n26g). Same scorer, runtime, throttle, 16 workers, floor.
- Started 20:06 (lane A pid 2897465, lane B pid 2902208; nice 19, ionice -c 3, 2 threads, HF offline). Strawberry_LAD2
  deferred (needs ~13.8 GB, 38.6 GB free, floor 25 GB); lane A took Egg_m6_OFF3, lane B Egg_m6_LAD2.
- FLAG: N26-D's Strawberry_OFF3 (31/50) is not resumed: its folder is under results/n26d, outside N26-F's write area. Pending.
- 21:09:46 C1 DECISION (results/n26f/p5/C1_DECISION.json): Plum OFF3 of 8 at × 3 / × 6 / × 12 = 8 / 4 / 0 -> × 6;
  Walnut 8 / 8 / 0 -> × 12. C2 started on GPU 1: p5_C2_Plum_m6 (block C used 1.04 h on GPU 1), then p5_C2_Walnut_m12.
- 21:25:06 Part 2 (resumed) stopped at its rollout cap (1.83 h on the resume; 3 h in all): Egg partial at 25 of 50 episodes
  (stock 12/25); the other five objects complete. p2r END 21:25:07.
- 21:26:06 Part 3 PLAN: stock <= 25/50 on Walnut 3, Potato 7, CherryTomatoW30L40 7, Strawberry 3, Plum 15 (Egg incomplete,
  not eligible); A1 gate (nearest-closing <= 60 mm in >= 25 of 50): Walnut 35, Potato 45, CherryTomatoW30L40 25,
  Strawberry 29, Plum 43 -> all five. Calibration Walnut. Server started 21:26:07 on GPU 0; cap 2.5 h (later stages may be
  partial or missing at the cap).
- 21:39:43 Part 3 calibration done (Walnut seeds 0-9, 799 s): accepted offsets on 3 of 10 seeds ((0, 0), (-30, 0), (-10, 0));
  pi0's stored offset = per-axis median (-10, 0) mm (pi05's: (-20, 0)); results/n26f/memory_pi0.json. FLAG: rests on 3
  accepted seeds. OFF3P started on Walnut seeds 10-49.
- 21:59 both scoring lanes HALTed at their 25 GB floor (Egg_m6_LAD2, Egg_LAD3; partial folders kept, deferred, resumed in
  place after 30 min when the pre-check passes). /ssd_4TB 24 GiB free; rollouts continue (launcher guard 20 GB).
- 22:21:25 block C ended on GPU 1 (g1 END; 2.22 h used on that card, all stages complete: C3 x4, C1 x6, C2 Plum x6, Walnut x12).
  GPU 0's block C launcher still waits for Part 3 and will find no stage left. PART5.md written (H-1 HELD, H-2 NOT HELD).
  N26-G took GPU 1 at 22:22.
- 22:41:54 Part 3 END (1.26 h of its 2.5 h cap; no cap stop): calibration + OFF3P on all five objects. Seeds without a Part 2
  fork point (stock pi0 sent no closing command) have no OFF3P episode: Walnut 3, Potato 1, CherryTomatoW30L40 3,
  Strawberry 7, Plum 3 (FLAG: tools/n26c/tab.py labels these rows "partial"; PART3 adds a note that this is not a cap stop).
  S-2 NOT HELD (2 of 5 objects meet the bar: Potato, Plum). FREE_GPU0 written; GPU 0's block C launcher found no stage left
  (g0 END 22:42:22). N26-G's GPU 0 launcher may now start.
- 22:45 all N26-F tables re-rendered (PART0, PART2, PART3, PART4, PART5). N26-F's GPU work is finished. Still running: scoring
  lanes A/B (score2.py; halted at the 25 GB floor since 21:59, retrying every 30 min). FLAG: N26-F's finisher
  (tools/n26f/finish.py) is not running (PART0 had last been refreshed 19:36); PART0 was re-rendered by hand at 22:45.
- 22:44 Found 25 orphaned febio4 solves (ppid 1, running ~3 h 45 min, past the 45-min rule, which only the dead parent
  enforced), still writing into /ssd_4TB (21 GB free): 12 from N26-F lane A's Strawberry_LAD2 (halted 19:32:49) and 13 from
  N26-D lane 1's Strawberry_OFF3 (halted 19:32:48). The scorer's HALT kill_all does not reach solves running in their own
  sessions (FLAG: score2.py has the same behaviour, so a later HALT can orphan solves again). N26-F's 12 were stopped by pid
  (SIGTERM, then SIGKILL; stops.log): their parent is gone, so nothing would record their results. N26-D's 13 are NOT
  touched (outside the brief's kill rule); asked the user.
