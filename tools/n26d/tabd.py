"""N26-D table helpers (CPU, read only): tools/n26c/tab.py imported unchanged, plus per-episode outcome and squeeze
(results/n26d/NOTES.md forms). PRIVILEGED (analysis only): the object's rise; the pad-object forces of the recorder.
  outcome: success / refused / lifted then lost (COM rose >= 20 mm above its height at the fork row, back below 20 mm at
           the end) / never lifted (max rise < 20 mm) / other (lifted, neither success nor lost).
  squeeze: highest S with both recorder pad-object forces (contact_f_L, contact_f_R) >= S for >= 0.2 s (100 rows of
           2 ms, unbroken); peak = max over rows of min(L, R)."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26c'))
import tab  # noqa: E402  (unchanged)
from tab import recs, med, census, paired, write_csv, ROWS  # noqa: E402,F401
WIN, LIFT = 100, 0.020
OUTC = ('success', 'refused', 'lifted then lost', 'never lifted', 'other')


def egg_metrics(z_path, fork_t, refused):
    z = np.load(z_path); meta = json.load(open(str(z_path).replace('.npz', '.json')))
    m = np.minimum(z['contact_f_L'], z['contact_f_R'])
    if len(m) >= WIN:
        sq = float(np.lib.stride_tricks.sliding_window_view(m, WIN).min(axis=1).max())
    else:
        sq = 0.0
    cs = z['control_step']
    w = np.flatnonzero(cs - 1 == fork_t) if fork_t is not None else []
    a = int(w[0]) if len(w) else 0
    zr = z['obj_p'][a:, 2] - z['obj_p'][a, 2]
    rise_max, rise_end = float(zr.max()) if len(zr) else 0.0, float(zr[-1]) if len(zr) else 0.0
    if meta['success']:
        o = 'success'
    elif refused:
        o = 'refused'
    elif rise_max < LIFT:
        o = 'never lifted'
    elif rise_end < LIFT:
        o = 'lifted then lost'
    else:
        o = 'other'
    return dict(outcome=o, squeeze_N=sq, peak_N=float(m.max()) if len(m) else 0.0, both_pads=bool(((z['contact_f_L'] > 0) & (z['contact_f_R'] > 0)).any()),
                rise_max_mm=rise_max * 1e3, obj_mass_json=meta.get('obj_mass'))


def rows(obj, arm, d, seeds, jdir, tag=None):
    """tab.arm_rows (census, levels, ...) + outcome / squeeze. jdir: folder with the w*.jsonl records."""
    R = recs(jdir, arm)
    A = tab.arm_rows(obj, tag or arm, d, seeds, R)
    for s, row in A.items():
        r = R[s]
        row.update(egg_metrics(Path(d) / 'traj' / f'env01_ep{s:04d}_traj.npz', r.get('fork_t'), bool(r.get('refused'))))
        row['mass_scale'] = r.get('mass_scale', 1.0)
        ROWS[-len(A) + list(A).index(s)].update({k: row[k] for k in ('outcome', 'squeeze_N', 'peak_N', 'both_pads', 'rise_max_mm', 'mass_scale')})
    return A


def outcomes(obj, A, arms):
    print('| object | arm | episodes | ' + ' | '.join(OUTC) + ' | highest sustained two-pad squeeze, N (median [IQR]) | episodes > 4 N | > 4.2 N | peak min(L, R), N (median [IQR]) | chosen level (first that held) | carrying cap |')
    print('|---|---|---|' + '---|' * len(OUTC) + '---|---|---|---|---|---|')
    for a in arms:
        R = list(A[a].values())
        if not R:
            print(f'| {obj} | {a} | 0 |' + ' |' * (len(OUTC) + 6)); continue
        c = Counter(r['outcome'] for r in R)
        lv = dict(sorted(Counter(str(r.get('hold_level')) for r in R).items())) if 'hold_level' in R[0] else '–'
        mg = dict(sorted(Counter(str(r.get('margin')) for r in R).items())) if 'margin' in R[0] else '–'
        print(f"| {obj} | {a} | {len(R)} | " + ' | '.join(str(c[o]) for o in OUTC) +
              f" | {med([r['squeeze_N'] for r in R], 2)} | {sum(r['squeeze_N'] > 4.0 for r in R)} | {sum(r['squeeze_N'] > 4.2 for r in R)} | "
              f"{med([r['peak_N'] for r in R], 2)} | {lv} | {mg} |")
    print()
