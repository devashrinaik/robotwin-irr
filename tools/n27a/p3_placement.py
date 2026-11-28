"""N27-A Part 3 (CPU, saved files only; no simulator, no solver): does finger placement predict the damage limit?
Data: arm folders results/*/assessment/<arm>/ (the brief's verdict files under results/*/assessment/*/cache/*). Episode
identity comes from the scorer's per-episode files <arm>/direct_NNNNN.json (episode = (arm folder, NNNNN)); each record there
is the verdict of one grasp (id, object_id, points_m, threshold = coupled, raw_threshold). One record per distinct grasp:
(object, arm folder, episode, points_m rounded to 1e-6 m) counted once. Verdict files in cache/ that no direct_ file
references are counted and left out (FLAG: no episode identity).
Damage limit = the COUPLED threshold's lower end, only where its kind is 'bracketed' (FLAG, conservative: right_censored =
no damage up to the largest load, its lower end is not a limit; path_dependent and neighbor_median = not a measured
bracket). Every left-out record is counted by reason.
Placement = the two finger contact points (points_m, the asset's bbox-centred frame = the object's frame). Distance between
two grasps = min over the two pairings of sqrt(|a1-b1|^2 + |a2-b2|^2) (independent of which finger is which).
Folds: five per object, split by episode (episodes shuffled with numpy seed 0, dealt round-robin).
C-1 kNN prediction = mean of the 10 nearest training limits (FLAG; the median of the 10 is logged beside it) vs the
training median; MAE over held-out grasps. C-2 budget = 5th percentile (numpy 'linear') of the training limits.
C-3 budget = lowest limit among the 10 nearest training grasps. "Above the true limit" = budget > limit.
Bootstrap 95 % intervals: 10 000 resamples of episodes (paired: both predictors on the same resampled grasps), numpy seed 0.
-> results/n27a/PART3.md, results/n27a/p3_records.csv. usage: python3 tools/n27a/p3_placement.py"""
import csv, glob, json, os, re
from collections import Counter, defaultdict
import numpy as np
MPB = '/ssd_4TB/devashri/mpb/'
os.environ.setdefault('OMP_NUM_THREADS', '2')
K = 10
NAME = {'chicken-egg': 'Egg', 'strawberry': 'Strawberry', 'boiled-potato': 'Potato', 'cherry-tomato-w30l40mm': 'CherryTomatoW30L40'}

recs, seen, left = [], set(), Counter()
ref_ids = set()
for arm in sorted(glob.glob(MPB + 'results/*/assessment/*/')):
    for f in sorted(glob.glob(arm + 'direct_[0-9]*.json')):
        ep = int(re.search(r'direct_(\d+)\.json$', f).group(1))
        try:
            G = json.load(open(f))
        except ValueError:
            left['unreadable direct file'] += 1; continue
        for g in G:
            o = NAME.get(g.get('object_id'), g.get('object_id'))
            P = np.asarray(g.get('points_m') or [], float)
            if P.shape != (2, 3):
                left[f'{o}: no two contact points'] += 1; continue
            key = (o, arm, ep, tuple(np.round(P.ravel(), 6)))
            ref_ids.add((arm, json.dumps(g.get('points_m'))))
            if key in seen:
                left[f'{o}: duplicate (same episode, same points)'] += 1; continue
            seen.add(key)
            th = g.get('threshold') or {}
            if th.get('kind') != 'bracketed' or th.get('lower') is None:
                left[f'{o}: coupled threshold {th.get("kind")}'] += 1; continue
            recs.append(dict(obj=o, arm=arm.replace(MPB, ''), ep=ep, p=P, lim=float(th['lower'])))
# verdict files in cache that no direct_ file references
orph = Counter()
for v in glob.glob(MPB + 'results/*/assessment/*/cache/*/verdict_*.json'):
    arm = v.split('/cache/')[0] + '/'
    try:
        d = json.load(open(v))
    except ValueError:
        continue
    if (arm, json.dumps(d.get('points_m'))) not in ref_ids:
        orph[NAME.get(d.get('object_id'), d.get('object_id'))] += 1
for o, n in orph.items():
    left[f'{o}: verdict file not referenced by any direct_ file (no episode identity)'] += n

with open(MPB + 'results/n27a/p3_records.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['object', 'arm', 'episode', 'p1x', 'p1y', 'p1z', 'p2x', 'p2y', 'p2z', 'limit_N'])
    for r in recs:
        w.writerow([r['obj'], r['arm'], r['ep'], *np.round(r['p'].ravel(), 6), round(r['lim'], 5)])


def dist(A, B):
    """A (n,2,3), B (m,2,3) -> (n,m) pairing-independent distance."""
    d1 = ((A[:, None, 0] - B[None, :, 0]) ** 2).sum(-1) + ((A[:, None, 1] - B[None, :, 1]) ** 2).sum(-1)
    d2 = ((A[:, None, 0] - B[None, :, 1]) ** 2).sum(-1) + ((A[:, None, 1] - B[None, :, 0]) ** 2).sum(-1)
    return np.sqrt(np.minimum(d1, d2))


def cv(o):
    R = [r for r in recs if r['obj'] == o]
    if len(R) < 2 * K:
        return None
    eps = sorted(set((r['arm'], r['ep']) for r in R))
    rng = np.random.default_rng(0); order = rng.permutation(len(eps))
    fold_of = {eps[i]: j % 5 for j, i in enumerate(order)}
    P = np.stack([r['p'] for r in R]); Y = np.array([r['lim'] for r in R])
    F = np.array([fold_of[(r['arm'], r['ep'])] for r in R]); EP = np.array([eps.index((r['arm'], r['ep'])) for r in R])
    out = dict(knn_mean=np.zeros(len(R)), knn_med=np.zeros(len(R)), med=np.zeros(len(R)), b2=np.zeros(len(R)), b3=np.zeros(len(R)))
    for k in range(5):
        te, tr = F == k, F != k
        Dm = dist(P[te], P[tr]); nn = np.argsort(Dm, axis=1, kind='stable')[:, :K]; Yn = Y[tr][nn]
        out['knn_mean'][te] = Yn.mean(1); out['knn_med'][te] = np.median(Yn, 1)
        out['med'][te] = np.median(Y[tr]); out['b2'][te] = np.percentile(Y[tr], 5); out['b3'][te] = Yn.min(1)
    return dict(Y=Y, EP=EP, n=len(R), n_ep=len(eps), **out)


def boot(fn, EP, n=10000):
    rng = np.random.default_rng(0); u = np.unique(EP); idx = {e: np.where(EP == e)[0] for e in u}; vals = []
    for _ in range(n):
        s = np.concatenate([idx[e] for e in rng.choice(u, len(u))]); vals.append(fn(s))
    return np.percentile(vals, [2.5, 97.5])


L = ['# N27-A PART 3 — does finger placement predict the damage limit? (saved verdicts; no simulator, no solver)\n',
     'Damage limit = coupled threshold, lower end, kind "bracketed" only; placement = the two finger contact points in the '
     "object's frame (pairing-independent distance); five folds per object split by episode; k = 10. Code: tools/n27a/p3_placement.py; "
     'records: results/n27a/p3_records.csv. Bootstrap 95 % intervals over episodes (10 000, seed 0), paired.\n',
     f'Records kept: {len(recs)} (' + ', '.join(f'{o} {n}' for o, n in sorted(Counter(r["obj"] for r in recs).items())) + ').\n',
     'Left out, by reason:\n'] + [f'- {k}: {v}' for k, v in sorted(left.items())] + ['']
L += ['## Limits per object (N)\n', '| object | grasps | episodes | lowest | 5th percentile | median |', '|---|---|---|---|---|---|']
for o in ('Egg', 'Strawberry', 'Potato', 'CherryTomatoW30L40'):
    Y = np.array([r['lim'] for r in recs if r['obj'] == o])
    ne = len(set((r['arm'], r['ep']) for r in recs if r['obj'] == o))
    L.append(f'| {o} | {len(Y)} | {ne} | ' + (' | '.join(f'{x:.2f}' for x in (Y.min(), np.percentile(Y, 5), np.median(Y))) if len(Y) else '– | – | –') + ' |')
L += ['', '## The three readings (Egg decides; Strawberry and Potato without a verdict)\n',
      '| object | grasps (episodes) | MAE training median | MAE 10-NN mean [95 %] | cut, % [95 %] | (10-NN median: MAE, cut %) | C-2: 5th-pct budget, mean N | C-2 above true limit | C-3: 10-NN min budget, mean N | C-3 above true limit | C-3 − C-2 budget, mean N [95 %] |',
      '|---|---|---|---|---|---|---|---|---|---|---|']
RES = {}
for o in ('Egg', 'Strawberry', 'Potato'):
    c = cv(o)
    if c is None:
        L.append(f'| {o} | too few | | | | | | | | | |'); continue
    Y, EP = c['Y'], c['EP']
    mae_m = np.abs(c['med'] - Y).mean(); mae_k = np.abs(c['knn_mean'] - Y).mean(); mae_kd = np.abs(c['knn_med'] - Y).mean()
    cut = 1 - mae_k / mae_m
    ci_k = boot(lambda s: np.abs(c['knn_mean'][s] - Y[s]).mean(), EP)
    ci_cut = boot(lambda s: 1 - np.abs(c['knn_mean'][s] - Y[s]).mean() / np.abs(c['med'][s] - Y[s]).mean(), EP)
    e2 = (c['b2'] > Y).mean(); e3 = (c['b3'] > Y).mean()
    dd = c['b3'].mean() - c['b2'].mean(); ci_d = boot(lambda s: c['b3'][s].mean() - c['b2'][s].mean(), EP)
    RES[o] = dict(cut=cut, e2=e2, e3=e3, dd=dd)
    L.append(f'| {o} | {c["n"]} ({c["n_ep"]}) | {mae_m:.3f} | {mae_k:.3f} [{ci_k[0]:.3f}, {ci_k[1]:.3f}] | {100 * cut:+.1f} [{100 * ci_cut[0]:+.1f}, {100 * ci_cut[1]:+.1f}] | '
             f'{mae_kd:.3f}, {100 * (1 - mae_kd / mae_m):+.1f} | {c["b2"].mean():.2f} | {(c["b2"] > Y).sum()} of {c["n"]} ({100 * e2:.1f} %) | '
             f'{c["b3"].mean():.2f} | {(c["b3"] > Y).sum()} of {c["n"]} ({100 * e3:.1f} %) | {dd:+.2f} [{ci_d[0]:+.2f}, {ci_d[1]:+.2f}] |')
L += ['', '## Descriptive only: each object\'s budget if it were set from the other objects (5th percentile of the other objects\' limits)\n',
      '| object | budget from the others, N | its grasps above that budget? (budget > true limit) |', '|---|---|---|']
for o in ('Egg', 'Strawberry', 'Potato', 'CherryTomatoW30L40'):
    Y = np.array([r['lim'] for r in recs if r['obj'] == o]); Z = np.array([r['lim'] for r in recs if r['obj'] != o])
    if len(Y) and len(Z):
        b = np.percentile(Z, 5); L.append(f'| {o} | {b:.2f} | {(b > Y).sum()} of {len(Y)} ({100 * (b > Y).mean():.1f} %) |')
    else:
        L.append(f'| {o} | – | no bracketed coupled limit |')
L += ['', '## Readings (registered in NOTES.md before this ran)\n']
if 'Egg' in RES:
    r = RES['Egg']
    L.append(f'- **C-1** (Egg: 10-NN cuts held-out MAE by ≥ 20 % vs the training median): cut {100 * r["cut"]:+.1f} % → **{"HELD" if r["cut"] >= 0.20 else "NOT HELD"}**')
    L.append(f'- **C-2** (Egg: 5th-percentile budget above the true limit in ≤ 10 %): {100 * r["e2"]:.1f} % → **{"HELD" if r["e2"] <= 0.10 else "NOT HELD"}**')
    ok3 = r['e3'] <= 0.10 and r['dd'] >= 0.3
    L.append(f'- **C-3** (Egg: 10-NN-min budget above the true limit in ≤ 10 % AND its mean ≥ C-2 budget + 0.3 N): {100 * r["e3"]:.1f} %, mean difference {r["dd"]:+.2f} N → **{"HELD" if ok3 else "NOT HELD"}**')
else:
    L.append('- C-1, C-2, C-3: Egg has too few records → NOT HELD (recorded as a miss)')
open(MPB + 'results/n27a/PART3.md', 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
