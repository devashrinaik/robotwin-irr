# M25-H — NOTES (host 48, started 2026-11-25 ~15:35 CST)

Where the brief gives no rule I take the conservative option and write down why (marked FLAG). New code only in
tools/m25h, new output only in results/m25h. M25-E's scoring and M25-G keep running. M25-H runs on the card M25-G's
server is not on.

## Readings (registered before any policy run)
- **S-1:** on Potato AND on CherryTomatoW30L40, success(SEARCH) − success(REC) ≥ 0.30 × n on the paired seeds 0–49
  (complete seeds only): ≥ 15 of 50 for each of the two foods.
- **S-2:** on Potato AND on CherryTomatoW30L40, |success(MEMORY) − success(CEN3)| ≤ 0.15 × n on seeds 10–49 (n 40:
  ≤ 6 successes apart). FLAG: "within 0.15" read as an absolute difference of rates.
- Walnut is reported without a bar.
- Point estimates decide; a miss is recorded as a miss.

## Forms (tools/m25h/m25h_runner.py, class Search)
- **Fork:** M25-C Part 1's REC fork points (results/m25c/p1_<food>/forkpoints, the query snapshot before the first
  closing command), seeds 0–49. The restored plan runs as in REC up to the first closing command; the wrapper takes
  over at that step. REC = M25-C Part 1's REC; CEN3 = M25-E's CEN3 (privileged, beside).
- **The wrapper reads only:**
  - the finger joint gap q1 − q2;
  - the contact normal force on each pad geom (finger1/2_pad_collision; any contact on that pad except the other pad.
    FLAG: a pad sensor cannot tell what it touches);
  - the hand's own pose (grip site, and the pad positions for the pad axis).
  The object's position is never read by the wrapper. It is logged only to measure the push for the table.
- **Axes** fixed at the takeover:
  - across u = the horizontal unit vector from pad L to pad R;
  - along v = z × u;
  - fork pose P0 = the grip-site position at the takeover.
- **Cap:** 3 N from the takeover to the end of the episode, as CEN3 (recorder limit 3 N).
- **One try at offset (along, across) mm:**
  1. **Move** with the gripper open: up 10 mm, over to P0 + offset (+10 mm), down to P0 + offset. FLAG: at the first
     closing command the hand is at the table (grip site about 10–20 mm up). In the CPU check, sliding sideways at
     that height dragged the fingertips: 60-step stalls, 15 mm short. Steps are at most 1 mm (≤ 2 cm/s, FLAG: M25-E's
     limit), and each waypoint runs until within 1 mm or 60 steps. (0, 0) = no move.
  2. **Close** with the arm still, until both fingers have moved ≥ 1 mm and stopped (< 0.1 mm per step), at most 100
     steps.
  3. **Good grasp** (the brief's test; fully closed gap = 0 mm from the joint limits):
     - both pads report contact and the gap is ≥ 5 mm;
     - then lift 10 mm at 1 cm/s (20 steps) and hold 0.3 s (6 steps);
     - both pads still report contact and the gap changed by < 1 mm.
  4. **Good:** lower 10 mm at 1 cm/s; clear the plan (fresh query); keep the 3 N cap.
  5. **Not good:** open (arm still, until the fingers stop; at most 100 steps), then the next offset.
- **All 17 fail:** open, return to P0 (up, over, down), clear the plan and query fresh, cap stays 3 N; marked
  "search failed". FLAG: "resume the policy unchanged" read as no further wrapper action. The old chunk is not
  replayed because the scene has changed.
- **Step budget (FLAG):** the episode's 600-step limit counts policy steps only; wrapper steps are added and reported
  as "time added" (wrapper steps × 0.05 s). In the CPU check, one try took about 70–190 steps, so 17 tries could
  never fit inside 600.
- **MEMORY:**
  - per food, the per-axis median of the offsets SEARCH accepted on seeds 0–9 (FLAG: component-wise median; it may
    lie off the 17-point list), written to results/m25h/p1/memory.json before any MEMORY episode;
  - seeds 10–49: the first try at that offset, then the SEARCH order (an identical entry skipped);
  - if SEARCH accepted none on seeds 0–9 for a food: memory = (0, 0) (FLAG), so MEMORY = SEARCH there.
- **CEN3 check:** seeds 0–4 of each food rerun with tools/m25e/m25e_runner.py's Episode unchanged
  (results/m25h/chk_<food>/CEN3) and compared array by array with results/m25e/p1_<food>/CEN3 (tools/m25c/same.py).
  If any of the 15 differs, CEN3 is rerun on all 50 seeds of every food in the same launch.
- **Per episode logged:** every try (offset, move steps and residual, close steps, gap, pad forces, lift result, why
  rejected); accepted offset; wrapper steps; push = the object's displacement from the takeover to the end of the
  search (privileged, logging only); search failed; policy reopen commands.
- **Table per food and arm:**
  - success; stable grasps (100-row two-pad run, tools/m25c/stage.py);
  - tries per episode; accepted offset (median and quartiles per axis) beside M25-E's true correction (CEN, along and
    across);
  - time added; push; search failures;
  - paired success differences against REC (all 50 seeds) and against CEN3 (seeds 10–49), with a paired bootstrap 95 %
    interval.
- **Launch:** one server and 4 workers, nice 19, on a card running none of our servers; gate 8,682 + 2,048 MiB; server
  as F5; port 7871; GPU cap 2.5 h from SERVING (at the cap, the table from complete seeds, said so).
  - Order: CEN3 checks, then SEARCH seeds 0–9 (all foods), then memory.json, then per food SEARCH + MEMORY on seeds
    10–29, then 30–49 (CEN3 0–49 added if the check failed).

## Run log
- 15:36–15:45 CPU checks (stub policy, results/m25h/cpucheck, test only).
  - Fixed before any policy run: sideways moves at table height stalled (now up, over, down), and the 600-step budget
    (now policy steps only).
  - After the fixes: Walnut s0 accepted (−20, 0) after 7 tries; CherryTomato s0 accepted (−30, 0) after 13; Potato
    s0 and s1 failed all 17. Push over the search 3–33 mm.
- 15:39:55 Launch (launcher pid 1141885): GPU 1 (free 24,459 MiB >= 10,730 -> GO; GPU 0 excluded: M25-G server), port 7871, SERVING 15:40:10, cap 18:10:10. /ssd_4TB 38 GB free.
