#!/bin/bash
# N26-F (= tools/n26d/cpurun.sh copied, RTROOT default results/n26f; = tools/n26c/cpurun.sh = tools/t25d/cpurun.sh copied): run a CPU-side simulator script with the workers' job environment (results/census_mpb/pi05/run/Egg/launch.json),
# EGL on GPU $GPU (default 0), MPB_RUNTIME_ROOT=$RTROOT. usage: GPU=0 RTROOT=DIR tools/t25d/cpurun.sh script.py args...
M=/ssd_4TB/devashri/mpb; source $M/env.sh
eval "$($M/envs/libero/bin/python -I -c "
import json, shlex
j = json.load(open('$M/results/census_mpb/pi05/run/Egg/launch.json'))['jobs'][0]
for k, v in j['env'].items():
    print(f'export {k}={shlex.quote(v)}')
")"
[ -n "$THREADS" ] && export OMP_NUM_THREADS=$THREADS MKL_NUM_THREADS=$THREADS OPENBLAS_NUM_THREADS=$THREADS
export CUDA_VISIBLE_DEVICES=${GPU:-0} MUJOCO_EGL_DEVICE_ID=${GPU:-0} MPB_RUNTIME_ROOT=${RTROOT:-$M/results/n26f/cpucheck/generated}
unset HF_TOKEN HF_TOKEN_PATH; export HF_HUB_OFFLINE=1
cd $M/ManiPhysicsBench && exec nice -n 19 ionice -c 3 $M/envs/libero/bin/python "$@"
