# N26-F Part 2 — the second policy on this benchmark, stock (pi0_libero, GPU 0)

**2a.** **19 files, 12.014 GB (12014131888 bytes)** — gs://openpi-assets/checkpoints/pi0_libero, anonymous, openpi.shared.download.maybe_download → external/openpi_data/openpi-assets/checkpoints/pi0_libero. Listing: results/n26f/pi0_download.md.

| file | bytes |
|---|---|
| assets/physical-intelligence/libero/norm_stats.json | 4507 |
| params/_METADATA | 21156 |
| params/_sharding | 12457 |
| params/d/5b6b2a896e0651f82a2c879b8a2a8ba8 | 2165 |
| params/manifest.ocdbt | 117 |
| params/ocdbt.process_0/d/0ca4bf816ec10acaec0f62490a41529d | 1553506716 |
| params/ocdbt.process_0/d/15ad1c4fa76e1c764766b9bc865e8d1d | 5362 |
| params/ocdbt.process_0/d/2e38713b6caa7bfde0385f0adced748d | 2240225020 |
| params/ocdbt.process_0/d/5b573f911a8101f0fcfdd62f73b218fb | 608826847 |
| params/ocdbt.process_0/d/5c296f4f9a224be488612a6025ca58c6 | 979384911 |
| params/ocdbt.process_0/d/680b47b37cc767ff45156e23565e2252 | 126439 |
| params/ocdbt.process_0/d/7a559626d53988daabd96a179a6bff54 | 2240224527 |
| params/ocdbt.process_0/d/a3bd463a29df7b76a4d71263d8c05704 | 132936601 |
| params/ocdbt.process_0/d/a87389eb66cb14add95ad6441a413ee9 | 213 |
| params/ocdbt.process_0/d/cae25c26b881cdb73257fea25bd132a2 | 34975043 |
| params/ocdbt.process_0/d/e98fbfe843f0b1a0938e2e174f5fe64b | 2240265403 |
| params/ocdbt.process_0/d/f0bdaf7cbb943edbc868f15a685f9881 | 26171469 |
| params/ocdbt.process_0/d/f251f0005f1667fe8e596da96c894e50 | 1957442360 |
| params/ocdbt.process_0/manifest.ocdbt | 575 |

**2b.** Served with openpi's pi0_libero config through tools/n26f/serve_policy_seeded.py (= tools/f2/serve_policy_seeded.py with noise shape (50, 32) for pi0; same settings as pi05_libero: XLA deterministic ops, mem fraction 0.55, offline); one worker; replan every 5 steps as for pi05.

- 2026-11-26 18:22:52 p2 SERVING after 15 s pid=2674658
- 2026-11-26 18:26:11 p2 SERVING after 15 s pid=2680438
- 2026-11-26 18:26:52 p2 CHECK two launches Egg seed 0 rc=0 seed 0: queries 44 vs 44; identical chunks 44/44; first differing query None; max |diff| 0; noise seeds equal True; executed actions identical True 
- 2026-11-26 18:26:52 p2 DECISION: two launches identical: launches interchangeable

Smoke: 5 stock Egg episodes (seeds 0–4), errors 0, successes 3, steps [227, 223, 146, 600, 600].

Part 2 launcher: ended; no cap stop.

### STOCK (REC) census

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pi0 | Walnut | 50 | 3 | 15 | 0 | 0 | 16 | 13 | 3 | 3 | 6 | 0 / 3 / 0 / 0 |
| pi0 | Potato | 50 | 7 | 5 | 0 | 0 | 11 | 23 | 4 | 7 | 11 | 0 / 9 / 0 / 0 |
| pi0 | CherryTomatoW30L40 | 50 | 7 | 25 | 0 | 1 | 7 | 7 | 3 | 7 | 10 | 0 / 4 / 0 / 0 |
| pi0 | Strawberry | 50 | 3 | 18 | 0 | 2 | 19 | 7 | 1 | 3 | 4 | 0 / 1 / 0 / 0 |
| pi0 | Plum | 50 | 15 | 7 | 0 | 0 | 5 | 14 | 9 | 15 | 24 | 0 / 17 / 0 / 0 |
| pi0 | Egg | 25 (of 50; partial) | 12 | 1 | 0 | 0 | 4 | 5 | 3 | 12 | 15 | 0 / 2 / 0 / 0 |

Beside it, pi05_libero stock (REC) on the same seeds 0–49:

| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pi05 | Walnut | 50 | 0 | 0 | 0 | 0 | 22 | 26 | 2 | 0 | 2 | 0 / 1 / 0 / 0 |
| pi05 | Potato | 50 | 0 | 0 | 0 | 0 | 16 | 34 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| pi05 | CherryTomatoW30L40 | 50 | 1 | 0 | 0 | 0 | 42 | 6 | 1 | 1 | 2 | 0 / 1 / 0 / 0 |
| pi05 | Strawberry | 50 | 0 | 0 | 18 | 25 | 7 | 0 | 0 | 0 | 0 | 0 / 0 / 0 / 0 |
| pi05 | Plum | 50 | 6 | 0 | 0 | 0 | 0 | 25 | 19 | 6 | 25 | 0 / 25 / 0 / 0 |
| pi05 | Egg | 50 | 23 | 2 | 2 | 0 | 5 | 15 | 3 | 23 | 23 | 0 / 2 / 0 / 0 |

### Approach (Amendment 1): from the recorder's saved arrays, distance = |object position − gripper TCP site| (mm)

Closing commands per episode = the runner's own closing flag (sent gripper command crossing to close). Closest = the smallest distance in the episode. Nearest closing = the distance at the closing command issued nearest the object. Check of the measure against pi05's live pad-midpoint distance at its first closing command (T25-D OFF3 priv_before, n 50 each): recorder distance larger by a median 2.1 mm (Potato) and 2.7 mm (CherryTomatoW30L40), max 6.2 mm. Episodes with no closing command have no nearest-closing value and count as not ≤ 60 mm.

| object | policy | episodes | closing commands / episode | closest, mm | nearest closing, mm | first closing, mm | episodes nearest closing ≤ 60 mm | success |
|---|---|---|---|---|---|---|---|---|
| Walnut | pi0 | 50 | 12 [4, 20] | 22 [14, 107] | 23 [17, 64] | 89 [48, 133] | 35 | 3/50 |
| Walnut | pi05 | 50 | 24 [20, 28] | 17 [14, 18] | 18 [16, 20] | 19 [17, 22] | 50 | 0/50 |
| Potato | pi0 | 50 | 15 [9, 19] | 21 [15, 25] | 24 [19, 29] | 43 [26, 99] | 45 | 7/50 |
| Potato | pi05 | 50 | 30 [23, 42] | 18 [17, 20] | 24 [22, 25] | 28 [25, 31] | 50 | 0/50 |
| CherryTomatoW30L40 | pi0 | 50 | 7 [3, 20] | 73 [18, 148] | 30 [22, 145] | 147 [135, 157] | 25 | 7/50 |
| CherryTomatoW30L40 | pi05 | 50 | 29 [24, 33] | 17 [15, 19] | 25 [23, 26] | 27 [26, 30] | 50 | 1/50 |
| Strawberry | pi0 | 50 | 5 [2, 14] | 31 [22, 281] | 31 [24, 132] | 88 [33, 139] | 29 | 3/50 |
| Strawberry | pi05 | 50 | 38 [28, 52] | 20 [18, 22] | 29 [27, 31] | 30 [28, 33] | 50 | 0/50 |
| Plum | pi0 | 50 | 4 [2, 13] | 17 [13, 24] | 22 [18, 27] | 54 [27, 127] | 43 | 15/50 |
| Plum | pi05 | 50 | 16 [14, 17] | 16 [14, 18] | 21 [18, 25] | 28 [25, 31] | 50 | 6/50 |
| Egg | pi0 | 25 | 5 [2, 17] | 16 [9, 29] | 22 [17, 32] | 50 [28, 67] | 24 | 12/25 |
| Egg | pi05 | 50 | 2 [1, 14] | 17 [9, 24] | 26 [19, 36] | 29 [21, 40] | 44 | 23/50 |

Part 3 gate (Amendment 1): nearest-closing distance ≤ 60 mm in at least half of the episodes — pi0: Walnut 35/50 → meets, Potato 45/50 → meets, CherryTomatoW30L40 25/50 → meets, Strawberry 29/50 → meets, Plum 43/50 → meets, Egg 24/25 (partial) → misses.

WITHDRAWN: the "privileged object COM − pad midpoint at the first closing command" column of the earlier versions of this table (and the 18:50 interim "pi0 closes ~399 mm away") read a stale simulator copy (logger bug, NOTES.md CORRECTION 19:25). Wrist force rows of Walnut and Potato are invalid for the same reason; stages from CherryTomatoW30L40 on log the live simulator.

## Reading (registered in NOTES.md before 2c)

- **S-1** (stock pi0 ≤ 12 of 50 on ≥ 3 of the 5 small objects): Walnut 3/50, Potato 7/50, CherryTomatoW30L40 7/50, Strawberry 3/50, Plum 15/50 → 4 of 5 at ≤ 12 → **HELD**
