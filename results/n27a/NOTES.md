# N27-A — NOTES (host 48, started 2026-11-27 ~00:45 CST)

Brief: restart N26-G cells B and C (Part 1); what should follow a failed first lift — W / S / R (Part 2); does finger
placement predict the damage limit (Part 3, CPU); does the language model's uncertainty give a safe budget (Part 4).
New code only in tools/n27a, new output only in results/n27a and /hdd_10tb/devashri/mpb_n27a (pointer:
results/n27a/DATA_POINTER.txt); exceptions: Part 0's deletions, and Part 1's claim markers under
/hdd_10tb/devashri/mpb_n26g/claims. Where the brief gives no rule I take the conservative option and say why (FLAG).
User, mid-start (00:4x): "dont overload things tho" -> FLAG: Parts 3 and 4 are run one after the other (not side by side
with each other) and every process keeps nice 19 / ionice -c 3 / 2 threads; no damage scorer, no front.py.

## Readings (registered here BEFORE the first run of any part; point estimates decide; a miss is recorded as a miss)

### Part 1 (N26-G's own, unchanged; results/n26g/NOTES.md)
- K-4 (Egg x 4): LAD4 at least OFF3 - 3 successes, and LAD4 at least OFF2 + 15 successes, of 50.
- K-5 (Egg x 6): as N26-G NOTES.md defines it (decline in >= 0.70 of the episodes with both pads on the egg; and the
  squeeze / lifted-then-lost parts N26-G's table states).

### Part 2 (failed first lift: W / S / R)
- A-0, the fix matters: over x 1 failed first lifts in both blocks (Block I x 1 and Block II), success of S minus success
  of W is at least +0.10.
- A-1, better than "both pads": over failed first lifts where R1 and R2 choose differently, success of R2's choice minus
  success of R1's choice is at least +0.15. With fewer than 20 such cases: "too few to judge".
- A-2, raise when it says raise: where R2 says R, success of R minus success of S is at least +0.15.
- A-3, same when it says same: where R2 says S, success of S is at least success of R minus 0.05.
- Rules (fixed before any run): R0 always S. R1 R if c1 else S. R2 R only if c1 and c2 and c3 >= 0.8 and c4, else S.
  R3 a depth <= 2 decision tree on c1-c6 fitted on even seeds, judged on odd seeds.
- FLAG (pooling, conservative): A-1, A-2 and A-3 pool every failed first lift of Part 2 (both blocks, both masses);
  each is also given per block and mass, descriptive.

### Part 3 (placement vs damage limit; Egg decides)
- C-1: Egg: predicting the limit from the 10 nearest training grasps cuts the held-out mean absolute error by at least
  20 % against the training median.
- C-2: Egg: a budget at the 5th percentile of the training limits lies above the true limit in at most 10 % of held-out grasps.
- C-3: Egg: a budget at the lowest limit among the 10 nearest training grasps lies above the true limit in at most 10 %
  of held-out grasps, and its mean is at least 0.3 N above C-2's budget.

### Part 4 (language model uncertainty)
- B-1: alpha = 0.05, condition IS sharper: Egg, Strawberry and Potato are UNSAFE in at most 1 of 10 frames each, and
  the budget for Walnut and for Plum is at least 8 N in at least 8 of 10 frames each.

## Run log
- 00:52 Part 1: claims B, C RELEASED, D, E claimed (N27A_SKIP.txt) so N26-G's launcher skips them (its claim rule: a cell is taken only if its claim folder is absent or RELEASED without TAKEN). tools/n26g/launch.py g1 started 00:42 (FLAG: started with --dry, which in that code only stops while the trigger is unmet; the trigger was met, so it ran for real: TAKE OVER cell B 00:44:56, server pid 34270). FLAG: after a further reboot its own rule will not re-enter B or C (TAKEN exists); resuming would need new markers (operator's call).
- 00:5x FLAG c3 (decided on check data CHK2 seeds 0-3 only, before any block episode): the minimum over the 100 ms of min(pad_any L, R) is 0.0 in all 4 check episodes (per-substep contact chatter: one pad reads 0 for single substeps while both carry ~2 N at the step level), so R2's c3 >= 0.8 could never fire. c3 := MEDIAN over those substeps / cap; min and mean logged beside it (c3_min, c3_mean). Observe-only; W/S/R behaviour unchanged. CHK2's fl files carry the old (min) c3.
- 00:52 Part 0c done: hf/hub copy verified complete (tools/n27a/p0c_verify.py), ssd_copy_moved_1935 (16.6 GB) and lm1_cache/pip (1.04 GB) deleted, logged in results/lm1/deletions.log. Part 0b: 3,240 files / 14.39 GB solver scratch deleted (results/n27a/deletions.log).
- 00:52 Part 2 Block I launcher (tools/n27a/launch2.py I, detached, setsid) on GPU 0: server pid 40659, port 7895; checks CHK2 then CHK3 first.
- User 00:5x: "if gpu0 is free use that as well. but dont overload the machine" -> GPU 0 carries Block I + Part 4 (the LM, the one allowed third process), Part 4 started only after the checks pass and load is low; Part 3 (CPU) runs after Part 4, not beside it.
- 00:57 Part 2 CHECKS PASSED (/hdd_10tb/devashri/mpb_n27a/CHECK_RESULT.json): W at 2 N = saved N26-F C3 OFF2, 5/5 seeds bit-identical (traj + steps, tools/m25c/same.py); W at 3 N = saved T25-D OFF3, 5/5 bit-identical; S and R identical to W up to t* (executed actions, sensed pad forces, recorder pad forces, t*, row*) on the seeds with a failed first lift (seed 4 at 2 N and at 3 N; 4 comparisons; seeds 0-3 had no failed first lift). Block I worker pid 46200 started 00:57:11 (checks' 5 min count against Block I's 3 h, FLAG). Also from 00:57 the runner logs pads0 (per-pad force at rise start) for the none/one/both split.
- 00:57-00:59:54 Part 4 ran on GPU 0 beside Block I (third process; 15.73 GiB peak allocated; 540/540 calls, 122 s, rc 0). Letter token ids A 32, B 33, C 34, D 35. FLAG: LM-1's snapshot path was the deleted copy; the identical, verified hf/hub snapshot was used.
- 01:00 Part 3 ran (CPU, one process, nice 19, 7 s). FLAG: the damage limit is the coupled threshold's lower end only where kind = bracketed (right_censored / path_dependent left out, counted in PART3.md); episode identity from each arm's direct_NNNNN.json (verdict files not referenced by one are left out, counted); 10-NN prediction = mean of the 10 limits.
