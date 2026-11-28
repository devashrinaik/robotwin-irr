"""M25-C per-episode analysis of one recorder trajectory (CPU, read-only).
Stage S0-S6, closing commands, first-contact quantities: tools/n25c/part2.py's definitions copied unchanged.
Added (results/m25c/NOTES.md forms): stable two-sided grasp (any 100-row run of both pads), last-held class,
recorder flags, time to a stable grasp (scorer's own event extraction, after the fork row).
"""
import json
import numpy as np

NEAR, STABLE, SUB = 0.03, 100, 25
FLAGS = ('toppled', 'slipped', 'rot_slipped', 'spilled')


def runs(mask):
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0; best = max(best, cur)
    return best


def analyze(npz, fork_t=None, drift=None):
    z = np.load(npz); meta = json.load(open(str(npz).replace('.npz', '.json')))
    tcp, obj = z['tcp_p'], z['obj_p']; cs = z['control_step']
    dist = np.linalg.norm(tcp - obj, axis=1)
    L, R = z['contact_f_L'] > 0, z['contact_f_R'] > 0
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
    r = dict(stage=st, success=int(succ), stable=int(stable), n_closing=len(cl), n_closing_near=len(cl_near),
             obj_move_0p5s_mm='', last_held='', t_stable_s='',
             **{f: int(bool(meta['violations'].get(f))) for f in FLAGS})
    t = np.nonzero(L | R)[0]
    if len(t):
        i = int(t[0]); j = min(i + 250, len(obj) - 1)
        r['obj_move_0p5s_mm'] = float(np.linalg.norm(obj[j] - obj[i]) * 1e3)
    # last held moment (failed episodes only)
    if not succ:
        both = np.nonzero(L & R)[0]
        if not len(both):
            r['last_held'] = 'never held'
        else:
            e = int(both[-1]); b = max(e - 50, 0)
            dz_t = tcp[e, 2] - tcp[b, 2]; dz_o = obj[e, 2] - obj[b, 2]
            rel = np.linalg.norm((obj[e] - tcp[e]) - (obj[b] - tcp[b]))
            closed = z['grip_cmd'][e, 0] < 0.02
            if dz_t >= 0.002 and dz_o < 0.5 * dz_t:
                r['last_held'] = 'hand moving up (left early)'
            elif closed and rel >= 0.002:
                r['last_held'] = 'slipping in a closed grip'
            elif not closed:
                r['last_held'] = 'released'
            else:
                r['last_held'] = 'other'
    if drift is not None:
        from maniphysics.assessment.core.events import extract
        a = 0
        if fork_t is not None:
            w = np.flatnonzero(cs - 1 == fork_t)
            a = int(w[0]) if len(w) else 0
        ev = [x for x in extract(str(npz), sustain_s=.2, max_drift_m=drift)['events'] if x['start'] >= a]
        if ev:
            r['t_stable_s'] = (min(x['start'] for x in ev) - a) * 0.002
    return r
