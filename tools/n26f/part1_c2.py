"""N26-F Part 1c, second view (read only): after the ladder chose a hold (state 'done'), windows of 0.2 s in which the sustained
two-pad squeeze is above the CARRYING CAP (ladder margin) by > 0.05 N, with the limit actually in force there (tp cap), the
latch state, the latch gap G (= two-pad width at step a + 4 mm) and the finger gap. usage: python -B tools/n26f/part1_c2.py"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from part1_analyze import SETS, SRC, eps  # noqa: E402
TOL = 0.05
out, tab = [], defaultdict(lambda: [0, 0, 0, 0])
for setname, arm, task, K, jd in SETS:
    for seed, r in sorted(eps(jd, arm).items()):
        L = r.get('ladder') or {}
        mg, te = L.get('margin'), L.get('t_end')
        k = (SRC[setname], task, K, arm); tab[k][0] += 1
        if mg is None or te is None:
            continue
        tab[k][1] += 1
        Z = np.load(jd / arm / 'traj' / f'env01_ep{seed:04d}_traj.npz'); tp = np.load(jd / arm / 'tp' / f'tp_seed{seed:03d}.npz')
        J = json.load(open(jd / arm / 'tp' / f'tp_seed{seed:03d}.json'))
        r0 = int(tp['row'][0]); n = len(tp['row'])
        f = np.minimum(Z['contact_f_L'], Z['contact_f_R'])[r0:r0 + n]
        if len(f) < 100:
            continue
        wmin = np.lib.stride_tricks.sliding_window_view(f, 100).min(1)
        cap = np.maximum(tp['cap1'], tp['cap2'])[:len(f)]
        wcap = np.lib.stride_tricks.sliding_window_view(cap, 100).max(1)
        tt = tp['t'][:len(wmin)]
        m = (tt >= te) & (wmin > mg + TOL)
        if not m.any():
            continue
        tab[k][2] += 1
        i = int(np.argmax(np.where(m, wmin, -1)))
        notforce = bool(wcap[i] > mg + 1e-9)
        tab[k][3] += notforce
        out.append(dict(src=SRC[setname], task=task, mass_x=K, arm=arm, seed=seed, success=r['success'], margin=mg, t=int(tt[i]),
                        squeeze=round(float(wmin[i]), 2), cap_in_force=float(wcap[i]), latched=int(tp['latched'][i]),
                        G_mm=round(J['G'] * 1e3, 1) if J.get('G') else None, width_mm=round(L['width'] * 1e3, 1) if L.get('width') else None,
                        gap_mm=round(float(tp['gap'][i]) * 1e3, 1), latch_events=len(J.get('switches') or [])))
print('| source | object | mass × | arm | episodes | with a hold (carrying cap set) | squeeze > carrying cap after the hold | of which the limit in force was above the carrying cap (latch released / not re-engaged) |')
print('|---|---|---|---|---|---|---|---|')
for k, v in tab.items():
    print(f'| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {v[0]} | {v[1]} | {v[2]} | {v[3]} |')
print()
print('| source | object ×mass | arm | seed | success | carrying cap N | step | sustained squeeze N | limit in force N | latched | G mm (width + 4) | finger gap mm | latch events after the hold |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for d in out:
    print(f"| {d['src']} | {d['task']} ×{d['mass_x']} | {d['arm']} | {d['seed']} | {d['success']} | {d['margin']:g} | {d['t']} | {d['squeeze']} | {d['cap_in_force']:g} | {d['latched']} | {d['G_mm']} (width {d['width_mm']}) | {d['gap_mm']} | {d['latch_events']} |")
json.dump(out, open('/ssd_4TB/devashri/mpb/results/n26f/part1/squeeze_over_carrying.json', 'w'), indent=1)
