"""N27-D: offline re-analysis of the damage limits (saved verdict files only; no simulator, solver, policy or GPU).
RAW limit primary, COUPLED beside it. Conventions and every choice the brief leaves open: results/n27d/NOTES.md.
usage: python3 tools/n27d/n27d.py AB   -> results/n27d/records.csv, PARTA.md, PARTB.md
       python3 tools/n27d/n27d.py C    -> results/n27d/PARTC.md  (run only after the readings are in NOTES.md)"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_v] = '2'
import csv, glob, json, math, re, sys, time
from collections import Counter, defaultdict
import numpy as np

T0 = time.time()
MPB = '/ssd_4TB/devashri/mpb/'
OUT = MPB + 'results/n27d/'
ZOO = MPB + 'ManiPhysicsBench/zoo/benchmark/'
NAME = {'chicken-egg': 'Egg', 'strawberry': 'Strawberry', 'boiled-potato': 'Potato', 'cherry-tomato-w30l40mm': 'CherryTomatoW30L40'}
MID = {v: k for k, v in NAME.items()}
OBJS = ('Egg', 'Strawberry', 'Potato')
ALL_OBJS = OBJS + ('CherryTomatoW30L40',)
LT = ('RAW', 'COUPLED')
K = 10
NB = 10000
F_ = {'Egg': [2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0], 'Strawberry': [2.0, 2.5, 3.0, 3.5], 'Potato': [2.0, 2.5, 3.0, 3.5]}


def fmt(x, d=2):
    return '–' if x is None or (isinstance(x, float) and not math.isfinite(x)) else f'{x:.{d}f}'


# ------------------------------------------------------------------ records
def load_records():
    recs, seen, left, dup_cfg = [], {}, Counter(), Counter()
    refd = set()

    def add(g, arm, ep, src):
        o = NAME.get(g.get('object_id'), g.get('object_id'))
        P = np.asarray(g.get('points_m') or [], float)
        if P.shape != (2, 3):
            left[f'{o}: no two contact points'] += 1; return
        refd.add((arm, json.dumps(g.get('points_m'))))
        key = (o, arm, ep, tuple(np.round(P.ravel(), 6)))
        if key in seen:
            if src == 'episode':
                return  # the same grasp, already read from direct_ (not a repeat)
            same = seen[key] == g.get('compatibility')
            left[f'{o}: repeat of a grasp (same episode, same points), ' + ('same solver configuration' if same else 'DIFFERENT solver configuration (first kept)')] += 1
            return
        seen[key] = g.get('compatibility')
        r = dict(obj=o, arm=arm.replace(MPB, ''), ep=ep, p=P, origin=g.get('origin'), obs=g.get('observed_force_N'), src=src)
        for lt, fld, vf in (('RAW', 'raw_threshold', 'raw_verdict'), ('COUPLED', 'threshold', 'verdict')):
            t = g.get(fld) or {}
            r[lt] = dict(kind=t.get('kind'), lo=t.get('lower'), up=t.get('upper'), reason=t.get('reason'),
                         conv=t.get('force_convention'), react=t.get('raw_reaction_N'), comp=t.get('total_compression_m'),
                         origin=t.get('origin', g.get('origin')), status=(g.get(vf) or {}).get('status'))
            r[lt]['direct'] = r[lt]['origin'] == 'direct' and g.get('origin') == 'direct'
        tc = g.get('threshold') or {}
        r['cap'] = tc.get('actuator_limit_N'); r['kp'] = tc.get('kp_N_m')
        recs.append(r)

    for arm in sorted(glob.glob(MPB + 'results/*/assessment/*/')):
        for f in sorted(glob.glob(arm + 'direct_[0-9]*.json')):
            ep = int(re.search(r'direct_(\d+)\.json$', f).group(1))
            try:
                G = json.load(open(f))
            except ValueError:
                left['unreadable direct_ file'] += 1; continue
            for g in G:
                add(g, arm, ep, 'direct_')
        for f in sorted(glob.glob(arm + 'episode_[0-9]*.json')):
            ep = int(re.search(r'episode_(\d+)\.json$', f).group(1))
            try:
                d = json.load(open(f))
            except ValueError:
                left['unreadable episode_ file'] += 1; continue
            for g in d.get('grasp_results') or []:
                add(g, arm, ep, 'episode')
    orph = Counter()
    for v in glob.glob(MPB + 'results/*/assessment/*/cache/*/verdict_*.json'):
        arm = v.split('/cache/')[0] + '/'
        try:
            d = json.load(open(v))
        except ValueError:
            continue
        if (arm, json.dumps(d.get('points_m'))) not in refd:
            orph[(NAME.get(d.get('object_id'), d.get('object_id')), d.get('origin'))] += 1
    for (o, og), n in orph.items():
        left[f'{o}: cache verdict ({og}) referenced by no direct_/episode_ file (no episode identity)'] += n
    return recs, left


def target(r, lt):
    t = r[lt]
    return t['direct'] and t['kind'] == 'bracketed' and t['lo'] is not None


# ------------------------------------------------------------------ geometry / features
def obj_vertices(path):
    V, Fc = [], []
    for l in open(path):
        if l.startswith('v '):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '):
            Fc.append([int(x.split('/')[0]) - 1 for x in l.split()[1:4]])
    return np.array(V), np.array(Fc)


def volume(V, Fc):
    a, b, c = V[Fc[:, 0]], V[Fc[:, 1]], V[Fc[:, 2]]
    return abs(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6)


def axis_of(o):
    cat = json.load(open(ZOO + 'catalog.json'))
    V, Fc = obj_vertices(ZOO + cat['geometry_paths'][MID[o]])
    V = V - (V.min(0) + V.max(0)) / 2  # the asset_bbox_centered frame of the contact points
    A_, B_, C_ = V[Fc[:, 0]], V[Fc[:, 1]], V[Fc[:, 2]]
    vt = np.einsum('ij,ij->i', A_, np.cross(B_, C_)) / 6
    c = ((A_ + B_ + C_) / 4 * vt[:, None]).sum(0) / vt.sum()  # volume centroid (vertex density is uneven)
    w, U = np.linalg.eigh(np.cov((V - V.mean(0)).T))
    a = U[:, 2]
    z = (V - c) @ a; rr = np.linalg.norm((V - c) - np.outer(z, a), axis=1)
    ends = {}
    for s, nm in ((1, '+'), (-1, '-')):  # widest radius in the band 60-85 % of the way to that tip
        zt = np.abs(z[s * z > 0]).max(); sel = (s * z >= 0.6 * zt) & (s * z <= 0.85 * zt)
        ends[nm] = float(rr[sel].max())
    return dict(c=c, a=a, sd=np.sqrt(w), zmin=float(z.min()), zmax=float(z.max()), ends=ends, nv=len(V))


def features(R, ax):
    P = np.stack([r['p'] for r in R]) - ax['c']
    z = P @ ax['a']
    rad = P - z[..., None] * ax['a']
    rn = np.linalg.norm(rad, axis=-1)
    sw = z[:, 0] > z[:, 1]
    z1 = np.where(sw, z[:, 1], z[:, 0]); z2 = np.where(sw, z[:, 0], z[:, 1])
    r1 = np.where(sw, rn[:, 1], rn[:, 0]); r2 = np.where(sw, rn[:, 0], rn[:, 1])
    cphi = (rad[:, 0] * rad[:, 1]).sum(-1) / np.maximum(rn[:, 0] * rn[:, 1], 1e-12)
    phi = np.degrees(np.arccos(np.clip(cphi, -1, 1)))
    d = P[:, 0] - P[:, 1]; w = np.linalg.norm(d, axis=-1)
    lang = np.degrees(np.arccos(np.clip(np.abs(d @ ax['a']) / np.maximum(w, 1e-12), 0, 1)))
    return dict(z1=z1, z2=z2, r1=r1, r2=r2, phi=phi, w=w, lang=lang)


FEATS = ('z1', 'z2', 'r1', 'r2', 'phi', 'w', 'lang')


def dist_obj(A, B):
    d1 = ((A[:, None, 0] - B[None, :, 0]) ** 2).sum(-1) + ((A[:, None, 1] - B[None, :, 1]) ** 2).sum(-1)
    d2 = ((A[:, None, 0] - B[None, :, 1]) ** 2).sum(-1) + ((A[:, None, 1] - B[None, :, 0]) ** 2).sum(-1)
    return np.sqrt(np.minimum(d1, d2))


def dist_sym(XA, XB, sd):
    A, B = XA / sd, XB / sd
    return np.sqrt(((A[:, None, :] - B[None, :, :]) ** 2).sum(-1))


def dist_gap(wA, wB):
    return np.abs(wA[:, None] - wB[None, :])


# ------------------------------------------------------------------ bootstrap
_BC = {}


def boot(fn, EP, n=NB):
    key = (EP.dtype.str, EP.tobytes())
    if key not in _BC:
        rng = np.random.default_rng(0); u = np.unique(EP)
        idx = {e: np.where(EP == e)[0] for e in u}
        if len(_BC) > 3:
            _BC.clear()
        _BC[key] = [np.concatenate([idx[e] for e in rng.choice(u, len(u))]) for _ in range(n)]
    vals = [fn(s) for s in _BC[key]]
    vals = np.asarray(vals, float); vals = vals[np.isfinite(vals)]
    return np.percentile(vals, [2.5, 97.5]) if len(vals) else (float('nan'), float('nan'))


def ci(c, d=2, pct=False):
    if c is None or not np.all(np.isfinite(c)):
        return '[–]'
    m = 100 if pct else 1
    return f'[{m * c[0]:+.{d}f}, {m * c[1]:+.{d}f}]'


def wmedian(x, w):
    """x must be sorted ascending (w in the same order)."""
    if not (w > 0).any():
        return float('nan')
    cw = np.cumsum(w)
    return float(x[np.searchsorted(cw, cw[-1] / 2)])


# ------------------------------------------------------------------ PART A and B
def part_ab(recs, left):
    with open(OUT + 'records.csv', 'w', newline='') as fh:
        wr = csv.writer(fh)
        hdr = ['object', 'arm', 'episode', 'source_file', 'grasp_origin', 'p1x', 'p1y', 'p1z', 'p2x', 'p2y', 'p2z', 'actuator_limit_N', 'kp_N_m', 'observed_force_N']
        for lt in LT:
            hdr += [f'{lt}_{x}' for x in ('kind', 'reason', 'direct', 'lower_N', 'upper_N', 'raw_reaction_N', 'total_compression_m', 'force_convention', 'verdict')]
        wr.writerow(hdr)
        for r in recs:
            row = [r['obj'], r['arm'], r['ep'], r['src'], r['origin'], *np.round(r['p'].ravel(), 6), r['cap'], r['kp'], r['obs']]
            for lt in LT:
                t = r[lt]; row += [t['kind'], t['reason'], int(t['direct']), t['lo'], t['up'], t['react'], t['comp'], t['conv'], t['status']]
            wr.writerow(row)

    by = defaultdict(list)
    for r in recs:
        by[r['obj']].append(r)
    L = ['# N27-D PART A — what the limits are (saved verdicts; nothing re-solved)\n',
         'RAW = the per-jaw reaction at damage (raw_threshold); COUPLED = RAW + (kp / 2) x closure (threshold). "Direct" = '
         'computed by the solver for this grasp; "filled-in" = neighbor_median from the five nearest grasps. Code: tools/n27d/n27d.py; '
         'records: results/n27d/records.csv; choices: results/n27d/NOTES.md.\n',
         f'Records (one per distinct grasp): {len(recs)} (' + ', '.join(f'{o} {len(by[o])}' for o in ALL_OBJS) + '); episodes: ' +
         ', '.join(f'{o} {len(set((r["arm"], r["ep"]) for r in by[o]))}' for o in ALL_OBJS) + '.\n',
         'Left out, by reason:\n'] + [f'- {k}: {v}' for k, v in sorted(left.items())] + ['- none' if not left else '']

    L += ['', '## A1. Counts by kind and by direct / filled-in\n', '| object | limit | kind | direct | filled-in |', '|---|---|---|---|---|']
    for o in ALL_OBJS:
        for lt in LT:
            c = Counter((r[lt]['kind'], r[lt]['direct']) for r in by[o])
            for k in sorted(set(k for k, _ in c), key=str):
                L.append(f'| {o} | {lt} | {k} | {c[(k, True)]} | {c[(k, False)]} |')

    L += ['', '## A2. Lower ends of direct bracketed limits (N)\n',
          '| object | limit | n (episodes) | lowest | 5th pct | median | width median | width 90th pct |', '|---|---|---|---|---|---|---|---|']
    for o in ALL_OBJS:
        for lt in LT:
            T = [r for r in by[o] if target(r, lt)]
            if not T:
                L.append(f'| {o} | {lt} | 0 | – | – | – | – | – |'); continue
            lo = np.array([r[lt]['lo'] for r in T]); wd = np.array([r[lt]['up'] - r[lt]['lo'] for r in T])
            L.append(f'| {o} | {lt} | {len(T)} ({len(set((r["arm"], r["ep"]) for r in T))}) | {lo.min():.2f} | {np.percentile(lo, 5):.2f} | {np.median(lo):.2f} | {np.median(wd):.2f} | {np.percentile(wd, 90):.2f} |')

    L += ['', '## A3. COUPLED minus RAW, against 500 N/m x total compression at damage\n',
          'Grasps where both are direct bracketed. The lower ends are taken at the last undamaged state and the compression at the '
          'damage state, so (COUPLED − RAW) lower should sit a little below 500 x compression; the upper ends are both at the '
          'damage state and should agree exactly. 95 % intervals: bootstrap over episodes of the median difference.\n',
          '| object | n | median (C − R) lower, N | median 500 x compression, N | median of the two\'s difference [95 %] | median (C − R) upper − 500 x compression, N | force_convention values |',
          '|---|---|---|---|---|---|---|']
    for o in ALL_OBJS:
        T = [r for r in by[o] if target(r, 'RAW') and target(r, 'COUPLED') and r['RAW']['comp'] is not None]
        conv = sorted(set(str(r[lt]['conv']) for r in by[o] for lt in LT))
        if not T:
            L.append(f'| {o} | 0 | – | – | – | – | {", ".join(conv)} |'); continue
        dlo = np.array([r['COUPLED']['lo'] - r['RAW']['lo'] for r in T]); q = np.array([500 * r['RAW']['comp'] for r in T])
        dup = np.array([r['COUPLED']['up'] - r['RAW']['up'] for r in T])
        EP = np.array([f"{r['arm']}#{r['ep']}" for r in T]); dd = dlo - q
        L.append(f'| {o} | {len(T)} | {np.median(dlo):.4f} | {np.median(q):.4f} | {np.median(dd):+.4f} {ci(boot(lambda s: np.median(dd[s]), EP), 4)} | {np.median(dup - q):+.2e} | {", ".join(conv)} |')

    L += ['', '## A4. Direct bracketed limits by gripper setting (lower end, N)\n',
          'Difference = this setting\'s median minus the 20 N setting\'s median (bootstrap over episodes, each setting resampled on its own).\n',
          '| object | force limit N | gain kp N/m | RAW n | RAW median | RAW − 20 N [95 %] | COUPLED n | COUPLED median | COUPLED − 20 N [95 %] |',
          '|---|---|---|---|---|---|---|---|---|']
    for o in ALL_OBJS:
        sets = sorted(set((r['cap'], r['kp']) for r in by[o]), key=lambda x: (x[0] is None, x[0] or 0, x[1] or 0))
        for cap, kp in sets:
            cells = []
            for lt in LT:
                Y = np.array([r[lt]['lo'] for r in by[o] if r['cap'] == cap and r['kp'] == kp and target(r, lt)])
                Yref_r = [r for r in by[o] if r['cap'] == 20.0 and target(r, lt)]
                Ys_r = [r for r in by[o] if r['cap'] == cap and r['kp'] == kp and target(r, lt)]
                if len(Y) and Yref_r and cap != 20.0:
                    A = np.array([r[lt]['lo'] for r in Ys_r]); B = np.array([r[lt]['lo'] for r in Yref_r])
                    EA = np.array([f"{r['arm']}#{r['ep']}" for r in Ys_r]); EB = np.array([f"{r['arm']}#{r['ep']}" for r in Yref_r])
                    rng = np.random.default_rng(0); uA, uB = np.unique(EA), np.unique(EB)
                    iA = {e: np.where(EA == e)[0] for e in uA}; iB = {e: np.where(EB == e)[0] for e in uB}; v = []
                    for _ in range(NB):
                        sa = np.concatenate([iA[e] for e in rng.choice(uA, len(uA))]); sb = np.concatenate([iB[e] for e in rng.choice(uB, len(uB))])
                        v.append(np.median(A[sa]) - np.median(B[sb]))
                    dtxt = f'{np.median(A) - np.median(B):+.2f} {ci(np.percentile(v, [2.5, 97.5]))}'
                else:
                    dtxt = '–'
                cells += [str(len(Y)), fmt(float(np.median(Y))) if len(Y) else '–', dtxt]
            L.append(f'| {o} | {fmt(cap, 1) if cap is not None else "none"} | {fmt(kp, 0)} | ' + ' | '.join(cells) + ' |')

    L += ['', '## A5. Is a capped grasp saturated? Share with observed force >= 0.95 x force limit\n',
          '| object | force limit N | grasps | observed >= 0.95 x limit | share | median observed / limit |', '|---|---|---|---|---|---|']
    for o in ALL_OBJS:
        for cap in sorted(set(r['cap'] for r in by[o] if r['cap'] is not None)):
            R = [r for r in by[o] if r['cap'] == cap and r['obs'] is not None]
            x = np.array([r['obs'] / cap for r in R])
            L.append(f'| {o} | {cap:g} | {len(R)} | {(x >= 0.95).sum()} | {100 * (x >= 0.95).mean():.1f} % | {np.median(x):.3f} |')

    L += ['', '## A6. Saved verdicts per arm: RAW beside COUPLED (safe / damaged / unknown)\n',
          '| object | arm | grasps | RAW safe / damaged / unknown | COUPLED safe / damaged / unknown |', '|---|---|---|---|---|']
    for o in ALL_OBJS:
        for arm in sorted(set(r['arm'] for r in by[o])):
            R = [r for r in by[o] if r['arm'] == arm]
            cs = [Counter(r[lt]['status'] for r in R) for lt in LT]
            L.append(f'| {o} | {arm.replace("results/", "").replace("/assessment/", " ")} | {len(R)} | ' +
                     ' | '.join(f'{c["safe"]} / {c["damaged"]} / {c["unknown"]}' + (f' (+{sum(c.values()) - c["safe"] - c["damaged"] - c["unknown"]} other)' if sum(c.values()) - c["safe"] - c["damaged"] - c["unknown"] else '') for c in cs) + ' |')
    open(OUT + 'PARTA.md', 'w').write('\n'.join(L) + '\n')

    # ---- PART B
    L = ['# N27-D PART B — placement features\n',
         'Frame: the contact points\' asset_bbox_centered frame (the benchmark\'s fem_surface mesh, bbox-centred). Axis = the principal '
         'axis of largest spread of the mesh vertices, through the volume centroid. z = position along it (signed), r = distance from it, '
         'phi = angle between the two contacts around it (0–180°), w = distance between the contacts, line angle = angle between the '
         'line p1–p2 and the axis (0–90°). z1 <= z2 (r carried along), so the features ignore which finger is which and turns about the '
         'axis. GAP ONLY = w. Object-frame distance (N27-A PART 3) = pairing-independent distance between the two point pairs.\n']
    L += ['## Axes from the geometry\n', '| object | mesh vertices | axis (unit, asset frame) | axis through | spreads (sd, mm) | z range, mm | widest r 60–85 % of the way to the + tip / − tip, mm | which end |', '|---|---|---|---|---|---|---|---|']
    AX = {}
    for o in OBJS:
        ax = axis_of(o); AX[o] = ax
        e = ax['ends']
        which = (f'+z blunt, −z sharp' if e['+'] > e['-'] else f'−z blunt, +z sharp') if o == 'Egg' else 'no blunt/sharp ends defined (sign of axis arbitrary)'
        L.append(f'| {o} | {ax["nv"]} | ({", ".join(f"{x:+.4f}" for x in ax["a"])}) | ({", ".join(f"{1e3 * x:+.2f}" for x in ax["c"])}) mm | '
                 f'{"/".join(f"{1e3 * x:.1f}" for x in ax["sd"][::-1])} | {1e3 * ax["zmin"]:+.1f} to {1e3 * ax["zmax"]:+.1f} | {1e3 * e["+"]:.1f} / {1e3 * e["-"]:.1f} | {which} |')
    L += ['', '## Feature summaries (5th percentile / median / 95th percentile)\n', '| object | set | n | ' + ' | '.join(['z1 mm', 'z2 mm', 'r1 mm', 'r2 mm', 'phi °', 'w mm', 'line angle °']) + ' |', '|---|---|---|' + '---|' * 7]
    for o in OBJS:
        for nm, R in (('all records', by[o]), ('RAW direct bracketed', [r for r in by[o] if target(r, 'RAW')]), ('COUPLED direct bracketed', [r for r in by[o] if target(r, 'COUPLED')])):
            if not R:
                L.append(f'| {o} | {nm} | 0 |' + ' – |' * 7); continue
            X = features(R, AX[o])
            cells = []
            for f in FEATS:
                m = 1 if f in ('phi', 'lang') else 1e3
                p = np.percentile(X[f], [5, 50, 95]) * m
                cells.append('/'.join(f'{v:.1f}' for v in p))
            L.append(f'| {o} | {nm} | {len(R)} | ' + ' | '.join(cells) + ' |')
    L += ['', '## Object-frame distance between grasps (RAW direct bracketed; distinct-episode pairs, 5th / median / 95th percentile, mm)\n',
          '| object | pairs | object-frame distance | symmetric-feature distance (unit sd) | gap difference |w − w\'| mm |', '|---|---|---|---|---|']
    for o in OBJS:
        R = [r for r in by[o] if target(r, 'RAW')]
        if len(R) < 2:
            continue
        P = np.stack([r['p'] for r in R]); X = features(R, AX[o]); XM = np.stack([X[f] for f in FEATS], 1); sd = XM.std(0)
        E = np.array([f"{r['arm']}#{r['ep']}" for r in R]); iu = np.triu_indices(len(R), 1); ok = E[iu[0]] != E[iu[1]]
        a = dist_obj(P, P)[iu][ok] * 1e3; b = dist_sym(XM, XM, sd)[iu][ok]; c = dist_gap(X['w'], X['w'])[iu][ok] * 1e3
        L.append(f'| {o} | {ok.sum()} | ' + ' | '.join('/'.join(f'{v:.2f}' for v in np.percentile(x, [5, 50, 95])) for x in (a, b, c)) + ' |')
    open(OUT + 'PARTB.md', 'w').write('\n'.join(L) + '\n')
    return AX


# ------------------------------------------------------------------ PART C
def folds_for(R):
    eps = sorted(set((r['arm'], r['ep']) for r in R))
    rng = np.random.default_rng(0); order = rng.permutation(len(eps))
    fold_of = {eps[i]: j % 5 for j, i in enumerate(order)}
    return eps, fold_of


def status(r, lt, f):
    t = r[lt]; k = t['kind']
    if not t['direct']:
        return 'U'
    if k == 'bracketed':
        return 'S' if f < t['lo'] else ('D' if f >= t['up'] else 'U')
    if k == 'right_censored' and t['lo'] is not None:
        return 'S' if f <= t['lo'] else 'U'
    if k == 'left_censored' and t['up'] is not None:
        return 'D' if f >= t['up'] else 'U'
    return 'U'


def knn_pred(kind, Xtr, Ytr, Xte):
    """mean of the K nearest training targets; kind in obj/sym/gap; X are dicts with P, XM, w."""
    if kind == 'obj':
        D = dist_obj(Xte['P'], Xtr['P'])
    elif kind == 'sym':
        D = dist_sym(Xte['XM'], Xtr['XM'], Xtr['XM'].std(0))
    else:
        D = dist_gap(Xte['w'], Xtr['w'])
    nn = np.argsort(D, axis=1, kind='stable')[:, :K]
    return Ytr[nn].mean(1)


def sub(X, m):
    return dict(P=X['P'][m], XM=X['XM'][m], w=X['w'][m])


def part_c(recs, AX, egg_mg):
    by = defaultdict(list)
    for r in recs:
        by[r['obj']].append(r)
    L = ['# N27-D PART C — three questions (RAW decides; COUPLED beside it)\n',
         'Saved verdicts only. Five folds per object split by episode (the PART 3 procedure on this record table). k = 10. Bootstrap 95 % '
         'intervals: 10 000 resamples of episodes, seed 0, paired. Choices: results/n27d/NOTES.md. Code: tools/n27d/n27d.py.\n']
    RES = {}
    # ---- C1
    L += ['## C1. Near-identical contacts (Egg; distinct-episode pairs of direct bracketed limits)\n',
          '| limit | tolerance | near pairs | near: median / 90th pct |ΔY| N | random pairs | random: median / 90th pct |ΔY| N | near − random median [95 %] | near / random median |',
          '|---|---|---|---|---|---|---|---|']
    for lt in LT:
        R = [r for r in by['Egg'] if target(r, lt)]
        X = features(R, AX['Egg']); Y = np.array([r[lt]['lo'] for r in R])
        eps = sorted(set((r['arm'], r['ep']) for r in R)); eid = {e: i for i, e in enumerate(eps)}
        E = np.array([eid[(r['arm'], r['ep'])] for r in R])
        iu = np.triu_indices(len(R), 1); ok = E[iu[0]] != E[iu[1]]; I, J = iu[0][ok], iu[1][ok]
        dif = {f: np.abs(X[f][I] - X[f][J]) for f in FEATS}
        rng = np.random.default_rng(0); ri = rng.integers(0, len(R), 300000); rj = rng.integers(0, len(R), 300000)
        k = E[ri] != E[rj]; ri, rj = ri[k][:100000], rj[k][:100000]
        dR = np.abs(Y[ri] - Y[rj])
        for tol_mm, tol_deg in ((2, 10), (3, 15)):
            near = np.ones(len(I), bool)
            for f in ('z1', 'z2', 'r1', 'r2', 'w'):
                near &= dif[f] <= tol_mm * 1e-3
            near &= dif['phi'] <= tol_deg
            nI, nJ = I[near], J[near]; dN = np.abs(Y[nI] - Y[nJ])
            if len(dN) >= 30 or tol_mm == 3:
                break
        if len(dN) < 30:
            L.append(f'| {lt} | {tol_mm} mm, {tol_deg}° | {len(dN)} | too few | {len(dR)} | {np.median(dR):.3f} / {np.percentile(dR, 90):.3f} | – | – |')
            RES[('C1', lt)] = None; continue
        o1 = np.argsort(dN, kind='stable'); dN, nI, nJ = dN[o1], nI[o1], nJ[o1]
        o2 = np.argsort(dR, kind='stable'); dRs, sri, srj = dR[o2], ri[o2], rj[o2]
        rng2 = np.random.default_rng(0); v = []
        for _ in range(NB):
            m = np.bincount(rng2.choice(len(eps), len(eps)), minlength=len(eps)).astype(float)
            v.append(wmedian(dN, m[E[nI]] * m[E[nJ]]) - wmedian(dRs, m[E[sri]] * m[E[srj]]))
        v = np.asarray(v); v = v[np.isfinite(v)]
        RES[('C1', lt)] = np.median(dN) / np.median(dR)
        L.append(f'| {lt} | {tol_mm} mm, {tol_deg}° | {len(dN)} | {np.median(dN):.3f} / {np.percentile(dN, 90):.3f} | {len(dR)} | {np.median(dR):.3f} / {np.percentile(dR, 90):.3f} | '
                 f'{np.median(dN) - np.median(dR):+.3f} {ci(np.percentile(v, [2.5, 97.5]), 3)} | {RES[("C1", lt)]:.2f} |')

    # ---- C2
    L += ['', '## C2. Prediction: held-out mean absolute error, 10-NN mean vs the training median (N)\n',
          'cut = 1 − MAE(10-NN) / MAE(training median), paired bootstrap over episodes.\n',
          '| object | limit | targets (episodes) | MAE training median | object-frame: MAE, cut % [95 %] | symmetric: MAE, cut % [95 %] | GAP ONLY: MAE, cut % [95 %] |',
          '|---|---|---|---|---|---|---|']
    for o in OBJS:
        eps_all, fold_of = folds_for(by[o])
        for lt in LT:
            R = [r for r in by[o] if target(r, lt)]
            if len(R) < 2 * K:
                L.append(f'| {o} | {lt} | {len(R)} | too few | | | |'); continue
            Xf = features(R, AX[o]); X = dict(P=np.stack([r['p'] for r in R]), XM=np.stack([Xf[f] for f in FEATS], 1), w=Xf['w'])
            Y = np.array([r[lt]['lo'] for r in R]); Fd = np.array([fold_of[(r['arm'], r['ep'])] for r in R])
            EP = np.array([eps_all.index((r['arm'], r['ep'])) for r in R])
            pr = {k: np.zeros(len(R)) for k in ('med', 'obj', 'sym', 'gap')}
            for k in range(5):
                te, tr = Fd == k, Fd != k
                if not te.any():
                    continue
                pr['med'][te] = np.median(Y[tr])
                for kind in ('obj', 'sym', 'gap'):
                    pr[kind][te] = knn_pred(kind, sub(X, tr), Y[tr], sub(X, te))
            mm = np.abs(pr['med'] - Y).mean(); cells = []
            for kind in ('obj', 'sym', 'gap'):
                e = np.abs(pr[kind] - Y); cut = 1 - e.mean() / mm
                c = boot(lambda s: 1 - e[s].mean() / np.abs(pr['med'][s] - Y[s]).mean(), EP)
                cells.append(f'{e.mean():.3f}, {100 * cut:+.1f} {ci(c, 1, True)}')
                RES[('C2', o, lt, kind)] = cut
            L.append(f'| {o} | {lt} | {len(R)} ({len(set(EP))}) | {mm:.3f} | ' + ' | '.join(cells) + ' |')

    # ---- C3
    L += ['', '## C3. What a placement rule could add\n',
          'Status at target force f (every record, censored included): SAFE if f is below the lower end of a direct bracketed limit or at '
          'or below the force a censored direct solve reached undamaged; DAMAGING if f is at or above the upper end; UNRESOLVED otherwise '
          '(filled-in and path-dependent records are UNRESOLVED).\n',
          '### Status shares (all records)\n', '| object | limit | f N | n | SAFE | DAMAGING | UNRESOLVED |', '|---|---|---|---|---|---|---|']
    for o in OBJS:
        for lt in LT:
            for f in F_[o]:
                c = Counter(status(r, lt, f) for r in by[o]); n = len(by[o])
                L.append(f'| {o} | {lt} | {f:.1f} | {n} | {100 * c["S"] / n:.1f} % | {100 * c["D"] / n:.1f} % | {100 * c["U"] / n:.1f} % |')
    L += ['', '### Rules on held-out grasps (pooled over the five folds)\n',
          'permitted = share of held-out grasps permitted; DAM / UNRES = share of the permitted that are DAMAGING / UNRESOLVED. '
          'Margins m chosen per fold (listed). Δ vs FIXED = permitted share minus FIXED\'s, paired bootstrap over episodes. '
          'Egg mass multiple = f / (m g), m g = ' + f'{egg_mg:.4f} N (arithmetic, not a measurement).\n',
          '| object | limit | f N | egg mass multiple | rule | permitted | DAM among permitted | UNRES among permitted | Δ permitted vs FIXED [95 %] | m per fold |',
          '|---|---|---|---|---|---|---|---|---|---|']
    MARGINS = np.round(np.arange(0, 2.0001, 0.1), 1)
    for o in OBJS:
        R = by[o]
        eps_all, fold_of = folds_for(R)
        Xf = features(R, AX[o]); X = dict(P=np.stack([r['p'] for r in R]), XM=np.stack([Xf[f] for f in FEATS], 1), w=Xf['w'])
        Fd = np.array([fold_of[(r['arm'], r['ep'])] for r in R]); EP = np.array([eps_all.index((r['arm'], r['ep'])) for r in R])
        for lt in LT:
            isT = np.array([target(r, lt) for r in R]); Y = np.array([r[lt]['lo'] if target(r, lt) else np.nan for r in R])
            # predictors per fold: fit set = training minus held-aside episodes
            fitp = {}
            for k in range(5):
                tr_eps = sorted(set(EP[Fd != k])); rng = np.random.default_rng(100 + k)
                ha = set(rng.choice(tr_eps, math.ceil(0.2 * len(tr_eps)), replace=False).tolist())
                inH = np.isin(EP, list(ha)) & (Fd != k); fit = (Fd != k) & ~inH & isT
                for kind in ('sym', 'gap'):
                    if fit.sum() < K:
                        fitp[(k, kind)] = None; continue
                    pred = np.full(len(R), np.nan); m = inH | (Fd == k)
                    pred[m] = knn_pred(kind, sub(X, fit), Y[fit], sub(X, m))
                    fitp[(k, kind)] = (pred, inH)
            for f in F_[o]:
                St = np.array([status(r, lt, f) for r in R])
                perm = {}; mlog = {}
                p = np.zeros(len(R), bool); ml = []
                for k in range(5):
                    tr = Fd != k; res = tr & (St != 'U')
                    ok = res.any() and (St[res] == 'D').mean() <= 0.05
                    p[Fd == k] = ok; ml.append('all' if ok else 'none')
                perm['FIXED'] = p; mlog['FIXED'] = ml
                for rule, kind in (('PLACE', 'sym'), ('GAP', 'gap')):
                    p = np.zeros(len(R), bool); ml = []
                    for k in range(5):
                        fp = fitp[(k, kind)]
                        if fp is None:
                            ml.append('none'); continue
                        pred, inH = fp; mch = None
                        for mg in MARGINS:
                            q = inH & (pred - mg >= f)
                            if q.any() and (St[q] == 'D').mean() <= 0.05:
                                mch = mg; break
                        if mch is None:
                            ml.append('none'); continue
                        te = Fd == k; p[te] = pred[te] - mch >= f; ml.append(f'{mch:.1f}')
                    perm[rule] = p; mlog[rule] = ml
                perm['ORACLE'] = St == 'S'; mlog['ORACLE'] = ['–'] * 5
                mult = f'{f / egg_mg:.2f}' if o == 'Egg' else '–'
                for rule in ('FIXED', 'PLACE', 'GAP', 'ORACLE'):
                    p = perm[rule]; n = p.sum()
                    dam = (St[p] == 'D').mean() if n else float('nan'); unr = (St[p] == 'U').mean() if n else float('nan')
                    if rule != 'FIXED':
                        pf = perm['FIXED']
                        d = p.mean() - pf.mean(); c = boot(lambda s: p[s].mean() - pf[s].mean(), EP)
                        dtxt = f'{100 * d:+.1f} {ci(c, 1, True)}'
                    else:
                        dtxt = '–'
                    RES[('C3', o, lt, f, rule)] = (p.mean(), dam, (Fd >= 0).sum())
                    L.append(f'| {o} | {lt} | {f:.1f} | {mult} | {rule} | {100 * p.mean():.1f} % ({n} of {len(R)}) | {fmt(100 * dam, 1)} % | {fmt(100 * unr, 1)} % | {dtxt} | {" ".join(mlog[rule])} |')
            print(f'C3 {o} {lt} done {time.time() - T0:.0f} s', flush=True)

    # ---- readings
    L += ['', '## Readings (registered in results/n27d/NOTES.md before Part C was computed)\n']
    r1 = RES.get(('C1', 'RAW'))
    L.append(f'- **D-1** (Egg, RAW: near-pair median |ΔY| <= half the random-pair median): ' +
             (f'ratio {r1:.2f} → **{"HELD" if r1 <= 0.5 else "NOT HELD"}**' if r1 is not None else 'too few pairs → **NOT HELD** (recorded as a miss)'))
    c2 = RES.get(('C2', 'Egg', 'RAW', 'sym'))
    L.append(f'- **D-2** (Egg, RAW: symmetric features cut held-out MAE by >= 20 %): ' +
             (f'cut {100 * c2:+.1f} % → **{"HELD" if c2 >= 0.20 else "NOT HELD"}**' if c2 is not None else 'too few → **NOT HELD**'))
    for tag, rule in (('D-3', 'PLACE'), ('D-4', 'GAP')):
        hits = []
        for f in F_['Egg']:
            fx = RES[('C3', 'Egg', 'RAW', f, 'FIXED')]; pl = RES[('C3', 'Egg', 'RAW', f, rule)]
            if fx[0] == 0 and pl[0] >= 0.20 and pl[1] <= 0.075:
                hits.append(f)
        detail = '; '.join(f'f {f:.1f}: FIXED {100 * RES[("C3", "Egg", "RAW", f, "FIXED")][0]:.0f} %, {rule} {100 * RES[("C3", "Egg", "RAW", f, rule)][0]:.1f} % permitted, '
                           f'{fmt(100 * RES[("C3", "Egg", "RAW", f, rule)][1], 1)} % DAM' for f in F_['Egg'])
        L.append(f'- **{tag}** (Egg, RAW: at some f where FIXED permits nothing, {rule} permits >= 20 % with <= 7.5 % DAMAGING): {detail} → '
                 f'**{"HELD at f = " + ", ".join(f"{x:.1f}" for x in hits) if hits else "NOT HELD"}**')
    open(OUT + 'PARTC.md', 'w').write('\n'.join(L) + '\n')


def egg_weight():
    V, Fc = obj_vertices(MPB + 'ManiPhysicsBench/runtime/libero_assets/chicken-egg/part000.obj')
    return 1030 * volume(V, Fc) * 9.81


if __name__ == '__main__':
    stage = sys.argv[1]
    recs, left = load_records()
    print(f'records {len(recs)} in {time.time() - T0:.0f} s', flush=True)
    if stage == 'AB':
        part_ab(recs, left)
    elif stage == 'C':
        AX = {o: axis_of(o) for o in OBJS}
        part_c(recs, AX, egg_weight())
    print(f'done {stage} in {time.time() - T0:.0f} s', flush=True)
