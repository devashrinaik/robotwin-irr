"""M25-D Part 2 (read-only): why stock (REC) fails on the containers. Last night's REC runs, results/n25c/p4_<Task>/REC,
50 seeds each. Per episode (definitions in results/m25d/PART2.md):
- furthest stage S0-S6: tools/m25c/stage.py (= N25-C Part 2 definitions, unchanged);
- toppled / slipped episodes: first row where the recorder's flag fires (traj 'flags'), relative to the first closing
  command (first row of the control step whose finger-1 target grip_cmd < 0.02 after >= 0.02, as stage.py) and to the
  first pad contact (contact_f_L or contact_f_R > 0), in seconds (rows x 0.002 s); first touch of the object other than
  its support: from the runner's per-row contact classes (egg/e_seedNNN.npz): pad (fingers_N, pad geoms) vs non-pad
  contact (other_N); a non-pad contact is "finger body" when the fingers' non-pad force (finger1_any_N + finger2_any_N
  - fingers_N) is >= 0.5 x other_N at that row, else "other (hand body or arm link)";
- stable-grasp episodes that fail: loss row r = the last row with both pads > 0. "held to the end" if r is in the last
  0.1 s of the episode (the 600-step limit, not a loss). Otherwise phase at r: "placement" if the gripper target is open at
  r (policy released) or the object touches the basket within +-0.1 s of r; else "lift" if the object touches its
  support (floor / table, runner class floor) in the 0.1 s before r (it had not left the table); else "carry" (airborne).
  (A first cut used horizontal displacement < 3 cm for lift; replaced before any table was written: objects pushed
  along the table were counted as carried.) Hand rise = TCP z change over the 0.1 s before and the 0.5 s after r. Hand speed = |tcp_v| at r (m/s) and its maximum over
  the 0.1 s before r. Also the object height above its start at r and the object's drop in the 0.5 s after r.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python -B tools/m25d/p2_why.py -> stdout, results/m25d/p2_episodes.csv"""
import csv, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25c')
from stage import analyze
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n25c'; OUT = MPB / 'results/m25d'
TASKS = ('PaperCup', 'Yakult', 'PortionCup'); DT = 0.002


def first(mask):
    i = np.flatnonzero(mask)
    return int(i[0]) if len(i) else None


def ep(task, seed):
    d = N / f'p4_{task}/REC'
    p = d / f'traj/env01_ep{seed:04d}_traj.npz'
    z = np.load(p); meta = json.load(open(str(p).replace('.npz', '.json')))
    e = np.load(d / f'egg/e_seed{seed:03d}.npz')
    assert len(e['row']) == len(z['contact_f_L']) and (e['row'] == np.arange(len(e['row']))).all()
    st = analyze(str(p))
    cs = z['control_step']; fr = np.r_[0, np.nonzero(np.diff(cs))[0] + 1]; tgt = z['grip_cmd'][fr, 0]
    cl = [fr[i] for i in range(1, len(fr)) if tgt[i] < 0.02 and tgt[i - 1] >= 0.02]
    r_close = int(cl[0]) if cl else None
    L, R = z['contact_f_L'] > 0, z['contact_f_R'] > 0
    r_pad = first(L | R)
    nonpad_f = e['finger1_any_N'] + e['finger2_any_N'] - e['fingers_N']
    touch = (e['fingers_N'] > 0) | (e['other_N'] > 0)
    r_touch = first(touch); what = ''
    if r_touch is not None:
        if e['fingers_N'][r_touch] > 0:
            what = 'pad'
        elif nonpad_f[r_touch] >= 0.5 * e['other_N'][r_touch]:
            what = 'finger body'
        else:
            what = 'other (hand body or arm link)'
    out = dict(task=task, seed=seed, success=int(meta['success']), stage=st['stage'], stable=st['stable'],
               toppled=st['toppled'], slipped=st['slipped'], first_close_s='', first_pad_s='', first_touch_s='',
               first_touch=what)
    for k, r in (('first_close_s', r_close), ('first_pad_s', r_pad), ('first_touch_s', r_touch)):
        out[k] = '' if r is None else round(r * DT, 3)
    for f, j in (('toppled', 0), ('slipped', 1)):
        r = first(z['flags'][:, j] > 0)
        out[f'{f}_s'] = '' if r is None else round(r * DT, 3)
        out[f'{f}_minus_close_s'] = '' if (r is None or r_close is None) else round((r - r_close) * DT, 3)
        out[f'{f}_minus_pad_s'] = '' if (r is None or r_pad is None) else round((r - r_pad) * DT, 3)
    out.update(loss_phase='', loss_s='', hand_speed_mps='', hand_speed_max_0p1s_mps='', obj_dz_at_loss_mm='',
               obj_dxy_at_loss_mm='', obj_drop_0p5s_mm='')
    if st['stable'] and not meta['success']:
        both = np.flatnonzero(L & R); r = int(both[-1])
        p0 = z['obj_p'][0]; pr = z['obj_p'][r]
        dxy = float(np.linalg.norm(pr[:2] - p0[:2])); dz = float(pr[2] - p0[2])
        opened = z['grip_cmd'][r, 0] >= 0.02
        bask = (e['basket_N'][max(r - 50, 0):r + 51] > 0).any()
        sup = (e['floor_N'][max(r - 50, 0):r + 1] > 0).any()
        if r >= len(L) - 50:
            out['loss_phase'] = 'held to the end'
        else:
            out['loss_phase'] = 'placement' if (opened or bask) else ('lift' if sup else 'carry')
        out['tcp_rise_before_mm'] = round(float(z['tcp_p'][r, 2] - z['tcp_p'][max(r - 50, 0), 2]) * 1e3, 1)
        out['tcp_rise_after_mm'] = round(float(z['tcp_p'][min(r + 250, len(L) - 1), 2] - z['tcp_p'][r, 2]) * 1e3, 1)
        out['support_contact_before'] = int(sup)
        v = np.linalg.norm(z['tcp_v'], axis=1)
        j = min(r + 250, len(v) - 1)
        out.update(loss_s=round(r * DT, 3), hand_speed_mps=round(float(v[r]), 4),
                   hand_speed_max_0p1s_mps=round(float(v[max(r - 50, 0):r + 1].max()), 4),
                   obj_dz_at_loss_mm=round(dz * 1e3, 1), obj_dxy_at_loss_mm=round(dxy * 1e3, 1),
                   obj_drop_0p5s_mm=round(float(pr[2] - z['obj_p'][j][2]) * 1e3, 1),
                   loss_gripper=('open' if opened else 'closed'), loss_basket_contact=int(bask))
    return out


def med(v):
    v = [float(x) for x in v if x != '']
    return f'{np.median(v):+.2f} [{np.percentile(v, 25):+.2f}, {np.percentile(v, 75):+.2f}] (n {len(v)})' if v else '-'


def main():
    rows = [ep(t, s) for t in TASKS for s in range(50)]
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / 'p2_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    L = ['### Furthest stage per episode (REC, 50 seeds each)', '',
         '| task | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable two-sided grasp (any time) | stable but failed |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for t in TASKS:
        R = [r for r in rows if r['task'] == t]; c = Counter(r['stage'] for r in R)
        L.append(f"| {t} | {sum(r['success'] for r in R)}/50 | " + ' | '.join(str(c[s]) for s in range(7)) +
                 f" | {sum(r['stable'] for r in R)} | {sum(r['stable'] and not r['success'] for r in R)} |")
    L += ['', '### Toppled and slipped episodes: when the flag first fires, and the first touch', '',
          '| task | flag | episodes | flag − first closing command, s: median [IQR] | flag before the closing command | '
          'flag − first pad contact, s: median [IQR] | flag before any pad contact | first touch: pad / finger body / other | '
          'first touch − first closing command, s: median [IQR] |', '|---|---|---|---|---|---|---|---|---|']
    for t in TASKS:
        for f in ('toppled', 'slipped'):
            R = [r for r in rows if r['task'] == t and r[f]]
            if not R:
                L.append(f'| {t} | {f} | 0 | - | - | - | - | - | - |'); continue
            c = Counter(r['first_touch'] for r in R)
            bc = sum(r[f'{f}_minus_close_s'] != '' and r[f'{f}_minus_close_s'] < 0 for r in R)
            bp = sum(r['first_pad_s'] == '' or (r[f'{f}_minus_pad_s'] != '' and r[f'{f}_minus_pad_s'] < 0) for r in R)
            tc = [round(r['first_touch_s'] - r['first_close_s'], 3) for r in R if r['first_touch_s'] != '' and r['first_close_s'] != '']
            L.append(f"| {t} | {f} | {len(R)} | {med([r[f'{f}_minus_close_s'] for r in R])} | {bc} | "
                     f"{med([r[f'{f}_minus_pad_s'] for r in R])} | {bp} | {c['pad']} / {c['finger body']} / "
                     f"{c['other (hand body or arm link)']} | {med(tc)} |")
    L += ['', '### Stable grasp, still failed: where the object is lost and the hand speed there', '',
          '| task | episodes | lift / carry / placement / held to the end | gripper at loss open / closed | hand speed at loss, m/s: median [IQR] | '
          'max hand speed in the 0.1 s before, m/s | hand rise in the 0.5 s after, mm | object drop in the 0.5 s after, mm |',
          '|---|---|---|---|---|---|---|---|']
    for t in TASKS:
        for ph in (None, 'lift', 'carry', 'placement'):
            R = [r for r in rows if r['task'] == t and r['loss_phase'] and (ph is None or r['loss_phase'] == ph)]
            lab = t if ph is None else f'{t}: {ph} only'
            if not R:
                if ph is None:
                    L.append(f'| {lab} | 0 | - | - | - | - | - | - |')
                continue
            c = Counter(r['loss_phase'] for r in R); g = Counter(r['loss_gripper'] for r in R)
            Rl = [r for r in R if r['loss_phase'] != 'held to the end']
            L.append(f"| {lab} | {len(R)} | {c['lift']} / {c['carry']} / {c['placement']} / {c['held to the end']} | {g['open']} / {g['closed']} | "
                     f"{med([r['hand_speed_mps'] for r in Rl])} | {med([r['hand_speed_max_0p1s_mps'] for r in Rl])} | "
                     f"{med([r['tcp_rise_after_mm'] for r in Rl])} | {med([r['obj_drop_0p5s_mm'] for r in Rl])} |")
    L += ['', '#### Per episode (stable, failed)', '', '| task | seed | phase | loss at, s | gripper | table contact 0.1 s before | basket contact ±0.1 s | hand speed, m/s | max in 0.1 s before | hand rise 0.5 s after, mm | object height vs start, mm | xy from start, mm | drop in 0.5 s, mm |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        if r['loss_phase']:
            L.append(f"| {r['task']} | {r['seed']} | {r['loss_phase']} | {r['loss_s']} | {r['loss_gripper']} | {r['support_contact_before']} | {r['loss_basket_contact']} | "
                     f"{r['hand_speed_mps']} | {r['hand_speed_max_0p1s_mps']} | {r['tcp_rise_after_mm']} | {r['obj_dz_at_loss_mm']} | {r['obj_dxy_at_loss_mm']} | {r['obj_drop_0p5s_mm']} |")
    print('\n'.join(L))


if __name__ == '__main__':
    main()
