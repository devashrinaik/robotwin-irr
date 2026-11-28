# N26-D Part 0 — housekeeping (approved)

**a. T25-C's unfinished CherryTomatoW30L40_CEN3 scoring.**
- tools/n26d/part0a.py deleted, in each cache entry's case/ folder, the solver files not listed in that entry's artifacts.json.
  - These are CalculiX scratch: case.frd, .dat, .12d, .rout, .sta, .cvg, solver log, spooles.out.
  - Result: **740 files, 30.40 GB freed**. The folder went from 33 GB to 4.1 GB, and /ssd_4TB from about 55 to 81 GB free.
- Kept:
  - all 74 verdict files
  - all 22 direct_*.json
  - inputs.json
  - every curve, grasp, provenance and artifact-listed file
- The 17 cache entries without artifacts.json are left whole. Their solves were cut off at T25-C's 12 h cap.
- There is no summary.json and there are no episode files: that queue never reached its donor pass.
- Log: results/n26d/deletions.log.

**b. T25-D's queue** (log: results/n26d/stops.log).
- 12:03:30: SIGTERM sent to febio4 pid 1272979 (running since 07:48) and pid 1280376 (since 08:23). These were Potato_OFF3 episodes 24 and 32. Ownership and working directory were checked first.
- 12:07:43: the arm closed (`Potato_OFF3 rc=0`, checks passed). In the same second tools/n26d/stopper.py sent SIGTERM to the queue (pid 4042934).
  - The queue had only logged "CherryTomatoW30L40_OFF3 -> folder"; no batch was started and no folder created.
  - T25-D's PART2.md and DONE.md were not written, because the queue writes them only at its own end.
- **The two killed grasps did not come out unknown.** The benchmark scored each from its valid prefix:
  - rc −15, raw and coupled both "safe" (cache b499c2…, 1c05ad…).
  - T25-D's own row therefore reads: 50 episodes, 49 with a scored grasp, raw 39 safe / 0 damaged / 11 unknown (per episode).
  - Recounted per grasp, with those two as unknown as the brief intended:

| T25-D Potato_OFF3 | grasps | safe / damaged / unknown | successes | no damaged | every grasp safe |
|---|---|---|---|---|---|
| raw, as scored | 123 | 109 / 0 / 14 | 50 | 50 | 39 |
| raw, killed → unknown | 123 | 107 / 0 / 16 | 50 | 50 | 37 |
| coupled, as scored | 123 | 109 / 0 / 14 | 50 | 50 | 37 |
| coupled, killed → unknown | 123 | 107 / 0 / 16 | 50 | 50 | 35 |

- Also stopped, as the user decided (asked 2026-11-26 ~12:00):
  - N26-C scorer lane B (pid 1324965) at 12:03:28. It was idle, waiting for T25-D.
  - N26-C lane A (pid 1324964) is stopped by the same stopper right after its "Egg_OFF3 ARM_DONE" line.
- Side effect: N26-C's finisher waits for a lane A END line, which will not come, so it will not write N26-C's DONE.md. It keeps refreshing N26-C's PART3.md every 10 min.

**c. Scoring order.** See NOTES.md and PART3.md.
- Not scored, per the brief: CherryTomatoW30L40, Plum and Walnut arms that close under a limit. Their damage forces (12.8, 30, 51 N) are far above any limit we apply.

**d. Disk guard.** tools/n26d/guard.py checks every 5 min and moves only when /ssd_4TB is below 35 GB free. Log: results/n26d/moves.log.

**e. pi0_libero checkpoint: not on this host.**
- The only openpi checkpoint here is pi05_libero, at external/openpi_data/openpi-assets/checkpoints/pi05_libero (12 GB).
- Public location: `gs://openpi-assets/checkpoints/pi0_libero`.
  - Named in openpi/src/openpi/shared/download.py:200 (dated 2025-02-06).
  - The README in our openpi copy lists only pi05_libero for LIBERO.
- Size: not established without a network request. Expected to be of the order of the local pi05_libero (12 GB); this is an estimate, not a measurement.
- Nothing was downloaded.
