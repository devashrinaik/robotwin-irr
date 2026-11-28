#!/bin/bash
# N27-A Part 4 launcher = tools/lm1/launch.sh copied and adapted: GPU 0 only (the LM is the one allowed third process, beside
# Block I's server and worker); waits until Part 2's checks have passed (CHECK_RESULT.json), GPU 0 has >= 19,550 MiB free
# (LM-1's measured 16.02 GiB peak reserved + context + 2 GB; LM-1's own gate) and the 1-min load is < 16 ("dont overload").
# Cap 1 h (timeout 3600). nice 19, ionice -c 3, 2 threads, HF_HUB_OFFLINE=1, HF_TOKEN / HF_TOKEN_PATH unset, caches on /hdd_10tb.
NEED_MIB=19550
source /ssd_4TB/devashri/mpb/tools/lm1/hddenv.sh
unset HF_TOKEN HF_TOKEN_PATH
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 HF_HUB_OFFLINE=1
cd /ssd_4TB/devashri/mpb
L=/hdd_10tb/devashri/mpb_n27a/p4_launch.log
while true; do
  ok=$(python3 -c "import json;print(int(json.load(open('/hdd_10tb/devashri/mpb_n27a/CHECK_RESULT.json')).get('passed',False)))" 2>/dev/null)
  free=$(nvidia-smi -i 0 --query-gpu=memory.free --format=csv,noheader,nounits)
  load=$(cut -d' ' -f1 /proc/loadavg)
  echo "$(date '+%F %T') checks=${ok:-none} gpu0_free=$free need=$NEED_MIB load1=$load" >> $L
  [ "$ok" = "0" ] && { echo "$(date '+%F %T') checks failed: Part 4 not started" >> $L; exit 1; }
  [ "$ok" = "1" ] && [ "$free" -ge $NEED_MIB ] && awk -v l=$load 'BEGIN{exit !(l<16)}' && break
  sleep 60
done
export CUDA_VISIBLE_DEVICES=0
echo "$(date '+%F %T') START p4_lm.py on GPU 0" >> $L
nice -n 19 ionice -c 3 timeout 3600 /hdd_10tb/devashri/envs/lm1/bin/python -u tools/n27a/p4_lm.py >> /hdd_10tb/devashri/mpb_n27a/p4_lm.log 2>&1
echo "$(date '+%F %T') END rc=$?" >> $L
