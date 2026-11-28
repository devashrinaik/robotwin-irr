#!/bin/bash
# M25-C amendment: wait for PART's first launch to END, then start its continuation with the rest of the amended budget.
# usage: tools/m25c/cont_watch.sh p1|p2 TOTAL_CAP_S
P=$1; TOT=$2; M=/ssd_4TB/devashri/mpb; L=$M/results/m25c/$P/launch.log
until grep -q "^.* $P END " $L; do sleep 20; done
GH=$(grep " $P END " $L | head -1 | sed 's/.*gpu_h=\([0-9.]*\).*/\1/')
B=$(python3 -c "print(round($TOT - $GH*3600))")
echo "$(date '+%F %T') $P first launch END gpu_h=$GH -> continuation budget_s=$B" >> $L
if grep -q "STOP: rollout cap" $L && [ "$B" -gt 900 ]; then
  cd $M; source env.sh; exec python3 tools/m25c/launch.py $P --cont $B
else
  echo "$(date '+%F %T') $P no continuation (finished, other stop, or budget <= 900 s)" >> $L
fi
