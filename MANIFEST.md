# MANIFEST — N27-M push from host 48 (/ssd_4TB/devashri/mpb), 2026-11-27

Copies of our own runner code and result notes; relative paths as in /ssd_4TB/devashri/mpb.

## Commits in use

- ManiPhysicsBench (benchmark): `db717ec0b80ad5e26c14c47564067a4fe4efb495` (working tree clean)
- LIBERO (external/repos/LIBERO): `f78abd68ee283de9f9be3c8f7e2a9ad60246e95c` (working tree clean)
- openpi (external/repos/openpi): `215abfb217dbac7d5f1273282331b9b1866c0479`

## Notes on what was staged

- tools/: .py .sh .md .json .yaml, each < 1 MB; __pycache__ and tools/uv (the third-party uv package) left out.
- memory.json: the brief names results/m25h/memory.json; it is at results/m25h/p1/memory.json (staged).
- results/n27d/records.csv: 1,264,444 B (below the 50 MB limit).
- Start files: results/census_mpb/pi05/run/Egg/launch.json (server + worker command/env template the drivers read),
  env.sh, cache/libero_cfg/config.yaml (LIBERO config), runtime_pi05.json; ENV_libero.txt is new.
- Not staged: checkpoints, forkpoints/snapshots, trajectory arrays, logs, keys.

## How one Egg episode is launched (fixed grip limit, stored offset, hidden mass multiple)

As N27-F ran it on host 48 (tools/n27f/launch.sh -> n27f_drive.py). One cell = one (mass multiple K, grip cap) pair over
fork seeds 0-49; the stored offset (-20, 0) mm and the fixed cap come from arm W of tools/n27a/n27a_runner.py
(T25-D Offset); the hidden mass x K is N26-D's Mass (D.K). Cells are in tools/n27f/n27f_runner.py `_C`
(e.g. c1 = x 6, 3.5 N). Every episode forks from results/f2/full/forkpoints/fp_seedNNN.pkl (NOT staged: simulator
snapshots, 602 MB) and resumes skip finished seeds, so a one-episode run = a block whose other seeds already count.

```bash
cd /ssd_4TB/devashri/mpb && source tools/n27f/env.sh        # caches + MPB_RUNTIME_ROOT on /hdd_10tb, HF offline
# 1. policy server (openpi env; seeded wrapper around openpi scripts/serve_policy.py), cwd ManiPhysicsBench,
#    env = "server.env" of results/census_mpb/pi05/run/Egg/launch.json with CUDA_VISIBLE_DEVICES=1
nice -n 19 ionice -c 3 envs/openpi/bin/python tools/n26f/serve_policy_seeded.py --port 7897 policy:checkpoint \
  --policy.config=pi05_libero --policy.dir=/ssd_4TB/devashri/mpb/external/checkpoints/openpi/pi05_libero
# 2. worker (libero env), cwd ManiPhysicsBench, env = "jobs[0].env" of the same launch.json
#    (PYTHONPATH = ManiPhysicsBench/src : external/repos/LIBERO : openpi-client), MUJOCO_EGL_DEVICE_ID=1,
#    LIBERO_CONFIG_PATH = folder holding cache/libero_cfg/config.yaml
nice -n 19 ionice -c 3 envs/libero/bin/python tools/n27f/n27f_runner.py --block c1 --port 7897
#    -> /hdd_10tb/devashri/mpb_n27f/c1/x6/W/{traj,steps,queries,sense,sub,egg,fl} + c1/w1.jsonl (one row per episode)
```
Change the cap / mass by choosing another block (`CHK` = x 6, 3.0 N, seeds 0-4). Paths are host 48's.

## Files (269, plus this MANIFEST.md)

| path | bytes | sha256 |
|---|---|---|
| ENV_libero.txt | 1433 | 13b466ff7ff75fa7ce61d12b5ef8acb452809ef6a48211317e4e58662c5b2907 |
| cache/libero_cfg/config.yaml | 380 | f692aae4760c39691c34fea9b5c6abc985efdd43f9b6cc18b5f14c8e9990392f |
| env.sh | 911 | e6484db3db88d699f50a61ab4412de4e4e3ff03e09dcaba835a50d22bace617e |
| results/census_mpb/pi05/run/Egg/launch.json | 2716 | 6d4c0b11ace3ef305c5051bf6f71796a47cb4d623f9f09dc98531644074dd470 |
| results/m25h/NOTES.md | 5964 | 25ea6fe959df866c0b4d756dde9fe32398a47e187b495ef83100358c7ddf07d7 |
| results/m25h/p1/memory.json | 783 | 22b249473a6eb126a5e0cd707251c2678c1325f37abcdea9dce7e28952c2f071 |
| results/n26d/NOTES.md | 9471 | 775bc85b95af02ba87c075812ea82350d02c5cdd3e0fc027f0a73b83456da3b1 |
| results/n26d/PART0.md | 3520 | a8f86a69ba9ecc887ead77800c88de75b08e5fbba2761c5cca41409e5469bb9c |
| results/n26d/PART1.md | 7132 | e197e27bcd0454e778752a0d7b19722da9235a04ccaee0a791371ee10d41bb3b |
| results/n26d/PART2.md | 4024 | da215dec9aa54cb58a8826a1e38420a1a14adf8ee6c7a1ae0c74fa12286e7e7a |
| results/n26d/PART3.md | 3253 | de183e682427cb2e44400169dc16c8abcc7d6d4d91c4dfac25a7896315f8b7bf |
| results/n26f/NOTES.md | 25110 | 51fec512878494fd7bc76da725f80cc7d3815c7cdd72d52d4a2dce2f99154b70 |
| results/n26f/PART0.md | 23467 | ca2c98eddcaf5a34c89034ea7f6944202cbc334c206b8b656bc84014bda0717f |
| results/n26f/PART0_record.md | 1703 | 1e6b599fb3e254f43b891ec70c2fa42e5e6db007c4f5a76db10d0b5e73f21950 |
| results/n26f/PART1.md | 36758 | 6b46f4fb512a80f65c5be0d8c8360b65a1d1a6500092bfaa7e547d60cf3b3733 |
| results/n26f/PART2.md | 6716 | b9f4410cd46db048cccdf03ffaf6a7c9b5721ac3c279befb27ef0e21e2451f88 |
| results/n26f/PART3.md | 9862 | a0fb45eba597e92d7ed8f952913c3fc87ad5f6c154da23544291c840e0b27bbb |
| results/n26f/PART4.md | 13185 | c89140037ffbb67d9286f9d88d167492de01741362eebb5825f764484353d402 |
| results/n26f/PART5.md | 13611 | 8dc582addf0f9f50a0a841c569a37576a0c044ae6729adf79c49a9f0bba6aadd |
| results/n26g/NOTES.md | 15471 | e8aee2a4480b26e390afa239dab0c57d21a45c917ba720a1d4fdf868c77a0e06 |
| results/n26g/PARTA.md | 10934 | aff78a7d52426689811ecff12e5d9352ab6fce197bb58338c719535df52c6793 |
| results/n26g/PARTB_interim.md | 9564 | 8e2bcf567957223e6ba83b3c9ec25156c89d5ce5189285cf23c01e4037510833 |
| results/n26g/PARTID.md | 1003 | 2aceedc6332df4d6b2369f846851088e63ccea937f18635ca7c73518bbb35ede |
| results/n27a/NOTES.md | 5996 | 6788a4eb2255a9c412837dc9fbd372af391e877c2d61d244bd8a72a0f091ec77 |
| results/n27a/PART2.md | 3541 | b23559fa3bff7916a763c4bdbebad9ca43f30d390104ecd4e9cad3ac6b14d11e |
| results/n27a/PART2_interim.md | 4558 | 816ccb832410b560db7fbbb40fb3e20556c5bf9d48955a4c50efb295bd3ad93c |
| results/n27a/PART3.md | 3247 | f2faf7095e3f087c8af8dedf1801e08aec9ec64be0bcb74ec677f9602f5af9bc |
| results/n27a/PART4.md | 8304 | 93ad49aba76117ae34ef812ab7b2c8f9591f1633ef850b3212f72c45bd0e888f |
| results/n27d/NOTES.md | 5885 | 11e5da8c5bb0d55baba7a5591f06d18f2c6f24eb46ea10ef99c3af1236042ccc |
| results/n27d/PARTA.md | 8300 | 82a6fe6a510a69e31f3feb7970fcf5760fa9ce724e2565c7d18eaa34fd1427ed |
| results/n27d/PARTB.md | 3492 | cde19529e63cd687a61c98d617f9b36633c776e709af877e8e091c1e898a7c35 |
| results/n27d/PARTC.md | 20061 | f73607142271c2be2d90f34051a8108767120e7105fd5e67eea45036d7364694 |
| results/n27d/records.csv | 1264444 | 2028d2e6b180aad0c26ae0be0f70d44b9502ea8b1bd51d704451f88a702c99a8 |
| results/n27f/NOTES.md | 6750 | 447a9d4846cdb14fd9d847fecdce96de3f003d03d3b080bdf2a6ceed9c89da7a |
| results/n27f/PART1.md | 5133 | 02f9cfb5a4dad6a09372a5b178f1a04f506ab4d72a3770debcc2655a37bdb540 |
| results/n27h/PART1.md | 2533 | b16936e98a6a4e40e51a7c44ff99657a408af68489d213253bd0982250ca3d70 |
| results/n27h/PART2.md | 2669 | 89231e701fc94cb0ced77629d2b524c611ad93c1439c5d73f3e33f938b603c82 |
| results/n27h/PART3.md | 10833 | e74e2449e7c1b397e2cf77a7f7064bcdc542480a1a10abf73d4e1116e432246e |
| runtime_pi05.json | 214 | 53961469e309ab47793b5ad7247db086e6c46a6a46cb652f1b96aa665fc8a07e |
| tools/f1/part1_table.py | 6106 | 475039f2292cc4fe965f3bc48b503feba263337862e91cccd7f5f3e7afdc4845 |
| tools/f1/pilot.py | 6845 | 05ec65812ce9604a53cd4fd39b63fc62e3c997fd19e2e4f79152f1c19a4adc7d |
| tools/f1/pilot_compare.py | 3197 | c3999799a543b91403d403176c4686e84f5b412c9a366e867f100d82f04d9675 |
| tools/f1/score.py | 4521 | fb317693205abef5b37cee353f4e028d3123a461b80c2de536e7b6fd3f4a8673 |
| tools/f1/timing.py | 11995 | b805f9cfc5a168a06629913bdfe6969b0d5f592dc4691ed400bd1acf5390cbf8 |
| tools/f2/checks.py | 10460 | 86c584d17b92da4ff691a068bf87aed4cf7a7a0a0768aaac2220c415aa8db610 |
| tools/f2/f2_runner.py | 15619 | 0cc32b5aacf1297c3ccdd8e96f25ea8cedafd5883ffc15741872236e1c53f59c |
| tools/f2/item4_pairs.py | 1536 | 57b64df9ccfbb8633f36c3d1b35926a330ab4aee35f73589b2c1f8879a85260f |
| tools/f2/launch.py | 8458 | a9fc8ad907823871751365d78d85c9e93a9e2f5706a9ea5e905bef1b04d4bbf9 |
| tools/f2/rollout_tables.py | 8010 | 114d255f0d66b2f883a7a070730f50c21a1c9647a28cc2ff3ac01847b757beb9 |
| tools/f2/score.py | 5401 | 685b75557fd24bbeaae6ac6434df78d4b745d48576205ef806bfc19ec78fe2bb |
| tools/f2/serve_policy_seeded.py | 2026 | bf7f898e9585a6c69d17a8829b3814f9e0e45d3dcc6a1cea4e3679d1c78f2d25 |
| tools/f2/verdict_table.py | 5598 | 003fa550a0b0806c3c3692a90284751253d9007c3ba24959f3c9987123ab65c4 |
| tools/f3/f3_analysis.py | 6596 | 221c92fac6d1c4cdc5a4008ffaac401f232bb340c7bcc0ad565c6dda2443aa50 |
| tools/f3/report.py | 10304 | 6aabb7f3bc47302ba2cd5896049f890dbc7ae4e7524f4ecc923864ea99add293 |
| tools/f4/a3_handover.sh | 700 | f24e5a8f2f826a56e97133705d52737206601b3e7cdf1048c24ee941c8bf05ad |
| tools/f4/after_rerun.sh | 1375 | 138f8a72712cb9820e8f6a6891b95b6c5c4126a97b9d80c44ae40c5e22b2d54c |
| tools/f4/after_rerun2.sh | 1720 | 22a7b51374e2936d5738b210ee9f052b9e446e476ba2613524aeb83fe1844190 |
| tools/f4/after_rollouts.sh | 1294 | 47d257aa93477da539ca282bae3118b7bdaf8320db6011e830571280f27c3a53 |
| tools/f4/arm_done.py | 6460 | d817ad0834d7dbb5007d67ea2f665667f584f09ddc257d8dc93b5972a642e7cb |
| tools/f4/checks.py | 7240 | 492c4ca33e55a2b679a932dd369a87e29043143d0316ba3976f414dc10eeff05 |
| tools/f4/f4_runner.py | 13968 | dde410a3475be918082cfa170d06ea14941c73a33a04be9141b6e06a4a2dbbc0 |
| tools/f4/inflight.py | 2340 | 0a8e6afc02a0919ce66ee77af4ce2ef29a5277dff5045c9ef87f34701ff2fbf6 |
| tools/f4/kinds.py | 6251 | 3ea4bee2f1152c3166ea826013817757e3053d533318106dc7709ce61e1dec3c |
| tools/f4/kinds_watch.sh | 678 | 5cdd1ad146fa1ae9e329330f870985f658fb414296fa0f903a2b531c039d27f5 |
| tools/f4/launch.py | 9066 | 0275287146e80716ad90efa7d6f17e726ea7bdd2e05c011288065a5c25566fe2 |
| tools/f4/report.py | 16018 | 596d50a4de9c127ba5a6d4eeb6a54c485169e7d31b0821e777afcc4f20830195 |
| tools/f4/score.py | 7292 | 06fde4768f7827fe58f8d0d0a06e8f19ae0d000ec62857d30128a9c68dc894c6 |
| tools/f4/score_a3.py | 9657 | aaaf4e2178af121369f2c5aa283003e6a2aeb68887a6623be80f99e02884b51e |
| tools/f4/vd2_compare.py | 2789 | 9509f42dc756d6450ef4254c717357373601b51a433e01cb93aeb6dda09d44bb |
| tools/f5/a4_rollouts.py | 10436 | f1369311ddf4e07421279ce6bdff998a0fa88e54e81d2d5a6c51d6943f68a8b7 |
| tools/f5/arm_done.py | 6968 | 4b1911978a3808ed2846465186ab09bf28f929f32e9c9fb11f4d5bf28eb9b94c |
| tools/f5/chain_a3.sh | 1796 | a1d140c230a224147e33a1435d292029598713b6d9bcd5c96a10dc28b29648f7 |
| tools/f5/checks.py | 8652 | a98b04c8ef43efad196bc00acc76df8768d38d443c103d6006c65a01103b6ec8 |
| tools/f5/f5_runner.py | 20007 | 2732bfea26c971bece703f90f6844d57ab513440be8ca89552bd9cd9d06caa7e |
| tools/f5/launch.py | 9843 | cfbffd2c5bedea10d04b9a5d0692f2c3466484341b0eb5438aba668b864b97c8 |
| tools/f5/part0.py | 4469 | 97bfaa1254aee503ab2e54640f9deaed3f2432e8771c5adf2faa274e8946ba30 |
| tools/f5/score_f5.py | 10478 | f93a0b9ce1d1986f627a1868ba396eb8ffa73f9c0eacee78d5fb6f12836fb84a |
| tools/f5/score_handover.sh | 730 | efe771ac8d9e033a1b744005b176e27fea0f709121aba6a413c7f773e4e5d495 |
| tools/f6/f6_audit.py | 18706 | c34b71b8eacb6d65f591d69e9aefd3fed2835f3692a8fbd49e975d27a27de492 |
| tools/lm1/ask.py | 7301 | 6034c190ee31c8af352f0d11d26ecbcdeeb5a1113527605ddf5515c7c58809b4 |
| tools/lm1/download.py | 1077 | c969965fa8c7b85aacfd8494b3e13e6ddc8574a5aee956369ffe04b94741482d |
| tools/lm1/floors.py | 2465 | 141255317fb9063d1b51f04c0085fa4615bb43b4deac4511463d5647b7aa6e81 |
| tools/lm1/frames224.py | 2415 | bc33f2904c96ce9b9b9c6ae6bccfb12cbc6ba7f9ef8764b4b2b2a51998e60fb0 |
| tools/lm1/hddenv.sh | 946 | 6f0835531596f2693d63464f28bd0f511d978829edbaf57fecc3f6ffe3236afa |
| tools/lm1/launch.sh | 1111 | 354ebe2b56ab886bb5b429a6b5c6c809f2602bd5843d3d7bb4c7181b37130deb |
| tools/lm1/render448.py | 3033 | 484232318ec2ec2985264f01af4010409610b7489c626162070c8f37dddcdaaa |
| tools/lm1/table.py | 6541 | 8c764b055f0e40378409132ebc50d33162177bec27a593ceea0509757204415b |
| tools/m25c/arm_done.py | 7747 | 3a5889bfbace3731c07f2787f8466ffbe4b571c28846f8b65f0bd81893df0c33 |
| tools/m25c/bench2.py | 4114 | 637871e812c999c38d74ec66a95bd2edfc5541beaa39675642da11ff8e47473a |
| tools/m25c/cont_watch.sh | 746 | ee924cfc7f5f2d7395c5f1506117fe15aa07e40df828dbb027f498dd59a9f8a5 |
| tools/m25c/jobenv.py | 630 | 212279387a1639b50cd9983b98c7f7102b12ac618a89658652e6d3440415e5ee |
| tools/m25c/launch.py | 14697 | 7c9eabb60fb17a8c12c0547bbe89ff082a86e24faab740d17b4a9dc444e72300 |
| tools/m25c/launches.py | 1099 | bddbba54f23e12e4c882eb98aa9282faf35e7f1da9065f8ca37f2892e554bf4b |
| tools/m25c/m25c_runner.py | 20553 | 2f38ee63e979bc998ae210a0d0d7ff6de98e01bd5c86c5621d37f5521e1685e3 |
| tools/m25c/p1_table.py | 5054 | c44cee3f98a7936fdaa1168780bfa23a92a8fe1ec11378a96273e1a2f19bc959 |
| tools/m25c/p2_table.py | 7411 | f3142f65d24b06c35fdc8e8cc9a1177e81bff21cd02406653ce17be0bfe1d188 |
| tools/m25c/same.py | 1789 | c434fbb2cbe6ed516bdbb77bbff25f538ef72b5c7c954de63c1d4ba215ef4de7 |
| tools/m25c/scene_check.py | 1283 | cd2e85d821a3c2a6fdb58e8353d5f63bc16a99997fac5f0bba920b09595fed9f |
| tools/m25c/score.py | 11527 | 28e7e4a138e12a2e174b279827c63089278c00b4526ed5d4bc6583a16cc7b663 |
| tools/m25c/stage.py | 3073 | 69c59cf3db40e8a17532863111bc05e2382b101db7386ececa7d4c03fa4afbb8 |
| tools/m25d/launch.py | 15519 | 7196cf5cbd158ae6e20123fab5373cac16e18fbc449a3e0538835ce3f3cf77f9 |
| tools/m25d/m25d_runner.py | 22919 | 3db2c02c8341d8ceb52bf6c81ad190a116e3f35dbc61fb9f95910d2b651dd22c |
| tools/m25d/p2_why.py | 10394 | 3546d77ce25d6ce4650795f2406000b0e918b9a85f367ac71d344fd0929ff465 |
| tools/m25d/p3_table.py | 6040 | 45eb4329cb9cab8fbf46e26239ce7967789286e95681d6f607eb3e20f189793e |
| tools/m25d/verdicts.py | 3193 | ed09bdcb6ed88202bbe8d9399b6007973412271c85ff66d06e98ef7584e9a9f7 |
| tools/m25e/arm_done.py | 7886 | e0f9b9c19fc0787fe731142a178766c6b736268624a04efd395f577a439529cd |
| tools/m25e/cpu_check.py | 3128 | a2f8ca809deca7f61cf8618de74881ddd6d0166e8464dee8a861732c073eb53a |
| tools/m25e/launch.py | 17323 | d881f239a6d439bb852a32b097bfd15d971824fa73d6d6497e4e4aff27cffb94 |
| tools/m25e/m25e_runner.py | 27604 | 05631dbf5a48f6c2566ee2290836f0da03fc6ae4710aa46e9d70097938c0f524 |
| tools/m25e/move.py | 3069 | 05abc26603e7df2e156b61675821621dd4fb4eaae1b372b95139ea7a750464e2 |
| tools/m25e/p1_table.py | 8696 | 9b020bb355786c49f45a77267a619c596cd3a6821c6e5a907f21d99eed5c3a02 |
| tools/m25e/score.py | 11663 | dc5b9aa01d3eabb2bde83621767be6bf31f510c7866198bf896794c9442176f1 |
| tools/m25g/arm_done.py | 7877 | cb8274d0a67612fd5d26bef4d2d519a7e1f7f02d14b0bff311916c1236a477a0 |
| tools/m25g/cpu_check.py | 1030 | 51de3010377a800d8a5388839831630b5e6a4ca3f47fbe95604c74e8d38d9946 |
| tools/m25g/diag_restore.py | 1969 | c9f915534ae722085f1692d772c6c170cc7abd1ab29b893bd980227c4d4c7ac1 |
| tools/m25g/launch.py | 17773 | 645446efd8de60e03e857182a57d891fd1eff7df2975d3eef558d8490675e46b |
| tools/m25g/m25g_runner.py | 19985 | a0a6a4788c55bbde357b26cea1da3bd9759965b1a5cb5a537eee91ca5c902806 |
| tools/m25g/p1_table.py | 4444 | 98e78cec14d1bb5df5cd7e1d3d2e761c6d3d738f21ff827654c75a935b9e5292 |
| tools/m25g/p2_table.py | 5738 | 4aa23a28d05c6a8e01aa67665b975528abdeca6fcda1ee5eb51d4f0161afa989 |
| tools/m25g/probe_model.py | 2398 | 087bc84d2b3785439096dbf946185e4b26681df801c403d3579a129093e0d97f |
| tools/m25g/score.py | 11654 | b28caace34b453638a591cd237c5621dc734fb0714165edb23f7c250435e22f2 |
| tools/m25g/score_after.sh | 661 | bfa8f33f25bdf5e5ed8e8ef450e45aefac881267067f8c647ff3dff740d6fbca |
| tools/m25g/states.py | 1750 | f82b275cf2c8a8dac70333ed45be3a727551f6074735cc2d3e76a76bcc3408ee |
| tools/m25g/window_map.py | 7538 | 912ff5f078fe78d39858bd00c9ebcfa749933a34dc2df67b582dc72ee4c2805a |
| tools/m25h/cpu_check.py | 1670 | 389e1623d6e180b2b4d25c3f371b98eb476218d2f43cd13c02b4112d7ef6083f |
| tools/m25h/launch.py | 19257 | c86b7a2fdacca957f2d2954f598de48ede1b019f433db29e9a3120b5c09b2d5d |
| tools/m25h/m25h_runner.py | 19424 | 9f3bfb76d01981f80902008b2032320728c3ce4ef3bf9a002f79ed113bf4830a |
| tools/m25h/memo.py | 1208 | 3a14e85db768abd5fdfa8743239cb9d1713e8e5a61279e74db7cba2cb0149cf3 |
| tools/m25h/p1_table.py | 6386 | c450ac9e5ab6f385950c95c4036afa86d8647de61f33fa374e58936cb0cf97a1 |
| tools/m25s/pilot.py | 2356 | e9516afbda404be490375df7cfe41db7f8645315e1a1a294fe0693d799327e4b |
| tools/m25s/run_pilot.sh | 1428 | bb8d4e5f32906abbbd0aa5a63682f2267cfae39a4dadc4b70a197592e8b11ee9 |
| tools/m25s/runtime_check.py | 828 | cc9c78e67ed2a68a8655ad663fa03056a3da612729080d9b6b539df4e96c7495 |
| tools/m25s/solver_env.sh | 415 | 474cef140bab980848d3d1b3050183813598053b5894fd4020d45ee7035c02f3 |
| tools/n25c/arm_done.py | 7272 | 3becd88db242e6b513d2366c5f5ce3784e447067d4ec074561e117923b57b552 |
| tools/n25c/bench.py | 3876 | ceb03da6d0efad7556e92f5d5c7862535c4970985b92196de6014dd50feedd82 |
| tools/n25c/f5_report.py | 8253 | 059d20120eafba70c4c140b62335cb0a4c734180ac39673a2d02048f989d2c8c |
| tools/n25c/fc3_same.py | 1698 | 01ef80d3b5c1b0a99835fbf8ff0d444a7ab187b827cc81eac869769f2036b3af |
| tools/n25c/launch.py | 8885 | 6bfa43e15ca99a9ab588f6ea4856d8b0b4402a8e2207922c8482cd8de709c2a3 |
| tools/n25c/move.py | 2979 | 0c45f8c5c1958dc5d42e2a111fe9a0b6f594183653613f859a92c9fc36aba7a7 |
| tools/n25c/n25c_runner.py | 18812 | f2f9d972096ff11d8c05b287686a6c2215e583e60bcd1cbf8355b05114f061ac |
| tools/n25c/p1_table.py | 5663 | e51321286d06a9416987a9bf62579aafa4ff84a44260d6e3f49beb9241281fea |
| tools/n25c/p4_table.py | 4531 | 95ec176f664ccece7bffc0b6c32df2400f683615a11addf2e660d08fa20a1c27 |
| tools/n25c/part2.py | 4887 | f59c1f6a8257c93aefb5449519502a29a728c01e21259953a99a8943fa8ba47c |
| tools/n25c/score.py | 11025 | c2a599276eee5d3ab03994dfe6cb18f33f285c160900eb2202ff1e02852193cf |
| tools/n26c/arm_done.py | 6898 | 5bf6fb510296de58b922965742f58a0e247edff22ed88609c132569647afb48b |
| tools/n26c/cpu_check.py | 2130 | eb10a8d3f44f6bf630445db336a2fb9b5da99ec04a3bae53d62b0cca66d119ed |
| tools/n26c/cpurun.sh | 913 | 19585bf37d19ae7dd4a963e405d4b0237de3633a7ffb92fe6118e5969d59dbc8 |
| tools/n26c/fem45.json | 711 | 4f7ad5df5fdb87f5853f38a297a06b7fd3100ea0a04b45d6d3318eec088d3f11 |
| tools/n26c/finish.py | 2552 | 28781792db8d7b00758c8e04ae67a15a805b0bfdbc7619f9b6d30ddb03578e9b |
| tools/n26c/launch.py | 13585 | 5c036af44350f79930810f135566bddc8d88d39a6951b2a8923aadd2b39a79c2 |
| tools/n26c/n26c_runner.py | 25014 | b87196ac594b0c5d9a067d1db0f894cde80ebc59d1d751fabd4061d96c5e4a04 |
| tools/n26c/p1_table.py | 2682 | 19edf250d992559ad1f672fb7b5981b70b65246ce2e101311031f501109a1096 |
| tools/n26c/p2_table.py | 4689 | 6cc04acfc71a4588156917a12d469448e51f5aad7e73f36e1fc50ddd507b34a3 |
| tools/n26c/p3_table.py | 3623 | 79727483cced1ec10c28c76a3c498d0c9f2ad959e06a432ddafeb913b34844a6 |
| tools/n26c/score.py | 12550 | 684105108aa9a567c1154918a1b2364f57f5dc4ad4a9d5325bced1d37e153f6f |
| tools/n26c/tab.py | 6519 | dcebe684e4c86ac9f2ecf4790c81598cc7021cd9340dfec1dd04b7da7d1eab54 |
| tools/n26d/arm_done.py | 7155 | ba739b7f5333ddc7a4718bfff63c46db1230bbcf14fdb5a5fc2d4a2541e05630 |
| tools/n26d/cpu_check.py | 1743 | 8b3af9e35dfb02a73c9fd5cfd1d54c6d2202575f14cca9db449ccb464ca80224 |
| tools/n26d/cpurun.sh | 936 | b24fb4bfdacba9eb3cb0ac35c65f9a29aa3f3ea32ec453d1517c85480124b713 |
| tools/n26d/fem45.json | 711 | 4f7ad5df5fdb87f5853f38a297a06b7fd3100ea0a04b45d6d3318eec088d3f11 |
| tools/n26d/finish.py | 2476 | 9451f2c19223f2a522cd27d3e7ef8c2dc8fb6d9228ffc02faea41546b42c63b0 |
| tools/n26d/guard.py | 3720 | 44dcd424c07b5d4fcd8404a276a4d6b5306fba3a874118274fc0806aa4101c22 |
| tools/n26d/launch.py | 13091 | fe62b4671c1906b2c24d4978ed092d041e8c4c67660628f2ecff296711bafe7d |
| tools/n26d/n26d_runner.py | 6154 | 657e3d9bb150bd188f44e4abe06739743685a7acd959be5fde82cb2c7ade2b90 |
| tools/n26d/p1_table.py | 4616 | e32d18f684efa36da2902f56656e68465c91cb1d559dfba534c7c3780fb45c29 |
| tools/n26d/p2_table.py | 3950 | 5ba5f521bbd03c503ee0054a31ed733deace00e6e78785c345e947898a6a9c4d |
| tools/n26d/p3_table.py | 3917 | 0ead64915ef537638382c8c0d84e91b5eb64dae898b785f133cbd6978d1b923d |
| tools/n26d/part0a.py | 2073 | 4c00248addf04a8e5a8136a1f13edf44e73fed0e8d1ff7d0822d17c91028b673 |
| tools/n26d/relane.py | 2746 | 164f6e614e68a2ac93ce1124dbadf27f576ad81d769577dd2b1458655b2cb0b8 |
| tools/n26d/score.py | 14687 | 55ff78e6f7d0f37001580b16dc585693c16501f8c37db047e390d947ff249ae8 |
| tools/n26d/stopper.py | 2631 | c9c42dc39d61c37b2134026d1e8321349b391fbcefd9b8d6b2acaccf0881a77c |
| tools/n26d/tabd.py | 3750 | 123348ee56576028c9da6edad666406d00ec6958801b5cda769ac8f397836fff |
| tools/n26f/approach.py | 3099 | b9454595faf4760edf18cba01e91f5ae4a03c7627ccddd0bb6af4d344bba0a6f |
| tools/n26f/arm_done.py | 7278 | 2d5ed3f8f55628571dc4d30a2d2288ecac2f4fd3e23458e91f8f1ad19f817c21 |
| tools/n26f/cpu_check.py | 1857 | 6f13c1f068c5f623b8e58a7c614895fce7090ababcddde7c1d6ac39309604b60 |
| tools/n26f/cpu_check3.py | 1362 | e8ebb97710d02343e89a43a041d80b78da55f126120616fb9f05f221a94125cd |
| tools/n26f/cpu_check5.py | 1547 | 8654b84a03e0c8e8684b297c5ec99a99d23e4903ac33c4c914cb95ad67fb3593 |
| tools/n26f/cpurun.sh | 1008 | 4a7a630fb737e4c629373e62b6b02d128e88ee64197722f1113587c909fd5a0e |
| tools/n26f/download_pi0.py | 3229 | 98fae5abc8c065d82a2f2e8dcaa0b119db408fbf70833935c9a57d6584d93d5d |
| tools/n26f/finish.py | 1266 | 9d94296a389bcac05e740ba46ad7e9f6412db41edfd1a80823452ff72b92e55f |
| tools/n26f/jobenv.sh | 752 | f13c82af3a41d70a7435f141235bd4201fb010fc44f49a24dc76cbb50385b224 |
| tools/n26f/launch.py | 14135 | c54ac7b511c19a76bc4eb4510c5d6d6b1eb69d9f4a42130890dfb39b560a56ba |
| tools/n26f/launch2r.py | 13358 | a557eeb0f018d7d501ab2b27450d11121e8654c7a2d7e284ff61eecb2aabbad9 |
| tools/n26f/launch3.py | 16169 | 34f0538bb0cbbb56ff742256beb6a79fcf0b5dca98e867066aa47f0df0b6f3fc |
| tools/n26f/launch3b.py | 17770 | 118d2f44a55ab7efe742a7c1af2abf36cc90d8345cfe54579d85da0c73278f5c |
| tools/n26f/launch3c.py | 18019 | 676a684aa4f98ca1f6519a09aba278d1baa3fd44782a69a6687793c3ccd940c9 |
| tools/n26f/launch5.py | 14629 | 05bf021b4a3b0fe19e19a8edf9f8aa39c749bf3a2678579b03bcf2a8dbd196cf |
| tools/n26f/launch5b.py | 15452 | 3b330da11dd94834d30a945df6e0326a9ffcf816f21d06b161cfbb6588935c4d |
| tools/n26f/memo_pi0.py | 1392 | ccaf432117d52d44c9100e27c28bc1d35eb8210ff9731d01c54f6458ad117991 |
| tools/n26f/n26f_runner.py | 11582 | 51e24849451a16690011d67e89cda3dd5b4737e7242b23fe175341c39e7c4d37 |
| tools/n26f/p0_table.py | 9719 | 2a5798e8ef095545c4c131d24593ff4e2bc785ab597c31bad05f5513318c2f13 |
| tools/n26f/p2_table.py | 7345 | b5ebeef085da12796922ae3e85706684bc69965431ba370c86f83b73c151f531 |
| tools/n26f/p3_runner.py | 2311 | deb634b336584b349d12e982084ade402ff520eaf7ea006863c20c1c8840e74b |
| tools/n26f/p3_table.py | 4900 | d17815780e5fe46a96bf66f6f7537dd5fe87b6e38b292d75159ac5602aec2a08 |
| tools/n26f/p4_mu.py | 3857 | 299ad5cd92acb42ff398c78d0a06288062f930f10a0b90b473bdd384088e9065 |
| tools/n26f/p4_table.py | 8661 | 756b40c5c496065531bcff68d2866cfa6fca033952554330397a701de635d8b2 |
| tools/n26f/p5_runner.py | 2379 | b0209da34fc8d37ccb6126e4540d137be14d1d09a3221b618ed0a2451a47a95e |
| tools/n26f/p5_table.py | 6916 | c76e5c111c5f14867e40b595b37b42c93d64ca660363c791ff666ddf2c0a645f |
| tools/n26f/part1_analyze.py | 12856 | 200dfd7401f17d4357ad5ca50da646eb21220d6766dc3883a3368dd8c043a4c5 |
| tools/n26f/part1_c.py | 6318 | b65780d0a50ae0f7da36d8bf17d69d352918b75c9fcd3c101fc58eb2a09b5a6b |
| tools/n26f/part1_c2.py | 3324 | b9e972973b1f4b867ba0a3eac845d647dc4961f0141bab1ad97324bf22b01642 |
| tools/n26f/part1_d.py | 7688 | 6c4729b3e3268fc22bb2b0c57c362e2bfafa6a73e0a8c80ba896b5b4df1b1e5a |
| tools/n26f/part1_freeclose.py | 1963 | 6e6223f15a0d6fe3288740bce4f1649e3c64900f525b069d459e47c554977f92 |
| tools/n26f/part1_jobs.py | 1477 | 7acb2b7a3f94c1e8295613e8d0dbdd9388640387267fab879845eedec6afdc42 |
| tools/n26f/part1_qcheck.py | 1448 | fc89d0468a1181fb74aa3a345dc9cb8e78573db3d35a949de6377947fbe7c802 |
| tools/n26f/part1_replay.py | 10152 | ac89c4dbe210d3b795c3d05b866337284667cb3296b04d84eb563d2150fbba9b |
| tools/n26f/part1_run.sh | 562 | 41bd4a88849a2fa3a4119574796b58b7c0b54b85b3fcaaba243c453dcfa8950e |
| tools/n26f/probe_friction.py | 1687 | fe8a031c5e6927b1cc835b14a1ce620e1a24054a73579c6949368ccb739a48e9 |
| tools/n26f/same_chunks.py | 1527 | 202b7104e84c976995c7bf5f321a7a3f922e27840cfe0f71cd0c8ff06fa4d53d |
| tools/n26f/same_exe.py | 883 | 25431ec3558c1fb2117ceae396a899a290558d7f4d5288fe2d9408914c0b0a0d |
| tools/n26f/score.py | 15575 | cc127fdabcfa66465f032fd4d1c42ed1728e332efcb6809a76b5c0b23b60e300 |
| tools/n26f/score2.py | 18380 | d0baabacfae1703df69e7f782fb8a1dba016e96fb9eecc8a180720221dfaccb7 |
| tools/n26f/serve_policy_seeded.py | 2374 | 5486e00129385fa86e95a6ca15faac59fb040456ce5d9e2975fc85eb0f90c99d |
| tools/n26f/stop_off20.py | 3581 | 3695a57168f78104a7fe1349afa0b648d64aae906d09b36fd302d5df1e8e298c |
| tools/n26g/cpucheck.py | 2691 | 51728d4eaff9ee0d1fa466f3b58b8a0bca253724c5c34dc8abb504efefa2889a |
| tools/n26g/cpucheck_eval.py | 10512 | 04f9a0aabdbd028ffec7e10172e476cae47001d55b067ef0d0f10c30acd11527 |
| tools/n26g/cpurun.sh | 835 | 75996b08214f9cdc5525fbb719b0c3a98184ca27b24cd50e5097854a39b7172e |
| tools/n26g/env.sh | 860 | 6bc94c02150f57f457d32d5363e2c8de4d328504e709fd325c4e40da3fe8e487 |
| tools/n26g/front.py | 1969 | 0cdd0db89c37619699e4148c14ccf1f83773b9d7ea737f2e549230df480548ca |
| tools/n26g/launch.py | 15145 | f2a6da82fc2fe96e349e9eea09ed993080e9f2d63c7e51587747a4f2ed77dd59 |
| tools/n26g/n26g_runner.py | 37091 | 591f7643576d9ab599d439a7467932cc3047c3d67be8600441fe12f0d8b9c70f |
| tools/n26g/table.py | 24179 | 116abf8250f5a5d6c64df5a98f6432f758b8c134ea725b2014a6eb811cdb09eb |
| tools/n27a/blackbox.py | 3540 | 73336773351a13abded55234cec80218f9e0d25658d46301f5e1cd3da486299c |
| tools/n27a/check2.py | 3344 | 6f38b5f59c5a3598959246acdcad75c53fbd903d928a6f44394e7536f21a6823 |
| tools/n27a/env.sh | 845 | 93a86d5e4541bd85ea5c7c00054d218e3534f942525284229c2c8e7b63558e74 |
| tools/n27a/launch2.py | 12368 | 3332027f303a1bfaaf30b50aed699be65e3196afb9ec53c6801e577ecdc50d2b |
| tools/n27a/launch4.sh | 1583 | 522e7e8adf0d9c06a7b429723f5c511a30b215480d5c574b8d74045f7be6954e |
| tools/n27a/n27a_runner.py | 23010 | de99c717b1af89ebdae35428be11ba679827707590842837f3735be10890e9c6 |
| tools/n27a/n27b_drive.py | 20035 | 4db63720b0f900f3971d6f6d5e89c77c82a525a4f1c94541649234f5aee80fa8 |
| tools/n27a/n27b_runner.py | 8105 | 83bc89942040b6af99f48a14108b5a1191bc83f65e6148ab86223aab79f908f8 |
| tools/n27a/p0b.py | 2205 | d2bcfd3b438d6e46258ea0fe9cbb011de85eca3539f0c810f7d19a5a90b23fb8 |
| tools/n27a/p0c_verify.py | 1430 | 76cc53ccfaeac27704cf048f9fa436f3d914f8cb918113d2da056e7f55b33abe |
| tools/n27a/p3_placement.py | 10177 | 6683db3bc19bbafc95dd6e29c6af0b87bc7dc00d9a867749256591872b1e096a |
| tools/n27a/p4_lm.py | 6357 | 60a5db51a6181b1f58ac527d96234c25fd22770e066270cc7de7881044c217ba |
| tools/n27a/table2.py | 13248 | 731f75a1e07997d48bf2c3de9e9ade2c9fa611479ee138431b2679967abe08c1 |
| tools/n27a/table2b.py | 2598 | e0c8d9b074cb8631525348e3edbc3be6b22eb8e46c6afde12983cfd2530cc2dc |
| tools/n27a/table4.py | 5990 | 21036c1a0dec1ad691063d0cce8d85336c3a046cc99951cebc296e2b900679f7 |
| tools/n27d/n27d.py | 32929 | db8d966a09401c787621db9de771020588a02c8273e677996c39b306b62eea67 |
| tools/n27f/blackbox.py | 3664 | 8aa82fbb1302369f88bc43893dd5fe88dcba31fe893e2264ed7514a36c896975 |
| tools/n27f/check.py | 1285 | 53c8a43cf14d616153a277a72310edf3cdd7ca1fca2d51e5d2f3f1e0056d88ff |
| tools/n27f/env.sh | 741 | 705a96547ec332349f4db858ccceaa48a7e3bf39c2f2e8586f0d7f9dc25cea5a |
| tools/n27f/launch.sh | 405 | 8072b9f8d1873e7b9d5a86b779dccc6fa85da139144d5e23d5dd0314541f639c |
| tools/n27f/n27f_drive.py | 16703 | 0017b6976236886167e56489d0db9fa558bb172b6d15208a9d357e51788a1267 |
| tools/n27f/n27f_runner.py | 8848 | 52278a8ab81520fcfa8bdfb6bf5ef6a5cbfebce207aaa296f04455a2c04d8572 |
| tools/n27f/table.py | 12002 | 34f6a29223bf6f732d4808a77744877868cba3fac7f88906fb8295fbd947ae34 |
| tools/n27h/count_c2.py | 4970 | 51beb8a1f0209613f5b6d4d06580b25b40339642bc6087bec5a3e9176ade0b0a |
| tools/n27h/damage_est.py | 6550 | 53281fed6e13e42135f1cb3f6aad9d3d04ffc38c6cc005f918a50d859d509859 |
| tools/n27h/lost_scan.py | 13979 | 465dac775450cea0fad972df7997252ba40fb3b2274dff3fa06a8b695496189e |
| tools/t25c/arm_done.py | 8349 | 51ecca36dedd3fb240447820e44cf0e9462a432a7f4171a8bc7bc65231885210 |
| tools/t25c/cpu_check.py | 1814 | 89c987e102946db23ea2aca43565eaf9bcc7b4716ed22bdf2c71f131b741c456 |
| tools/t25c/cpurun.sh | 881 | 220cd1b030bce555fa40d90e88f1b49e3d67e4452eebf4a7cc2827ad8c26b9cf |
| tools/t25c/launch.py | 19574 | 40e7b9bcaeb6b848df6c37bebd79e6c629cfa214a45df84845e1d697a1a8bd30 |
| tools/t25c/p0_table.py | 3612 | ebb26dc3260e23c0faecd427f877e0f5edd551e879244851b6e0bf7318774e93 |
| tools/t25c/p1_table.py | 9801 | bd7c743e17ce800c23b131467c72b7bf36658a58e3c330dab49d80f111a91a18 |
| tools/t25c/p2_table.py | 3414 | 51ab9e4560faa90c5ea40889b34f33d72993162131755ecc1261aeacbe4364d2 |
| tools/t25c/p3_launch.py | 2152 | 229520d99fb83c1ba7f60ae52bf7c44b8fac60ac107a7e3f0aa902e1f4ca5cb3 |
| tools/t25c/p3_states.py | 1890 | 8a2cd247361ecff933c23c6c983602307f8f60d6b58106b5cd02af59d12fa3a6 |
| tools/t25c/p3_table.py | 2855 | 09175ddbfe1c5c0f47ed39fca659a4f360d8e333a27eaaf56fc02004e0d277e0 |
| tools/t25c/part0.py | 6796 | e20d41e8aa1e4147913501df79297e90639d7ca7204f997cdbaeab4b411c85b9 |
| tools/t25c/score.py | 14465 | 8c4b9ce56d803b9f310a32dcc0d11366eed598a86a22cc660836f368e670a5e9 |
| tools/t25c/t25c_runner.py | 30015 | 5d99319f14c7eb0225782b73aabb048293525e9023c89f97c4ec2699f9655b28 |
| tools/t25d/arm_done.py | 8429 | 39f0022357da232b64908a86c86bcbc73a94a831ad207adf05325352c7ad8239 |
| tools/t25d/cpu_check.py | 1869 | dc67668daee25a450032b73276659dd2671be8b5f39ad31e1633b4d857770a25 |
| tools/t25d/cpurun.sh | 913 | 102f9c1a5872165a02bd5ed5dcfcc6d81e4301f6be9427534898866deb743364 |
| tools/t25d/launch.py | 12605 | 13de730daf4df5dcbcc5a6f645e5467b3bbd85c7621f953b931d2fb2f5749112 |
| tools/t25d/p1_table.py | 11342 | 349a2893eb86337a52eae0e297521ea677effabb0fdc22db56e681e0572afff3 |
| tools/t25d/p2_table.py | 3517 | 1fef669452de000c8cf93036a3649673d4e72dc9d019ba785a10fc44dd1bc055 |
| tools/t25d/score.py | 16485 | d7d124c24aed3bfe2574fb099d1f2dece0012545a026cb02def67cd5a5556ddc |
| tools/t25d/t25d_runner.py | 28812 | 0d7ae12b70d2045e53de516d03717a757f33e8c186893870a6c21a430e48c26e |

## N27-M2 additions (2026-11-28)

The first push missed our own modules under src/. Found by reading the staged code (AST imports, sys.path
literals and script paths, followed transitively; nothing imported). Missing and now staged: src/pocg2_run.py,
src/grasp_fork.py (imported by pocg2_run as `gf`), src/census_run.py, src/pocg2_a3.py, src/pocg2_proxy_table.py.
All other non-stdlib imports are third-party (numpy, scipy, mujoco, torch, transformers, PIL, tyro, websockets,
huggingface_hub, openpi, openpi_client, maniphysics, and openpi's own scripts/serve_policy.py).

Third-party repositories, `git status --short`: ManiPhysicsBench (db717ec0b80a), external/repos/LIBERO
(-> openpi/third_party/libero, f78abd68ee28) and external/repos/openpi (-> /ssd_4TB/devashri/mpb/openpi, 215abfb217db;
submodules aloha d1dc83afd89d, libero f78abd68ee28): all clean, so no .patch file.
external/repos/_openpi_stubs and external/repos/_openpi_client_deps: **do not exist on this host** (searched
/ssd_4TB/devashri, depth 5). They are named on PYTHONPATH in launch.json / tools/n26f/jobenv.sh, but Python skips
missing PYTHONPATH entries, so nothing of them is used; openpi_client comes from
external/repos/openpi/packages/openpi-client/src (also on that PYTHONPATH).

### What pocg2_run provides (what the runners take from it)

- `_setup()` (used by every runner, ~40 call sites): imports and returns, in order,
  `numpy`, `grasp_fork` as `gf` (snapshot / restore at grasp onset: `snapshot`, `restore`, `restore_qpos_qvel_only`,
  `mj_state`, `onset`), `openpi_client.image_tools`, `maniphysics.bench.libero.tasks.make_maniphys_env`,
  `make_client`, `build_element`, `DUMMY_ACTION` (from maniphysics.evaluation.libero.openpi.run_libero_openpi) and
  `maniphysics.evaluation.record.finalize_episode`. Nothing else runs at import (simulator modules load inside `_setup`).
- `event(msg)`: timestamped line to stdout and to `EV` (= logs/pocg2_events.log).
- `EV`, `PORT`, `TEMPLATE` (= results/census_mpb/pi05/run/Egg/launch.json) and `port_open()` (127.0.0.1:PORT check).
- Its own phase1 / forks / driver code (POCG-2) is not called by the later runners.

### Files added by N27-M2

| path | bytes | sha256 |
|---|---|---|
| src/census_run.py | 19557 | ba734dc445d3da74a7cadda67789ae742d31e18ed88900d034bb103a491e2f02 |
| src/grasp_fork.py | 5542 | 06a028127552b3e74c678b546666aad98053b53775260ddf2e5fe1eb45662b49 |
| src/pocg2_a3.py | 17861 | 7a9dcdc2b9a11180d4cc6bfe253a732e451abc8034d30b38957b54f9649cc54c |
| src/pocg2_proxy_table.py | 6257 | c6588036363990cd4158f1e8ecff70a69d9749274f408000d29ffae84a4c8a8b |
| src/pocg2_run.py | 21248 | c813968f60ef9626b3e644fdd497cb111ddbe72c1cb4e2ac39a0d2cfba5f179f |
| GRIPPER_CHECK.md | 2005 | f3e7ec8f62b7caf3f6af00a9756dd01983387557deb00b1143b6312e128ce588 |
| CKPT_sha256.txt | 2179 | e4787e689bdc88102dfbc5350fbe8c7544ef34ac34816ee825bea3516caf1dcc |
