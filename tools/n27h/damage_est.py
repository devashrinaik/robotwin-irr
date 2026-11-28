"""N27-H2: place each episode's highest sustained two-pad squeeze s against the egg's saved RAW damage limits
(results/n27d/records.csv) with N27-D's status rule -> results/n27h/PART2.md. CPU only, read only, simulator not imported.
s: tools/n27f/table.py cell_eps + metrics (tabd.egg_metrics), unchanged. Status: tools/n27d/n27d.py status(), copied
verbatim here (that module is not imported because it reads/writes on import paths of its own), applied to the CSV.
Per finger on both sides (s = min of the two pad forces held >= 0.2 s; RAW limits are per_finger).
usage: nice -n 19 env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=2 envs/libero/bin/python -I tools/n27h/damage_est.py"""
import csv, io, os, sys, time
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n27f'))
import table as T  # noqa: E402  (unchanged; main() not called)

OUTF = MPB / 'results/n27h/PART2.md'
SIM = ('sapien', 'mani_skill', 'mujoco', 'robosuite', 'libero', 'maniphysics', 'torch', 'jax')


def fl(x):
    return float(x) if x not in ('', None) else None


def load_egg():
    R = []
    with open(MPB / 'results/n27d/records.csv') as fh:
        for r in csv.DictReader(fh):
            if r['object'] != 'Egg':
                continue
            R.append(dict(kind=r['RAW_kind'], direct=r['RAW_direct'] in ('1', 'True', 'true'),
                          lo=fl(r['RAW_lower_N']), up=fl(r['RAW_upper_N']), conv=r['RAW_force_convention']))
    return R


def status(t, f):  # = tools/n27d/n27d.py status(r, 'RAW', f), verbatim logic
    k = t['kind']
    if not t['direct']:
        return 'U'
    if k == 'bracketed':
        return 'S' if f < t['lo'] else ('D' if f >= t['up'] else 'U')
    if k == 'right_censored' and t['lo'] is not None:
        return 'S' if f <= t['lo'] else 'U'
    if k == 'left_censored' and t['up'] is not None:
        return 'D' if f >= t['up'] else 'U'
    return 'U'


def shares(G, f):
    c = Counter(status(t, f) for t in G); n = len(G)
    return 100 * c['S'] / n, 100 * c['U'] / n, 100 * c['D'] / n


def main():
    t0 = time.time()
    G = load_egg()
    arms = []
    for name, lab in (('c1', 'N27-F c1: x 6, 3.5 N'), ('c2', 'N27-F c2: x 6, 4.0 N (43 of 50 seeds run)')):
        E = T.cell_eps(name, 6.0)
        arms.append((lab, {s: T.metrics(r['_dir'], s, r) for s, r in E.items()}))
    lab, d, jd, seeds, arm = T.SAVED[6.0][1]
    R = T.jrows(jd, arm)
    arms.append(('saved x 6, stock force (N26-D OFF20)',
                 {s: T.metrics(d, s, R[s]) for s in seeds if s in R and (d / 'traj' / f'env01_ep{s:04d}_traj.npz').exists()}))
    chk = {f: shares(G, f) for f in (3.5, 4.0, 5.0)}
    buf = io.StringIO()
    with redirect_stdout(buf):
        print('# N27-H2 PART 2 — the episodes\' squeeze against the egg\'s saved RAW damage limits\n')
        print(f"Written {time.strftime('%Y-%m-%d %H:%M:%S')}. Processor only; nothing rerun, the simulator not imported "
              '(tools/n27h/damage_est.py).\n')
        print('**Estimate from the limits of other grasps; these episodes were not scored for damage.**\n')
        print(f'- s = each episode\'s highest sustained (0.2 s) two-pad squeeze, N per finger (tools/n27f/table.py metrics → '
              'tools/n26d/tabd.py egg_metrics, unchanged; the same column as results/n27f/PART1.md).')
        print(f'- Limits: every Egg record of results/n27d/records.csv, RAW limit, n = {len(G)} saved egg grasps '
              f'(kinds: {dict(Counter(t["kind"] or "none" for t in G))}; force convention: {dict(Counter(t["conv"] or "none" for t in G))}).')
        print('- Status at force s (N27-D C3 rule, tools/n27d/n27d.py status, logic copied): SAFE if s < lower end of a direct '
              'bracketed limit, or s ≤ the force a direct right-censored solve reached undamaged; DAMAGING if s ≥ the upper end '
              '(bracketed or left-censored, direct); UNRESOLVED otherwise (filled-in, path-dependent, failed records always UNRESOLVED).')
        print(f"- Check against N27-D PART C (Egg RAW, all records): at 3.5 / 4.0 / 5.0 N this gives SAFE "
              f"{chk[3.5][0]:.1f} / {chk[4.0][0]:.1f} / {chk[5.0][0]:.1f} %, DAMAGING {chk[3.5][2]:.1f} / {chk[4.0][2]:.1f} / "
              f"{chk[5.0][2]:.1f} % (PART C: SAFE 87.0 / 62.0 / 8.0 %, DAMAGING 0.0 / 0.0 / 9.2 %, n 3277).\n")
        print('## Share of saved egg grasps by status at each episode\'s s\n')
        print('Median over episodes, and the worst episode (the one with the highest s, i.e. the largest DAMAGING share, '
              'ties broken by the smallest SAFE share, then the highest s). Shares in % of the saved egg grasps.\n')
        print('| arm | episodes | s, N: median [quartiles]; highest | SAFE median / worst | UNRESOLVED median / worst | DAMAGING median / worst |')
        print('|---|---|---|---|---|---|')
        sub_lines = []
        for lab, A in arms:
            for which, keep in (('all', lambda r: True), ('succeeded', lambda r: r['success'])):
                S = sorted((s, A[s]['squeeze_N']) for s in A if keep(A[s]))
                if not S:
                    sub_lines.append(f'| {lab} — {which} | 0 | – | – | – | – |'); continue
                sq = [x for _, x in S]
                sh = np.array([shares(G, x) for x in sq])
                w = max(range(len(sq)), key=lambda i: (sh[i, 2], -sh[i, 0], sq[i]))
                med = np.median(sh, axis=0)
                sub_lines.append(f"| {lab} — {which} | {len(sq)} | {np.median(sq):.2f} [{np.percentile(sq, 25):.2f}, "
                                 f"{np.percentile(sq, 75):.2f}]; {max(sq):.2f} | {med[0]:.1f} / {sh[w, 0]:.1f} | "
                                 f"{med[1]:.1f} / {sh[w, 1]:.1f} | {med[2]:.1f} / {sh[w, 2]:.1f} (seed {S[w][0]}, s {sq[w]:.2f} N) |")
        print('\n'.join(sub_lines))
        print('\nThe medians of the three shares are taken separately, so they need not add to 100 %. '
              'The worst column is one episode, so its three shares do add to 100 %.')
        loaded = sorted(m for m in sys.modules if m.split('.')[0] in SIM)
        print(f'\nSimulator / GPU modules loaded: {", ".join(loaded) if loaded else "none"}. (built in {time.time() - t0:.0f} s)')
    tmp = OUTF.with_name(OUTF.name + '.tmp')
    with open(tmp, 'w') as f:
        f.write(buf.getvalue()); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, OUTF)
    print(buf.getvalue())


if __name__ == '__main__':
    main()
