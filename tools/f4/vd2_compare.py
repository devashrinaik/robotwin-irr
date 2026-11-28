"""V-D2: episodes re-run through the reconnect path (forced websocket drop at the 3rd query, then reconnect and
re-run from the fork snapshot) vs the originals in results/f4/full. Must match exactly: outcome, steps, final egg
pose, and every recorder array. usage: envs/libero/bin/python tools/f4/vd2_compare.py -> results/f4/vd2/compare.md
"""
import json, sys
from pathlib import Path
import numpy as np

F4 = Path('/ssd_4TB/devashri/mpb/results/f4')


def recs(root):
    R, X = {}, {}
    for f in sorted(root.glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
            elif r.get('kind') == 'reconnect':
                X.setdefault((r['arm'], r['seed']), []).append(r)
    return R, X


O, _ = recs(F4 / 'full')
V, X = recs(F4 / 'vd2')
pairs = [tuple(p) for p in json.loads((F4 / 'vd2/pairs.json').read_text())]
L = ['# V-D2: reconnect path vs original (exact match required)', '',
     '| arm | seed | forced drop -> reconnect | success orig / V-D2 | steps orig / V-D2 | final egg pos diff (m) | '
     'final egg quat diff | all recorder arrays identical | step log identical | match |', '|---|---|---|---|---|---|---|---|---|---|']
ok_all = True
for a, s in pairs:
    o, v = O.get((a, s)), V.get((a, s))
    if o is None or v is None:
        L.append(f'| {a} | {s} | {len(X.get((a, s), []))} | missing record | | | | | | NO |'); ok_all = False; continue
    zo, zv = np.load(o['trajectory']), np.load(v['trajectory'])
    same = set(zo.files) == set(zv.files) and all(np.array_equal(zo[k], zv[k], equal_nan=zo[k].dtype.kind == 'f')
                                                  for k in zo.files)   # NaN = no contact; NaN positions must match
    so = np.load(F4 / 'full' / a / 'steps' / f's_seed{s:03d}.npz'); sv = np.load(F4 / 'vd2' / a / 'steps' / f's_seed{s:03d}.npz')
    ssame = set(so.files) == set(sv.files) and all(np.array_equal(so[k], sv[k], equal_nan=so[k].dtype.kind == 'f')
                                                   for k in so.files)
    dp = float(np.abs(zo['obj_p'][-1] - zv['obj_p'][-1]).max()); dq = float(np.abs(zo['obj_q'][-1] - zv['obj_q'][-1]).max())
    m = o['success'] == v['success'] and o['steps'] == v['steps'] and dp == 0 and dq == 0 and same and ssame \
        and len(X.get((a, s), [])) >= 1
    ok_all &= m
    L.append(f"| {a} | {s} | {len(X.get((a, s), []))} | {o['success']} / {v['success']} | {o['steps']} / {v['steps']} | "
             f"{dp:.3g} | {dq:.3g} | {same} | {ssame} | {'YES' if m else 'NO'} |")
L += ['', f"**V-D2: {'PASS - all match exactly' if ok_all else 'FAIL - stop before scoring'}**"]
(F4 / 'vd2/compare.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
sys.exit(0 if ok_all else 1)
