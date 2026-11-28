"""JOB F4 smoke/full checks on the manipulated variable only (results/f4/NOTES.md item 7).
W-1  W arms: commanded joint gap (recorder grip_cmd, cmd1 - cmd2) >= L at every substep from the FORK POINT.
T-1  TP arms: closing cap 20 N where not latched, 3 N where latched (both fingers, every logged substep), and no
     substep with the policy closing, gap <= G and cap 20 N (a missed switch).
T-2  TP arms: the measured gap at every switch lies in [G - 0.5 mm, G].
Descriptive: measured-gap minimum (W arms); first pad touch vs first switch (TP arms); REC re-run from the on-disk
fork point vs F2's REC (egg pose at every substep), success per arm.
usage: envs/libero/bin/python tools/f4/checks.py smoke|full   -> results/f4/<stage>/checks/{checks.json, checks.md}
"""
import json, sys
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
WL = {'W34': 0.034, 'W46': 0.046}
TG = {'TP34': 0.036, 'TP40': 0.042, 'TP46': 0.048}
FC = {'FC2': 2.0, 'FC4': 4.0, 'FC6': 6.0}          # Amendment 1, C-1: cap == F at every substep from the FORK POINT


def records(root):
    R, err = {}, []
    for f in sorted(root.glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
            elif r.get('kind') == 'error':
                err.append(r)
    err = [e for e in err if (e['arm'], e['seed']) not in R]          # D2: only unresolved errors
    return R, err


def row_of(z, t):
    idx = np.flatnonzero(z['control_step'] == t + 1)
    return None if not idx.size else int(idx[0])


def main(stage):
    root = MPB / 'results/f4' / stage
    R, err = records(root)
    out = root / 'checks'
    out.mkdir(exist_ok=True)
    res = dict(errors=err, W=[], T=[], C=[], REC=[], success={})
    for (arm, seed), r in sorted(R.items()):
        res['success'].setdefault(arm, []).append((seed, int(r['success'])))
        z = np.load(r['trajectory'])
        a = row_of(z, r['fork_t'])
        if arm in WL:
            cmd, q = z['grip_cmd'][a:], z['grip_qpos'][a:]
            cg, mg = cmd[:, 0] - cmd[:, 1], q[:, 0] - q[:, 1]
            res['W'].append(dict(arm=arm, seed=seed, substeps=len(cg), min_cmd_gap_mm=1e3 * float(cg.min()),
                                 min_meas_gap_mm=1e3 * float(mg.min()), pass_=bool(cg.min() >= WL[arm] - 1e-9)))
        if arm in TG:
            G = TG[arm]
            p = np.load(root / arm / 'tp' / f'tp_seed{seed:03d}.npz')
            ev = json.loads((root / arm / 'tp' / f'tp_seed{seed:03d}.json').read_text())
            lat = p['latched'] > 0
            c1, c2 = p['cap1'], p['cap2']
            t1a = bool(np.all(np.isclose(c1[~lat], 20) & np.isclose(c2[~lat], 20)))
            t1b = bool(np.all(np.isclose(c1[lat], 3) & np.isclose(c2[lat], 3)))
            missed = int(np.sum((p['closing'] > 0) & (p['gap'] <= G) & ~lat))
            cross = [e for e in ev if not e.get('inside', False)]              # D1: T-2 on crossings
            gaps = [e['gap'] for e in cross]
            t2 = all(abs(g - G) <= 0.0005 for g in gaps)
            inside = [round(1e3 * e['gap'], 3) for e in ev if e.get('inside', False)]
            pad = np.flatnonzero((z['contact_f_L'][a:] > 0) | (z['contact_f_R'][a:] > 0))
            first_touch = int(pad[0] + a) if pad.size else None
            first_sw = int(ev[0]['row']) if ev else None
            res['T'].append(dict(arm=arm, seed=seed, substeps=len(lat), switches=len(ev),
                                 switch_gaps_mm=[round(1e3 * g, 3) for g in gaps], began_inside_G_mm=inside, latched_substeps=int(lat.sum()),
                                 T1_cap20_unlatched=t1a, T1_cap3_latched=t1b, T1_missed_switch_substeps=missed,
                                 T2_switch_gap_ok=bool(t2), pass_=bool(t1a and t1b and missed == 0 and t2),
                                 first_pad_touch_row=first_touch, first_switch_row=first_sw,
                                 touched_before_first_switch=(None if first_touch is None else
                                                              (first_sw is None or first_touch < first_sw))))
        if arm in FC:
            p = np.load(root / arm / 'tp' / f'tp_seed{seed:03d}.npz')
            ok = bool(len(p['cap1']) and np.all(np.isclose(p['cap1'], FC[arm])) and np.all(np.isclose(p['cap2'], FC[arm])))
            res['C'].append(dict(arm=arm, seed=seed, substeps=len(p['cap1']), cap_min=float(min(p['cap1'].min(), p['cap2'].min())),
                                 cap_max=float(max(p['cap1'].max(), p['cap2'].max())), first_row=int(p['row'][0]), fork_row=a, pass_=ok))
        if arm == 'REC':
            f2r = MPB / 'results/f2/full/REC/traj' / Path(r['trajectory']).name
            y = np.load(f2r)
            n = min(len(z['obj_p']), len(y['obj_p']))
            dp = float(np.abs(z['obj_p'][:n] - y['obj_p'][:n]).max())
            dq = float(np.abs(z['obj_q'][:n] - y['obj_q'][:n]).max())
            res['REC'].append(dict(seed=seed, rows=(len(z['obj_p']), len(y['obj_p'])), max_dpos_m=dp, max_dquat=dq,
                                   identical=bool(len(z['obj_p']) == len(y['obj_p']) and dp == 0 and dq == 0)))
    gate = [x['pass_'] for x in res['W'] + res['T'] + res['C']]
    res['all_gated_checks_pass'] = bool(gate and all(gate) and not err)
    (out / 'checks.json').write_text(json.dumps(res, indent=1, default=str))
    L = [f'# F4 checks ({stage})', '', f"- worker errors recorded: {len(err)}",
         f"- gated checks (W-1, T-1, T-2, C-1): {'ALL PASS' if res['all_gated_checks_pass'] else 'NOT ALL PASS'}", '',
         '| arm | seed | check | result | detail |', '|---|---|---|---|---|']
    for x in res['W']:
        L.append(f"| {x['arm']} | {x['seed']} | W-1 | {'pass' if x['pass_'] else 'FAIL'} | min commanded gap "
                 f"{x['min_cmd_gap_mm']:.3f} mm, min measured gap {x['min_meas_gap_mm']:.3f} mm, {x['substeps']} substeps |")
    for x in res['T']:
        L.append(f"| {x['arm']} | {x['seed']} | T-1, T-2 | {'pass' if x['pass_'] else 'FAIL'} | switches "
                 f"{x['switches']}: crossings at {x['switch_gaps_mm']} mm, closings begun inside G at {x['began_inside_G_mm']} mm; latched {x['latched_substeps']}/{x['substeps']}; "
                 f"missed {x['T1_missed_switch_substeps']}; pad touched before first switch: "
                 f"{x['touched_before_first_switch']} |")
    for x in res['C']:
        L.append(f"| {x['arm']} | {x['seed']} | C-1 | {'pass' if x['pass_'] else 'FAIL'} | cap {x['cap_min']:g}-{x['cap_max']:g} N over "
                 f"{x['substeps']} substeps, first logged row {x['first_row']} (fork row {x['fork_row']}) |")
    L += ['', '| REC re-run (descriptive) | seed | rows F4, F2 | max egg pos diff (m) | identical |', '|---|---|---|---|---|']
    for x in res['REC']:
        L.append(f"| REC | {x['seed']} | {x['rows']} | {x['max_dpos_m']:.3g} | {x['identical']} |")
    L += ['', '- success by arm (seed, success): ' + '; '.join(f'{a} {v}' for a, v in sorted(res['success'].items()))]
    (out / 'checks.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))
    return 0 if res['all_gated_checks_pass'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
