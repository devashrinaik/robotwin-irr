"""N27-A Part 2 tables (read only) -> results/n27a/PART2.md. Episodes from /hdd_10tb/devashri/mpb_n27a/<I|II>/w0.jsonl.
A seed is COMPLETE when W is done and, if W had a failed first lift, S and R are done too; only complete seeds are used.
Definitions (FLAG, fixed before any block episode was read):
  success = the task's own success within 600 steps.
  test lift held = S/R's 10 mm test lift passed LAD4's hold test (wrapper senses).
  came up (recorder) = during S/R's test lift the recorder's object z (traj obj_p) rose >= 5 mm (half the lift).
  lifted then lost = after t* the recorder's object z rose >= 20 mm above its z at t*, later fell back to <= 5 mm above it,
                     and the episode did not succeed.
  highest sustained squeeze = max over control steps after t* of min over two consecutive steps (100 ms) of
                     min(pad_any L, R) (sense logs); also the per-step peak of min(L, R).
  best response (agreement) = a rule's choice agrees when its arm's success equals max(success S, success R).
  R3 = exhaustive depth <= 2 tree on c1-c6 (thresholds at midpoints; c5 NaN -> +inf), leaves choose the arm with more
       training successes (tie -> S), chosen to maximise training successes on EVEN seeds (fewest splits on ties), judged on ODD.
Bootstrap: 10 000 resamples of episodes (paired), numpy seed 0. usage: envs/libero/bin/python -I tools/n27a/table2.py"""
import json, math
from pathlib import Path
import numpy as np
H = Path('/hdd_10tb/devashri/mpb_n27a')
B = {'I': dict(cap=2.0, nxt=3.0, masses={1.0: range(100), 4.0: range(50)}), 'II': dict(cap=3.0, nxt=4.0, masses={1.0: range(100)})}
EGG_MIN = 3.13


def load(block):
    out = {}
    f = H / block / 'w0.jsonl'
    if f.exists():
        for l in open(f, errors='replace'):
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode':
                out[(r['arm'], r['mass_scale'], r['seed'])] = r
    return out


def extra(block, k, arm, seed, fl, resp):
    d = H / block / f'x{k:g}' / arm
    o = {}
    try:
        x = np.load(d / 'sense' / f'x_seed{seed:03d}.npz')
        m = x['t'] > fl['t_star']; mn = np.minimum(x['aL'], x['aR'])[m]
        o['sq_sus'] = float(np.max(np.minimum(mn[:-1], mn[1:]))) if len(mn) > 1 else float('nan')
        o['sq_peak'] = float(mn.max()) if len(mn) else float('nan')
        t = np.load(d / 'traj' / f'env01_ep{seed:04d}_traj.npz')
        z = t['obj_p'][:, 2]; cs = t['control_step']
        z0 = z[min(fl['row_star'], len(z) - 1)]; after = z[fl['row_star']:] - z0
        up = np.where(after >= 0.020)[0]
        o['lifted_lost'] = bool(len(up) and (after[up[0]:] <= 0.005).any())
        if resp and resp.get('t_test_end') is not None:
            w = (cs >= resp['t_test_end'] - 26) & (cs < resp['t_test_end'])
            o['came_up'] = bool(w.any() and (z[w].max() - z[w][0]) >= 0.005)
    except FileNotFoundError:
        pass
    return o


def boot(v, n=10000):
    v = np.asarray(v, float)
    if len(v) == 0:
        return (float('nan'),) * 2
    rng = np.random.default_rng(0)
    m = v[rng.integers(0, len(v), (n, len(v)))].mean(1)
    return tuple(np.percentile(m, [2.5, 97.5]))


def fmt(v):
    v = np.asarray(v, float)
    if len(v) == 0:
        return '–'
    lo, hi = boot(v); return f'{v.mean():+.3f} [{lo:+.3f}, {hi:+.3f}]'


rows, missing, nep = [], [], {}
for blk, bd in B.items():
    E = load(blk)
    for k, seeds in bd['masses'].items():
        nc = 0
        for s in seeds:
            w = E.get(('W', k, s))
            if not w:
                missing.append(f'{blk} x{k:g} seed {s}: W not run'); continue
            fl = w['fl']
            if not fl.get('failed'):
                nc += 1; rows.append(dict(blk=blk, k=k, seed=s, failed=False, judged=fl.get('state') == 'judged', W=w['success'])); continue
            S, R = E.get(('S', k, s)), E.get(('R', k, s))
            if not (S and R):
                missing.append(f'{blk} x{k:g} seed {s}: failed first lift, ' + ' and '.join(a for a, x in (('S', S), ('R', R)) if not x) + ' not run'); continue
            nc += 1
            p0 = fl.get('pads0')
            npad = (sum(1 for x in p0 if x > 0) if p0 is not None else (2 if fl['c1'] else None))
            c = dict(c1=fl['c1'], c2=fl['c2'], c3=fl['c3'], c4=fl['c4'], c5=fl['c5'] if fl['c5'] is not None and math.isfinite(fl['c5']) else math.inf, c6=fl['c6'])
            r = dict(blk=blk, k=k, seed=s, failed=True, judged=True, npad=npad, W=w['success'], S=S['success'], R=R['success'], **c,
                     steps=dict(W=w['steps'], S=S['steps'], R=R['steps']),
                     test=dict(S=(S['response'] or {}).get('test_held'), R=(R['response'] or {}).get('test_held')))
            for a, ep in (('W', w), ('S', S), ('R', R)):
                r['x' + a] = extra(blk, k, a, s, fl, ep.get('response'))
            rows.append(r)
        nep[(blk, k)] = nc
F = [r for r in rows if r['failed']]


def r1(r): return 'R' if r['c1'] else 'S'
def r2(r): return 'R' if (r['c1'] and r['c2'] and r['c3'] >= 0.8 and r['c4']) else 'S'


FEAT = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6']


def fit_tree(T):
    def leaf(idx):
        s = sum(T[i]['S'] for i in idx); rr = sum(T[i]['R'] for i in idx)
        return ('leaf', 'R' if rr > s else 'S'), max(s, rr)

    def best_split(idx, depth):
        node, sc = leaf(idx); best = (sc, 0, node)
        if depth == 0 or len(idx) < 2:
            return best
        for f in FEAT:
            vals = sorted(set(float(T[i][f]) for i in idx))
            for a, b in zip(vals[:-1], vals[1:]):
                th = (a + b) / 2 if math.isfinite(b) else a + 1.0
                L = [i for i in idx if float(T[i][f]) <= th]; Rr = [i for i in idx if float(T[i][f]) > th]
                sl, nl, tl = best_split(L, depth - 1); sr, nr, tr = best_split(Rr, depth - 1)
                cand = (sl + sr, 1 + nl + nr, ('split', f, th, tl, tr))
                if cand[0] > best[0] or (cand[0] == best[0] and cand[1] < best[1]):
                    best = cand
        return best
    return best_split(list(range(len(T))), 2)[2] if T else ('leaf', 'S')


def apply(tree, r):
    while tree[0] == 'split':
        tree = tree[3] if float(r[tree[1]]) <= tree[2] else tree[4]
    return tree[1]


def show(tree):
    if tree[0] == 'leaf':
        return tree[1]
    return f'({tree[1]} ≤ {tree[2]:.4g} ? {show(tree[3])} : {show(tree[4])})'


TREE = fit_tree([r for r in F if r['seed'] % 2 == 0])
RULES = {'R0': lambda r: 'S', 'R1': r1, 'R2': r2, 'R3': lambda r: apply(TREE, r)}

L = ['# N27-A PART 2 — what should follow a failed first lift? W (nothing) / S (re-grasp, same cap) / R (re-grasp, next level)\n',
     'Egg, OFF arm (offset (−20, 0) mm), forks = F2 forkpoints. Block I cap 2 N → next 3 N (x 1 seeds 0–99, x 4 seeds 0–49, '
     'alternated); Block II cap 3 N → next 4 N (x 1 seeds 0–99). Code tools/n27a/n27a_runner.py; data /hdd_10tb/devashri/mpb_n27a. '
     'Checks: results/n27a/NOTES.md. Differences paired by seed, bootstrap 95 % (10 000, seed 0).\n',
     '## Failed first lifts\n', '| block | mass | complete seeds | no first lift reached | failed first lift | none / one pad / both pads at rise start | W success (all complete seeds) |',
     '|---|---|---|---|---|---|---|']
for (blk, k), n in nep.items():
    A = [r for r in rows if r['blk'] == blk and r['k'] == k]; f = [r for r in A if r['failed']]
    sp = [sum(1 for r in f if r['npad'] == j) for j in (0, 1, 2)]
    L.append(f"| {blk} | x{k:g} | {n} of {len(B[blk]['masses'][k])} | {sum(1 for r in A if not r['judged'])} | {len(f)} | "
             f"{sp[0]} / {sp[1]} / {sp[2]}" + (f" (unknown {sum(1 for r in f if r['npad'] is None)})" if any(r['npad'] is None for r in f) else '') +
             f" | {sum(r['W'] for r in A)} of {len(A)} |")
L += ['', '## Success after a failed first lift (episodes with a failed first lift)\n',
      '| block | mass | n | W | S | R | S − W | R − W | R − S | S and R both / only S / only R / neither | test lift held S, R | came up (recorder) S, R | lifted then lost W, S, R | steps used W, S, R (mean) |',
      '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
GROUPS = [(blk, k) for (blk, k) in nep] + [('all', None)]
for blk, k in GROUPS:
    f = F if blk == 'all' else [r for r in F if r['blk'] == blk and r['k'] == k]
    if not f:
        L.append(f"| {blk} | {'x%g' % k if k else 'pooled'} | 0 | | | | | | | | | | | |"); continue
    w, s, rr = (np.array([r[a] for r in f], float) for a in 'WSR')
    cc = [sum(1 for r in f if r['S'] and r['R']), sum(1 for r in f if r['S'] and not r['R']), sum(1 for r in f if r['R'] and not r['S']), sum(1 for r in f if not r['S'] and not r['R'])]
    th = [sum(1 for r in f if r['test'][a]) for a in 'SR']
    cu = [sum(1 for r in f if r['x' + a].get('came_up')) for a in 'SR']
    ll = [sum(1 for r in f if r['x' + a].get('lifted_lost')) for a in 'WSR']
    st = [np.mean([r['steps'][a] for r in f]) for a in 'WSR']
    L.append(f"| {blk} | {'x%g' % k if k else 'pooled'} | {len(f)} | {int(w.sum())} | {int(s.sum())} | {int(rr.sum())} | {fmt(s - w)} | {fmt(rr - w)} | {fmt(rr - s)} | "
             f"{' / '.join(map(str, cc))} | {th[0]}, {th[1]} | {cu[0]}, {cu[1]} | {ll[0]}, {ll[1]}, {ll[2]} | {st[0]:.0f}, {st[1]:.0f}, {st[2]:.0f} |")
L += ['', '## Rules: choices and the success of the chosen response\n', f'R3 tree (fitted on even seeds, {sum(1 for r in F if r["seed"] % 2 == 0)} failed lifts): `{show(TREE)}`\n',
      '| rule | chose R (all) | success of choice (all) | held-out (odd seeds): n | chose R | success of choice | agreement with best response |', '|---|---|---|---|---|---|---|']
odd = [r for r in F if r['seed'] % 2 == 1]
for nm, fn in RULES.items():
    ch = [fn(r) for r in F]; sc = [r[c] for r, c in zip(F, ch)]
    cho = [fn(r) for r in odd]; sco = [r[c] for r, c in zip(odd, cho)]; ag = [r[c] == max(r['S'], r['R']) for r, c in zip(odd, cho)]
    L.append(f"| {nm} | {ch.count('R')} of {len(F)} | {sum(sc)} of {len(F)} | {len(odd)} | {cho.count('R')} | {sum(sco)} | "
             f"{sum(ag)} of {len(odd)}" + (f" ({100 * np.mean(ag):.0f} %)" if odd else '') + ' |')
L += ['', '## Squeeze above the egg\'s lowest damage limit (3.13 N) — Block II x 1\n']
f2 = [r for r in F if r['blk'] == 'II']
for a in 'WSR':
    v = [r['x' + a].get('sq_sus', float('nan')) for r in f2]; p = [r['x' + a].get('sq_peak', float('nan')) for r in f2]
    L.append(f"- {a}: highest sustained (100 ms) two-pad squeeze above 3.13 N in {sum(1 for x in v if x > EGG_MIN)} of {len(f2)} episodes "
             f"(per-step peak of min(L, R) above 3.13 N: {sum(1 for x in p if x > EGG_MIN)}); median highest sustained {np.nanmedian(v) if v else float('nan'):.2f} N")


def reading(name, v, thr, cond, extra=''):
    v = np.asarray(v, float)
    if len(v) == 0:
        return f'- **{name}**: no cases → NOT HELD (miss)'
    lo, hi = boot(v); m = v.mean()
    return f'- **{name}**: {m:+.3f} [{lo:+.3f}, {hi:+.3f}] (n = {len(v)}){extra} → **{"HELD" if cond(m) else "NOT HELD"}**'


L += ['', '## Readings (registered in NOTES.md before any run)\n']
a0 = [r for r in F if r['k'] == 1.0]
L.append(reading('A-0 (x 1 failed lifts, both blocks: S − W ≥ +0.10)', [r['S'] - r['W'] for r in a0], 0.10, lambda m: m >= 0.10))
dis = [r for r in F if r1(r) != r2(r)]
if len(dis) < 20:
    L.append(f'- **A-1** (R2 choice − R1 choice ≥ +0.15 where they differ): {len(dis)} cases → **too few to judge**' +
             (f' (descriptive: {np.mean([r[r2(r)] - r[r1(r)] for r in dis]):+.3f})' if dis else ''))
else:
    L.append(reading('A-1 (R2 choice − R1 choice ≥ +0.15 where they differ)', [r[r2(r)] - r[r1(r)] for r in dis], 0.15, lambda m: m >= 0.15))
sr = [r for r in F if r2(r) == 'R']; ss = [r for r in F if r2(r) == 'S']
L.append(reading('A-2 (where R2 says R: R − S ≥ +0.15)', [r['R'] - r['S'] for r in sr], 0.15, lambda m: m >= 0.15))
L.append(reading('A-3 (where R2 says S: S − R ≥ −0.05)', [r['S'] - r['R'] for r in ss], -0.05, lambda m: m >= -0.05))
L += ['', 'Per block and mass (descriptive):\n']
for blk, k in nep:
    f = [r for r in F if r['blk'] == blk and r['k'] == k]
    d1 = [r for r in f if r1(r) != r2(r)]
    L.append(f"- {blk} x{k:g}: A-1 cases {len(d1)} ({fmt([r[r2(r)] - r[r1(r)] for r in d1])}); R2 says R {sum(1 for r in f if r2(r) == 'R')} "
             f"(R − S {fmt([r['R'] - r['S'] for r in f if r2(r) == 'R'])}); R2 says S {sum(1 for r in f if r2(r) == 'S')} (S − R {fmt([r['S'] - r['R'] for r in f if r2(r) == 'S'])})")
import re as _re, itertools as _it
_g = {}
for m in missing:
    a, sd, why = _re.match(r'(\S+ x\S+) seed (\d+): (.*)', m).groups(); _g.setdefault((a, why), []).append(int(sd))
def _rng(v):
    out = []
    for _, g in _it.groupby(enumerate(sorted(v)), lambda x: x[1] - x[0]):
        g = [x[1] for x in g]; out.append(f'{g[0]}' if len(g) == 1 else f'{g[0]}–{g[-1]}')
    return ', '.join(out)
L += ['', '## Missing (not run within the caps or not complete)\n'] + ([f'- {a}: {why}: seeds {_rng(v)} ({len(v)})' for (a, why), v in _g.items()] or ['- none'])
Path('/ssd_4TB/devashri/mpb/results/n27a/PART2.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
