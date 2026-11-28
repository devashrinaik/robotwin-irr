#!/bin/bash
# Re-run tools/f4/kinds.py after each ARM_DONE line, until the A3 driver (2331152) exits.
cd /ssd_4TB/devashri/mpb; L=results/f4/score_events.log
n=$(grep -c "ARM_DONE" $L)
while ps -p 2331152 >/dev/null; do
  m=$(grep -c "ARM_DONE" $L)
  if [ "$m" -gt "$n" ]; then n=$m; PYTHONPATH=ManiPhysicsBench/src nice -n 19 envs/libero/bin/python -B tools/f4/kinds.py > /dev/null 2>results/f4/tables/kinds_err.txt; echo "$(date '+%F %T') kinds.py rerun rc=$? after: $(grep ARM_DONE $L | tail -1 | cut -c1-40)"; fi
  sleep 30
done
PYTHONPATH=ManiPhysicsBench/src nice -n 19 envs/libero/bin/python -B tools/f4/kinds.py > /dev/null; echo "$(date '+%F %T') final kinds.py rc=$?"
