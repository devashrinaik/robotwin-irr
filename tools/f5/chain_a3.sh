#!/bin/bash
# F5 A3 chain: smoke3 -> checks -> smoke3_pause -> full -> P -> full_pause (if budget). Stops at the first failure.
cd /ssd_4TB/devashri/mpb; source env.sh; PY=envs/libero/bin/python; R=results/f5
log(){ echo "$(date '+%F %T') $*" | tee -a $R/chain_a3.log; }
gate(){ $PY -B tools/f5/checks.py "$@" > $R/$(basename $1)_checks.txt 2>&1; tail -1 $R/$(basename $1)_checks.txt | grep -q "^ALL PASS"; }
python3 tools/f5/launch.py smoke3 >> $R/chain_a3.out 2>&1 || { log "smoke3 launcher rc!=0 -> STOP"; exit 1; }
gate $R/smoke3 --pause-out $R/pause_steps_smoke3.json || { log "smoke3 checks FAIL -> STOP"; exit 1; }
log "smoke3 checks PASS"
python3 tools/f5/launch.py smoke3_pause >> $R/chain_a3.out 2>&1 || { log "smoke3_pause launcher rc!=0 -> STOP"; exit 1; }
gate $R/smoke3 || { log "smoke3 (+pause) checks FAIL -> STOP"; exit 1; }
log "smoke3_pause checks PASS -> full"
python3 tools/f5/launch.py full >> $R/chain_a3.out 2>&1 || { log "full launcher rc!=0 -> STOP"; exit 1; }
gate $R/full --pause-out $R/pause_steps.json || { log "full checks FAIL -> STOP (no pause arm)"; exit 1; }
log "full checks PASS"
B=$($PY -B -c "
import re,glob
u=sum(float(m) for f in glob.glob('$R/*/launch.log') for m in re.findall(r' END wall_s=\d+ gpu_h=([0-9.]+)', open(f).read()))
g=[float(m) for m in re.findall(r' END wall_s=\d+ gpu_h=([0-9.]+)', open('$R/full/launch.log').read())][-1]
est=g/700*100; print(f'{u:.3f} {est:.3f} {int(4-u >= 1.3*est)}')")
log "GPU used/est-pause/ok: $B"
if [ "$(echo $B | awk '{print $3}')" != "1" ]; then log "RCM+PAUSE DROPPED (GPU budget)"; exit 0; fi
python3 tools/f5/launch.py full_pause >> $R/chain_a3.out 2>&1 || { log "full_pause launcher rc!=0 -> STOP"; exit 1; }
gate $R/full && log "full_pause checks PASS; rollouts complete" || log "full_pause checks FAIL"
