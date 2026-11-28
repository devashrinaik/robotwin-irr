#!/bin/bash
# F5 A4: start the F5 scoring driver only after F4 scoring has ended (driver pid 2331152 gone and its END line written).
MPB=/ssd_4TB/devashri/mpb; cd $MPB
until ! ps -p 2331152 >/dev/null; do sleep 30; done
if ! grep -q "F4 A3 SCORING END" results/f4/score_events.log; then echo "$(date '+%F %T') F4 driver gone without its END line -> F5 scoring NOT started"; exit 1; fi
if pgrep -f "maniphysics.evaluation.batch" -u $(id -u) >/dev/null; then echo "$(date '+%F %T') a scorer of ours is still running -> F5 scoring NOT started"; exit 1; fi
source env.sh
nohup nice -n 19 envs/libero/bin/python -B tools/f5/score_f5.py > results/f5/score_f5_launcher.out 2>&1 &
echo "$(date '+%F %T') F5 scoring driver started pid=$!"
