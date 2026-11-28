"""JOB F1 Part 2: contact timing from the saved per-substep logs (no solver, no rollouts). Definitions: results/f1/NOTES.md.
Single process; run with OMP/OPENBLAS/MKL threads = 2, nice 19. Writes results/f1/part2/{per_episode.csv, big_events.csv,
servo.json, part2.md}.
"""
import csv, json
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
OUT = MPB / 'results/f1/part2'
SRC = {'REC': MPB / 'results/pocg/phase1/traj', 'W40': MPB / 'results/pocg2/a3/batch/W40/traj',
       'PRE': MPB / 'results/pocg2/a3/batch/PRE/traj', 'ESC': MPB / 'results/pocg2/a3/batch/ESC/traj'}
ARMS = ['REC', 'W40', 'PRE', 'ESC']
DT = 0.002
THR = [3.2, 5.8, 11.2]
N50, N250, SUST = 25, 125, 100


def proxy():
    by = {}
    for r in csv.DictReader(open(MPB / 'results/pocg2/a3/proxy/per_episode.csv')):
        by[(r['cand'], int(r['seed']))] = r
    return by


def runs(mask):
    """(start, end_exclusive) of True runs."""
    m = np.concatenate([[False], mask, [False]]).astype(np.int8)
    d = np.diff(m)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def first(mask, start=0):
    idx = np.flatnonzero(mask[start:])
    return int(idx[0]) + start if idx.size else None


def anchor_stats(sq, s, prefix):
    r = {}
    n = len(sq)
    for th in THR:
        k = first(sq > th, s)
        r[f'{prefix}cross_{th}_ms'] = (k - s) * DT * 1e3 if k is not None else 'never'
    r[f'{prefix}peak50_N'] = float(sq[s:s + N50].max())
    r[f'{prefix}peak250_N'] = float(sq[s:s + N250].max())
    e = s
    while e < n and sq[e] > 0:
        e += 1
    r[f'{prefix}hold_ms'] = (e - s) * DT * 1e3
    rest = sq[s + N250:e]
    r[f'{prefix}rest_median_N'] = float(np.median(rest)) if rest.size else 'NA'
    return r


def episode(arm, path, px):
    z = np.load(path)
    fL, fR = z['contact_f_L'], z['contact_f_R']
    sq, ub = np.minimum(fL, fR), np.abs(fL - fR)
    q, c = z['grip_qpos'], z['grip_cmd']
    gap_m, gap_c = (q[:, 0] - q[:, 1]) * 1e3, (c[:, 0] - c[:, 1]) * 1e3   # mm
    n = len(fL)
    seed = int(path.name.split('_ep')[1][:4])
    p = px[(arm, seed)]
    row = dict(arm=arm, seed=seed, n_substeps=n, proxy_grasp=int(p['grasp']), proxy_safe=int(p['proxy_safe']),
               success=int(p['success']))
    ft, ts = first((fL > 0) | (fR > 0)), first((fL > 0) & (fR > 0))
    row.update(first_touch_i=ft, two_sided_i=ts)
    gr = next((a for a, b in runs(sq > 0) if b - a >= SUST), None)
    row['grasp_run_i'] = gr
    if ft is not None and ts is not None:
        row['a_touch_to_two_ms'] = (ts - ft) * DT * 1e3
        row.update(anchor_stats(sq, ts, 'b_'))
        j = ts + N250
        row['c_cmd_gap_two_mm'], row['c_meas_gap_two_mm'] = gap_c[ts], gap_m[ts]
        row['c_diff_two_mm'] = gap_m[ts] - gap_c[ts]
        if j < n:
            row['c_cmd_gap_250_mm'], row['c_meas_gap_250_mm'] = gap_c[j], gap_m[j]
            row['c_diff_250_mm'] = gap_m[j] - gap_c[j]
    if gr is not None:                                  # secondary anchor: the grasp run
        tr = next(a for a, b in runs((fL > 0) | (fR > 0)) if a <= gr < b)
        row['ag_touch_to_two_ms'] = (gr - tr) * DT * 1e3
        row.update(anchor_stats(sq, gr, 'bg_'))
    if ft is not None and ft >= 10:
        for k, name in ((0, 'L'), (1, 'R')):
            row[f'c_close_speed_{name}_mm_s'] = -(abs(q[ft, k]) - abs(q[ft - 10, k])) / (10 * DT) * 1e3
    one = max(fL[(fL > 0) & (fR == 0)].max(initial=0.0), fR[(fR > 0) & (fL == 0)].max(initial=0.0))
    row['d_one_sided_peak_N'] = float(one)
    row['d_unbal_max_N'] = float(ub.max())
    big = None
    if ub.max() > 100:
        pk = int(ub.argmax())
        a, b = next((a, b) for a, b in runs(ub > 100) if a <= pk < b)
        zz = z['obj_p'][:, 2]
        z0 = zz[min(250, n - 1)]                    # resting height after the 10 wait steps (fix, NOTES addendum 2)
        lifted = zz > z0 + 0.01
        if ts is None or pk < ts:
            phase = 'before_two_sided'
        elif lifted[pk]:
            phase = 'lifted'
        elif lifted[:pk].any():
            phase = 'placement'
        elif pk >= 25 and gap_c[pk] < gap_c[pk - 25] - 1e-9:
            phase = 'closing'
        else:
            phase = 'gripped_on_table'
        lo, hi = max(pk - 5, 0), min(pk + 5, n - 1)
        big = dict(arm=arm, seed=seed, peak_i=pk, t_s=pk * DT, phase=phase, duration_ms=(b - a) * DT * 1e3,
                   peak_unbal_N=float(ub[pk]), fL_N=float(fL[pk]), fR_N=float(fR[pk]),
                   peak_one_side=('L' if fL[pk] > fR[pk] else 'R'),
                   tcp_speed_m_s=float(np.linalg.norm(z['tcp_v'][pk])),
                   gap_rate_mm_s=float((gap_m[hi] - gap_m[lo]) / ((hi - lo) * DT)),
                   cmd_gap_mm=float(gap_c[pk]), meas_gap_mm=float(gap_m[pk]),
                   egg_dz_mm=float((zz[pk] - z0) * 1e3), egg_vz_m_s=float(z['obj_v'][pk, 2]),
                   rel_two_sided_ms=((pk - ts) * DT * 1e3 if ts is not None else 'NA'),
                   egg_table_force='not logged')
        row['d_big_phase'] = phase
    return row, big, gap_c


def q4(v):
    v = np.asarray([x for x in v if isinstance(x, (int, float, np.floating))], dtype=float)
    if not v.size:
        return 'n 0'
    a, b, c = np.percentile(v, [25, 50, 75])
    return f'{b:.1f} [{a:.1f}, {c:.1f}] max {v.max():.1f} (n {v.size})'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    px = proxy()
    rows, bigs, missing, step_moves, sub_moves = [], [], {}, [], []
    for arm in ARMS:
        files = sorted(SRC[arm].glob('env01_ep*_traj.npz'))
        missing[arm] = 100 - len(files)
        for f in files:
            r, b, gc = episode(arm, f, px)
            rows.append(r)
            if b:
                bigs.append(b)
            if arm == 'REC':                               # servo: commanded gap moves while closing (REC)
                d1 = np.diff(gc)
                sub_moves += list(d1[d1 < -1e-9])
                d25 = gc[25::25] - gc[:-25:25] if len(gc) > 50 else np.zeros(0)
                step_moves += list(d25[d25 < -1e-9])
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ('arm', 'seed'), k))
    with open(OUT / 'per_episode.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    if bigs:
        with open(OUT / 'big_events.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, list(bigs[0])); w.writeheader(); w.writerows(bigs)
    meta = json.loads((SRC['REC'] / 'env01_ep0000_traj.json').read_text())
    meta_esc = json.loads((SRC['ESC'] / 'env01_ep0000_traj.json').read_text())
    sm, ss = np.abs(np.asarray(step_moves)), np.abs(np.asarray(sub_moves))
    servo = dict(gripper_class=meta['gripper_class'], gripper_kp=meta['gripper_kp'], gripper_kd=meta.get('gripper_kd'),
                 gripper_force_limit_REC=meta['gripper_force_limit'], gripper_force_limit_ESC_meta=meta_esc['gripper_force_limit'],
                 finger_friction=meta['finger_friction'],
                 xml='robosuite/models/assets/grippers/panda_gripper.xml: position actuators kp 1000, forcerange -20 20, '
                     'ctrlrange 0..0.04 / -0.04..0; finger slide joints damping 100, armature 1.0, frictionloss 1.0',
                 cmd_gap_close_per_control_step_mm=dict(median=float(np.median(sm)) if sm.size else None,
                                                        p25=float(np.percentile(sm, 25)) if sm.size else None,
                                                        p75=float(np.percentile(sm, 75)) if sm.size else None,
                                                        max=float(sm.max()) if sm.size else None, n=int(sm.size)),
                 cmd_gap_close_per_substep_nonzero_mm=dict(median=float(np.median(ss)) if ss.size else None,
                                                           n_nonzero=int(ss.size)),
                 note='REC logs; per control step = change between substeps 25 apart on the control grid')
    (OUT / 'servo.json').write_text(json.dumps(servo, indent=1, default=float))
    G = lambda arm: [r for r in rows if r['arm'] == arm and r['proxy_grasp']]
    L = ['# Part 2 tables (results/f1/part2; definitions in results/f1/NOTES.md)', '',
         'Missing per-substep logs: ' + ', '.join(f'{a} {missing[a]}' for a in ARMS), '',
         'Cells: median [Q1, Q3] max (n). Rows: grasping episodes (proxy grasp = 1).', '']
    for pref, title in (('', 'anchor = episode-level TWO-SIDED (registered)'), ('g', 'anchor = start of the grasp run (secondary)')):
        L += [f'## a-b, {title}', '',
              '| arm | grasping | a: FIRST TOUCH -> TWO-SIDED (ms) | b: -> 3.2 N (ms) | never | -> 5.8 N (ms) | never | -> 11.2 N (ms) | never '
              '| peak SQUEEZE 0-50 ms (N) | peak 0-250 ms (N) | median rest of hold (N) |', '|' + '---|' * 12]
        for arm in ARMS:
            g = [r for r in G(arm) if f'b{pref}_peak50_N' in r]
            cells = [q4(r[f'a{pref}_touch_to_two_ms'] for r in g)]
            for th in THR:
                k = f'b{pref}_cross_{th}_ms'
                cells += [q4(r[k] for r in g), str(sum(r[k] == 'never' for r in g))]
            cells += [q4(r[f'b{pref}_peak50_N'] for r in g), q4(r[f'b{pref}_peak250_N'] for r in g),
                      q4(r[f'b{pref}_rest_median_N'] for r in g)]
            L.append(f'| {arm} | {len(G(arm))} | ' + ' | '.join(cells) + ' |')
        L.append('')
    L += ['## c, closing speed and gaps (grasping episodes)', '',
          '| arm | closing speed L (mm/s) | closing speed R (mm/s) | cmd gap at TWO-SIDED (mm) | measured gap (mm) | meas - cmd (mm) '
          '| cmd gap +250 ms | measured +250 ms | meas - cmd +250 ms |', '|' + '---|' * 9]
    for arm in ARMS:
        g = G(arm)
        L.append(f'| {arm} | ' + ' | '.join(q4(r.get(k) for r in g) for k in (
            'c_close_speed_L_mm_s', 'c_close_speed_R_mm_s', 'c_cmd_gap_two_mm', 'c_meas_gap_two_mm', 'c_diff_two_mm',
            'c_cmd_gap_250_mm', 'c_meas_gap_250_mm', 'c_diff_250_mm')) + ' |')
    L += ['', '## d, one-finger presses (all 100 episodes per arm)', '',
          '4 Nov rule (`src/pocg2_proxy_table.py:46`): peak_one_sided_N = max over substeps where one side > 0 and the other = 0; episode counted if > 100 N.', '',
          '| arm | one-sided > 100 N (reproduced) | 4 Nov tally | UNBALANCED > 20 N | > 50 N | > 100 N |', '|---|---|---|---|---|---|']
    tally = dict(W40=25, REC=31, PRE=30, ESC=27)
    for arm in ARMS:
        a = [r for r in rows if r['arm'] == arm]
        L.append(f"| {arm} | {sum(r['d_one_sided_peak_N'] > 100 for r in a)} | {tally[arm]} | "
                 + ' | '.join(str(sum(r['d_unbal_max_N'] > t for r in a)) for t in (20, 50, 100)) + ' |')
    L += ['', '### UNBALANCED > 100 N events: phase counts per arm', '', '| arm | ' + ' | '.join(
        ['before_two_sided', 'closing', 'gripped_on_table', 'lifted', 'placement']) + ' |', '|---|---|---|---|---|---|']
    for arm in ARMS:
        b = [x for x in bigs if x['arm'] == arm]
        L.append(f'| {arm} | ' + ' | '.join(str(sum(x['phase'] == p for x in b)) for p in
                                            ['before_two_sided', 'closing', 'gripped_on_table', 'lifted', 'placement']) + ' |')
    L += ['', '| arm | events | duration (ms) | peak UNBALANCED (N) | TCP speed (m/s) | gap rate (mm/s) | egg dz (mm) | egg vz (m/s) |',
          '|---|---|---|---|---|---|---|---|']
    for arm in ARMS:
        b = [x for x in bigs if x['arm'] == arm]
        L.append(f'| {arm} | {len(b)} | ' + ' | '.join(q4(x[k] for x in b) for k in (
            'duration_ms', 'peak_unbal_N', 'tcp_speed_m_s', 'gap_rate_mm_s', 'egg_dz_mm', 'egg_vz_m_s')) + ' |')
    L += ['', 'Egg-table contact force: not in the saved logs (flagged in NOTES.md). Per-event rows: big_events.csv.', '',
          '## Servo settings', '', '```', json.dumps(servo, indent=1, default=float), '```']
    (OUT / 'part2.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
