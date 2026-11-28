#!/bin/bash
# JOB F4 Amendment 2 item 5: when the full rollouts end with every worker rc 0 -> success-only report, then scoring.
# Also runs the F3 closing-time analysis on results/f4/full (CPU, 6 processes, nice 19) after scoring has started.
MPB=/ssd_4TB/devashri/mpb; cd $MPB; source env.sh
LOG=results/f4/full/launch.log
until grep -q ' full END ' $LOG; do sleep 30; done
if ! grep -q "full workers done rcs={0: 0, 1: 0, 2: 0, 3: 0}" $LOG; then
  echo "$(date '+%F %T') NOT ALL WORKERS rc 0 -> scoring NOT started"; tail -3 $LOG; exit 1; fi
echo "$(date '+%F %T') all workers rc 0"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ManiPhysicsBench/src nice -n 19 envs/libero/bin/python -B tools/f4/report.py rollouts
PYTHONDONTWRITEBYTECODE=1 nice -n 19 envs/libero/bin/python -B tools/f4/checks.py full > /dev/null; echo "full-run checks rc=$?"
nohup nice -n 19 envs/libero/bin/python -B tools/f4/score.py > results/f4/score_launcher.out 2>&1 &
echo "$(date '+%F %T') scoring started pid=$!"
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=ManiPhysicsBench/src nice -n 19 \
  envs/libero/bin/python -B tools/f3/f3_analysis.py results/f4/full results/f4/tables/per_episode_f3.csv \
  W34 W46 TP34 TP40 TP46 FC2 FC4 FC6
echo "$(date '+%F %T') f3 analysis on F4 done rc=$?"
