"""N27-H1: count N27-F cell c2 (Egg, x 6, 4.0 N) from the rows and saved arrays already on disk -> results/n27h/PART1.md.
CPU only, read only. Uses tools/n27f/table.py's own functions unchanged (cell_eps = the runner's resume rule: a row plus
all nine files that load; metrics = tools/n26d/tabd.py egg_metrics; line = the table's row format; paired =
tools/n26c/tab.py paired, bootstrap 10 000, default_rng(0)). The simulator is never imported (checked at the end).
usage: nice -n 19 env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=2 envs/libero/bin/python -I tools/n27h/count_c2.py"""
import io, os, sys, time
from contextlib import redirect_stdout
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n27f'))
import table as T  # noqa: E402  (unchanged; main() not called)

OUTF = MPB / 'results/n27h/PART1.md'
SIM = ('sapien', 'mani_skill', 'mujoco', 'robosuite', 'libero', 'maniphysics', 'torch', 'jax')


def main():
    t0 = time.time()
    E1, E2 = T.cell_eps('c1', 6.0), T.cell_eps('c2', 6.0)
    c1 = {s: T.metrics(r['_dir'], s, r) for s, r in E1.items()}
    c2 = {s: T.metrics(r['_dir'], s, r) for s, r in E2.items()}
    rows2 = T.jrows(T.H / 'c2', 'W')
    SV = {}
    for lab, d, jd, seeds, arm in T.SAVED[6.0]:
        R = T.jrows(jd, arm)
        SV[lab] = {s: T.metrics(d, s, R[s]) for s in seeds if s in R and (d / 'traj' / f'env01_ep{s:04d}_traj.npz').exists()}
    s3, sst = SV['x 6, 3 N (saved: N26-D OFF3)'], SV['x 6, stock force (saved: N26-D OFF20)']
    n2 = sum(r['success'] for r in c2.values()); n1 = sum(r['success'] for r in c1.values())
    buf = io.StringIO()
    with redirect_stdout(buf):
        print('# N27-H1 PART 1 — N27-F cell c2 (Egg, x 6, 4.0 N) counted from the files on disk\n')
        print(f"Written {time.strftime('%Y-%m-%d %H:%M:%S')}. N27-F was cut off by a machine reset (boot 2026-11-27 09:09:45; "
              'last c2 row 09:06:33). Nothing was rerun: no GPU, no policy, no solver, the simulator not imported. '
              'Counted with tools/n27f/table.py\'s own functions, unchanged (tools/n27h/count_c2.py imports them): an episode '
              'counts only if its row exists and all nine of its files exist and load (the runner\'s resume rule); outcome and '
              'sustained squeeze from tools/n26d/tabd.py egg_metrics on the saved trajectory arrays; paired differences from '
              'tools/n26c/tab.py paired (bootstrap 10 000, seed 0). Data /hdd_10tb/devashri/mpb_n27f/c2 (no c2_redo rows).\n')
        print(f'c2 rows on disk: {len(rows2)} (seeds {T.rng(sorted(rows2))}); episodes that count: {len(c2)}'
              + (f"; rows that do not count: {T.rng(sorted(set(rows2) - set(c2)))}" if set(rows2) - set(c2) else '') + '.\n')
        print('## Cells (same columns as results/n27f/PART1.md)\n')
        print('| cell | episodes | success | first lift held | lifted then lost | never lifted | other | sustained squeeze, N | > 3.0 / 3.5 / 4.0 N | steps used |')
        print('|---|---|---|---|---|---|---|---|---|---|')
        print(T.line('x 6, 3 N (saved: N26-D OFF3)', s3, 50, False))
        print(T.line('x 6, stock force (saved: N26-D OFF20)', sst, 50, False))
        print(T.line('**c1: x 6, 3.5 N**', c1, 50, True))
        print(T.line('**c2: x 6, 4 N** (incomplete: 43 of 50 seeds run)' if len(c2) < 50 else '**c2: x 6, 4 N**', c2, 50, True))
        print('\n## Paired differences (success, paired by seed on the seeds both have; bootstrap 95 %, 10 000, seed 0)\n')
        P = {'x6 4 N': c2, 'x6 3.5 N': c1, 'x6 3 N (saved)': s3, 'x6 stock (saved)': sst}
        T.paired('Egg', P, [('x6 4 N', 'x6 3.5 N'), ('x6 4 N', 'x6 3 N (saved)'), ('x6 4 N', 'x6 stock (saved)')])
        print(f'c2 is paired on its {len(c2)} counted seeds only.\n')
        print('## Reading W-A (at x 6, a limit of 3.5 N or 4.0 N succeeds in at least 20 of 50)\n')
        print(f'- c1 (3.5 N): {n1} of 50 (complete). c2 (4.0 N): {n2} of {len(c2)} counted ({50 - len(c2)} seeds not run).')
        if max(n1, n2) >= 20:
            print(f'- **bar met with {len(c2)} of 50 seeds run** (c2 {n2} successes). c2 is not complete; seeds '
                  f'{T.rng([s for s in T.S50 if s not in c2])} were never run.')
        else:
            print(f'- Bar not reached on the seeds run: c2 {n2}; with {50 - len(c2)} seeds missing the most c2 can reach is '
                  f'{n2 + 50 - len(c2)}. W-A stays NOT YET (c2 incomplete).')
        loaded = sorted(m for m in sys.modules if m.split('.')[0] in SIM)
        print(f'\nSimulator / GPU modules loaded by this count: {", ".join(loaded) if loaded else "none"}. '
              f'(built in {time.time() - t0:.0f} s)')
    OUTF.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUTF.with_name(OUTF.name + '.tmp')
    with open(tmp, 'w') as f:
        f.write(buf.getvalue()); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, OUTF)
    print(buf.getvalue())


if __name__ == '__main__':
    main()
