"""JOB F1 Part 3a-c: compare the two pilot runs per seed, and each with the 3 Nov episode (proxy per_episode.csv;
REC 3 Nov = POC-G phase 1). grasp = A3.4 "grasp occurred" via src/pocg2_proxy_table.per_episode (unchanged);
also the recorder's debounced `grasped` flag (any). Writes results/f1/pilot/compare.md.
"""
import csv, json, sys
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'src'))
import pocg2_proxy_table as pt  # noqa: E402
P = MPB / 'results/f1/pilot'
prox = {(r['cand'], int(r['seed'])): r for r in csv.DictReader(open(MPB / 'results/pocg2/a3/proxy/per_episode.csv'))}


def recs(run):
    out = {}
    f = P / f'run{run}/batch/w0.jsonl'
    for l in (f.read_text().splitlines() if f.exists() else []):
        r = json.loads(l)
        out[(r['cand'], r['seed'])] = r
    return out


def quat_deg(q1, q2):
    d = np.abs(np.sum(q1 * q2, axis=1)).clip(0, 1)
    return np.degrees(2 * np.arccos(d))


R = {1: recs(1), 2: recs(2)}
L = ['# Part 3: pilot (results/f1/pilot)', '',
     '| arm | seed | run1 success / grasp / grasped flag / steps | run2 success / grasp / grasped / steps | same length | max egg pos diff (mm) | max egg rot diff (deg) | first substep pos diff > 1 mm | 3 Nov success / grasp | run1 = 3 Nov | run2 = 3 Nov | wall s run1 / run2 |',
     '|' + '---|' * 12]
for cand in ('REC', 'W40'):
    for seed in (0, 1, 2):
        cell, z = {}, {}
        for run in (1, 2):
            r = R[run].get((cand, seed))
            if r is None:
                cell[run] = None; continue
            tr = Path(r['trajectory'])
            pe = pt.per_episode(tr)
            zz = np.load(tr)
            z[run] = zz
            cell[run] = dict(success=int(r['success']), grasp=pe['grasp'], flag=int(zz['grasped'].any()), steps=r['steps'], wall=r['wall_s'])
        o = prox[(cand, seed)]
        old = (int(o['success']), int(o['grasp']))
        f = lambda c: f"{c['success']} / {c['grasp']} / {c['flag']} / {c['steps']}" if c else 'missing'
        if cell.get(1) and cell.get(2):
            a, b = z[1], z[2]
            n = min(len(a['obj_p']), len(b['obj_p']))
            dp = np.linalg.norm(a['obj_p'][:n] - b['obj_p'][:n], axis=1) * 1e3
            dq = quat_deg(a['obj_q'][:n], b['obj_q'][:n])
            k = np.flatnonzero(dp > 1.0)
            cmp_ = [str(len(a['obj_p']) == len(b['obj_p'])), f'{dp.max():.2f}', f'{dq.max():.2f}', str(int(k[0])) if k.size else 'never']
        else:
            cmp_ = ['—'] * 4
        same = lambda c: ('yes' if (c['success'], c['grasp']) == old else 'no') if c else '—'
        L.append(f"| {cand} | {seed} | {f(cell.get(1))} | {f(cell.get(2))} | " + ' | '.join(cmp_) +
                 f" | {old[0]} / {old[1]} | {same(cell.get(1))} | {same(cell.get(2))} | "
                 f"{cell[1]['wall'] if cell.get(1) else '—'} / {cell[2]['wall'] if cell.get(2) else '—'} |")
walls = [c['wall_s'] for run in (1, 2) for c in R[run].values()]
if walls:
    L += ['', f'Wall time per episode (s): median {np.median(walls):.1f}, range {min(walls):.1f}–{max(walls):.1f}, n {len(walls)}.']
(P / 'compare.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
