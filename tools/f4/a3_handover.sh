#!/bin/bash
# A3: wait until the old driver (819054) has finished TP46 and exited; then start score_a3.py.
MPB=/ssd_4TB/devashri/mpb; cd $MPB
until ! ps -p 819054 >/dev/null; do sleep 2; done
L=results/f4/score_events.log
if ! grep -q "TP46 rc=0" $L; then echo "$(date '+%F %T') TP46 did not end rc=0 -> A3 driver NOT started"; grep -E "TP46 rc=|HALT|CAP" $L | tail -2; exit 1; fi
if [ -e results/f4/assessment/FC2 ]; then echo "$(date '+%F %T') old driver had started FC2 (race lost) -> A3 driver NOT started; report"; exit 1; fi
source env.sh
nohup nice -n 19 envs/libero/bin/python -B tools/f4/score_a3.py > results/f4/score_a3_launcher.out 2>&1 &
echo "$(date '+%F %T') A3 driver started pid=$!"
