"""M25-H table (CPU, read-only). Per food x arm: REC (results/m25c/p1_<food>/REC), CEN3 (results/m25e/p1_<food>/CEN3,
privileged), SEARCH and MEMORY (results/m25h/p1_<food>): success, stable grasps (tools/m25c/stage.py 100-row two-pad
run), tries per episode, accepted offset (median [IQR] per axis) beside M25-E's true correction (CEN, pad-centre
displacement along / across, same axes), time added (wrapper steps x 0.05 s), push over the search, search failures.
Paired differences with a paired bootstrap 95 % interval (10,000, default_rng(0)): SEARCH - REC (seeds 0-49, complete),
MEMORY - CEN3 (seeds 10-49). S-1, S-2. -> stdout, results/m25h/p1_episodes.csv"""
import csv, json, sys
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/m25c'))
import stage
FOODS = ('Potato', 'CherryTomatoW30L40', 'Walnut')
def recs(d):
    out = {}
    for f in Path(d).glob('w*.jsonl'):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                out[(r['arm'], r['seed'])] = r
    return out
q = lambda x: f"{np.median(x):.1f} [{np.percentile(x, 25):.1f}, {np.percentile(x, 75):.1f}] (n {len(x)})" if len(x) else '–'
rows, T1, T2, T3 = [], [], [], []
mem = json.loads((MPB / 'results/m25h/p1/memory.json').read_text()) if (MPB / 'results/m25h/p1/memory.json').exists() else {}
for f in FOODS:
    H = recs(MPB / f'results/m25h/p1_{f}'); EE = recs(MPB / f'results/m25e/p1_{f}')
    dirs = {'REC': MPB / f'results/m25c/p1_{f}/REC', 'CEN3': MPB / f'results/m25e/p1_{f}/CEN3',
            'SEARCH': MPB / f'results/m25h/p1_{f}/SEARCH', 'MEMORY': MPB / f'results/m25h/p1_{f}/MEMORY'}
    st = {}
    for a, d in dirs.items():
        for s in range(50):
            z = d / 'traj' / f'env01_ep{s:04d}_traj.npz'
            if a in ('SEARCH', 'MEMORY') and (a, s) not in H:
                continue
            if not z.exists():
                continue
            r = stage.analyze(z); st[(a, s)] = r
            row = dict(food=f, arm=a, seed=s, success=r['success'], stable=r['stable'], stage=r['stage'])
            if a in ('SEARCH', 'MEMORY'):
                S = H[(a, s)]['search']
                row.update(tries=len(S['tries']), acc_along=S['accepted'][0] if S['accepted'] else '', acc_across=S['accepted'][1] if S['accepted'] else '',
                           failed=int(S['failed']), wrapper_steps=H[(a, s)]['wrapper_steps'], push_mm=S['push_mm'], reopens=H[(a, s)]['reopens'])
            rows.append(row)
    cen = [EE[('CEN3', s)]['cen'] for s in range(50) if ('CEN3', s) in EE]
    for a in ('REC', 'CEN3', 'SEARCH', 'MEMORY'):
        ss = sorted(s for (b, s) in st if b == a)
        R = [st[(a, s)] for s in ss]
        if not R:
            continue
        line = dict(food=f, arm=a + (' (privileged)' if a == 'CEN3' else ''), seeds=f'{ss[0]}–{ss[-1]} ({len(ss)})', success=sum(r['success'] for r in R), stable=sum(r['stable'] for r in R))
        if a in ('SEARCH', 'MEMORY'):
            E_ = [H[(a, s)] for s in ss]; A = [e['search']['accepted'] for e in E_ if e['search']['accepted']]
            line.update(tries=q([len(e['search']['tries']) for e in E_]), along=q([x[0] for x in A]), across=q([x[1] for x in A]),
                        added=q([e['wrapper_steps'] * .05 for e in E_]), push=q([e['search']['push_mm'] for e in E_ if e['search']['push_mm'] is not None]),
                        failed=sum(e['search']['failed'] for e in E_), accepted=len(A))
        elif a == 'CEN3':
            line.update(along=q([c['corr_along_mm'] for c in cen]) + ' (true correction)', across=q([c['corr_across_mm'] for c in cen]) + ' (true correction)')
        T1.append(line)
    def pair(a, b, seeds, bar, kind):
        ss = [s for s in seeds if (a, s) in st and (b, s) in st]
        if not ss:
            return
        d = np.array([st[(a, s)]['success'] - st[(b, s)]['success'] for s in ss])
        bs = np.random.default_rng(0).choice(d, (10000, len(d))).mean(axis=1)
        T2.append(dict(food=f, comp=f'{a} − {b}', seeds=len(ss), sa=sum(st[(a, s)]['success'] for s in ss), sb=sum(st[(b, s)]['success'] for s in ss),
                       diff=f'{d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}]', only=f'{int((d > 0).sum())} / {int((d < 0).sum())}',
                       bar=(('yes' if d.sum() >= np.ceil(bar * len(ss) - 1e-9) else 'no') if kind == 'S-1' else ('yes' if abs(d.sum()) <= np.floor(bar * len(ss) + 1e-9) else 'no')), kind=kind))
    pair('SEARCH', 'REC', range(50), 0.30, 'S-1')
    pair('MEMORY', 'CEN3', range(10, 50), 0.15, 'S-2')
with open(MPB / 'results/m25h/p1_episodes.csv', 'w', newline='') as fo:
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    w = csv.DictWriter(fo, fieldnames=keys); w.writeheader(); w.writerows(rows)
print('Memory offsets (along, across) mm from SEARCH seeds 0–9:', {k: (v['offset_mm'], f"{v['n_accepted']} accepted") for k, v in mem.items()})
print()
print('| food | arm | seeds | success | stable grasps | tries per episode | accepted offset along, mm | accepted offset across, mm | time added, s | push during the search, mm | search failures |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for l in T1:
    print(f"| {l['food']} | {l['arm']} | {l['seeds']} | {l['success']} | {l['stable']} | {l.get('tries', '')} | {l.get('along', '')} | {l.get('across', '')} | {l.get('added', '')} | {l.get('push', '')} | {l.get('failed', '')} |")
print()
print('| food | comparison | paired seeds | successes (arm / ref) | difference [bootstrap 95 %] | arm only / ref only | bar | reading |')
print('|---|---|---|---|---|---|---|---|')
for l in T2:
    print(f"| {l['food']} | {l['comp']} | {l['seeds']} | {l['sa']} / {l['sb']} | {l['diff']} | {l['only']} | {l['bar']} | {l['kind'] if l['food'] != 'Walnut' else 'no bar (Walnut)'} |")
for k, txt in (('S-1', 'SEARCH − REC >= 0.30 x n'), ('S-2', '|MEMORY − CEN3| <= 0.15 x n, seeds 10–49')):
    L = {l['food']: l for l in T2 if l['kind'] == k}
    ok = all(L.get(f, {}).get('bar') == 'yes' for f in ('Potato', 'CherryTomatoW30L40'))
    print(f"- **{k}** ({txt}, on Potato AND CherryTomatoW30L40): Potato {L.get('Potato', {}).get('bar', 'missing')}, CherryTomatoW30L40 {L.get('CherryTomatoW30L40', {}).get('bar', 'missing')} -> **{'HELD' if ok else 'NOT HELD'}**")
