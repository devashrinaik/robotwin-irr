# N27-D NOTES — offline re-analysis of the damage limits (processor only; saved verdict files; nothing re-solved)

Written 27 Nov, before Part C was computed. The COUPLED version of this data has already been seen (N27-A PART 3:
C-1 NOT HELD on the egg with the coupled limit, object-frame distance, 10 nearest grasps).

## Readings (registered before Part C; point estimates decide; a miss is recorded as a miss)

- D-1, Egg, RAW: the median limit difference among near-identical pairs is at most half that among random pairs.
- D-2, Egg, RAW: the symmetric features cut held-out error by at least 20 % against the training median.
- D-3, Egg, RAW (this one decides): at some f where FIXED permits nothing, PLACE permits at least 20 % of held-out
  grasps with at most 7.5 % of them DAMAGING.
- D-4, Egg, RAW: the same as D-3 for GAP.
- Strawberry and Potato are reported the same way without a verdict.

## Choices where the brief gives no rule (conservative option, and why)

- Source. Per grasp: the scorer's per-episode files results/*/assessment/<arm>/direct_NNNNN.json (as N27-A PART 3),
  plus the grasps of <arm>/episode_NNNNN.json that are not in direct_ (these are the filled-in, origin "estimated",
  kind "neighbor_median" ones). Episode = (arm folder, NNNNN). Verdict files in cache/ that neither file references
  have no episode identity: counted and left out (as PART 3).
- One record per distinct grasp: key (object, arm folder, episode, both contact points rounded to 1e-6 m). Every
  repeat seen in the survey had the same solver configuration (compatibility hash), so a repeat is dropped; a repeat
  with a different configuration would be counted and dropped as well (first one kept), and logged.
- "Limit" = the lower end of a DIRECT BRACKETED threshold (kind bracketed, grasp origin direct). Filled-in
  (neighbor_median) limits are kept in the record table, flagged, never a target and never a status (UNRESOLVED).
- Gripper setting = (actuator_limit_N, kp_N_m) of the COUPLED threshold record for that grasp (the RAW one carries
  actuator_limit_N = null by construction).
- Status at f (C3): right_censored -> SAFE if f <= lower else UNRESOLVED; left_censored -> DAMAGING if f >= upper
  else UNRESOLVED; path_dependent / failed / neighbor_median -> UNRESOLVED.
- Folds: the PART 3 procedure (episodes of the object sorted, numpy default_rng(0) permutation, dealt round robin into
  five) applied to every episode in this record table (FLAG: the episode set is larger than PART 3's, so fold
  membership is not identical to PART 3's). The same folds serve C2 and C3, RAW and COUPLED.
- Symmetric-feature scaling ("unit spread"): each feature divided by its standard deviation over the training
  targets of that fit (training fold, or the PLACE fit set).
- Line angle = angle between the line p1-p2 and the long axis, 0 to 90 degrees (a line has no direction).
- PLACE / GAP: the held-aside 20 % = ceil(0.2 x training episodes), chosen with numpy default_rng(100 + fold); the
  predictor is fitted on the remaining training episodes; the SAME fitted predictor (not a refit on all training
  folds) then scores the held-out fold, so that the chosen margin applies to the predictor it was chosen for. An m
  "works" only if at least one held-aside grasp is permitted at that m (a vacuous 0 of 0 does not count); the DAMAGING
  share is over all permitted held-aside grasps (UNRESOLVED ones in the denominator).
- FIXED: DAMAGING share over training-fold grasps whose status is SAFE or DAMAGING; permit all held-out grasps if <= 5 %.
- "FIXED permits nothing" at f = FIXED permits no held-out grasp in any of the five folds.
- C1 random pairs: 100 000 pairs of distinct-episode targets drawn with numpy default_rng(0).
- C1 "agree within 2 mm": |dz1|, |dz2|, |dr1|, |dr2|, |dw| each <= 2 mm and |dphi| <= 10 degrees (z1 <= z2 ordering
  with r carried along, so a finger swap is already removed).
- Bootstrap: 10 000 resamples of episodes, numpy default_rng(0); pairs (C1) are weighted by the product of their two
  episodes' multiplicities; C2/C3 differences are paired (same resampled grasps).
- Egg mass multiple (C3): need per finger at x1 = m g / (2 x 0.5) = m g; multiple = f / (m g). m = 1030 kg/m^3 x the
  volume of the simulator's collision mesh (runtime/libero_assets/chicken-egg/part000.obj, density from chicken-egg.xml),
  g = 9.81. Arithmetic, not a measurement.

## Run log

- 02:40 Parts A, B started: nice 19, ionice -c 3, 2 threads (tools/n27d/n27d.py AB)
- 02:42 FLAG: first A/B run located the egg axis through the vertex mean and judged the ends by mean radius, which put the blunt end at -z; the mesh's vertex density is uneven, so the axis now passes through the volume centroid and the ends are judged by the widest radius 60-85 % of the way to each tip (volume centroid +0.71 mm on z, radius profile fuller at +z). A/B rerun before Part C.
- 02:42 Part C started (tools/n27d/n27d.py C), nice 19, ionice -c 3, 2 threads; readings above unchanged.
- 02:44 Part C done in 71 s (rc 0). One process throughout, nice 19, ionice -c 3, 2 threads; N27-B's processes and files untouched. Free space /ssd_4TB above 20 GB.
- Results: D-1 NOT HELD (near / random median |ΔY| 0.95); D-2 NOT HELD (cut +3.0 %); D-3 NOT HELD; D-4 NOT HELD.
- FLAG (reading the C3 table): the rules' DAMAGING share counts UNRESOLVED grasps as permitted but not DAMAGING, as the brief defines it. RAW egg brackets are wide (median 1.49 N), so between 3.5 and 4.5 N most grasps are UNRESOLVED, not DAMAGING, and FIXED permits every grasp up to 4.5 N. FIXED permits nothing only at 5.0 N, where PLACE permits 0.5 % and GAP 0.3 %.
- FLAG (A3): the interval on the median of (C − R lower) − 500 x compression is a single value. The closure is sampled in fixed steps, so the difference takes a handful of discrete values and the median does not move under resampling.
