#!/bin/bash
# M25-S: the three pilot solves in parallel, CPU only, nice 19, 2 threads each (fem.json), 1 h wall limit each.
# Each solve runs in its own session (setsid); the disk guard (free /ssd_4TB < 20 GB) and the limit act only on these.
# Log results/m25s/pilot/run.log
M=/ssd_4TB/devashri/mpb; cd $M; source env.sh; mkdir -p results/m25s/pilot; LOG=results/m25s/pilot/run.log
export PYTHONPATH=$M/ManiPhysicsBench/src HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=; unset HF_TOKEN HF_TOKEN_PATH
declare -A PG ST
for T in PaperCup Yakult PortionCup; do
  setsid nice -n 19 envs/fem/bin/python tools/m25s/pilot.py $T > results/m25s/pilot/$T.log 2>&1 < /dev/null &
  PG[$T]=$!; ST[$T]=$(date +%s); echo "$(date '+%F %T') START $T pid=${PG[$T]}" >> $LOG
done
while :; do
  alive=0
  for T in "${!PG[@]}"; do
    p=${PG[$T]}; [ -z "$p" ] && continue
    if ! kill -0 $p 2>/dev/null; then wait $p; echo "$(date '+%F %T') END $T rc=$? wall_s=$(( $(date +%s) - ${ST[$T]} ))" >> $LOG; PG[$T]=; continue; fi
    alive=1; free=$(df --output=avail -B1G /ssd_4TB | tail -1 | tr -d ' ')
    if [ $(( $(date +%s) - ${ST[$T]} )) -gt 3600 ] || [ "$free" -lt 20 ]; then
      echo "$(date '+%F %T') STOP $T (limit 3600 s or disk free ${free} GB < 20): TERM to process group $p" >> $LOG
      kill -TERM -- -$p; sleep 30; kill -KILL -- -$p 2>/dev/null
    fi
  done
  [ $alive = 0 ] && break; sleep 10
done
echo "$(date '+%F %T') ALL DONE" >> $LOG
