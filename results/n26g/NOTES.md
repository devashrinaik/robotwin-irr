# N26-G — LAD4: hold test from the contact-point shift, a limit that never returns to stock, open before lowering (pi05_libero)

Brief received 2026-11-26 ≈ 19:45 CST, forwarded by the N26-F session (forwarding = the user's approval). Written before the
first policy run. Rule followed where the brief gives one; where it gives none, the conservative option is taken and
marked **FLAG** below.

## Where things are

- Code (new files only): `tools/n26g/` — `n26g_runner.py` (LAD4 + loggers + child), `launch.py` (one per card),
  `env.sh` (every cache on /hdd_10tb), `cpurun.sh`, `cpucheck.py` + `cpucheck_eval.py` (CPU checks), `table.py` (PART tables).
  Existing code is imported unchanged (N26-D `n26d_runner.py` → N26-C, T25-D, …; N26-F `p5_runner.py` for OFF2).
- Run data: `/hdd_10tb/devashri/mpb_n26g/<stage>/<arm>/` (traj, steps, queries, sense, sub, tp, arrive), jsonl, launcher
  logs, claims, per-card GPU seconds. Pointer: `results/n26g/DATA_POINTER.txt`. Tables: `results/n26g/PART<cell>.md`.
- CPU check: `results/n26g/CPUCHECK.md`.

## Arms

- **LAD4** = N26-C `Lad2.run` copied into `tools/n26g/n26g_runner.py` with exactly the five changes; LAD2's behaviour is
  logged beside each change (never used):
  1. **Hold test.** A test lift holds iff at the end of the 26-step lift both pads sense contact (pad_any > 0, the same
     sensed two-pad test LAD2 uses to end a close) AND the contact point moved ≤ 3.1 mm since the start of the lift.
     Contact point = force-weighted point of the pad–object contacts, expressed in the pad geom's frame; start = state
     after the last settle step, end = after the 26th lift step; mean of the two pads (pads without a contact point at
     both ends are left out; none on either pad → no value → not held). This is N26-F Part 1 table 1b's "contact-point
     shift magnitude, mean of 2 pads" with its threshold ≤ 3.1 mm; the code reproduces Part 1's values exactly on 508
     replayed lifts (CPUCHECK). Logged beside: LAD2's verdict (`holds_lad2`: both pads > 0.5 N and gap > 5 mm).
  2. **The limit never returns to stock.** From the first closing command to the end of the episode the closing-force
     limit is set at every substep (2 ms) from the ladder's state: 1.5 N before any hold (outside a close, which runs as
     change 4), the carrying cap after a hold, never above the 4 N ceiling. Opening changes nothing. LAD2's latch
     (switch gap = width + 4 mm; un-latch on opening = stock 20 N) is removed; the cap LAD2 would have had is logged per
     substep (`tp/…npz` `old_cap`).
  3. **Open before lowering.** After a test lift that does not hold (and a next level exists): open (gripper −1, arm
     still) until neither pad senses contact, then until the gap is 2 mm wider than at that moment; lower the hand to its
     height before the lift (LAD2's lowering profile) with the gripper still commanded open; then close at the next
     level (no new offset move). Logged beside: what LAD2 would have done ("lower squeezing, next level").
  4. **First contact at the level under test.** A close runs at 3 N until either pad senses contact (checked at every
     substep, in the force-limit hook); from that substep the cap is the level under test (1.5 N at the first level); for
     the 4 N level the cap stays 3 N until both pads sense contact, then 4 N.
  5. **Commit or decline.** Levels 1.5, 2, 3, 4 N; carrying caps 1.5→2, 2→3, 3→4, 4→6 N; ceiling 4 N for every object
     (typed in). Commit at the first level that holds if its carrying cap ≤ 4 N. Decline (open, retreat 5 cm as LAD2,
     the episode ends there, so no further closing command is acted on) if every level was tested after a close that
     ended in two-pad contact and none holds, or if the level that holds has a carrying cap above the ceiling (only
     4 N → 6 N). A close that ends without two-pad contact (at any level): open and resume (LAD2's open1); at the next
     closing command the routine restarts (offset move, 1.5 N). Not a decline.
  Unchanged: stored offset (−20, 0) mm, the move, the lift (26 steps, 10 mm), settle, close stop rule, retreat.
- **OFF3** T25-D Offset (3 N from the fork); **OFF2** the same with a 2 N cap (N26-F block C `Offset2`); **OFF20** N26-C
  Offset20 (stock 20 N); **LAD2** N26-C Lad2 (identity check only). All unchanged.
- Every arm: hidden mass × K at the fork (body mass and principal inertia, N26-D's `Mass` mixin, unchanged). Read-only
  logs added: per substep the closing-force limit on each finger (`sub/`); per step the executed action, finger qpos/gap,
  pad_any per pad, pad–object normal sums, contact points (world) and pad poses, wrist force/torque
  (`gripper0_force_ee`, site frame) + site rotation, object COM (privileged, logged only) (`sense/`). All read from the live
  simulator after each step (no mj_forward, no rendering in rollouts). Per query (as before): both images, state, prompt,
  noise seed, chunk, simulator snapshot (`queries/`); every wrapper decision with its step (`tp/…json`, jsonl).

## Cells (one launch per cell; arms interleaved per seed; order ID, A, B, C, D, E)

| cell | object | mass | fork points | seeds | arms |
|---|---|---|---|---|---|
| ID | Egg | × 1 / × 6 | F2 (results/f2/full/forkpoints) | 0–4 | OFF3, LAD2, OFF2 (× 1); OFF20 (× 6) — identity check |
| A | Strawberry | × 1 | N26-C (results/n26c/p1_Strawberry/forkpoints) | 0–49 | LAD4 |
| B | Egg | × 4 | F2 = N26-D Part 1's 50 | 0–49 | LAD4, OFF2, OFF3, OFF20 |
| C | Egg | × 6 | same | 0–49 | LAD4, OFF2 |
| D | Egg | × 1 | F2's 100 | 0–99 | LAD4 |
| E | Potato, CherryTomatoW30L40 / Walnut | × 1 | M25-C (results/m25c/p1_<obj>/forkpoints) | 0–49 / 10–49 | LAD4 |

Saved arms shown beside (after the identity check): Strawberry LAD2 (N26-D P2), OFF3 (N26-C P1); Egg × 6 OFF3, OFF20,
LAD2 (N26-D P1); Egg × 1 OFF3 (T25-D, 67/100), LAD2 (N26-C P2), OFF2 (N26-F block C, seeds 0–49); Potato /
CherryTomatoW30L40 / Walnut LAD2 (N26-C P2), OFF3 (T25-D), OFF2 (block C: Potato, CherryTomatoW30L40). Identity check: the
ID cell reruns OFF3, LAD2, OFF2 at × 1 and OFF20 at × 6 on seeds 0–4 with the N26-G runner and compares array-by-array
(tools/m25c/same.py) with the saved runs; a saved arm is shown only beside a passed check of its arm (OFF2: if block C's
Egg seeds 0–4 exist when the tables are written).

## Readings (registered here before the first policy run; point estimates decide; a miss is recorded as a miss)

Definitions used: *recorder* = the privileged per-substep log (traj/). *Rise* of a test lift = object COM height at the
last substep of the lift − at the last substep before the lift (Part 1). *Recorder verdict* = rise ≥ 7 mm AND both
recorder pad–object forces > 0 at the last substep of the lift (Part 1's CAME UP). *Sustained two-pad squeeze* =
min(L, R) of the recorder pad–object forces held for 100 consecutive substeps (0.2 s), N26-D's definition.
*Limit in force* = the closing-direction force limit on each finger at that substep (sub/ and tp/).

- **K-1, hold test:** over all LAD4 test lifts (all cells), no lift is judged "holds" while the object has risen less
  than 2 mm, and the sensed verdict agrees with the recorder's (rose at least 7 mm with both pads on it) in at least 0.97
  of lifts. The recorder is used for this check only.
- **K-2, limit:** in every LAD4 episode, at every substep after the first closing command, the limit in force is at most
  the authorised level and at most the ceiling (zero substeps at the stock limit); and the sustained two-pad squeeze is
  never more than 10 % above the limit in force, the lowering phase included.
  Measured as: (a) every substep from the first closing command: both fingers' limit ≤ 4 N, none at 20 N, and equal to
  the schedule of changes 2/4 (the authorised level: 1.5 N before a hold, the level under test from first contact in a
  close / 3 N before first contact (change 4), the carrying cap after a hold) — the number of substeps at 3 N before
  first contact while 1.5 N is the last authorised level is reported separately (**FLAG**: change 4 requires them);
  (b) every 100-substep window starting at or after the first closing command: min over the window of min(L, R) ≤ 1.1 ×
  the highest limit in force in that window; windows touching a lowering phase ('lower', 'lower4') reported separately.
- **K-3, needs less:** Strawberry LAD4 at least 45 of 50, with sustained squeeze at most 2.2 N in every episode.
- **K-4, needs more:** Egg × 4: LAD4 at least OFF3 − 3 successes, and LAD4 at least OFF2 + 15 successes, of 50.
- **K-5, decline:** Egg × 6: LAD4 declines in at least 0.70 of the episodes in which both pads reach the egg (recorder:
  both pad–object forces > 0 at one substep after the fork); sustained squeeze at most 4.4 N in every episode; at most 1
  episode "lifted then lost" (N26-D outcome).
- **K-6, no harm:** Egg × 1: LAD4 at least OFF3 − 5 of 100 (OFF3 is 67, so ≥ 62). Potato and CherryTomatoW30L40: at least
  45 of 50 each.

A reading whose cell is incomplete (cap) is reported as not met, with the episode count.

## Tables (results/n26g/PART<cell>.md, written as each cell ends; tools/n26g/table.py)

As N26-D Part 1 (success / declined / lifted then lost / never lifted / other; sustained squeeze; level chosen; carrying
cap; test lifts and closes per episode); per episode: wrapper steps, attempts, whether the 600-step end came while the
wrapper was acting; peak pad force in the first 100 ms (50 substeps) after first contact after the fork, LAD4 vs LAD2 on
the same seeds; after each hold: weight from the change in wrist vertical force (world z, step before the lift → 4 steps
after its end, as Part 1) vs the true weight (logged only); every reading on all seeds and split into seeds 0–24 and ≥ 25;
paired differences with bootstrap 95 % intervals (10 000 resamples, seed 0).

## Operations

- Cards: g1 = GPU 1 (port 7893), g0 = GPU 0 (port 7894). A card starts only when N26-F's block C has finished on it:
  `tools/n26f/launch5b.py <card>` no longer running AND `results/n26f/<card>/launch.log` has a ' <card> END ' line after
  its last ' <card> START server' line (the 19:33:05 g1 END before the 19:35:04 restart does not count; checked by
  `launch.py --dry` at 19:59: g1 not triggered, g0 not triggered).
- GPU gate: free ≥ 8794 MiB (measured peak server + worker, N26-F) + 2048 MiB, polled every 60 s. One server and one
  worker per card; nice 19, ionice -c 3, 2 threads per process. GPU cap 3 h per card (worker seconds on that card).
- Guards: MemAvailable ≥ 16 GB, /ssd_4TB ≥ 20 GB, /hdd_10tb ≥ 40 GB free, own server ≤ 10 024 MiB.
- Environment of every process: HF_HUB_OFFLINE=1, HF_TOKEN / HF_TOKEN_PATH unset, HF_HOME, HF_HUB_CACHE,
  TRANSFORMERS_CACHE, XDG_CACHE_HOME, TMPDIR, CUDA_CACHE_PATH, MPB_RUNTIME_ROOT (+ Triton/Inductor/Warp/torch/pip/uv/conda
  caches) under /hdd_10tb/devashri/mpb_n26g (checked by the launcher before anything starts). OPENPI_DATA_HOME stays at
  /ssd_4TB/devashri/mpb/external/openpi_data, read only: after the CPU checks no file there is newer than
  tools/n26g/env.sh (re-checked at the end).
- Kill by pid only: the launcher stops only the process groups it started.

## FLAGs (interpretations; conservative option where the brief is silent)

1. **Hold test contact point** uses the pad–object contacts (Part 1's signal, as the brief says), not every contact on
   the pad; "both pads sense contact" uses pad_any > 0 (LAD2's sensed two-pad contact). No contact point on either pad at
   both ends → not held (the conservative verdict).
2. **3 N before first contact vs "at most the authorised level".** Change 4 sets 3 N until first contact, above the
   1.5 N authorised before a hold; change 4 is taken as the authorisation for those substeps. K-2 counts them separately.
3. **Closes after a hold** (the policy re-closing later in the episode) run at the carrying cap from the start (no 3 N
   phase): change 2 forbids a limit above the carrying cap after a hold.
4. **Lowering after a hold** keeps LAD2's lowering with the grip (at the carrying cap): change 3 is about failed lifts;
   "nothing else changes". K-2's squeeze test includes it.
5. **Decline when no level holds** no longer requires two-pad contact at the end of the last lift (LAD2 opened and
   resumed if contact was lost there): change 5 lists the only non-decline case (a close that ends without two-pad
   contact). LAD2's choice is logged (`lad2_would`).
6. **A level-4 hold always declines** (carrying cap 6 N > ceiling 4 N), so LAD4 commits only at 1.5, 2 or 3 N; the 4 N lift
   is still run (the brief lists 4 N among the levels) and its verdict logged.
7. **Open before lowering**: if contact persists while the fingers are fully open (rest) or for 100 steps, the hand is
   lowered anyway with the gripper open (logged as `rest_contact_persisted` / `max_steps_contact_persisted`; none in the
   CPU check). A miss at a higher level's close → open and resume, the routine restarts at 1.5 N (LAD2's rule).
8. **The close stop rule is unchanged** (fingers both moved ≥ 1 mm and both < 0.1 mm per step, or 100 steps). With 1.5 N
   from first contact, the fingers can move slower than that and the close may end "at rest" or at 100 steps without
   two-pad contact; seen in the CPU check (Egg × 1 seed 1, × 4 seeds 0/1, × 6 seeds 0/1, where one pad already touched
   the egg during the move). Not changed (not in the brief); it will show in the outcomes.
9. **Identity check** on seeds 0–4: OFF3, LAD2, OFF2 at × 1 and OFF20 at × 6 (one per saved arm kind), as an ID cell before
   cell A on the first card (≈ 20 episodes). LAD2 is not rerun at × 4 (not in the cells): cell B's peak-force
   comparison has no LAD2 column.
10. **A cell stopped by one card's cap** is released; the other card may resume it once (finished episodes kept, the two
   cards never run it at the same time). The brief forbids dropping episodes and gives the cap per card.
11. **Scoring queue (updated 20:10 after the coordinator's message of 20:07).** N26-F's lanes were restarted as
   tools/n26f/score2.py A/B (at most two lanes; no third scorer is started by N26-G). score2 reads
   results/n26f/score_front.json at every scan. `tools/n26g/front.py` (pid 2938190) adds Strawberry_LAD4 (after cell A
   is complete), then Egg_m4_LAD4 and Egg_m4_OFF3 (after cell B is complete) to that file, with assessment folders under
   results/n26g/assessment, and exits once all three are queued. "Exists" = the cell is complete (all 50 seeds written);
   a cell left incomplete at a cap is not queued (recorded). score2 runs no arm_done check on these items: N26-G runs
   its own count check of the scored episodes against the 50 rollouts when the tables are written.

## Log

- 19:48 started building on CPU. 19:55–20:05 CPU checks (22 LAD4 stub replays over 7 sets, 0 errors; all five changes
  pass; LAD2/OFF3/OFF20 replays through the N26-G runner bit-identical to their saved runs) → CPUCHECK.md.
- 20:10 front.py started (scoring queue, FLAG 11).
- 20:01 launchers started, waiting for their trigger: `tools/n26g/launch.py g1` (pid 2887334), `g0` (pid 2887335);
  stdout /hdd_10tb/devashri/mpb_n26g/g{1,0}_launch.out, events /hdd_10tb/devashri/mpb_n26g/launch.log.
  tools/n26g/table.py tested on the CPU-check replays (scratch output /hdd_10tb/devashri/mpb_n26g/tabletest, not results).
