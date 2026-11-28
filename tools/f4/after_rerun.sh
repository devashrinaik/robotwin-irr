#!/bin/bash
# D2: after the rerun -> require worker rc 0 AND an episode record for all 8 x 100; then report, checks, scoring.
MPB=/ssd_4TB/devashri/mpb; cd $MPB; source env.sh
LOG=results/f4/full/launch.log
until [ "$(grep -c ' full END ' $LOG)" -ge 2 ]; do sleep 30; done
N=$(cat results/f4/full/w*.jsonl | grep '"kind": "episode"' | python3 -c "import sys,json; print(len({(json.loads(l)['arm'],json.loads(l)['seed']) for l in sys.stdin}))")
echo "$(date '+%F %T') distinct episodes recorded: $N"; tail -2 $LOG
if [ "$N" != "800" ] || [ "$(grep ' full workers done ' $LOG | tail -1 | grep -c 'rcs={0: 0, 1: 0, 2: 0, 3: 0}')" != "1" ]; then
  echo "NOT COMPLETE -> scoring NOT started"; exit 1; fi
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ManiPhysicsBench/src nice -n 19 envs/libero/bin/python -B tools/f4/report.py rollouts
PYTHONDONTWRITEBYTECODE=1 nice -n 19 envs/libero/bin/python -B tools/f4/checks.py full | head -4
nohup nice -n 19 envs/libero/bin/python -B tools/f4/score.py > results/f4/score_launcher.out 2>&1 &
echo "$(date '+%F %T') scoring started pid=$!"
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ManiPhysicsBench/src nice -n 19 \
  envs/libero/bin/python -B tools/f3/f3_analysis.py results/f4/full results/f4/tables/per_episode_f3.csv \
  W34 W46 TP34 TP40 TP46 FC2 FC4 FC6
echo "$(date '+%F %T') f3 analysis on F4 done rc=$?"
