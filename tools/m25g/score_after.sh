#!/bin/bash
# M25-G: start LADDER scoring only after M25-E's scorer has ended (its log line "SCORING END" and no tools/m25e/score.py process).
cd /ssd_4TB/devashri/mpb
until grep -q "SCORING END" results/m25e/score.out && ! pgrep -u "$(id -u)" -f "tools/m25e/score.py" > /dev/null; do sleep 60; done
echo "$(date '+%F %T') M25-E scoring ended; starting LADDER scoring" >> results/m25g/score_after.log
CAPEND=$(( $(date +%s) + 12*3600 ))
exec nice -n 19 envs/libero/bin/python -B tools/m25g/score.py $CAPEND LADDER=/ssd_4TB/devashri/mpb/results/m25g/p2/LADDER/traj=/ssd_4TB/devashri/mpb/results/m25g/p2=LADDER=0.0005115 > results/m25g/score.out 2>&1 < /dev/null
