# N26-D scoring (CPU; at most two scorers; runtime with timeout_s 2700: a solve past 45 min is stopped)

N26-D lanes: 1 START, 2 START, 2 START, 1 START, 1 END 

A grasp whose solve was stopped at 45 min is counted **unknown** in both kinds (brief; the benchmark would keep a prefix or donor verdict).

**Not scored (brief):** CherryTomatoW30L40, Plum and Walnut arms that close under a limit (OFF3, LAD2, LAD3, LADX-type arms): their damage forces (12.8, 30 and 51 N) are far above any limit we apply.

| # | item | state | episodes scored / in arm | verdict | grasps scored | safe / damaged / unknown | successes | successes with no damaged grasp | successes with every grasp safe | solves stopped at 45 min |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | Egg_OFF3 (folder n26c/assessment/Egg_OFF3) | checks passed (N26-C lane A) | 100 / 100 | raw | 178 | 165 / 0 / 13 | 67 | 67 | 58 | 1 |
| 0 | Egg_OFF3 (folder n26c/assessment/Egg_OFF3) | checks passed (N26-C lane A) | 100 / 100 | coupled | 178 | 18 / 0 / 160 | 67 | 67 | 3 | 1 |
| 1 | Egg_LAD2 (folder n26d/assessment/Egg_LAD2) | checks passed | 100 / 100 | raw | 171 | 155 / 0 / 16 | 58 | 58 | 52 | 2 |
| 1 | Egg_LAD2 (folder n26d/assessment/Egg_LAD2) | checks passed | 100 / 100 | coupled | 171 | 21 / 0 / 150 | 58 | 58 | 0 | 2 |
| 2 | Strawberry_OFF3 (folder n26d/assessment/Strawberry_OFF3) | rc_halted, counts partial | 31 / 50 | raw | 92 | 16 / 30 / 46 | 30 | 11 | 0 | 40 |
| 2 | Strawberry_OFF3 (folder n26d/assessment/Strawberry_OFF3) | rc_halted, counts partial | 31 / 50 | coupled | 92 | 25 / 0 / 67 | 30 | 30 | 1 | 40 |
| 3 | Strawberry_OFF20 (folder n26d/assessment/Strawberry_OFF20) | stopped: solves do not finish in 45 min, counts partial | 4 / 50 | raw | 13 | 0 / 9 / 4 | 4 | 2 | 0 | 4 |
| 3 | Strawberry_OFF20 (folder n26d/assessment/Strawberry_OFF20) | stopped: solves do not finish in 45 min, counts partial | 4 / 50 | coupled | 13 | 0 / 9 / 4 | 4 | 2 | 0 | 4 |
| 4 | Potato_LAD2 (folder n26d/assessment/Potato_LAD2) | deferred to N26-F (results/n26f/assessment), counts partial | 4 / 50 | raw | 7 | 7 / 0 / 0 | 4 | 4 | 4 | 0 |
| 4 | Potato_LAD2 (folder n26d/assessment/Potato_LAD2) | deferred to N26-F (results/n26f/assessment), counts partial | 4 / 50 | coupled | 7 | 7 / 0 / 0 | 4 | 4 | 4 | 0 |
| 5 | Egg_m6_OFF20 (folder n26d/assessment/Egg_m6_OFF20) | checks passed | 50 / 50 | raw | 138 | 0 / 128 / 10 | 33 | 1 | 0 | 2 |
| 5 | Egg_m6_OFF20 (folder n26d/assessment/Egg_m6_OFF20) | checks passed | 50 / 50 | coupled | 138 | 0 / 131 / 7 | 33 | 1 | 0 | 2 |
| 6 | Egg_m6_OFF3 | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 7 | Egg_m6_LAD2 | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 8 | Egg_m6_LADX | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 9 | Egg_m3_LAD2 | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 10 | Egg_m3_LADX | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 11 | Strawberry_LAD2C2 | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 12 | Strawberry_LAD2 | deferred to N26-F (results/n26f/assessment) | | | | | | | | |
| 13 | Egg_LAD3 | deferred to N26-F (results/n26f/assessment) | | | | | | | | |

Solves stopped at 45 min, all items: **49**.
