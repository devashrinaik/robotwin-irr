"""N27-A Part 2 checks. (1) W at 2 N (CHK2) vs N26-F C3's saved OFF2 and W at 3 N (CHK3) vs T25-D's saved OFF3, Egg x 1
seeds 0-4: every array of traj and steps identical (tools/m25c/same.py). (2) S and R vs W up to t* (the control step that
contains the failed first lift): executed actions (steps exe, t <= t*), sensed pad forces (sense aL/aR, t <= t*) and the
recorder's pad forces (traj contact_f_L/R, rows < row_star) identical. Writes /hdd_10tb/devashri/mpb_n27a/CHECK_RESULT.json;
exit 0 iff all pass. usage: envs/libero/bin/python -I tools/n27a/check2.py"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); H = Path('/hdd_10tb/devashri/mpb_n27a')
PY = str(MPB / 'envs/libero/bin/python')
ref = {'CHK2': MPB / 'results/n26f/p5_C3_Egg/OFF2', 'CHK3': MPB / 'results/t25d/p1_Egg/OFF3'}
out = dict(passed=True, same={}, sr={})
for stg, R in ref.items():
    csv = H / f'{stg}_W_same.csv'
    q = subprocess.run([PY, '-I', str(MPB / 'tools/m25c/same.py'), str(R), str(H / stg / 'x1' / 'W'), '0,1,2,3,4', str(csv)],
                       capture_output=True, text=True)
    out['same'][stg] = dict(rc=q.returncode, csv=str(csv), table=csv.read_text() if csv.exists() else q.stderr[-500:])
    if q.returncode != 0:
        out['passed'] = False
    for s in range(5):
        fw = H / stg / 'x1' / 'W' / 'fl' / f'fl_seed{s:03d}.json'
        if not fw.exists():
            out['passed'] = False; out['sr'][f'{stg} s{s}'] = 'W missing'; continue
        fl = json.loads(fw.read_text())['fl']
        if not fl.get('failed'):
            out['sr'][f'{stg} s{s}'] = 'no failed first lift (S, R not run)'; continue
        ts, rs = fl['t_star'], fl['row_star']
        for arm in ('S', 'R'):
            A, B = H / stg / 'x1' / 'W', H / stg / 'x1' / arm
            try:
                sa, sb = np.load(A / 'steps' / f's_seed{s:03d}.npz'), np.load(B / 'steps' / f's_seed{s:03d}.npz')
                ma, mb = sa['t'] <= ts, sb['t'] <= ts
                ok = np.array_equal(sa['exe'][ma], sb['exe'][mb])
                xa, xb = np.load(A / 'sense' / f'x_seed{s:03d}.npz'), np.load(B / 'sense' / f'x_seed{s:03d}.npz')
                ka, kb = xa['t'] <= ts, xb['t'] <= ts
                ok &= all(np.array_equal(xa[k][ka], xb[k][kb]) for k in ('aL', 'aR', 'nL', 'nR'))
                ta = np.load(A / 'traj' / f'env01_ep{s:04d}_traj.npz'); tb = np.load(B / 'traj' / f'env01_ep{s:04d}_traj.npz')
                ok &= all(np.array_equal(ta[k][:rs], tb[k][:rs]) for k in ('contact_f_L', 'contact_f_R', 'pd_force'))
                fb = json.loads((B / 'fl' / f'fl_seed{s:03d}.json').read_text())['fl']
                ok &= fb.get('t_star') == ts and fb.get('row_star') == rs
            except FileNotFoundError as e:
                ok = False; print('missing', e)
            out['sr'][f'{stg} s{s} {arm}'] = 'identical to W up to t*' if ok else 'DIFFERS'
            if not ok:
                out['passed'] = False
n_sr = sum(1 for k, v in out['sr'].items() if v.startswith('identical'))
out['n_sr_compared'] = n_sr
if not out['passed']:
    out['why'] = 'see same / sr'
(H / 'CHECK_RESULT.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: (v if k != 'same' else {s: x['rc'] for s, x in v.items()}) for k, v in out.items()}))
sys.exit(0 if out['passed'] else 1)
