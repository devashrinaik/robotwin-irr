"""N26-C table helpers (CPU, read only) = functions of tools/t25d/p1_table.py adapted (T25-D's not edited).
Stage S0-S6, stable grasp and recorder flags: tools/m25c/stage.py. Paired differences: paired bootstrap 95 % interval
(10,000 resamples, default_rng(0), percentile) on the seeds present in both arms."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/m25c'))
import stage  # noqa: E402
N = MPB / 'results/n26c'
FLAGS = stage.FLAGS
ROWS = []


def recs(d, arm):
    out = {}
    for f in sorted(Path(d).glob('w*.jsonl')):
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and r.get('arm', 'REC') == arm:
                out[r['seed']] = r
    return out


def med(x, nd=1):
    x = [v for v in x if v is not None]
    return f'{np.median(x):.{nd}f} [{np.percentile(x, 25):.{nd}f}, {np.percentile(x, 75):.{nd}f}] (n {len(x)})' if x else '–'


def arm_rows(obj, arm, d, seeds, R=None, only_recs=False):
    out = {}
    for s in seeds:
        z = Path(d) / 'traj' / f'env01_ep{s:04d}_traj.npz'
        if (R is not None and s not in R) or not z.exists():
            continue
        st = stage.analyze(z)
        row = dict(object=obj, arm=arm, seed=s, success=st['success'], stage=st['stage'], stable=st['stable'],
                   **{f: st[f] for f in FLAGS})
        if R is not None and arm != 'REC':
            r = R[s]; EV = r.get('events', [])
            fin = [e for e in EV if 'pads' in e]
            mv = [e for e in EV if 'move_steps' in e]
            row.update(n_close_events=len(EV), closes_ended=len(fin), two_pad_at_rest=sum(1 for e in fin if min(e['pads']) > 0),
                       move_steps_first=(EV[0].get('move_steps') if EV else None), move_err_first=(EV[0].get('move_err_mm') if EV else None),
                       move_steps_all=[e['move_steps'] for e in mv],
                       priv_before_first=(EV[0].get('priv_before') if EV else None), priv_after_first=(EV[0].get('priv_after') if EV else None),
                       reopens=r.get('reopens'), steps=r.get('steps'))
            if 'ladder' in r:
                L = r['ladder']; TS = r['tests']; AT = L.get('attempts', [])
                row.update(refused=int(r['refused']), hold_level=next((x['level'] for x in TS if x['holds']), None),
                           margin=L['margin'], tests=len(TS), attempts=len(AT),
                           reopen_no_contact=L.get('reopen_no_contact', 0), reopen_contact_lost=L.get('reopen_contact_lost', 0),
                           refusal_pads=next((a.get('pads_at_refusal') for a in AT if a.get('result') == 'refused'), None),
                           refusal_gap_mm=next((a.get('gap_at_refusal_mm') for a in AT if a.get('result') == 'refused'), None),
                           wrapper_steps=L.get('wrapper_steps'), m25g_rule_agree=sum(x['holds'] == x['m25g_rule_priv'] for x in TS))
        out[s] = row
        ROWS.append({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in row.items()})
    return out


def census(obj, A, order, n_expect):
    print('| object | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | stable grasps | recorder flags: toppled / slipped / rot_slipped / spilled |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for a in order:
        R = list(A[a].values()); c = Counter(r['stage'] for r in R)
        ne = n_expect.get(a, n_expect['*'])
        print(f"| {obj} | {a} | {len(R)}{'' if len(R) == ne else f' (of {ne}; partial)'} | {sum(r['success'] for r in R)} | " +
              ' | '.join(str(c[k]) for k in range(7)) + f" | {sum(r['stable'] for r in R)} | " +
              ' / '.join(str(sum(r[f] for r in R)) for f in FLAGS) + ' |')
    print()


def offset(obj, A, arms):
    print('| object | arm | closing events per episode | closings that end with both pads in contact (sensed; LAD2: wrapper closes after the ladder) | move steps, first closing | move residual, first closing, mm | PRIVILEGED COM − pad midpoint at the first closing BEFORE the move, mm: across / along / vertical / distance | AFTER the move |')
    print('|---|---|---|---|---|---|---|---|')
    for a in arms:
        R = list(A[a].values())
        if not R:
            print(f'| {obj} | {a} | – | – | – | – | – | – |'); continue
        B = [r['priv_before_first'] for r in R if r.get('priv_before_first')]
        F = [r['priv_after_first'] for r in R if r.get('priv_after_first')]
        f = lambda P: (f"{med([p['across_mm'] for p in P])} / {med([p['along_mm'] for p in P])} / "
                       f"{med([p['vertical_mm'] for p in P])} / {med([p['dist_mm'] for p in P])}")
        print(f"| {obj} | {a} | {med([r['n_close_events'] for r in R], 0)} | {sum(r['two_pad_at_rest'] for r in R)}/{sum(r['closes_ended'] for r in R)} | "
              f"{med([r['move_steps_first'] for r in R], 0)} | {med([r['move_err_first'] for r in R])} | {f(B)} | {f(F)} |")
    print()


def paired(obj, A, pairs):
    print('| object | comparison | paired seeds | successes | difference [bootstrap 95 %] | discordant (first only / second only) |')
    print('|---|---|---|---|---|---|')
    out = {}
    for x, y in pairs:
        S = sorted(set(A[x]) & set(A[y]))
        if not S:
            print(f'| {obj} | {x} − {y} | 0 | – | – | – |'); continue
        d = np.array([A[x][s]['success'] - A[y][s]['success'] for s in S])
        bs = np.random.default_rng(0).choice(d, (10000, len(S))).mean(axis=1)
        sx, sy = sum(A[x][s]['success'] for s in S), sum(A[y][s]['success'] for s in S)
        out[(x, y)] = (sx, sy, len(S))
        print(f'| {obj} | {x} − {y} | {len(S)} | {sx} vs {sy} | {d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] | {int((d > 0).sum())} / {int((d < 0).sum())} |')
    print()
    return out


def status(part):
    t = (N / part / 'launch.log').read_text() if (N / part / 'launch.log').exists() else ''
    return t, f' {part} END ' in t, 'STOP: rollout cap' in t


def write_csv(path):
    import csv
    keys = []
    for r in ROWS:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys or ['object']); w.writeheader(); w.writerows(ROWS)
