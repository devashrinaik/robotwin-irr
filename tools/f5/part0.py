"""JOB F5 PART 0: the probe widths from F2's FC3 episodes (3 N cap). CPU only, reads results/f2/full (unchanged).
For every FC3 episode with a stable grasp after the fork (cap 3 N active):
  stable grasp   = start row of the scorer's first eligible grasp event (core.events.extract, sustain 0.2 s,
                   drift 0.5115 mm, as F3 Part 3) at or after the first closing command at/after the fork.
  gap            = measured joint gap q1 - q2 (grip_qpos), the same quantity F4's TP switch reads.
  gap_stable     = gap at the stable-grasp start row (RECORDED WIDTH; also the median over the event, beside).
  gap_two_sided  = gap at the first row with contact_f_L > 0 and contact_f_R > 0 in the closing window that produced
                   the stable grasp (from the last closing command at or before the stable-grasp row).
usage: OMP_NUM_THREADS=1 nice -n 19 PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/f5/part0.py
  -> results/f5/part0_widths.csv, results/f5/PART0.md
"""
import csv, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from maniphysics.assessment.core.events import extract

sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/f3')
from f3_analysis import records, first  # noqa: E402

MPB = Path('/ssd_4TB/devashri/mpb')
ROOT, OUT = MPB / 'results/f2/full', MPB / 'results/f5'
DRIFT = 0.0005115


def one(args):
    seed, r = args
    z = np.load(r['trajectory'])
    s = np.load(ROOT / 'FC3' / 'steps' / f's_seed{seed:03d}.npz')
    cs = z['control_step'] - 1
    row0 = lambda t: int(np.flatnonzero(cs == t)[0])
    gap = z['grip_qpos'][:, 0] - z['grip_qpos'][:, 1]
    fL, fR = z['contact_f_L'], z['contact_f_R']
    cl_t = [int(t) for t, c in zip(s['t'], s['closing']) if c and int(t) >= r['fork_t']]
    out = dict(seed=seed, success=int(r['success']), fork_t=r['fork_t'], first_close_after_fork_t=cl_t[0] if cl_t else None)
    if not cl_t:
        return out
    a = row0(cl_t[0])
    ev = [x for x in extract(r['trajectory'], sustain_s=.2, max_drift_m=DRIFT)['events'] if x['start'] >= a]
    if not ev:
        return out
    e0 = min(ev, key=lambda x: x['start'])
    sg = int(e0['start'])
    w0 = row0(max(t for t in cl_t if row0(t) <= sg))
    ts = first((fL[w0:sg + 1] > 0) & (fR[w0:sg + 1] > 0))
    ts = None if ts is None else w0 + ts
    ee = int(e0.get('end', sg + 100))
    out.update(stable_row=sg, gap_stable_mm=1e3 * float(gap[sg]), gap_stable_event_median_mm=1e3 * float(np.median(gap[sg:ee])),
               two_sided_row=ts, gap_two_sided_mm=None if ts is None else 1e3 * float(gap[ts]),
               stable_minus_two_sided_mm=None if ts is None else 1e3 * float(gap[sg] - gap[ts]),
               closing_cmds_before_stable=sum(1 for t in cl_t if row0(t) <= sg))
    return out


def stats(v):
    v = np.asarray([x for x in v if x is not None], float)
    q = np.percentile(v, [0, 25, 50, 75, 100])
    return f'n {v.size}; median {q[2]:.2f}; quartiles [{q[1]:.2f}, {q[3]:.2f}]; range [{q[0]:.2f}, {q[4]:.2f}]'


def main():
    R = records(ROOT)
    jobs = [(s, R[('FC3', s)]) for s in range(100)]
    with Pool(6) as p:
        rows = p.map(one, jobs)
    OUT.mkdir(parents=True, exist_ok=True)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(OUT / 'part0_widths.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    G = [r for r in rows if r.get('stable_row') is not None]
    L = ['# JOB F5 PART 0 - probe widths from F2 FC3 (3 N cap)', '',
         f'FC3 episodes: 100. With a stable grasp after the fork: {len(G)}. Without: {100 - len(G)} '
         f'(no closing command after the fork: {sum(r.get("first_close_after_fork_t") is None for r in rows)}).', '',
         'Gap = measured joint gap q1 - q2 (mm), as F4\'s TP switch reads it.', '',
         f'- **Gap at the stable grasp (RECORDED WIDTH):** {stats([r["gap_stable_mm"] for r in G])}',
         f'- Gap over the stable event (median per episode), beside: {stats([r["gap_stable_event_median_mm"] for r in G])}',
         f'- **Gap at first two-sided contact** (same closing window): {stats([r["gap_two_sided_mm"] for r in G])}',
         f'- Stable minus two-sided (mm): {stats([r["stable_minus_two_sided_mm"] for r in G])}', '',
         'Per seed: results/f5/part0_widths.csv.']
    (OUT / 'PART0.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
