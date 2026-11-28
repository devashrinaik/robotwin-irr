#!/bin/bash
# N26-G (= tools/n26f/cpurun.sh copied; caches on /hdd_10tb via tools/n26g/env.sh, sourced AFTER the job environment):
# run a CPU-side simulator script with the workers' job environment, EGL on GPU $GPU (default 1), 2 threads, nice 19, ionice -c 3.
M=/ssd_4TB/devashri/mpb; source $M/env.sh
eval "$($M/envs/libero/bin/python -I -c "
import json, shlex
j = json.load(open('$M/results/census_mpb/pi05/run/Egg/launch.json'))['jobs'][0]
for k, v in j['env'].items():
    print(f'export {k}={shlex.quote(v)}')
")"
source $M/tools/n26g/env.sh
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=${GPU:-1} MUJOCO_EGL_DEVICE_ID=${GPU:-1} MPB_RUNTIME_ROOT=/hdd_10tb/devashri/mpb_n26g/runtime/cpucheck
cd $M/ManiPhysicsBench && exec nice -n 19 ionice -c 3 $M/envs/libero/bin/python -B "$@"
