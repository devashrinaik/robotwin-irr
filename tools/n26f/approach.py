"""N26-F Amendment A (CPU, read only): per-episode approach metrics from the RECORDER's saved arrays (live simulator data):
  closing commands per episode = steps npz 'closing' (sent gripper command crossing to close, the runner's own flag);
  distance d(row) = |obj_p - tcp_p| (recorder traj: object position and the gripper's TCP site, every physics substep);
  closest approach = min over the episode; distance at a closing command at step t = d at the last substep row of
  control step t (= the state the closing command was issued in; checked against pi05's live priv_before, see check());
  'nearest closing distance' = min over the episode's closing commands (no closing command -> None).
usage: envs/libero/bin/python tools/n26f/approach.py check"""
import json, sys
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb')


def episode(steps_npz, traj_npz):
    s = np.load(steps_npz); z = np.load(traj_npz)
    cs = np.asarray(z['control_step']); d = np.linalg.norm(np.asarray(z['obj_p']) - np.asarray(z['tcp_p']), axis=1) * 1e3
    tc = [int(t) for t in np.asarray(s['t'])[np.asarray(s['closing']).astype(bool)]]
    def at(t):
        i = np.flatnonzero(cs == t)
        return float(d[i[-1]]) if len(i) else None
    dc = [x for x in (at(t) for t in tc) if x is not None]
    return dict(n_close=len(tc), closest_mm=float(d.min()) if len(d) else None, close_mm=dc, nearest_close_mm=min(dc) if dc else None,
                first_close_mm=dc[0] if dc else None, first_close_t=tc[0] if tc else None)


def arm(folder, seeds, recs):
    """folder = <stage>/<ARM>; recs = {seed: episode record} (for the trajectory path)."""
    out = {}
    for sd in seeds:
        r = recs.get(sd)
        f = Path(folder) / 'steps' / f's_seed{sd:03d}.npz'
        if r is None or not f.exists():
            continue
        tp = Path(r['trajectory'])
        if not tp.exists():
            tp = Path(folder) / 'traj' / tp.name
        out[sd] = episode(f, tp)
    return out


def check():
    """pi05: T25-D OFF3 events[0].priv_before (live, at pi05's first closing command, before the OFFSET move) vs this
    module's first-closing distance on the matching REC episode (M25-C Part 1)."""
    sys.path.insert(0, str(MPB / 'tools/n26c')); from tab import recs
    for o in ('Potato', 'CherryTomatoW30L40'):
        A = recs(MPB / f'results/t25d/p1_{o}', 'OFF3'); B = recs(MPB / f'results/m25c/p1_{o}', 'REC')
        M = arm(MPB / f'results/m25c/p1_{o}/REC', range(50), B)
        diffs = []
        for sd, r in A.items():
            if sd in M and r.get('events') and r['events'][0].get('priv_before') and M[sd]['first_close_mm'] is not None:
                diffs.append(M[sd]['first_close_mm'] - r['events'][0]['priv_before']['dist_mm'])
        diffs = np.array(diffs)
        print(o, 'n', len(diffs), 'recorder TCP distance - live pad-midpoint COM distance, mm: median', round(float(np.median(diffs)), 2),
              'IQR', np.percentile(diffs, [25, 75]).round(2).tolist(), 'max |.|', round(float(np.abs(diffs).max()), 2))


if __name__ == '__main__':
    check()
