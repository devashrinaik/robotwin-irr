"""N27-F table -> results/n27f/PART1.md (CPU, read only; rewritten after every finished cell, written under a temporary
name, forced to disk, renamed). Outcome and sustained squeeze from tools/n26d/tabd.py egg_metrics (unchanged; squeeze =
highest S with both recorder pad forces >= S for >= 0.2 s; outcome: success / lifted then lost / never lifted / other).
An episode counts only if its row exists (any w*.jsonl of the cell's stage or its _redo stages, NUL tolerant) and all
nine of its files exist and load (the runner's own resume rule). A cell is complete when all 50 seeds count.
Paired differences: tools/n26c/tab.py paired (unchanged; bootstrap 10 000, seed 0).
usage: envs/libero/bin/python -I tools/n27f/table.py"""
import io, json, os, sys, time
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26d'))
import tabd  # noqa: E402  (unchanged)
from tabd import egg_metrics, med, paired  # noqa: E402
H = Path('/hdd_10tb/devashri/mpb_n27f')
HG = Path('/hdd_10tb/devashri/mpb_n26g')
OUTF = MPB / 'results/n27f/PART1.md'
CELLS = [('c1', 6.0, 3.5), ('c2', 6.0, 4.0), ('c3', 4.0, 3.5), ('c4', 4.0, 4.0), ('c5', 4.0, 3.0), ('c6', 8.0, 4.0),
         ('c7', 8.0, 3.5), ('c8', 8.0, 3.0)]
S50 = list(range(50))
SEEDS_B19 = [0, 1, 2, 3] + list(range(5, 20))        # the interim N26-G cell B seeds (all four arms complete)
SUBS = {'egg': 'e_seed{s:03d}.npz', 'fl': 'fl_seed{s:03d}.json', 'queries': ('q_seed{s:03d}.json', 'q_seed{s:03d}.npz'),
        'sense': 'x_seed{s:03d}.npz', 'steps': 's_seed{s:03d}.npz', 'sub': 'c_seed{s:03d}.npz',
        'traj': ('env01_ep{s4:04d}_traj.json', 'env01_ep{s4:04d}_traj.npz')}
# saved arms: (label, arm folder, jsonl folder, seeds)
SAVED = {
    1.0: [('x 1, 2 N (saved: N26-F C3 OFF2)', MPB / 'results/n26f/p5_C3_Egg/OFF2', MPB / 'results/n26f/p5_C3_Egg', S50, 'OFF2'),
          ('x 1, 3 N (saved: T25-D OFF3)', MPB / 'results/t25d/p1_Egg/OFF3', MPB / 'results/t25d/p1_Egg', S50, 'OFF3')],
    4.0: [('x 4, 2 N (saved: N26-G B OFF2, 19 interim seeds)', HG / 'B_Egg_m4/OFF2', HG / 'B_Egg_m4', SEEDS_B19, 'OFF2'),
          ('x 4, 3 N (saved: N26-G B OFF3, 19 interim seeds)', HG / 'B_Egg_m4/OFF3', HG / 'B_Egg_m4', SEEDS_B19, 'OFF3'),
          ('x 4, stock force (saved: N26-G B OFF20, 19 interim seeds)', HG / 'B_Egg_m4/OFF20', HG / 'B_Egg_m4', SEEDS_B19, 'OFF20')],
    6.0: [('x 6, 3 N (saved: N26-D OFF3)', MPB / 'results/n26d/p1_Egg_m6/OFF3', MPB / 'results/n26d/p1_Egg_m6', S50, 'OFF3'),
          ('x 6, stock force (saved: N26-D OFF20)', MPB / 'results/n26d/p1_Egg_m6/OFF20', MPB / 'results/n26d/p1_Egg_m6', S50, 'OFF20')]}


def loads(p):
    try:
        if p.stat().st_size == 0:
            return False
        if p.suffix == '.npz':
            with np.load(p, allow_pickle=True) as z:
                for f in z.files:
                    z[f]
        elif p.suffix == '.json':
            json.loads(p.read_text())
        return True
    except Exception:
        return False


def jrows(d, arm=None):
    out = {}
    for f in sorted(Path(d).glob('w*.jsonl')):
        for l in f.read_bytes().replace(b'\0', b'').decode(errors='replace').splitlines():
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode' and (arm is None or r.get('arm') == arm):
                out[r['seed']] = r
    return out


def cell_eps(name, k):
    """{seed: row} for episodes that count (row + nine files that load), the stage each came from."""
    out = {}
    for st in [name] + [name + '_redo' + ('' if i == 1 else str(i)) for i in range(1, 6)]:
        R = jrows(H / st, 'W')
        base = H / st / f'x{k:g}' / 'W'
        for s, r in R.items():
            if s in out:
                continue
            ex = [base / sub / p.format(s=s, s4=s) for sub, pat in SUBS.items() for p in (pat if isinstance(pat, tuple) else (pat,))]
            if all(p.exists() for p in ex) and all(loads(p) for p in ex):
                r = dict(r, _dir=str(base))
                out[s] = r
    return out


def metrics(d, s, r):
    m = egg_metrics(Path(d) / 'traj' / f'env01_ep{s:04d}_traj.npz', r.get('fork_t'), bool(r.get('refused')))
    fl = r.get('fl') or {}
    return dict(success=int(bool(r['success'])), outcome=m['outcome'], squeeze_N=m['squeeze_N'], steps=r.get('steps'),
                fl_judged=fl.get('state') == 'judged' if fl else None, fl_held=bool(fl.get('holds')) if fl else None)


def q(x):
    if not x:
        return '–'
    return f'{np.median(x):.2f} [{np.percentile(x, 25):.2f}, {np.percentile(x, 75):.2f}]; highest {max(x):.2f}'


def line(lab, A, n_plan, new):
    R = list(A.values())
    if not R:
        return f'| {lab} | 0 of {n_plan} | | | | | | | | | |'
    c = Counter(r['outcome'] for r in R); sq = [r['squeeze_N'] for r in R]
    fl = f"{sum(r['fl_held'] for r in R)} of {sum(r['fl_judged'] for r in R)} reached" if new else '– (not logged)'
    return (f"| {lab} | {len(R)} of {n_plan} | {sum(r['success'] for r in R)} | {fl} | {c['lifted then lost']} | {c['never lifted']} | "
            f"{c['other']} | {q(sq)} | {sum(x > 3.0 for x in sq)} / {sum(x > 3.5 for x in sq)} / {sum(x > 4.0 for x in sq)} | "
            f"{med([r['steps'] for r in R], 0)} |")


def rng(v):
    out, i = [], 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[j] + 1:
            j += 1
        out.append(str(v[i]) if i == j else f'{v[i]}–{v[j]}'); i = j + 1
    return ', '.join(out)


def main():
    t0 = time.time()
    A, done = {}, {}
    for name, k, cap in CELLS:
        E = cell_eps(name, k)
        A[name] = {s: metrics(r['_dir'], s, r) for s, r in E.items()}
        done[name] = all(s in E for s in S50)
    SV = {}
    for k, L in SAVED.items():
        for lab, d, jd, seeds, arm in L:
            R = jrows(jd, arm)
            SV[lab] = {s: metrics(d, s, R[s]) for s in seeds if s in R and (d / 'traj' / f'env01_ep{s:04d}_traj.npz').exists()}
    chk = json.loads((H / 'CHECK_RESULT.json').read_text()) if (H / 'CHECK_RESULT.json').exists() else None
    amd = json.loads((H / 'DONE_CHK.json').read_text()) if (H / 'DONE_CHK.json').exists() else {}
    used = json.loads((H / 'used.json').read_text())['s'] / 3600 if (H / 'used.json').exists() else 0.0
    buf = io.StringIO()
    with redirect_stdout(buf):
        print('# N27-F PART 1 — the egg under plain fixed grip limits at hidden weights (W arm only)\n')
        print(f"Written {time.strftime('%Y-%m-%d %H:%M:%S')}; card time used {used:.2f} h of 3 h. pi05_libero frozen, Egg, stored offset "
              '(−20, 0) mm, F2 fork points seeds 0–49, hidden mass × K set at the fork (inertia scaled, N26-D Mass). '
              'Fixed cap from the fork to the end; the first-lift check only observes. Code tools/n27f (runner = '
              'tools/n27a/n27b_runner.py copied: cap and mass per cell, W only); data /hdd_10tb/devashri/mpb_n27f. '
              'Readings and choices: results/n27f/NOTES.md. Not scored for damage.\n')
        if chk is None:
            print('Check (x 6, 3.0 N, seeds 0–4 vs saved N26-D x 6 OFF3): **not run yet**.\n')
        else:
            print(f"Check (x 6, 3.0 N, seeds 0–4 vs saved N26-D x 6 OFF3, every traj and steps array): "
                  f"**{'PASSED' if chk['passed'] else 'FAILED'}** (strict) — {chk['stdout'].splitlines()[0] if chk['stdout'] else chk['stderr']}; "
                  "the only differing array on every seed is the recorder's tcp_q.\n")
            if amd.get('note'):
                print(f"**Check PASSED under the amendment** — {amd['note']} (largest tcp_q difference {amd.get('max_tcp_q_diff', float('nan')):.1e}).\n")
        print('## Cells\n')
        print('Columns: episodes that count; success; first lift held (of first lifts reached; observe-only check); lifted then lost; '
              'never lifted; other; highest sustained (0.2 s) two-pad squeeze, N: median [quartiles]; highest; episodes with '
              'sustained squeeze above 3.0 / 3.5 / 4.0 N; steps used (median [IQR]).\n')
        print('| cell | episodes | success | first lift held | lifted then lost | never lifted | other | sustained squeeze, N | > 3.0 / 3.5 / 4.0 N | steps used |')
        print('|---|---|---|---|---|---|---|---|---|---|')
        for k in (1.0, 4.0, 6.0, 8.0):
            for lab, *_ in SAVED.get(k, []):
                n = len(SEEDS_B19) if 'interim' in lab else 50
                print(line(lab, SV[lab], n, False))
            for name, kk, cap in CELLS:
                if kk == k:
                    print(line(f"**{name}: x {k:g}, {cap:g} N**{'' if done[name] else ' (incomplete)'}", A[name], 50, True))
        print('\nSaved rows are from earlier runs on the same fork seeds (x 1 rows: seeds 0–49 of the saved 100); labelled saved, '
              'not rerun here. "Stock force" = the offset arm at the stock 20 N cap (OFF20).\n')
        print('## Paired differences between limits at the same mass (success, paired by seed; bootstrap 95 %, 10 000, seed 0)\n')
        P = {}
        for name, k, cap in CELLS:
            P[f'x{k:g} {cap:g} N'] = A[name]
        P['x6 3 N (saved)'] = SV['x 6, 3 N (saved: N26-D OFF3)']
        P['x6 stock (saved)'] = SV['x 6, stock force (saved: N26-D OFF20)']
        P['x4 3 N (saved, 19)'] = SV['x 4, 3 N (saved: N26-G B OFF3, 19 interim seeds)']
        pairs = [('x6 4 N', 'x6 3.5 N'), ('x6 3.5 N', 'x6 3 N (saved)'), ('x6 4 N', 'x6 3 N (saved)'), ('x6 4 N', 'x6 stock (saved)'),
                 ('x4 3.5 N', 'x4 3 N'), ('x4 4 N', 'x4 3 N'), ('x4 4 N', 'x4 3.5 N'), ('x4 3 N', 'x4 3 N (saved, 19)'),
                 ('x8 3.5 N', 'x8 3 N'), ('x8 4 N', 'x8 3 N'), ('x8 4 N', 'x8 3.5 N')]
        paired('Egg', P, pairs)
        print('A cell marked incomplete is paired on the seeds it has so far.\n')
        print('## Readings (registered in results/n27f/NOTES.md before cell 1; point estimates decide)\n')
        sc = {n: sum(r['success'] for r in A[n].values()) for n, *_ in CELLS}
        if done['c1'] and done['c2']:
            v = 'HELD' if max(sc['c1'], sc['c2']) >= 20 else 'NOT HELD'
            print(f"- **W-A** (x 6: 3.5 N or 4.0 N succeeds in ≥ 20 of 50): 3.5 N {sc['c1']} of 50, 4.0 N {sc['c2']} of 50 → **{v}**")
        else:
            print(f"- **W-A** (x 6: 3.5 N or 4.0 N succeeds in ≥ 20 of 50): **NOT YET** (c1 {len(A['c1'])} of 50, c2 {len(A['c2'])} of 50)")
        if done['c3'] and done['c5']:
            v = 'HELD' if sc['c3'] >= sc['c5'] - 3 else 'NOT HELD'
            print(f"- **W-B** (x 4: 3.5 N ≥ 3.0 N − 3): 3.5 N {sc['c3']}, 3.0 N {sc['c5']} → **{v}**")
        else:
            print(f"- **W-B** (x 4: 3.5 N ≥ 3.0 N − 3): **NOT YET** (c3 {len(A['c3'])} of 50, c5 {len(A['c5'])} of 50)")
        if done['c6'] and done['c7'] and done['c8']:
            v = 'HELD' if max(sc['c6'], sc['c7'], sc['c8']) <= 5 else 'NOT HELD'
            print(f"- **W-C** (x 8: no limit up to 4.0 N succeeds in more than 5 of 50): 3.0 N {sc['c8']}, 3.5 N {sc['c7']}, 4.0 N {sc['c6']} → **{v}**")
        else:
            print(f"- **W-C** (x 8: no limit up to 4.0 N > 5 of 50): **NOT YET** (c6 {len(A['c6'])}, c7 {len(A['c7'])}, c8 {len(A['c8'])} of 50)")
        print('\n## Missing\n')
        miss = [f"- {n} (x {k:g}, {cap:g} N): seeds {rng([s for s in S50 if s not in A[n]])} ({50 - len(A[n])})" for n, k, cap in CELLS if not done[n]]
        print('\n'.join(miss) if miss else '- none')
        print(f'\n(table built in {time.time() - t0:.0f} s)')
    tmp = OUTF.with_name(OUTF.name + '.tmp')
    with open(tmp, 'w') as f:
        f.write(buf.getvalue()); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, OUTF)
    fd = os.open(str(OUTF.parent), os.O_RDONLY); os.fsync(fd); os.close(fd)
    print('wrote', OUTF, 'complete cells:', [n for n in done if done[n]])


if __name__ == '__main__':
    main()
