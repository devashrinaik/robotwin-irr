# GRIPPER_CHECK — host 48, written 2026-11-28 (N27-M2)

Fields copied from the saved trajectory metadata (`traj/env01_ep0000_traj.json`, the first episode of each run; files
read only). Field names are as they appear in the JSON.

| field | N27-F c1 (x 6, 3.5 N) | N26-F p5_C3_Egg/OFF2 | N26-D p1_Egg_m1/OFF20 |
|---|---|---|---|
| gripper_class | AbsolutePandaGripper | AbsolutePandaGripper | AbsolutePandaGripper |
| gripper_force_limit | 3.5 | 2.0 | 20.0 |
| gripper_kp (gain) | 1000.0 | 1000.0 | 1000.0 |
| gripper_kd (gain) | 0.0 | 0.0 | 0.0 |
| grip_close_sign | [1.0, -1.0] | [1.0, -1.0] | [1.0, -1.0] |
| control_freq | 20.0 | 20.0 | 20.0 |
| sim_freq | 500.0 | 500.0 | 500.0 |
| camera size | not recorded | not recorded | not recorded |

Files:
- N27-F c1: `/hdd_10tb/devashri/mpb_n27f/c1/x6/W/traj/env01_ep0000_traj.json`
- N26-F p5_C3_Egg/OFF2: `/ssd_4TB/devashri/mpb/results/n26f/p5_C3_Egg/OFF2/traj/env01_ep0000_traj.json`
- N26-D p1_Egg_m1/OFF20: `/ssd_4TB/devashri/mpb/results/n26d/p1_Egg_m1/OFF20/traj/env01_ep0000_traj.json`

**Camera size (FLAG):** no camera, image or resolution field appears in these trajectory JSONs, or in the per-episode
query JSONs (`queries/q_seed000.json`: prompt, noise_sha, arm, hold_events, arrive_events, offset_mm) of c1 and
p5_C3_Egg/OFF2 (p1_Egg_m1/OFF20 has no query JSON). The value below comes from the code, not from saved metadata:
the episode runners build the env with `make_env(..., camera_size=256)` (`tools/n26d/n26d_runner.py`,
`tools/n26c/n26c_runner.py`, which also resizes both images to 224 for the policy with
`build_element(obs, lang, 224, image_tools)`); the N26-F, N26-G and N27-A/N27-F runners import those runners and set
no camera size of their own (no other `camera_size` in tools/n26f, n26g, n27a, n27f). `src/pocg2_run.py` uses the same
256 / 224. These match the benchmark launcher's defaults (`run_libero_openpi.py`: `--camera` 256, `--resize` 224).
So: camera 256 x 256, policy input 224 x 224, for all three runs, by code.
