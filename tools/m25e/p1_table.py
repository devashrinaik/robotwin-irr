"""M25-E Part 1 table (privileged): Potato, Walnut, CherryTomatoW30L40; REC (M25-C Part 1, results/m25c/p1_<food>/REC)
beside CEN20 and CEN3 (results/m25e/p1_<food>). Complete seeds only (both CEN arms present). Per arm: stage census
S0-S6 (tools/m25c/stage.py), success, stable grasps, S5+S6, correction per axis (median [IQR]), centring converged,
measured hand speed on wrapper-moving / hold steps, loss location of stable-but-failed episodes (M25-D Part 2 rule),
recorder flags. Paired differences vs REC (S5+S6, success) with a paired bootstrap 95 % interval (10,000, default_rng(0)).
Readings C-1, C-2 (results/m25e/NOTES.md).
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python -B tools/m25e/p1_table.py -> stdout, results/m25e/p1_episodes.csv"""
import csv, json, sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25c')
from stage import analyze, FLAGS
MPB = Path('/ssd_4TB/devashri/mpb'); E5 = MPB / 'results/m25e'; C5 = MPB / 'results/m25c'
FOODS = ('Potato', 'Walnut', 'CherryTomatoW30L40'); ARMS = ('CEN20', 'CEN3'); DT = 0.002


def recs(d, arm):
    out = {}
    for f in sorted(Path(d).glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == arm:
                out[r['seed']] = r
    return out


def loss(p, egg):
    """M25-D Part 2 rule (tools/m25d/p2_why.py), for a stable two-sided grasp that still fails."""
    z = np.load(p); e = np.load(egg)
    L, R = z['contact_f_L'] > 0, z['contact_f_R'] > 0
    r = int(np.flatnonzero(L & R)[-1])
    if r >= len(L) - 50:
        return 'held to the end', ''
    opened = z['grip_cmd'][r, 0] >= 0.02
    bask = (e['basket_N'][max(r - 50, 0):r + 51] > 0).any()
    sup = (e['floor_N'][max(r - 50, 0):r + 1] > 0).any()
    ph = 'placement' if (opened or bask) else ('lift' if sup else 'carry')
    return ph, round(float(np.linalg.norm(z['tcp_v'][r])), 4)


def one(a):
    food, arm, r, base = a
    p = r['trajectory']
    out = dict(food=food, arm=arm, seed=r['seed'], steps=r['steps'], **analyze(p))
    out['loss_phase'], out['loss_hand_speed'] = '', ''
    if out['stable'] and not out['success']:
        out['loss_phase'], out['loss_hand_speed'] = loss(p, base / 'egg' / f"e_seed{r['seed']:03d}.npz")
    c = r.get('cen') or {}
    for k in ('corr_across_mm', 'corr_along_mm', 'corr_vertical_mm', 'converged', 'steps', 'close_steps'):
        out[f'cen_{k}'] = c.get(k, '')
    out['cen_err0_mm'] = json.dumps(c.get('err0_mm', '')); out['cen_resid_mm'] = json.dumps(c.get('resid_mm', ''))
    out['v_moving_max'] = out['v_hold_max'] = ''
    if c:
        z = np.load(p); s = np.load(base / 'steps' / f"s_seed{r['seed']:03d}.npz")
        cen = s['cen']; tt = s['t'][len(s['t']) - len(cen):]; exe = s['exe'][-len(cen):]
        cs = z['control_step']; sp = np.linalg.norm(z['tcp_v'], axis=1)
        mv = (cen == 1) & (np.abs(exe[:, :3]).sum(axis=1) > 0); ho = (cen == 1) & ~mv
        f = lambda T: round(float(sp[np.isin(cs - 1, T)].max()), 4) if len(T) else ''
        out['v_moving_max'], out['v_hold_max'] = f(tt[mv]), f(tt[ho])
        out['n_moving'], out['n_hold'] = int(mv.sum()), int(ho.sum())
    return out


def boot(x, y, B=10000):
    d = np.asarray(x, float) - np.asarray(y, float); n = len(d)
    m = d[np.random.default_rng(0).integers(0, n, size=(B, n))].mean(axis=1)
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def q(v, f='{:.1f}'):
    v = [float(x) for x in v if x != '']
    return (f'{f.format(np.median(v))} [{f.format(np.percentile(v, 25))}, {f.format(np.percentile(v, 75))}] (n {len(v)})') if v else '-'


def main():
    jobs, complete, partial = [], {}, {}
    for f in FOODS:
        A = {a: recs(E5 / f'p1_{f}', a) for a in ARMS}
        rec = recs(C5 / f'p1_{f}', 'REC')
        complete[f] = sorted(set(A['CEN20']) & set(A['CEN3']) & set(rec))
        partial[f] = sorted((set(A['CEN20']) | set(A['CEN3'])) - set(complete[f]))
        for s in complete[f]:
            jobs.append((f, 'REC', rec[s], C5 / f'p1_{f}' / 'REC'))
            for a in ARMS:
                jobs.append((f, a, A[a][s], E5 / f'p1_{f}' / a))
    with Pool(12) as p:
        rows = p.map(one, jobs)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(E5 / 'p1_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys, restval=''); w.writeheader(); w.writerows(rows)
    E = {(r['food'], r['arm'], r['seed']): r for r in rows}
    L = ['| label | food | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S5+S6 | stable two-sided grasp | stable but failed: lift / carry / placement / held to the end | '
         + ' | '.join(FLAGS) + ' |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|' + '---|' * len(FLAGS)]
    for f in FOODS:
        for a in ('REC',) + ARMS:
            R = [r for r in rows if r['food'] == f and r['arm'] == a]
            if not R:
                continue
            n = len(R); c = [sum(r['stage'] == s for r in R) for s in range(7)]; lp = Counter(r['loss_phase'] for r in R)
            L.append(f"| privileged | {f} | {a}{' (M25-C, stock)' if a == 'REC' else ''} | {n} | {sum(r['success'] for r in R)}/{n} | " + ' | '.join(map(str, c)) +
                     f" | {c[5] + c[6]} | {sum(r['stable'] for r in R)} | {lp['lift']} / {lp['carry']} / {lp['placement']} / {lp['held to the end']} | "
                     + ' | '.join(str(sum(r[k] for r in R)) for k in FLAGS) + ' |')
    L += ['', '| label | food | arm | correction across the pads, mm | along the pads, mm | vertical, mm | centring converged (all axes within 1 mm) | centring steps | close steps | max hand speed, wrapper-moving steps, m/s | episodes with a wrapper-moving step > 2 cm/s | max on hold steps (pre-fork motion), m/s |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for f in FOODS:
        for a in ARMS:
            R = [r for r in rows if r['food'] == f and r['arm'] == a]
            if not R:
                continue
            L.append(f"| privileged | {f} | {a} | {q([r['cen_corr_across_mm'] for r in R])} | {q([r['cen_corr_along_mm'] for r in R])} | "
                     f"{q([r['cen_corr_vertical_mm'] for r in R])} | {sum(r['cen_converged'] is True for r in R)}/{len(R)} | {q([r['cen_steps'] for r in R], '{:.0f}')} | "
                     f"{q([r['cen_close_steps'] for r in R], '{:.0f}')} | {max(float(r['v_moving_max']) for r in R if r['v_moving_max'] != ''):.4f} | "
                     f"{sum(r['v_moving_max'] != '' and float(r['v_moving_max']) > 0.02 for r in R)} | "
                     f"{max([float(r['v_hold_max']) for r in R if r['v_hold_max'] != ''], default=float('nan')):.4f} |")
    L += ['', '| label | food | arm | vs | paired seeds | S5+S6 arm | S5+S6 REC | difference [bootstrap 95 %] | C-1 bar (>= 0.30 x n) | success arm | success REC | difference [bootstrap 95 %] | C-2 bar (>= 0.15 x n) |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    c1, c2 = [], []
    for f in FOODS:
        sd = complete[f]
        if not sd:
            continue
        y5 = [E[(f, 'REC', s)]['stage'] >= 5 for s in sd]; ys = [E[(f, 'REC', s)]['success'] for s in sd]
        for a in ARMS:
            x5 = [E[(f, a, s)]['stage'] >= 5 for s in sd]; xs = [E[(f, a, s)]['success'] for s in sd]
            m5, l5, h5 = boot(x5, y5); ms, ls, hs = boot(xs, ys)
            ok1 = sum(x5) - sum(y5) >= 0.30 * len(sd); ok2 = sum(xs) - sum(ys) >= 0.15 * len(sd)
            if ok1: c1.append((f, a, sum(x5), sum(y5), len(sd)))
            if ok2: c2.append((f, a, sum(xs), sum(ys), len(sd)))
            L.append(f"| privileged | {f} | {a} | REC | {len(sd)} | {sum(x5)} | {sum(y5)} | {m5:+.2f} [{l5:+.2f}, {h5:+.2f}] | {'yes' if ok1 else 'no'} | "
                     f"{sum(xs)} | {sum(ys)} | {ms:+.2f} [{ls:+.2f}, {hs:+.2f}] | {'yes' if ok2 else 'no'} |")
    L += ['', 'Complete seeds (CEN20 and CEN3 both present): ' + ', '.join(f'{f} {len(complete[f])}' for f in FOODS) + '.',
          f"Seeds with only one CEN arm (left out): {({f: v for f, v in partial.items() if v}) or 'none'}.",
          '', f"- **C-1** (privileged; S5+S6 of CEN20 or CEN3 >= REC + 0.30 x n on >= 1 food): {c1 or 'none'} -> **{'HELD' if c1 else 'NOT HELD'}**",
          f"- **C-2** (privileged; success of CEN20 or CEN3 >= REC + 0.15 x n on >= 1 food): {c2 or 'none'} -> **{'HELD' if c2 else 'NOT HELD'}**"]
    print('\n'.join(L))
    (E5 / 'p1_C.json').write_text(json.dumps(dict(c1=c1, c2=c2, complete={f: len(v) for f, v in complete.items()})))


if __name__ == '__main__':
    main()
