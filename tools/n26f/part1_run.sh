#!/bin/bash
# N26-F Part 1: run the replay jobs (results/n26f/part1/jobs.txt), at most 4 at once, each via tools/n26f/cpurun.sh
# (GPU 1 EGL for the env's camera, 2 threads, nice 19, ionice -c 3). usage: tools/n26f/part1_run.sh
M=/ssd_4TB/devashri/mpb
cd $M
cat results/n26f/part1/jobs.txt | xargs -P 4 -L 1 bash -c 'GPU=1 THREADS=2 RTROOT=$0/results/n26f/part1/scratch/generated/$1_$2 '"$M"'/tools/n26f/cpurun.sh '"$M"'/tools/n26f/part1_replay.py "$@" >> '"$M"'/results/n26f/part1/replay.log 2>&1' $M
echo "ALL DONE $(date)" >> $M/results/n26f/part1/replay.log
