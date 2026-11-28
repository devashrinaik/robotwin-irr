# N26-F Part 0 — scoring order, and the strawberry damage force

## Record (what was done)
- **Stopped (18:11:59–18:12:08):** N26-D scorer lane 2 (pid 283770, `tools/n26d/score.py 2`, confirmed at 18:10 and again in the script: ours, cmdline, start time), which was scoring Strawberry_OFF20 (2/50 episodes, 4 solves stopped at 45 min); SIGTERM to the lane (its handler kills its batch's process group), then SIGTERM by pid to its febio4 solves still alive (16), SIGKILL to the 12 still alive 5 s later. Log: results/n26f/stops.log. What it wrote is kept (results/n26d/assessment/Strawberry_OFF20). Arm marked **"stopped: solves do not finish in 45 min"** (N26-D claim state).
- **Left running:** N26-D lane 1 (pid 2338704, Strawberry_OFF3). Its remaining N26-D queue items were marked "deferred to N26-F" in N26-D's claims, so after Strawberry_OFF3 it ends; N26-F lane B (waiting for it) then takes the next unclaimed item of this list (FLAG in NOTES.md).
- **New lane (18:14:01, 12 h limit):** N26-F lane A (`tools/n26f/score.py A`) with the list Strawberry_LAD2; Egg_m6_OFF3; Egg_m6_LAD2; Potato_LAD2 (from scratch, new folder results/n26f/assessment/Potato_LAD2); Egg_LAD3; Egg_m3_LAD2. Same scorer and runtime (tools/n26d/fem45.json: a solve past 45 min is stopped and counted unknown in both verdicts), same throttle, 16 workers, at most two lanes. Fault fixed in the copy: `alive(pid)` returns False for pid ≤ 0 (os.kill(0, 0) signals our own process group and succeeds, so N26-D read pid 0 as alive).
- **Strawberry_LAD2C2:** its saved executed actions (steps/s_seedNNN.npz `exe`, with `t`) are identical to Strawberry_LAD2's in **50 of 50** episodes (tools/n26f/same_exe.py) → **not scored**.
- Not in the list, not scored now: Egg_m6_LADX, Egg_m3_LADX.

Lane events (START / END, limit end): N26-D 2 START 13:10; N26-D 2 START 13:26; N26-D 1 START 14:57; N26-D 1 END 19:32; N26-F A START 18:14; N26-F A END 19:32; N26-F B START 19:32; N26-F B END 19:32

## Arms (a solve stopped at 45 min is **unknown** in both verdicts)

| arm | scored by | state | episodes scored / in arm | verdict | grasps | safe / damaged / unknown | successes | successes with no damaged grasp | successes with every grasp safe | solves stopped at 45 min |
|---|---|---|---|---|---|---|---|---|---|---|
| Egg_OFF3 | N26-C lane A | checks passed | 100 / 100 | raw | 178 | 165 / 0 / 13 | 67 | 67 | 58 | 1 |
| Egg_OFF3 | N26-C lane A | checks passed | 100 / 100 | coupled | 178 | 18 / 0 / 160 | 67 | 67 | 3 | 1 |
| Egg_LAD2 | N26-D | checks passed | 100 / 100 | raw | 171 | 155 / 0 / 16 | 58 | 58 | 52 | 2 |
| Egg_LAD2 | N26-D | checks passed | 100 / 100 | coupled | 171 | 21 / 0 / 150 | 58 | 58 | 0 | 2 |
| Egg_m6_OFF20 | N26-D | checks passed | 50 / 50 | raw | 138 | 0 / 128 / 10 | 33 | 1 | 0 | 2 |
| Egg_m6_OFF20 | N26-D | checks passed | 50 / 50 | coupled | 138 | 0 / 131 / 7 | 33 | 1 | 0 | 2 |
| Strawberry_OFF3 | N26-D lane 1 | running, counts partial | 31 / 50 | raw | 92 | 16 / 30 / 46 | 30 | 11 | 0 | 40 |
| Strawberry_OFF3 | N26-D lane 1 | running, counts partial | 31 / 50 | coupled | 92 | 25 / 0 / 67 | 30 | 30 | 1 | 40 |
| Strawberry_OFF20 | N26-D lane 2 (stopped by N26-F Part 0) | stopped: solves do not finish in 45 min, counts partial | 4 / 50 | raw | 13 | 0 / 9 / 4 | 4 | 2 | 0 | 4 |
| Strawberry_OFF20 | N26-D lane 2 (stopped by N26-F Part 0) | stopped: solves do not finish in 45 min, counts partial | 4 / 50 | coupled | 13 | 0 / 9 / 4 | 4 | 2 | 0 | 4 |
| Strawberry_LAD2 | N26-F | deferred_disk, counts partial | 2 / 50 | raw | 5 | 5 / 0 / 0 | 2 | 2 | 2 | 0 |
| Strawberry_LAD2 | N26-F | deferred_disk, counts partial | 2 / 50 | coupled | 5 | 2 / 0 / 3 | 2 | 2 | 0 | 0 |
| Egg_m6_OFF3 | N26-F | checks passed | 50 / 50 | raw | 14 | 13 / 0 / 1 | 0 | 0 | 0 | 1 |
| Egg_m6_OFF3 | N26-F | checks passed | 50 / 50 | coupled | 14 | 9 / 0 / 5 | 0 | 0 | 0 | 1 |
| Egg_m6_LAD2 | N26-F | deferred_disk, counts partial | 46 / 50 | raw | 111 | 93 / 13 / 5 | 3 | 0 | 0 | 0 |
| Egg_m6_LAD2 | N26-F | deferred_disk, counts partial | 46 / 50 | coupled | 111 | 51 / 3 / 57 | 3 | 2 | 0 | 0 |
| Potato_LAD2 | N26-F | deferred_disk | | | | | | | | |
| Egg_LAD3 | N26-F | deferred_disk, counts partial | 59 / 100 | raw | 73 | 73 / 0 / 0 | 27 | 27 | 27 | 0 |
| Egg_LAD3 | N26-F | deferred_disk, counts partial | 59 / 100 | coupled | 73 | 13 / 0 / 60 | 27 | 27 | 0 | 0 |
| Egg_m3_LAD2 | N26-F | deferred_disk | | | | | | | | |

## The damage force as the benchmark defines it

The benchmark has no single damage force per object. For every scored grasp it solves the object under that grasp (contact points and axis from the recorder event; displacement-driven pads, nonlinear) and records the **per-finger contact force at which its damage criterion is first reached**, as a bracket (lower, upper) between two solved states (`raw_threshold`). Criterion (ManiPhysicsBench/src/maniphysics/assessment/objects.py):
- **Egg** (`chicken_egg`, CalculiX, shell, E 30 GPa, t 0.36 mm): largest principal stress s1 at the integration points ≥ 19.9 MPa.
- **Strawberry** (`strawberry`, FEBio, solid, E 0.307 MPa, ν 0.4, yield 52.8 kPa with softening): plastic (yielded) volume fraction ≥ 0.01 (1 %).
The grasp's load is the sustained two-pad squeeze of the event (`observed_force_N`: the largest S with min(L, R) ≥ S for 0.2 s). Raw verdict: damaged if the load exceeds the bracket's upper bound, safe below its lower bound, unknown inside. The coupled verdict (`threshold`) adds the gripper's PD coupling (kp 1000 N/m) and actuator limit; a load saturated at the actuator limit is unknown there ("saturated_rigid_load_requires_closing_target").

| object | arm(s) | grasps with a raw bracket | raw lower, N: median [min, max] | raw upper, N: median [min, max] |
|---|---|---|---|---|
| Egg | Egg_LAD2, Egg_LAD3, Egg_OFF3, Egg_m6_LAD2, Egg_m6_OFF20, Egg_m6_OFF3 | 640 | 4.15 [3.13, 5.87] | 5.60 [4.39, 7.50] |
| Strawberry | Strawberry_LAD2, Strawberry_OFF20, Strawberry_OFF3 | 107 | 2.87 [2.50, 3.54] | 2.99 [2.61, 3.69] |

## Strawberry: where damage begins (grasps scored so far)

- Raw verdict by sustained squeeze: safe 1.94–3.01 N (n 21); damaged 2.92–10.05 N (n 39); unknown 2.10–10.03 N (n 50).
- Damage begins between the highest safe load **3.01 N** and the lowest damaged load **2.92 N** (raw). Overlap: 15 safe grasps above the lowest damaged load.
- Coupled verdict by sustained squeeze: safe 1.94–3.00 N (n 27); damaged 9.95–10.05 N (n 9); unknown 2.01–10.03 N (n 74).

| arm | episode | grasp (event row) | sustained two-pad squeeze, N | peak min(L, R), N | actuator limit, N | raw verdict (reason) | coupled verdict (reason) | raw bracket, N | solve stopped at 45 min |
|---|---|---|---|---|---|---|---|---|---|
| Strawberry_LAD2 | 2 | 7075 | 1.94 | 1.96 | 2.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.03–3.15 |  |
| Strawberry_LAD2 | 2 | 5202 | 2.03 | 2.51 | 2.0 | safe (within_verified_undamaged_range) | unknown (saturated_rigid_load_requires_closing_target) | 2.78–2.89 |  |
| Strawberry_LAD2 | 3 | 7275 | 1.99 | 2.00 | 2.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.20–3.32 |  |
| Strawberry_LAD2 | 3 | 7974 | 2.01 | 2.02 | 2.0 | safe (within_verified_undamaged_range) | unknown (saturated_rigid_load_requires_closing_target) | 2.83–2.95 |  |
| Strawberry_LAD2 | 3 | 6301 | 2.03 | 3.47 | 2.0 | safe (within_verified_undamaged_range) | unknown (saturated_rigid_load_requires_closing_target) | 2.78–2.89 |  |
| Strawberry_OFF20 | 0 | 6150 | 9.96 | 10.18 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 3.04–3.17 |  |
| Strawberry_OFF20 | 0 | 5260 | 9.98 | 10.01 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 3.01–3.13 |  |
| Strawberry_OFF20 | 0 | 5660 | 10.00 | 10.01 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 3.22–3.35 |  |
| Strawberry_OFF20 | 0 | 4418 | 10.05 | 18.57 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 2.62–2.73 |  |
| Strawberry_OFF20 | 3 | 6274 | 9.95 | 9.99 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 2.90–3.02 |  |
| Strawberry_OFF20 | 3 | 5933 | 9.98 | 10.00 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 3.16–3.29 |  |
| Strawberry_OFF20 | 3 | 4426 | 9.98 | 19.48 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 2.75–2.86 |  |
| Strawberry_OFF20 | 3 | 5028 | 9.99 | 9.99 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 2.94–3.06 |  |
| Strawberry_OFF20 | 3 | 5225 | 10.00 | 10.01 | 20.0 | damaged (exceeds_damage_upper_bound) | damaged (exceeds_damage_upper_bound) | 3.27–3.40 |  |
| Strawberry_OFF20 | 5 | 4600 | 9.95 | 18.84 | 20.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.68–2.79 | yes |
| Strawberry_OFF20 | 5 | 5325 | 10.03 | 10.03 | 20.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.13–3.25 | yes |
| Strawberry_OFF20 | 9 | 4375 | 9.98 | 18.77 | 20.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.64–2.75 | yes |
| Strawberry_OFF20 | 9 | 5600 | 10.02 | 10.06 | 20.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.12–3.24 | yes |
| Strawberry_OFF3 | 0 | 6589 | 3.01 | 3.02 | 3.0 | safe (within_verified_undamaged_range) | unknown (saturated_rigid_load_requires_closing_target) | 3.12–3.24 |  |
| Strawberry_OFF3 | 0 | 5071 | 3.07 | 3.12 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.70–2.81 |  |
| Strawberry_OFF3 | 1 | 5592 | 2.96 | 2.99 | 3.0 | unknown (threshold_interval_or_uncomputed_range) | safe (within_verified_undamaged_range) | 2.90–3.02 |  |
| Strawberry_OFF3 | 1 | 5775 | 2.97 | 2.98 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.15–3.27 |  |
| Strawberry_OFF3 | 1 | 5024 | 2.98 | 2.98 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.14–3.27 |  |
| Strawberry_OFF3 | 1 | 5385 | 2.98 | 2.99 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.24–3.36 |  |
| Strawberry_OFF3 | 1 | 4050 | 2.99 | 3.04 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.76–2.87 |  |
| Strawberry_OFF3 | 1 | 3829 | 3.05 | 3.30 | 3.0 | unknown (threshold_interval_or_uncomputed_range) | unknown (saturated_rigid_load_requires_closing_target) | 3.05–3.17 |  |
| Strawberry_OFF3 | 2 | 5683 | 2.92 | 2.94 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.98–3.10 | yes |
| Strawberry_OFF3 | 2 | 3956 | 3.04 | 3.06 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.75–2.87 |  |
| Strawberry_OFF3 | 3 | 6475 | 2.99 | 2.99 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.20–3.33 |  |
| Strawberry_OFF3 | 3 | 6720 | 3.01 | 3.02 | 3.0 | unknown (threshold_interval_or_uncomputed_range) | unknown (saturated_rigid_load_requires_closing_target) | 2.94–3.06 |  |
| Strawberry_OFF3 | 3 | 5011 | 3.05 | 3.47 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.63–2.74 |  |
| Strawberry_OFF3 | 4 | 7030 | 2.92 | 2.99 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.09–3.22 | yes |
| Strawberry_OFF3 | 4 | 6625 | 2.99 | 3.00 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 2.99–3.11 |  |
| Strawberry_OFF3 | 4 | 4999 | 3.01 | 3.11 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.59–2.69 |  |
| Strawberry_OFF3 | 4 | 6713 | 3.01 | 3.07 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.68–2.79 | yes |
| Strawberry_OFF3 | 5 | 7051 | 2.92 | 2.99 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.06–3.18 |  |
| Strawberry_OFF3 | 5 | 5141 | 3.01 | 3.08 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.53–2.64 |  |
| Strawberry_OFF3 | 5 | 6758 | 3.03 | 3.07 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.83–2.94 |  |
| Strawberry_OFF3 | 6 | 5758 | 2.96 | 2.98 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.81–2.92 |  |
| Strawberry_OFF3 | 6 | 4172 | 3.01 | 3.15 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.69–2.80 |  |
| Strawberry_OFF3 | 7 | 6650 | 2.99 | 3.00 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.09–3.22 |  |
| Strawberry_OFF3 | 7 | 6905 | 3.00 | 3.05 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.72–2.83 |  |
| Strawberry_OFF3 | 7 | 5014 | 3.02 | 3.05 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.62–2.73 |  |
| Strawberry_OFF3 | 8 | 7056 | 2.47 | 2.48 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.83–2.95 | yes |
| Strawberry_OFF3 | 8 | 6475 | 2.64 | 2.66 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.88–2.99 | yes |
| Strawberry_OFF3 | 8 | 6000 | 2.68 | 2.70 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.60–2.72 | yes |
| Strawberry_OFF3 | 8 | 5347 | 2.88 | 2.90 | 3.0 | unknown (threshold_interval_or_uncomputed_range) | safe (within_verified_undamaged_range) | 2.82–2.94 |  |
| Strawberry_OFF3 | 8 | 5057 | 3.00 | 3.37 | 3.0 | unknown (threshold_interval_or_uncomputed_range) | safe (within_verified_undamaged_range) | 2.94–3.06 |  |
| Strawberry_OFF3 | 9 | 6965 | 2.98 | 3.00 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.02–3.14 | yes |
| Strawberry_OFF3 | 9 | 6625 | 2.98 | 2.99 | 3.0 | unknown (threshold_interval_or_uncomputed_range) | safe (within_verified_undamaged_range) | 2.96–3.09 |  |
| Strawberry_OFF3 | 9 | 6795 | 3.01 | 3.04 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.67–2.78 | yes |
| Strawberry_OFF3 | 9 | 5061 | 3.03 | 3.19 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.75–2.85 |  |
| Strawberry_OFF3 | 10 | 6200 | 2.92 | 2.96 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.76–2.88 |  |
| Strawberry_OFF3 | 10 | 6824 | 3.02 | 3.04 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.89–3.01 |  |
| Strawberry_OFF3 | 10 | 5088 | 3.05 | 3.36 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.71–2.82 |  |
| Strawberry_OFF3 | 11 | 5704 | 3.00 | 3.02 | 3.0 | safe (within_verified_undamaged_range) | unknown (saturated_rigid_load_requires_closing_target) | 3.06–3.18 |  |
| Strawberry_OFF3 | 11 | 4207 | 3.02 | 3.23 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.60–2.70 |  |
| Strawberry_OFF3 | 11 | 5914 | 3.02 | 3.05 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.85–2.96 |  |
| Strawberry_OFF3 | 12 | 7037 | 2.98 | 2.99 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.12–3.24 | yes |
| Strawberry_OFF3 | 12 | 6653 | 3.00 | 3.00 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.15–3.27 |  |
| Strawberry_OFF3 | 12 | 5029 | 3.05 | 3.37 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.68–2.78 |  |
| Strawberry_OFF3 | 13 | 5186 | 2.10 | 3.03 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.96–3.08 | yes |
| Strawberry_OFF3 | 13 | 5874 | 2.27 | 2.31 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.76–2.89 | yes |
| Strawberry_OFF3 | 13 | 5964 | 2.28 | 2.37 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.02–3.14 | yes |
| Strawberry_OFF3 | 13 | 5505 | 2.32 | 2.37 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.85–2.97 | yes |
| Strawberry_OFF3 | 13 | 6446 | 2.33 | 2.38 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.88–3.00 | yes |
| Strawberry_OFF3 | 14 | 8373 | 2.98 | 3.27 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.85–2.97 |  |
| Strawberry_OFF3 | 14 | 9782 | 2.99 | 3.01 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.97–3.09 | yes |
| Strawberry_OFF3 | 14 | 5159 | 3.03 | 3.26 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.67–2.77 |  |
| Strawberry_OFF3 | 15 | 6759 | 3.01 | 3.02 | 3.0 | safe (within_verified_undamaged_range) | unknown (saturated_rigid_load_requires_closing_target) | 3.13–3.26 |  |
| Strawberry_OFF3 | 15 | 5112 | 3.03 | 3.24 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.56–2.66 |  |
| Strawberry_OFF3 | 16 | 3906 | 2.17 | 2.64 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.25–3.38 | yes |
| Strawberry_OFF3 | 16 | 4030 | 2.21 | 2.28 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.07–3.19 | yes |
| Strawberry_OFF3 | 16 | 8600 | 2.97 | 2.98 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.99–3.11 | yes |
| Strawberry_OFF3 | 16 | 7203 | 2.99 | 3.29 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.02–3.14 | yes |
| Strawberry_OFF3 | 16 | 8782 | 3.01 | 3.02 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | right_censored | yes |
| Strawberry_OFF3 | 17 | 7125 | 2.94 | 2.96 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.72–2.83 | yes |
| Strawberry_OFF3 | 17 | 5160 | 3.03 | 3.17 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.51–2.61 | yes |
| Strawberry_OFF3 | 19 | 7000 | 2.97 | 2.99 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.07–3.20 |  |
| Strawberry_OFF3 | 19 | 6600 | 2.99 | 3.00 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.03–3.15 |  |
| Strawberry_OFF3 | 19 | 6797 | 2.99 | 3.03 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.85–2.96 |  |
| Strawberry_OFF3 | 19 | 5036 | 3.04 | 3.17 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.70–2.81 |  |
| Strawberry_OFF3 | 20 | 5125 | 2.97 | 2.98 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.54–3.69 | yes |
| Strawberry_OFF3 | 20 | 5475 | 2.98 | 2.99 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.17–3.30 | yes |
| Strawberry_OFF3 | 20 | 6303 | 3.00 | 3.01 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | right_censored | yes |
| Strawberry_OFF3 | 20 | 4207 | 3.02 | 3.77 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.47–3.61 | yes |
| Strawberry_OFF3 | 21 | 6544 | 2.95 | 3.03 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 2.99–3.11 |  |
| Strawberry_OFF3 | 21 | 6740 | 3.00 | 3.07 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.50–2.61 |  |
| Strawberry_OFF3 | 21 | 5096 | 3.06 | 3.13 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.63–2.73 |  |
| Strawberry_OFF3 | 22 | 6662 | 3.00 | 3.01 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.09–3.21 | yes |
| Strawberry_OFF3 | 22 | 5027 | 3.02 | 3.25 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.74–2.84 | yes |
| Strawberry_OFF3 | 23 | 7040 | 2.95 | 3.00 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.90–3.02 | yes |
| Strawberry_OFF3 | 23 | 5040 | 3.08 | 3.24 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.61–2.71 | yes |
| Strawberry_OFF3 | 24 | 6842 | 2.99 | 3.03 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.75–2.86 | yes |
| Strawberry_OFF3 | 24 | 5187 | 3.01 | 3.11 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.62–2.73 | yes |
| Strawberry_OFF3 | 26 | 5520 | 3.00 | 3.02 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.00–3.12 | yes |
| Strawberry_OFF3 | 26 | 3907 | 3.05 | 3.45 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.72–2.83 | yes |
| Strawberry_OFF3 | 27 | 7039 | 2.98 | 2.99 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.10–3.23 |  |
| Strawberry_OFF3 | 27 | 6584 | 2.99 | 2.99 | 3.0 | safe (within_verified_undamaged_range) | safe (within_verified_undamaged_range) | 3.01–3.14 |  |
| Strawberry_OFF3 | 27 | 6789 | 2.99 | 3.05 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.67–2.78 |  |
| Strawberry_OFF3 | 27 | 5054 | 3.05 | 3.10 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.57–2.68 |  |
| Strawberry_OFF3 | 28 | 5850 | 2.92 | 2.98 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.80–2.92 | yes |
| Strawberry_OFF3 | 28 | 5614 | 3.04 | 3.08 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 3.05–3.17 | yes |
| Strawberry_OFF3 | 29 | 6800 | 3.06 | 3.11 | 3.0 | damaged (exceeds_damage_upper_bound) | unknown (saturated_rigid_load_requires_closing_target) | 2.87–2.99 |  |
| Strawberry_OFF3 | 32 | 6824 | 3.01 | 3.02 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.80–2.92 | yes |
| Strawberry_OFF3 | 32 | 5047 | 3.07 | 3.09 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.62–2.73 | yes |
| Strawberry_OFF3 | 33 | 6762 | 2.97 | 3.00 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.61–2.71 |  |
| Strawberry_OFF3 | 33 | 5065 | 2.98 | 3.05 | 3.0 | damaged (exceeds_damage_upper_bound) | safe (within_verified_undamaged_range) | 2.66–2.76 |  |
| Strawberry_OFF3 | 34 | 6550 | 3.00 | 3.01 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | right_censored | yes |
| Strawberry_OFF3 | 34 | 4931 | 3.09 | 3.12 | 3.0 | unknown (solve_stopped_at_45_min) | unknown (solve_stopped_at_45_min) | 2.73–2.83 | yes |
