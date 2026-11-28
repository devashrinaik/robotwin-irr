"""JOB F3 PART 1 (carton press) and PART 3 (closing time) from saved rollout logs. Definitions: results/f3/NOTES.md.
Reads <root>/<ARM>/{traj, steps, egg} and <root>/w*.jsonl records (F2 or F4 layout, unchanged). No simulation.
usage: OMP_NUM_THREADS=1 nice -n 19 PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python tools/f3/f3_analysis.py \
         <root> <out_csv> ARM [ARM ...]
"""
import csv, json, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from maniphysics.assessment.core.events import extract

DT, H_CARRY, DRIFT, WAIT = 0.002, 0.03, 0.0005115, 10


def records(root):
    R = {}
    for f in sorted(Path(root).glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
    return R


def first(mask):
    i = np.flatnonzero(mask)
    return int(i[0]) if i.size else None


def run_len(above, i):
    """Length (rows) of the contiguous True run containing row i."""
    if not above[i]:
        return 0
    a = i
    while a > 0 and above[a - 1]:
        a -= 1
    b = i
    while b + 1 < len(above) and above[b + 1]:
        b += 1
    return b - a + 1


def episode(args):
    root, arm, seed, r = args
    root = Path(root)
    z = np.load(r['trajectory'])
    s = np.load(root / arm / 'steps' / f's_seed{seed:03d}.npz')
    e = np.load(root / arm / 'egg' / f'e_seed{seed:03d}.npz')
    cs = z['control_step'] - 1                      # control step of each row
    n = len(cs)
    assert np.array_equal(e['row'], np.arange(n)), 'egg rows'
    t_of = {int(t): i for i, t in enumerate(s['t'])}

    def row0(t):                                    # first row of control step t
        i = np.flatnonzero(cs == t)
        return int(i[0]) if i.size else None

    fL, fR = z['contact_f_L'], z['contact_f_R']
    carton = e['carton_N']
    other = e['other_N']
    side = np.maximum(e['finger1_any_N'] - fL, 0) + np.maximum(e['finger2_any_N'] - fR, 0)
    palm = np.maximum(other - side, 0)
    pads = fL + fR
    egg_z = z['obj_p'][:, 2]
    tz = z['tcp_v'][:, 2]
    gap = z['grip_qpos'][:, 0] - z['grip_qpos'][:, 1]
    # command windows from the step log
    cl_t = [int(t) for t, c in zip(s['t'], s['closing']) if c]
    op_t = [int(t) for t, o in zip(s['t'], s['opening']) if o]
    st_t = [int(t) for t, x in zip(s['t'], s['stopped_now']) if x]
    fork_row = row0(r['fork_t'])
    # ---------------- PART 1
    p = int(np.argmax(carton))
    tp = int(cs[p])
    last_c = max([t for t in cl_t if t <= tp], default=None)
    last_o = max([t for t in op_t if t <= tp], default=None)
    in_close = last_c is not None and (last_o is None or last_o < last_c)
    w0 = row0(WAIT)                                 # egg rest height = end of the 10 wait steps (reset pop settles)
    h = egg_z - egg_z[w0 - 1]
    carried_before = bool(np.any(h[w0:p + 1] >= H_CARRY))
    if tp < WAIT:
        phase = 'settling (wait steps 0-9)'
    elif not in_close:
        phase = 'place' if carried_before else 'approach'
    else:
        c0 = row0(last_c)
        touch = first(pads[c0:p + 1] > 0)
        stop = min([t for t in st_t if t >= last_c], default=None)
        if touch is None:
            phase = 'before first finger contact'
        elif stop is None or tp <= stop:
            phase = 'during closing'
        else:
            reached = bool(np.any(h[c0:p + 1] >= H_CARRY))
            phase = 'lift' if not reached else ('carry' if h[p] >= H_CARRY else 'place')
    comp = dict(pads=float(pads[p]), side=float(min(side[p], other[p])), palm=float(palm[p]))
    touching = 'nothing' if pads[p] == 0 and other[p] == 0 else max(comp, key=comp.get)
    n_pads = int(fL[p] > 0) + int(fR[p] > 0)
    ep_first_pad = first(pads > 0)
    win = [t for t in range(tp - 9, tp + 1) if t in t_of]
    exe_z = float(np.mean([s['exe'][t_of[t]][2] for t in win])) if win else float('nan')
    rows10 = (cs >= tp - 9) & (cs <= tp)
    v10 = float(tz[rows10].mean())
    out = dict(arm=arm, seed=seed, success=int(r['success']), peak_N=float(carton[p]), peak_row=p, peak_t=tp,
               peak_time_s=round(p * DT, 3), egg_h_mm=1e3 * float(h[p]), phase=phase, touching=touching, pads_touching=n_pads,
               pad_N=comp['pads'], finger_side_N_ub=comp['side'], palm_link_N_lb=comp['palm'], other_N=float(other[p]),
               exe_z_mean_10=exe_z, tcp_vz_mean_10=v10, descending=int(v10 < -0.01), gap_mm=1e3 * float(gap[p]),
               before_fork=int(fork_row is not None and p < fork_row), fork_t=r['fork_t'],
               strict_before_first_pad=int(ep_first_pad is None or p < ep_first_pad),
               floor_peak_N=float(e['floor_N'].max()), basket_peak_N=float(e['basket_N'].max()))
    for th in (20, 50, 100):
        ab = carton > th
        out[f'run_s_above_{th}'] = run_len(ab, p) * DT
        out[f'total_s_above_{th}'] = float(ab.sum() * DT)
    # ---------------- PART 3
    c_first = cl_t[0] if cl_t else None
    out.update(closing_commands=len(cl_t), first_close_t=c_first)
    if c_first is not None:
        a = row0(c_first)
        ev = extract(r['trajectory'], sustain_s=.2, max_drift_m=DRIFT)['events']
        st = [x['start'] for x in ev if x['start'] >= a]
        sg = min(st) if st else None
        sq = np.minimum(fL, fR)
        on = np.convolve(sq > 0, np.ones(100, int), 'valid') == 100
        gp = first(on[a:]) if len(on) > a else None
        out['stable_grasp_row'] = sg
        out['closing_time_s'] = None if sg is None else round((sg - a) * DT, 4)
        out['proxy_grasp_time_s'] = None if gp is None else round(gp * DT, 4)
        end_t = int(cs[sg]) if sg is not None else 10 ** 9
        out['reopen_before_grasp'] = sum(1 for t in op_t if c_first < t <= end_t)
        ts = first((fL > 0) & (fR > 0))                     # as F2 item 6: first TWO-SIDED in the episode
        out['first_contact_force_N'] = None if ts is None else float(sq[ts:ts + 50].max())
    return out


def main(root, out_csv, arms):
    R = records(root)
    jobs = [(root, a, s, R[(a, s)]) for a in arms for s in range(100) if (a, s) in R]
    with Pool(6) as pool:
        rows = pool.map(episode, jobs, chunksize=4)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    print(f'{len(rows)} episodes -> {out_csv}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
