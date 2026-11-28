"""M25-C Part 1 table: per food x arm (REC, FC3, FC3W, FC3S): episodes, success, stages S0-S6, stable two-sided grasps,
S5+S6, object moved in 0.5 s after first contact, recorder flags; reading F-1 on the seeds present in both arms.
usage: PYTHONPATH=ManiPhysicsBench/src envs/libero/bin/python -B tools/m25c/p1_table.py  -> stdout (markdown),
       results/m25c/p1_episodes.csv"""
import csv, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/m25c')
from stage import analyze, FLAGS
from launches import second, cont_start
M = Path('/ssd_4TB/devashri/mpb/results/m25c')
FOODS = ('Potato', 'CherryTomatoW30L40', 'Walnut')
ARMS = ('REC', 'FC3', 'FC3W', 'FC3S')


def one(a):
    food, r = a
    return dict(food=food, arm=r['arm'], seed=r['seed'], steps=r['steps'], trajectory=r['trajectory'], **analyze(r['trajectory']))


def main():
    jobs, nofork = [], {}
    for f in FOODS:
        for w in sorted((M / f'p1_{f}').glob('w*.jsonl')):
            for l in open(w):
                r = json.loads(l)
                if r.get('kind') == 'episode':
                    jobs.append((f, r))
                elif r.get('kind') == 'no_closing_command':
                    nofork.setdefault(f, []).append(r['seed'])
    with Pool(8) as p:
        rows = p.map(one, jobs)
    rows.sort(key=lambda r: (r['food'], ARMS.index(r['arm']), r['seed']))
    # complete seeds only: every arm present, or REC alone on a seed with no closing command
    have = {}
    for r in rows:
        have.setdefault((r['food'], r['seed']), set()).add(r['arm'])
    okset = {k for k, v in have.items() if v == set(ARMS) or (v == {'REC'} and k[1] in nofork.get(k[0], []))}
    dropped = sorted(k for k in have if k not in okset)
    rows = [r for r in rows if (r["food"], r["seed"]) in okset]
    sec = second(rows, 'p1', 'food')
    with open(M / 'p1_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    E = {(r['food'], r['arm'], r['seed']): r for r in rows}

    def med(v):
        v = [float(x) for x in v if x != '']
        return f'{np.median(v):.1f} [{np.percentile(v, 25):.1f}, {np.percentile(v, 75):.1f}] (n {len(v)})' if v else '-'
    L = ['| food | arm | episodes | success | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S5+S6 | episodes with a stable two-sided grasp | '
         'object moved 0.5 s after 1st contact, mm: median [IQR] | toppled | slipped | rot_slipped | spilled |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for f in FOODS:
        for a in ARMS:
            R = [r for r in rows if r['food'] == f and r['arm'] == a]
            if not R:
                continue
            n = len(R); c = [sum(r['stage'] == s for r in R) for s in range(7)]
            L.append(f"| {f} | {a} | {n} | {sum(r['success'] for r in R)}/{n} | " + ' | '.join(map(str, c)) +
                     f" | {c[5] + c[6]} | {sum(r['stable'] for r in R)} | {med([r['obj_move_0p5s_mm'] for r in R])} | "
                     + ' | '.join(f"{sum(r[k] for r in R)}" for k in FLAGS) + ' |')
    L += ['', '| food | arm | paired seeds with REC | S5+S6 arm | S5+S6 REC | difference | success arm | success REC | F-1 bar met (>= +8 of 50) |',
          '|---|---|---|---|---|---|---|---|---|']
    hit = []
    for f in FOODS:
        for a in ARMS[1:]:
            seeds = sorted(s for (ff, aa, s) in E if ff == f and aa == a and (f, 'REC', s) in E)
            if not seeds:
                continue
            x = sum(E[(f, a, s)]['stage'] >= 5 for s in seeds); y = sum(E[(f, 'REC', s)]['stage'] >= 5 for s in seeds)
            sx = sum(E[(f, a, s)]['success'] for s in seeds); sy = sum(E[(f, 'REC', s)]['success'] for s in seeds)
            ok = (x - y) >= 0.15 * len(seeds)
            if ok:
                hit.append((f, a, x, sx))
            L.append(f'| {f} | {a} | {len(seeds)} | {x} | {y} | {x - y:+d} | {sx} | {sy} | {"yes" if ok else "no"} |')
    L += ['', 'Complete seeds per food (all four arms, or REC alone when there was no closing command): '
          + ', '.join(f"{f} {len({s for (ff, s) in okset if ff == f})}" for f in FOODS) + '.',
          f"Incomplete seeds left out (some arm missing at the cap): {dropped or 'none'}.",
          'Launches: ' + ('two (first launch, then a continuation started ' + __import__('time').strftime('%H:%M:%S', __import__('time').localtime(cont_start('p1'))) + '); seeds from the second launch: '
                          + ('; '.join(f'{f}: {v}' for f, v in sec.items()) or 'none') if cont_start('p1') else 'one') + '.',
          '', f"Seeds with no closing command (REC only): {nofork or 'none'}.",
          '', f"- **F-1** (a capped arm reaches S5/S6 in >= 0.15 more of the seeds than REC, on >= 1 food): "
          f"{[(f, a) for f, a, _, _ in hit] or 'none'} -> **{'HELD' if hit else 'NOT HELD'}**"]
    print('\n'.join(L))
    (M / 'p1_F1.json').write_text(json.dumps(hit))


if __name__ == '__main__':
    main()
