"""N27-F check (before cell 1): W at mass x 6, cap 3.0 N, seeds 0-4 (stage CHK) vs the saved N26-D Egg x 6 OFF3 episodes
(results/n26d/p1_Egg_m6/OFF3, same F2 fork points, N26-D Mass): every array of traj and steps identical
(tools/m25c/same.py, unchanged). Writes /hdd_10tb/devashri/mpb_n27f/CHECK_RESULT.json; exit 0 iff 5/5 identical.
usage: envs/libero/bin/python -I tools/n27f/check.py"""
import json, os, subprocess, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); H = Path('/hdd_10tb/devashri/mpb_n27f')
PY = str(MPB / 'envs/libero/bin/python')
ref = MPB / 'results/n26d/p1_Egg_m6/OFF3'
csv = H / 'CHK_W_same.csv'
q = subprocess.run([PY, '-I', str(MPB / 'tools/m25c/same.py'), str(ref), str(H / 'CHK' / 'x6' / 'W'), '0,1,2,3,4', str(csv)],
                   capture_output=True, text=True)
out = dict(passed=q.returncode == 0, rc=q.returncode, ref=str(ref), stdout=q.stdout.strip()[-1500:], stderr=q.stderr.strip()[-800:],
           table=csv.read_text() if csv.exists() else None)
tmp = H / 'CHECK_RESULT.json.tmp'
with open(tmp, 'w') as f:
    f.write(json.dumps(out, indent=1)); f.flush(); os.fsync(f.fileno())
os.replace(tmp, H / 'CHECK_RESULT.json')
print(json.dumps({k: out[k] for k in ('passed', 'rc', 'stdout')}))
sys.exit(0 if out['passed'] else 1)
