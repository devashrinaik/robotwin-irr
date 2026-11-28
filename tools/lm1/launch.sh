#!/bin/bash
# LM-1 launcher: pick the card with >= NEED_MIB free (measured need of the bf16 7B model + 2 GB; need set from the load
# measurement of the first run, initial estimate 17,500 MiB for 16.6 GB of weights + working memory -> 19,550), checking
# every 60 s for at most 60 min, then run tools/lm1/ask.py there under nice 19 / ionice -c 3 / 2 threads. Our processes only.
NEED_MIB=${NEED_MIB:-19550}
source /ssd_4TB/devashri/mpb/tools/lm1/hddenv.sh
cd /ssd_4TB/devashri/mpb
for i in $(seq 0 60); do
  card=$(nvidia-smi --query-gpu=index,memory.free --format=csv,noheader,nounits | awk -F', ' -v n=$NEED_MIB '$2>=n {print $1" "$2}' | sort -k2 -nr | head -1 | cut -d' ' -f1)
  echo "$(date '+%F %T') check $i: free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | tr '\n' ' ') need=$NEED_MIB card=${card:-none}"
  [ -n "$card" ] && break
  [ $i -eq 60 ] && { echo "NO CARD within 60 min"; exit 3; }
  sleep 60
done
export CUDA_VISIBLE_DEVICES=$card
echo "$(date '+%F %T') START ask.py on GPU $card"
exec nice -n 19 ionice -c 3 /hdd_10tb/devashri/envs/lm1/bin/python -u tools/lm1/ask.py
