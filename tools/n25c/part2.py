"""N25-C Part 2 (CPU, read-only): furthest stage per census episode, small foods + Egg/Plum references.
Forms: results/n25c/NOTES.md "Part 2 - operational forms". -> results/n25c/part2/{episodes.csv, PART2 tables (stdout)}
usage: envs/libero/bin/python -I tools/n25c/part2.py"""
import csv, json, sys
from pathlib import Path
import numpy as np
RUN = Path('/ssd_4TB/devashri/mpb/results/census_mpb/pi05/run')
OUT = Path('/ssd_4TB/devashri/mpb/results/n25c/part2'); OUT.mkdir(parents=True, exist_ok=True)
TASKS = ['Walnut', 'CherryTomatoW30L40', 'Potato', 'Strawberry', 'Egg', 'Plum']
ASSET = {'Walnut': 'walnut-in-shell', 'CherryTomatoW30L40': 'cherry-tomato-w30l40mm', 'Potato': 'boiled-potato',
         'Strawberry': 'strawberry', 'Egg': 'chicken-egg', 'Plum': 'plum'}
NEAR, STABLE, SUB = 0.03, 100, 25

def width(task):
    p = RUN / task / 'generated' / task / 'libero_assets' / ASSET[task] / 'part000.obj'
    v = np.array([[float(x) for x in l.split()[1:4]] for l in open(p) if l.startswith('v ')])
    ext = v.max(0) - v.min(0)
    return float(ext.min()), ext.tolist()

def runs(mask):
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0; best = max(best, cur)
    return best

rows = []
for task in TASKS:
    w, ext = width(task)
    d = RUN / task / 'rollouts' / task / 'traj' / task
    for ep in range(100):
        z = np.load(d / f'env01_ep{ep:04d}_traj.npz'); meta = json.load(open(d / f'env01_ep{ep:04d}_traj.json'))
        tcp, obj = z['tcp_p'], z['obj_p']; cs = z['control_step']
        dist = np.linalg.norm(tcp - obj, axis=1)
        L, R = z['contact_f_L'] > 0, z['contact_f_R'] > 0
        # closing commands: first row of each control step, target finger 1 < 0.02 after >= 0.02
        first = np.r_[0, np.nonzero(np.diff(cs))[0] + 1]
        tgt = z['grip_cmd'][first, 0]
        cl = [first[i] for i in range(1, len(first)) if tgt[i] < 0.02 and tgt[i - 1] >= 0.02]
        cl_near = [r for r in cl if dist[r] < NEAR]
        anyL, anyR = bool(L.any()), bool(R.any())
        stable = runs(L & R) >= STABLE
        succ = bool(meta['success'])
        if succ: st = 6
        elif stable: st = 5
        elif anyL and anyR: st = 4
        elif anyL or anyR: st = 3
        elif cl_near: st = 2
        elif dist.min() < NEAR: st = 1
        else: st = 0
        r = dict(task=task, episode=ep, stage=st, success=int(succ), min_dist_cm=float(dist.min() * 100),
                 n_closing=len(cl), n_closing_near=len(cl_near), touch_without_near_close=int((anyL or anyR) and not cl_near),
                 width_mm=w * 1e3, pad_h_mm='', gap_first_contact_mm='', gap_minus_width_mm='', obj_move_0p5s_mm='',
                 flags=';'.join(k for k, v in meta.get('violations', {}).items() if v))
        if 2 <= st <= 5 or (st == 6):
            if cl_near:
                r['pad_h_mm'] = float((tcp[cl_near[0], 2] - obj[cl_near[0], 2]) * 1e3)
            t = np.nonzero(L | R)[0]
            if len(t):
                i = int(t[0]); q = z['grip_qpos'][i]
                g = float((q[0] - q[1]) * 1e3)
                r['gap_first_contact_mm'] = g; r['gap_minus_width_mm'] = g - w * 1e3
                j = min(i + 250, len(obj) - 1)
                r['obj_move_0p5s_mm'] = float(np.linalg.norm(obj[j] - obj[i]) * 1e3)
        rows.append(r)
with open(OUT / 'episodes.csv', 'w', newline='') as fh:
    wr = csv.DictWriter(fh, list(rows[0])); wr.writeheader(); wr.writerows(rows)

def q(v):
    v = [x for x in v if x != '']
    if not v: return 'n 0'
    a = np.array(v, float)
    return f'n {len(a)}; median {np.median(a):.1f} [{np.percentile(a,25):.1f}, {np.percentile(a,75):.1f}]'
print('| task | width (mm, min mesh extent) | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S3-S6 | touch w/o near close |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
n1 = 0
for task in TASKS:
    R = [r for r in rows if r['task'] == task]; c = [sum(r['stage'] == s for r in R) for s in range(7)]
    s36 = sum(c[3:])
    if task in TASKS[:4] and s36 >= 30: n1 += 1
    print(f"| {task}{' (ref)' if task in ('Egg', 'Plum') else ''} | {R[0]['width_mm']:.1f} | " + ' | '.join(map(str, c)) +
          f" | {s36} | {sum(r['touch_without_near_close'] for r in R)} |")
print()
print('| task | stage | pad height - object centre at 1st near close (mm) | gap at 1st pad contact (mm) | gap - width (mm) | object moved in 0.5 s after 1st contact (mm) |')
print('|---|---|---|---|---|---|')
for task in TASKS:
    for s in range(2, 6):
        R = [r for r in rows if r['task'] == task and r['stage'] == s]
        if R:
            print(f"| {task} | S{s} ({len(R)}) | {q([r['pad_h_mm'] for r in R])} | {q([r['gap_first_contact_mm'] for r in R])} | "
                  f"{q([r['gap_minus_width_mm'] for r in R])} | {q([r['obj_move_0p5s_mm'] for r in R])} |")
print()
print(f'N-1: foods with S3-S6 >= 30 of 100: {n1} of 4 -> {"HELD" if n1 >= 2 else "NOT HELD"}')
