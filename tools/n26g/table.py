"""N26-G tables (CPU, read only) -> results/n26g/PART<cell>.md for every cell with data (ID, A..E) and
results/n26g/episodes.csv. Run data from /hdd_10tb/devashri/mpb_n26g; saved arms from results/. Uses tools/n26d/tabd.py
(unchanged) for census / outcome / squeeze / paired bootstrap (10 000 resamples, seed 0). Readings K-1..K-6 as registered
in results/n26g/NOTES.md (recomputed from everything present each time; incomplete cells are marked)."""
import io, json, math, os, subprocess, sys
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26d'))
import tabd  # noqa: E402  (unchanged)
from tabd import rows, census, outcomes, paired, med  # noqa: E402
H = Path(os.environ.get('N26G_TEST_H', '/hdd_10tb/devashri/mpb_n26g'))                 # test override (CPU check of this script only)
OUTD = Path(os.environ.get('N26G_TEST_OUT', str(MPB / 'results/n26g')))
G = 9.81
S50, S100, SW = list(range(50)), list(range(100)), list(range(10, 50))
PY = str(MPB / 'envs/libero/bin/python')
CELLS = {'A': [('A_Strawberry', 'Strawberry', S50, ['LAD4'], 1)], 'B': [('B_Egg_m4', 'Egg', S50, ['LAD4', 'OFF2', 'OFF3', 'OFF20'], 4)],
         'C': [('C_Egg_m6', 'Egg', S50, ['LAD4', 'OFF2'], 6)], 'D': [('D_Egg_m1', 'Egg', S100, ['LAD4'], 1)],
         'E': [('E_Potato', 'Potato', S50, ['LAD4'], 1), ('E_CherryTomatoW30L40', 'CherryTomatoW30L40', S50, ['LAD4'], 1),
               ('E_Walnut', 'Walnut', SW, ['LAD4'], 1)]}
# saved arms: (label, arm, arm dir, jsonl dir, identity-check key)
SAVED = {
    'A_Strawberry': [('LAD2 (saved)', 'LAD2', 'results/n26d/p2_Strawberry', 'LAD2'), ('OFF3 (saved)', 'OFF3', 'results/n26c/p1_Strawberry', 'OFF3')],
    'B_Egg_m4': [],
    'C_Egg_m6': [('OFF3 (saved)', 'OFF3', 'results/n26d/p1_Egg_m6', 'OFF3'), ('OFF20 (saved)', 'OFF20', 'results/n26d/p1_Egg_m6', 'OFF20'),
                 ('LAD2 (saved)', 'LAD2', 'results/n26d/p1_Egg_m6', 'LAD2')],
    'D_Egg_m1': [('OFF3 (saved)', 'OFF3', 'results/t25d/p1_Egg', 'OFF3'), ('LAD2 (saved)', 'LAD2', 'results/n26c/p2_Egg', 'LAD2'),
                 ('OFF2 (saved, block C)', 'OFF2', 'results/n26f/p5_C3_Egg', 'OFF2')],
    'E_Potato': [('LAD2 (saved)', 'LAD2', 'results/n26c/p2_Potato', 'LAD2'), ('OFF3 (saved)', 'OFF3', 'results/t25d/p1_Potato', 'OFF3'),
                 ('OFF2 (saved, block C)', 'OFF2', 'results/n26f/p5_C3_Potato', 'OFF2')],
    'E_CherryTomatoW30L40': [('LAD2 (saved)', 'LAD2', 'results/n26c/p2_CherryTomatoW30L40', 'LAD2'),
                             ('OFF3 (saved)', 'OFF3', 'results/t25d/p1_CherryTomatoW30L40', 'OFF3'),
                             ('OFF2 (saved, block C)', 'OFF2', 'results/n26f/p5_C3_CherryTomatoW30L40', 'OFF2')],
    'E_Walnut': [('LAD2 (saved)', 'LAD2', 'results/n26c/p2_Walnut', 'LAD2'), ('OFF3 (saved)', 'OFF3', 'results/t25d/p1_Walnut', 'OFF3')]}
IDCHK = [('OFF3', 'ID_Egg_m1', 'results/t25d/p1_Egg'), ('LAD2', 'ID_Egg_m1', 'results/n26c/p2_Egg'),
         ('OFF2', 'ID_Egg_m1', 'results/n26f/p5_C3_Egg'), ('OFF20', 'ID_Egg_m6', 'results/n26d/p1_Egg_m6')]


def recs(stage, arm):
    return tabd.recs(H / stage, arm)


def complete(cell):
    return (H / 'claims' / cell / 'COMPLETE').exists()


def identity():
    """{arm: (passed, text)} from tools/m25c/same.py on seeds 0-4."""
    out = {}
    for arm, st, sv in IDCHK:
        a, b = MPB / sv / arm, H / st / arm
        R = recs(st, arm)
        if not all(s in R for s in range(5)):
            out[arm] = (False, f'not run yet ({len(R)} of 5 episodes in {st})'); continue
        if not all((a / 'traj' / f'env01_ep{s:04d}_traj.npz').exists() for s in range(5)):
            out[arm] = (False, f'saved run {sv}/{arm} has not got seeds 0–4 (yet)'); continue
        q = subprocess.run([PY, '-I', str(MPB / 'tools/m25c/same.py'), str(a), str(b), '0,1,2,3,4', str(H / f'ID_same_{arm}.csv')],
                           capture_output=True, text=True)
        out[arm] = (q.returncode == 0, q.stdout.strip().replace('\n', '; ')[:600])
    return out


def peak100(traj, fork_t):
    z = np.load(traj); cs = z['control_step']
    w = np.flatnonzero(cs - 1 == fork_t) if fork_t is not None else []
    a = int(w[0]) if len(w) else 0
    L, R = z['contact_f_L'][a:], z['contact_f_R'][a:]
    c = np.flatnonzero((L > 0) | (R > 0))
    if not len(c):
        return None
    i = int(c[0])
    return float(max(L[i:i + 50].max(), R[i:i + 50].max()))


def lad4_extra(stage, seeds):
    """per-episode LAD4 fields + lifts + K-2 checks."""
    R = recs(stage, 'LAD4'); d = H / stage / 'LAD4'
    E, lifts = {}, []
    for s in seeds:
        if s not in R or not (d / 'traj' / f'env01_ep{s:04d}_traj.npz').exists():
            continue
        r = R[s]; L = r['ladder']; T = r['tests']
        z = np.load(d / 'traj' / f'env01_ep{s:04d}_traj.npz')
        held = [a for a in L['attempts'] if a.get('result') == 'held']
        e = dict(seed=s, success=r['success'], declined=bool(r['refused']), level=held[0]['level'] if held else None,
                 carry=L['margin'], tests=len(T), closes=L.get('closes'), attempts=len(L['attempts']), wrapper_steps=L['wrapper_steps'],
                 cut600=bool(r.get('cut_by_600_in_wrapper')), declined_why=L.get('declined_why'),
                 peak100=peak100(d / 'traj' / f'env01_ep{s:04d}_traj.npz', r.get('fork_t')),
                 mass=r.get('mass_kg_run'))
        # lifts (K-1) and weight after holds
        X = np.load(d / 'sense' / f'x_seed{s:03d}.npz') if (d / 'sense' / f'x_seed{s:03d}.npz').exists() else None
        zz = z['obj_p'][:, 2]
        for x in T:
            ls = x['t'] + x['settle_steps']; le = ls + 25
            r0, r1 = 25 * ls - 1, 25 * le + 24
            if r1 >= len(zz):
                continue
            rise = (zz[r1] - zz[r0]) * 1e3
            both = bool(z['contact_f_L'][r1] > 0 and z['contact_f_R'][r1] > 0)
            li = dict(stage=stage, seed=s, level=x['level'], holds=bool(x['holds']), holds_lad2=bool(x['holds_lad2']),
                      rise_mm=float(rise), came_up=bool(rise >= 7 and both), shift_mm=x['shift_mm'])
            if X is not None and x['holds']:
                ti = {int(t): i for i, t in enumerate(X['t'])}
                if (ls - 1) in ti and (le + 4) in ti:
                    wz = lambda i: float((X['wR'][i].reshape(3, 3) @ X['wf'][i])[2])
                    dF = wz(ti[le + 4]) - wz(ti[ls - 1])
                    li.update(d_wrist_Fz_N=dF, est_mass_kg=abs(dF) / G, true_mass_kg=r.get('mass_kg_run'))
            lifts.append(li)
        # K-2
        sub = np.load(d / 'sub' / f'c_seed{s:03d}.npz'); tp = np.load(d / 'tp' / f'tp_seed{s:03d}.npz')
        J = json.loads((d / 'tp' / f'tp_seed{s:03d}.json').read_text())
        t1 = J['ladder'].get('first_close_cmd_t')
        k2 = dict(n_sub=0, above_ceiling=0, stock=0, off_schedule=0, pre_contact_3N=0, windows=0, windows_over=0,
                  windows_lower=0, windows_lower_over=0, worst_ratio=None)
        if t1 is not None:
            k = tp['t'] >= t1
            c1, c2 = tp['cap1'][k], tp['cap2'][k]
            k2.update(n_sub=int(k.sum()), above_ceiling=int(((c1 > 4 + 1e-9) | (c2 > 4 + 1e-9)).sum()),
                      stock=int(((c1 >= 19.99) | (c2 >= 19.99)).sum()),
                      off_schedule=int((np.abs(c1 - tp['target'][k]) > 1e-9).sum() + (np.abs(c2 - tp['target'][k]) > 1e-9).sum()))
            ev = J['cap_events']
            for a in J['ladder']['attempts']:
                for cl in a.get('closes', []):
                    ts, te = cl['t_end'] - cl['steps'], cl['t_end']
                    fc = [x['row'] for x in ev if x['kind'] == 'first_contact' and ts <= x['t'] < te]
                    kk = (tp['t'] >= ts) & (tp['t'] < te) & (tp['row'] < (fc[0] if fc else 10**12)) & (tp['cap1'] > 1.5 + 1e-9)
                    if J['ladder']['margin'] is None or ts < (J['ladder']['t_end'] or 10**9):
                        k2['pre_contact_3N'] += int(kk.sum())
            n = len(z['contact_f_L'])
            cap = np.full(n, np.nan)
            ra = sub['row_after'] - 1; ok = (ra >= 0) & (ra < n)
            cap[ra[ok]] = np.maximum(sub['cap1'][ok], sub['cap2'][ok])
            m = np.minimum(z['contact_f_L'], z['contact_f_R'])
            a0 = 25 * t1
            if n - a0 >= 100:
                W = np.lib.stride_tricks.sliding_window_view(m[a0:], 100).min(axis=1)
                C = np.lib.stride_tricks.sliding_window_view(np.nan_to_num(cap[a0:], nan=20.0), 100).max(axis=1)
                St = np.load(d / 'steps' / f's_seed{s:03d}.npz', allow_pickle=True)
                low = np.zeros(n, bool)
                for t, c in zip(St['t'], St['ladder']):
                    if c in ('lower', 'lower4'):
                        low[25 * int(t):25 * int(t) + 25] = True
                LW = np.lib.stride_tricks.sliding_window_view(low[a0:], 100).any(axis=1)
                over = W > 1.1 * C
                k2.update(windows=int(len(W)), windows_over=int(over.sum()), windows_lower=int(LW.sum()), windows_lower_over=int((over & LW).sum()),
                          worst_ratio=float(np.max(W / C)) if len(W) else None)
        e['k2'] = k2
        E[s] = e
    return E, lifts


def frac(a, b):
    return f'{a} of {b} ({a / b:.3f})' if b else '–'


def split(seeds):
    return [('all seeds', lambda s: True), ('seeds 0–24', lambda s: s < 25), ('seeds ≥ 25', lambda s: s >= 25)]


def readings(ID):
    """K-1..K-6 from everything present."""
    out = []
    allE, allL = {}, []
    for c, items in CELLS.items():
        for st, obj, seeds, arms, K in items:
            E, Lf = lad4_extra(st, seeds); allE[st] = E; allL += Lf
    inc = [c for c in CELLS if not complete(c)]
    out.append(f"Cells complete: {', '.join(c for c in CELLS if complete(c)) or 'none'}; incomplete or not run: {', '.join(inc) or 'none'}.\n")
    out.append('| reading | split | value | bar | verdict |\n|---|---|---|---|---|')
    for nm, f in split(None):
        L = [x for x in allL if f(x['seed'])]
        low = sum(x['holds'] and x['rise_mm'] < 2 for x in L); ag = sum(x['holds'] == x['came_up'] for x in L)
        ok = low == 0 and L and ag / len(L) >= 0.97
        out.append(f"| K-1 hold test | {nm} | holds with rise < 2 mm: {low}; agreement with recorder: {frac(ag, len(L))} | 0; ≥ 0.97 | "
                   f"{'met' if ok else 'not met'}{'' if not inc else ' (cells incomplete)'} |")
    for nm, f in split(None):
        eps = [e for E in allE.values() for s, e in E.items() if f(s)]
        bad_lim = sum(e['k2']['above_ceiling'] + e['k2']['stock'] + e['k2']['off_schedule'] > 0 for e in eps)
        bad_sq = sum(e['k2']['windows_over'] > 0 for e in eps)
        bad_low = sum(e['k2']['windows_lower_over'] > 0 for e in eps)
        pre = sum(e['k2']['pre_contact_3N'] for e in eps)
        ok = eps and bad_lim == 0 and bad_sq == 0
        out.append(f"| K-2 limit | {nm} | episodes with a substep above 4 N / at 20 N / off the schedule: {bad_lim} of {len(eps)}; "
                   f"with a 0.2 s squeeze > 1.1 × limit: {bad_sq} (lowering windows: {bad_low}); substeps at 3 N before first contact "
                   f"(change 4): {pre} | 0; 0 | {'met' if ok else 'not met'}{'' if not inc else ' (cells incomplete)'} |")

    def cnt(st, arm, seeds, f):
        R = recs(st, arm)
        S = [s for s in seeds if s in R and f(s)]
        return sum(R[s]['success'] for s in S), len(S)
    A = rows_cache('A_Strawberry', 'Strawberry', 'LAD4', S50)
    for nm, f in split(None):
        k, n = cnt('A_Strawberry', 'LAD4', S50, f)
        sq = [A[s]['squeeze_N'] for s in A if f(s)]
        bar = 45 if nm == 'all seeds' else round(0.9 * n, 1)
        ok = n == (50 if nm == 'all seeds' else n) and k >= bar and sq and max(sq) <= 2.2
        out.append(f"| K-3 Strawberry | {nm} | LAD4 {k} of {n}; max sustained squeeze {max(sq) if sq else float('nan'):.2f} N | ≥ {bar}; ≤ 2.2 N | "
                   f"{'met' if ok and complete('A') else 'not met' + ('' if complete('A') else ' (incomplete)')} |")
    for nm, f in split(None):
        l4, n4 = cnt('B_Egg_m4', 'LAD4', S50, f); o3, n3 = cnt('B_Egg_m4', 'OFF3', S50, f); o2, n2 = cnt('B_Egg_m4', 'OFF2', S50, f)
        sc = 1 if nm == 'all seeds' else (n4 / 50 if n4 else 0)
        ok = l4 >= o3 - 3 * sc and l4 >= o2 + 15 * sc
        out.append(f"| K-4 Egg × 4 | {nm} | LAD4 {l4} ({n4}), OFF3 {o3} ({n3}), OFF2 {o2} ({n2}) | LAD4 ≥ OFF3 − {3 * sc:g} and ≥ OFF2 + {15 * sc:g} | "
                   f"{'met' if ok and complete('B') else 'not met' + ('' if complete('B') else ' (incomplete)')} |")
    Cr = rows_cache('C_Egg_m6', 'Egg', 'LAD4', S50); Rc = recs('C_Egg_m6', 'LAD4')
    for nm, f in split(None):
        S = [s for s in Cr if f(s)]
        both = [s for s in S if both_after_fork(H / 'C_Egg_m6' / 'LAD4', s, Rc[s].get('fork_t'))]
        dec = sum(bool(Rc[s]['refused']) for s in both)
        sq = [Cr[s]['squeeze_N'] for s in S]; lost = sum(Cr[s]['outcome'] == 'lifted then lost' for s in S)
        ok = both and dec / len(both) >= 0.70 and sq and max(sq) <= 4.4 and lost <= 1
        out.append(f"| K-5 Egg × 6 | {nm} | declined {frac(dec, len(both))} of episodes with both pads on the egg; max squeeze "
                   f"{max(sq) if sq else float('nan'):.2f} N; lifted then lost {lost} (of {len(S)}) | ≥ 0.70; ≤ 4.4 N; ≤ 1 | "
                   f"{'met' if ok and complete('C') else 'not met' + ('' if complete('C') else ' (incomplete)')} |")
    for nm, f in split(None):
        k, n = cnt('D_Egg_m1', 'LAD4', S100, f)
        o3 = tabd.recs(MPB / 'results/t25d/p1_Egg', 'OFF3'); oo = sum(o3[s]['success'] for s in S100 if s in o3 and f(s))
        bar = oo - 5 * (1 if nm == 'all seeds' else 0.5)
        okD = k >= bar and complete('D')
        kp, npo = cnt('E_Potato', 'LAD4', S50, f); kc, nc = cnt('E_CherryTomatoW30L40', 'LAD4', S50, f)
        b2 = 45 if nm == 'all seeds' else 0.9 * (npo or 25)
        okE = kp >= b2 and kc >= b2 and complete('E')
        out.append(f"| K-6 no harm | {nm} | Egg × 1 LAD4 {k} of {n} (OFF3 saved {oo}); Potato {kp} of {npo}; CherryTomatoW30L40 {kc} of {nc} | "
                   f"Egg ≥ {bar:g}; each ≥ {b2:g} | {'met' if okD and okE else 'not met' + ('' if complete('D') and complete('E') else ' (incomplete)')} |")
    out.append('\nSplits are descriptive (bars scaled to the split where the bar is a count); the all-seeds row decides. '
               'The hold-test threshold was fitted on seeds 0–24 (N26-F Part 1).\n')
    return '\n'.join(out), allE, allL


_RC = {}


def rows_cache(st, obj, arm, seeds):
    key = (st, arm)
    if key not in _RC:
        d = H / st / arm
        _RC[key] = rows(obj, arm, d, seeds, H / st) if d.exists() else {}
    return _RC[key]


def both_after_fork(d, s, fork_t):
    z = np.load(d / 'traj' / f'env01_ep{s:04d}_traj.npz'); cs = z['control_step']
    w = np.flatnonzero(cs - 1 == fork_t) if fork_t is not None else []
    a = int(w[0]) if len(w) else 0
    return bool(((z['contact_f_L'][a:] > 0) & (z['contact_f_R'][a:] > 0)).any())


def cell_md(cell, ID, rtxt, allE, allL):
    buf = io.StringIO()
    with redirect_stdout(buf):
        names = {'A': 'Strawberry (needs less)', 'B': 'Egg × 4 (needs more)', 'C': 'Egg × 6 (decline)', 'D': 'Egg × 1 (no harm)',
                 'E': 'Potato, CherryTomatoW30L40, Walnut (no harm)'}
        print(f'# N26-G PART {cell} — {names[cell]}: LAD4 (pi05_libero, stored offset (−20, 0) mm)\n')
        st_txt = 'complete' if complete(cell) else ('RUNNING or STOPPED (partial rows)' if (H / 'claims' / cell).exists() else 'not started')
        rel = list((H / 'claims' / cell).glob('RELEASED*')) if (H / 'claims' / cell).exists() else []
        print(f"Cell status: **{st_txt}**{'; ' + '; '.join(p.name + ': ' + p.read_text()[:120] for p in rel) if rel else ''}. "
              'Not scored for damage. Definitions and readings: results/n26g/NOTES.md.\n')
        for st, obj, seeds, arms, K in CELLS[cell]:
            print(f'## {obj} × {K:g} ({st}; seeds {seeds[0]}–{seeds[-1]}, {len(seeds)})\n')
            A = {a: rows_cache(st, obj if obj != 'Egg' else 'Egg', a, seeds) for a in arms}
            order = list(arms)
            for lab, arm, sv, idk in SAVED.get(st, []):
                okid, txt = ID.get(idk, (False, 'no check'))
                if not okid:
                    print(f'- {lab}: **not shown** — identity check of {idk} not passed: {txt}')
                    continue
                if not (MPB / sv / arm).exists():
                    print(f'- {lab}: not shown — {sv}/{arm} does not exist'); continue
                A[lab] = rows(obj, arm, MPB / sv / arm, seeds, MPB / sv, tag=lab); order.append(lab)
            print()
            census(obj, A, order, {'*': len(seeds), **{lab: len(seeds) for lab in order}})
            outcomes(obj, A, order)
            E = allE.get(st, {})
            if E:
                ee = list(E.values())
                print('LAD4 ladder summary:\n')
                print('| episodes | declined | level chosen (commit) | carrying cap | test lifts / episode | closes / episode | attempts / episode | wrapper steps / episode | 600-step end while the wrapper acted |')
                print('|---|---|---|---|---|---|---|---|---|')
                print(f"| {len(ee)} | {sum(e['declined'] for e in ee)} | {dict(sorted(Counter(str(e['level']) for e in ee).items()))} | "
                      f"{dict(sorted(Counter(str(e['carry']) for e in ee).items()))} | {med([e['tests'] for e in ee])} | {med([e['closes'] for e in ee])} | "
                      f"{med([e['attempts'] for e in ee])} | {med([e['wrapper_steps'] for e in ee], 0)} | {sum(e['cut600'] for e in ee)} |\n")
                why = Counter(e['declined_why'] for e in ee if e['declined'])
                if why:
                    print('Declines: ' + '; '.join(f'{k}: {v}' for k, v in why.items()) + '\n')
            pairs = []
            if 'LAD4' in A:
                pairs = [('LAD4', x) for x in order if x != 'LAD4']
            P = paired(obj, A, pairs) if pairs else {}
            # peak force in first 100 ms, LAD4 vs LAD2
            lad2 = next((lab for lab in order if lab.startswith('LAD2')), None)
            if E:
                if lad2:
                    sv = next(x for x in SAVED[st] if x[0] == lad2)[2]
                    R2 = tabd.recs(MPB / sv, 'LAD2')
                    pk = [(s, E[s]['peak100'], peak100(MPB / sv / 'LAD2' / 'traj' / f'env01_ep{s:04d}_traj.npz', R2[s].get('fork_t')))
                          for s in sorted(E) if s in R2]
                    pk = [x for x in pk if x[1] is not None and x[2] is not None]
                    if pk:
                        d = np.array([a - b for _, a, b in pk])
                        bs = np.random.default_rng(0).choice(d, (10000, len(d))).mean(axis=1)
                        print(f'Peak pad force in the first 100 ms after first contact after the fork (recorder, max over pads): LAD4 '
                              f'{med([x[1] for x in pk], 2)} N vs LAD2 {med([x[2] for x in pk], 2)} N on {len(pk)} paired seeds; '
                              f'difference {d.mean():+.2f} N [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}].\n')
                else:
                    print(f"Peak pad force in the first 100 ms after first contact (LAD4): {med([e['peak100'] for e in E.values()], 2)} N; "
                          'no LAD2 shown beside on these seeds (not in this cell, or its identity check has not passed).\n')
                W = [x for x in allL if x['stage'] == st and 'est_mass_kg' in x]
                if W:
                    print('Weight after each hold (wrist vertical force change, step before the lift → 4 steps after; logged only):\n')
                    print('| seeds | holds | estimated mass, kg (median [IQR]) | true mass, kg | estimate / true (median [IQR]) |\n|---|---|---|---|---|')
                    for nm, f in split(None):
                        w = [x for x in W if f(x['seed'])]
                        if w:
                            print(f"| {nm} | {len(w)} | {med([x['est_mass_kg'] for x in w], 3)} | {med([x['true_mass_kg'] for x in w], 3)} | "
                                  f"{med([x['est_mass_kg'] / x['true_mass_kg'] for x in w if x['true_mass_kg']], 2)} |")
                    print()
                Lf = [x for x in allL if x['stage'] == st]
                if Lf:
                    print('Test lifts (hold test vs recorder):\n')
                    print('| seeds | lifts | judged holds | recorder came up | agree | holds with rise < 2 mm | LAD2 rule would hold |\n|---|---|---|---|---|---|---|')
                    for nm, f in split(None):
                        l = [x for x in Lf if f(x['seed'])]
                        print(f"| {nm} | {len(l)} | {sum(x['holds'] for x in l)} | {sum(x['came_up'] for x in l)} | {sum(x['holds'] == x['came_up'] for x in l)} | "
                              f"{sum(x['holds'] and x['rise_mm'] < 2 for x in l)} | {sum(x['holds_lad2'] for x in l)} |")
                    print()
                print('Split by seed (LAD4):\n')
                print('| seeds | episodes | success | declined | max sustained squeeze, N | episodes with K-2 limit fault | episodes with squeeze > 1.1 × limit |\n|---|---|---|---|---|---|---|')
                for nm, f in split(None):
                    ss = [s for s in E if f(s)]
                    sq = [A['LAD4'][s]['squeeze_N'] for s in ss if s in A['LAD4']]
                    print(f"| {nm} | {len(ss)} | {sum(E[s]['success'] for s in ss)} | {sum(E[s]['declined'] for s in ss)} | {max(sq) if sq else float('nan'):.2f} | "
                          f"{sum(E[s]['k2']['above_ceiling'] + E[s]['k2']['stock'] + E[s]['k2']['off_schedule'] > 0 for s in ss)} | "
                          f"{sum(E[s]['k2']['windows_over'] > 0 for s in ss)} |")
                print()
                print('Per episode (LAD4): seed | outcome | squeeze N | wrapper steps | attempts | closes | test lifts | level | carrying cap | '
                      '600-step end while wrapper acted | peak 100 ms N | worst 0.2 s squeeze / limit\n')
                print('| seed | outcome | squeeze | wrapper steps | attempts | closes | tests | level | cap | 600 in wrapper | peak 100 ms | squeeze/limit |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
                for s in sorted(E):
                    e = E[s]; row = A['LAD4'].get(s, {})
                    wr = e['k2']['worst_ratio']
                    print(f"| {s} | {row.get('outcome')} | {row.get('squeeze_N', float('nan')):.2f} | {e['wrapper_steps']} | {e['attempts']} | {e['closes']} | "
                          f"{e['tests']} | {e['level']} | {e['carry']} | {'yes' if e['cut600'] else ''} | "
                          f"{'' if e['peak100'] is None else format(e['peak100'], '.2f')} | {'' if wr is None else format(wr, '.2f')} |")
                print()
        print('## Readings so far (all cells present; registered in NOTES.md)\n')
        print(rtxt)
    return buf.getvalue()


def id_md(ID):
    t = ['# N26-G PART ID — identity check of the saved arms (seeds 0–4, N26-G runner vs saved runs, tools/m25c/same.py)\n',
         '| arm | stage | saved run | identical? | detail |', '|---|---|---|---|---|']
    for arm, st, sv in IDCHK:
        ok, txt = ID[arm]
        t.append(f'| {arm} | {st} | {sv} | {"yes" if ok else "NO / not available"} | {txt} |')
    t.append('\nA saved arm is shown beside the new LAD4 rows only if its arm passed here.')
    return '\n'.join(t) + '\n'


def main():
    ID = identity()
    (OUTD / 'PARTID.md').write_text(id_md(ID))
    rtxt, allE, allL = readings(ID)
    wrote = ['ID']
    for cell, items in CELLS.items():
        if not any((H / st).exists() for st, *_ in items):
            continue
        md = cell_md(cell, ID, rtxt, allE, allL)
        tmp = OUTD / f'PART{cell}.md.tmp'; tmp.write_text(md); tmp.replace(OUTD / f'PART{cell}.md')
        wrote.append(cell)
    tabd.write_csv(OUTD / 'episodes.csv')
    print('wrote PART ' + ', '.join(wrote))


if __name__ == '__main__':
    main()
