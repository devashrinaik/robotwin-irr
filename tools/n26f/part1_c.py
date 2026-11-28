"""N26-F Part 1c (read only, saved data): sustained two-pad squeeze vs the closing-force limit in force, LAD2 / LADX / LAD3 arms.
Squeeze rows: recorder contact_f_L/R per substep (0.002 s); sustained = min over 100 consecutive substeps (0.2 s) of
min(f_L, f_R). Limit in force per substep: the wrapper's tp/ file (cap1, cap2 = the closing-side actuator force range of the two
finger actuators, written by the wrapper's per-substep hook). Exceedance = (sustained squeeze of a window) - (largest cap in
force in that window). Also the recorder's pd_force (actuator force) and the angle of the summed contact normal of each pad
to the pad-to-pad line (object frame; recorder contact_normal_force_L/R, contact_pos_L/R).
usage: envs/libero/bin/python -B tools/n26f/part1_c.py  -> stdout markdown + results/n26f/part1/squeeze.csv"""
import csv, itertools, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from part1_analyze import SETS, SRC, eps  # noqa: E402

P1 = Path('/ssd_4TB/devashri/mpb/results/n26f/part1')
TOL = 0.05


def segs(t, c1, c2):
    out = []
    for k, g in itertools.groupby(range(len(t)), key=lambda i: (round(float(c1[i]), 3), round(float(c2[i]), 3))):
        g = list(g); out.append((int(t[g[0]]), int(t[g[-1]]), k[0], k[1]))
    return out


def main():
    rows, lst = [], []
    for setname, arm, task, K, jd in SETS:
        E = eps(jd, arm)
        for seed, r in sorted(E.items()):
            Z = np.load(jd / arm / 'traj' / f'env01_ep{seed:04d}_traj.npz')
            tp = np.load(jd / arm / 'tp' / f'tp_seed{seed:03d}.npz')
            S = np.load(jd / arm / 'steps' / f's_seed{seed:03d}.npz')
            r0 = int(tp['row'][0]); n = len(tp['row'])
            f = np.minimum(Z['contact_f_L'], Z['contact_f_R'])[r0:r0 + n]
            cap = np.maximum(tp['cap1'], tp['cap2'])[:len(f)]
            if len(f) < 100:
                continue
            wmin = np.lib.stride_tricks.sliding_window_view(f, 100).min(1)
            wcap = np.lib.stride_tricks.sliding_window_view(cap, 100).max(1)
            ex = wmin - wcap
            i = int(np.argmax(ex)); j = int(np.argmax(wmin))
            z = Z['obj_p'][:, 2]; zf = z[r0]
            fin_rise = (z[-1] - zf) * 1e3
            margin = (r.get('ladder') or {}).get('margin')
            d = dict(set=setname, src=SRC[setname], arm=arm, task=task, mass_x=K, seed=seed, success=r['success'], margin_cap=margin,
                     squeeze=float(wmin[j]), squeeze_t=int(tp['t'][j]), cap_at_squeeze=float(wcap[j]), max_excess=float(ex[i]),
                     excess_t=int(tp['t'][i]), final_rise_mm=float(fin_rise))
            rows.append(d)
            if ex[i] > TOL or (K == 6 and fin_rise >= 20):
                lad = dict(zip(S['t'].tolist(), S['ladder'].tolist()))
                a, b = r0 + i, r0 + i + 100
                pdf = np.abs(Z['pd_force'][a:b]).max(0)
                ang = []
                for s in ('L', 'R'):
                    nv = Z[f'contact_normal_force_{s}'][a:b]; pl, pr = Z['contact_pos_L'][a:b], Z['contact_pos_R'][a:b]
                    ax = (pr - pl); ax /= np.linalg.norm(ax, axis=1, keepdims=True) + 1e-12
                    nn = nv / (np.linalg.norm(nv, axis=1, keepdims=True) + 1e-12)
                    ang.append(float(np.degrees(np.arccos(np.clip(np.abs((nn * ax).sum(1)), 0, 1))).mean()))
                d2 = dict(d, win_squeeze=float(wmin[i]), win_cap=float(wcap[i]), phase=lad.get(int(tp['t'][i])), latched=float(tp['latched'][i:i + 100].max()),
                          pd_force_max=[round(float(x), 2) for x in pdf], normal_angle_deg=[round(x, 1) for x in ang],
                          fL=float(Z['contact_f_L'][a:b].mean()), fR=float(Z['contact_f_R'][a:b].mean()),
                          segments=segs(tp['t'][::25], tp['cap1'][::25], tp['cap2'][::25]))
                lst.append(d2)
    with open(P1 / 'squeeze.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    print('### 1c. Sustained two-pad squeeze against the closing-force limit in force\n')
    print(f'Episodes checked: {len(rows)} (all LAD2 / LADX / LAD3 / LAD2C2 episodes of the 1a sets). The limit is in tp/ for every substep from the fork '
          f'(cap1, cap2). Exceedance tolerance {TOL} N.\n')
    print('| source | object | mass × | arm | episodes | sustained squeeze > limit in force (episodes) | max excess N | carrying cap(s) | rows with a cap ≥ 20 N (stock) after the fork |')
    print('|---|---|---|---|---|---|---|---|---|')
    from collections import defaultdict
    g = defaultdict(list)
    for d in rows:
        g[(d['src'], d['task'], d['mass_x'], d['arm'])].append(d)
    for k, v in g.items():
        print(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {len(v)} | {sum(d['max_excess'] > TOL for d in v)} | {max(d['max_excess'] for d in v):.2f} | "
              f"{sorted({d['margin_cap'] for d in v}, key=str)} | {sum(d['cap_at_squeeze'] >= 20 for d in v)} episodes with the stock 20 N in force at their best squeeze window |")
    print('\nListed episodes (excess > tolerance, or × 6 with the egg ≥ 20 mm above its fork height at the end): '
          'window start step, phase, sustained squeeze, the limit in force, recorder actuator force |pd_force| max (finger 1, finger 2), '
          'mean angle of each pad\'s summed contact normal to the pad-to-pad line, and the limit timeline (step range: cap finger 1 / finger 2, N).\n')
    print('| source | object ×mass | arm | seed | success | final rise mm | window t | phase | squeeze N (f_L, f_R mean) | limit in force N | excess N | |pd_force| max N | normal angle ° (L, R) | limit timeline |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for d in lst:
        tl = '; '.join(f'{a}-{b}: {c1:g}/{c2:g}' for a, b, c1, c2 in d['segments'])
        print(f"| {d['src']} | {d['task']} ×{d['mass_x']} | {d['arm']} | {d['seed']} | {d['success']} | {d['final_rise_mm']:.1f} | {d['excess_t']} | {d['phase']} | "
              f"{d['win_squeeze']:.2f} ({d['fL']:.2f}, {d['fR']:.2f}) | {d['win_cap']:g} | {d['max_excess']:.2f} | {d['pd_force_max']} | {d['normal_angle_deg']} | {tl} |")
    json.dump(lst, open(P1 / 'squeeze_listed.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
