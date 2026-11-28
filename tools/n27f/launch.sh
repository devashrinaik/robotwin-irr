#!/bin/bash
# N27-F launcher: detached driver at nice 19 / ionice idle; the driver starts the black box, then the server and workers on GPU 1.
set -e
cd /ssd_4TB/devashri/mpb
source tools/n27f/env.sh
mkdir -p /hdd_10tb/devashri/mpb_n27f/launch_n27f
setsid nice -n 19 ionice -c 3 python3 tools/n27f/n27f_drive.py >> /hdd_10tb/devashri/mpb_n27f/launch_n27f/drive.out 2>&1 < /dev/null &
echo "driver pid $!"
