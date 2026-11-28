"""N27-H3: every saved "lifted then lost" episode (Egg, Strawberry, Potato, CherryTomato, Plum, Walnut) in N27-F, N27-A
Block I, N26-G, N26-F, N26-D -> results/n27h/PART3.md (+ per-episode CSV results/n27h/part3_episodes.csv).
CPU only, read only; the simulator is never imported (checked at the end).

Sources: every w*.jsonl episode row under each study's experiment stages (rows carry their trajectory path; rows without
one fall back to <stage>/<arm>/traj/env01_ep<seed>_traj.npz). Left out, as reproductions or diagnostics of episodes
saved elsewhere: identity checks (CHK*, chk_*, ID_*), cpucheck*, smoke, scratch, calib, p4_mu, tabletest; N27-A outside
Block I. Duplicate rows of one trajectory: last row kept (the runner's resume rule rewrites the same file).
Outcome: tools/n26d/tabd.py egg_metrics, unchanged (lifted then lost = COM rose >= 20 mm above its height at the fork
row, back below 20 mm at the end) — the same classification as every table of these studies.
PRIVILEGED (analysis only), from the recorder arrays (2 ms rows):
  height above the table = COM rise above its height at the fork row (the object rests on the table there).
  loss row = first row with both pad forces 0 after the last row where the object was held aloft (rise >= 20 mm with
             both contact_f_L and contact_f_R > 0).
  squeeze before the loss = over the 100 rows (0.2 s) ending at the row before the loss row: the mean, and the minimum,
             of min(contact_f_L, contact_f_R).
  end of episode: LEFT THE TABLE if the final COM z (world) is below -0.05 m; otherwise ON THE TABLE, at rest if the final
             COM speed < 0.01 m/s, else still moving. (Objects resting on the table end at z 0.011-0.054 m; one that fell off
             a table would end far below; an object lying on its side gives table plane ~ z 0.)
  also: COM z (world) at the loss row.
usage: nice -n 19 env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=2 envs/libero/bin/python -I tools/n27h/lost_scan.py"""
import csv, io, json, os, re, sys, time
from collections import defaultdict
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26d'))
from tabd import egg_metrics, LIFT, WIN  # noqa: E402  (unchanged)

OUT = MPB / 'results/n27h'
SIM = ('sapien', 'mani_skill', 'mujoco', 'robosuite', 'libero', 'maniphysics', 'torch', 'jax')
OBJ = {'Egg': 'Egg', 'Strawberry': 'Strawberry', 'Potato': 'Potato', 'CherryTomatoW30L40': 'CherryTomato', 'Plum': 'Plum',
       'Walnut': 'Walnut'}
STUDIES = [('N27-F', Path('/hdd_10tb/devashri/mpb_n27f'), r'^c\d+(_redo\d*)?$'),
           ('N27-A Block I', Path('/hdd_10tb/devashri/mpb_n27a'), r'^I(_redo\d*)?$'),
           ('N26-G', Path('/hdd_10tb/devashri/mpb_n26g'), r'^[ABC]_'),
           ('N26-F', MPB / 'results/n26f', r'^p\d_'),
           ('N26-D', MPB / 'results/n26d', r'^p\d_')]
SKIP = re.compile(r'(CHK|chk_|ID_|cpucheck|smoke|scratch|calib|p4_mu|tabletest)')


def rows_of(stage):
    out = {}
    for f in sorted(stage.glob('w*.jsonl')):
        for l in f.read_bytes().replace(b'\0', b'').decode(errors='replace').splitlines():
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') != 'episode':
                continue
            t = r.get('trajectory')
            if not t:
                continue
            out[os.path.normpath(t)] = r
    return out


def mass_mult(label):
    m = re.search(r'(?:_m|/x)(\d+(?:\.\d+)?)(?:/|_|$)', label)
    return float(m.group(1)) if m else 1.0


def scan():
    E = []
    for study, root, pat in STUDIES:
        for stage in sorted(p for p in root.iterdir() if p.is_dir() and re.match(pat, p.name) and not SKIP.search(p.name)):
            for t, r in rows_of(stage).items():
                tp = Path(t)
                if not tp.exists() or not tp.with_suffix('.json').exists():
                    continue
                meta = json.loads(tp.with_suffix('.json').read_text())
                obj = OBJ.get(meta.get('task_id') or meta.get('task'))
                if obj is None:
                    continue
                armdir = tp.parent.parent
                rel = str(armdir.relative_to(root))
                group = re.sub(r'_redo\d*', '', rel)          # a redo stage belongs to its cell
                try:
                    m = egg_metrics(tp, r.get('fork_t'), bool(r.get('refused')))
                except Exception as e:  # noqa: BLE001
                    E.append(dict(study=study, group=group, obj=obj, seed=r.get('seed'), success=int(bool(r.get('success'))),
                                  outcome='unreadable: ' + type(e).__name__, traj=t)); continue
                e = dict(study=study, group=group, obj=obj, seed=r.get('seed'), success=int(bool(meta['success'])),
                         outcome=m['outcome'], mass_kg=meta.get('obj_mass'), cap_N=meta.get('gripper_force_limit'),
                         mult=mass_mult('/' + group), traj=t)
                if m['outcome'] == 'lifted then lost':
                    e.update(lost_detail(tp, r.get('fork_t')))
                E.append(e)
    return E


def lost_detail(tp, fork_t):
    z = np.load(tp)
    cs = z['control_step']; w = np.flatnonzero(cs - 1 == fork_t) if fork_t is not None else []
    a = int(w[0]) if len(w) else 0
    rise = z['obj_p'][:, 2] - z['obj_p'][a, 2]
    L, R = z['contact_f_L'], z['contact_f_R']
    both = (L > 0) & (R > 0)
    held = np.flatnonzero((np.arange(len(rise)) >= a) & (rise >= LIFT) & both)
    v_end = float(np.linalg.norm(z['obj_v'][-1]))
    end = 'left the table' if z['obj_p'][-1, 2] < -0.05 else ('on the table, at rest' if v_end < 0.01 else 'on the table, still moving')
    d = dict(end=end, rise_end_mm=1e3 * float(rise[-1]), z_end_mm=1e3 * float(z['obj_p'][-1, 2]), v_end=v_end, rise_max_mm=1e3 * float(rise[a:].max()))
    if not len(held):
        return dict(d, loss='no two-pad hold above 20 mm')
    th = int(held[-1])
    nz = np.flatnonzero(~((L[th + 1:] > 0) | (R[th + 1:] > 0)))
    if not len(nz):
        return dict(d, loss='both pads never let go')
    lr = th + 1 + int(nz[0])
    win = np.minimum(L, R)[max(a, lr - WIN):lr]
    return dict(d, loss='ok', h_loss_mm=1e3 * float(rise[lr]), z_loss_mm=1e3 * float(z['obj_p'][lr, 2]), t_loss_s=(lr - a) * 0.002, sq_mean=float(win.mean()),
                sq_min=float(win.min()), n_win=len(win))


def q(x, d=1):
    return '–' if not x else f'{np.median(x):.{d}f}; {max(x):.{d}f}'


def main():
    t0 = time.time()
    E = scan()
    keys = sorted({k for e in E for k in e})
    with open(OUT / 'part3_episodes.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(E)
    G = defaultdict(list)
    for e in E:
        G[(e['obj'], e.get('mult'), e['study'], e['group'])].append(e)
    lost = [e for e in E if e['outcome'] == 'lifted then lost']
    buf = io.StringIO()
    with redirect_stdout(buf):
        print('# N27-H3 PART 3 — every saved "lifted then lost" episode: where the object was when the pads let go\n')
        print(f"Written {time.strftime('%Y-%m-%d %H:%M:%S')}. Processor only; nothing rerun, the simulator not imported "
              '(tools/n27h/lost_scan.py; per-episode values results/n27h/part3_episodes.csv). PRIVILEGED quantities from the '
              'saved recorder arrays (object pose obj_p, velocity obj_v, pad forces contact_f_L / contact_f_R); analysis only.\n')
        print('**Definitions** (full text in the script header):')
        print('- Outcome: tools/n26d/tabd.py egg_metrics, unchanged — "lifted then lost" = the object\'s centre rose ≥ 20 mm above '
              'its height at the fork row and was back below 20 mm at the end (the classification every table of these studies uses).')
        print('- Height: the table plane is not stored in the arrays, so two readings are given. (a) rise = the object\'s centre '
              'above its height at the fork row (the reference the outcome rule uses; NOT exactly the table plane: e.g. the egg\'s '
              'fork-row centre is at z 0.052-0.053 m, an egg lying on the table at about 0.022 m, and arms that fork after a first '
              'lift can fork with the object raised). (b) z = the centre\'s world height; objects lying on the table end at '
              'z 0.011-0.054 m (an egg on its side about 0.022 m, its half-width), so the table plane is near z 0.')
        print('- Loss = the first 2 ms row in which both pad forces are 0, after the last row in which the object was held aloft '
              '(rise ≥ 20 mm, both pads > 0).')
        print('- Squeeze before the loss = the smaller of the two pad forces over the 0.2 s (100 rows) ending just before the '
              'loss row: mean over the window, and its minimum; N per finger.')
        print('- End: **left the table** if the final centre is below z = -0.05 m (world); otherwise **on the table** (at rest '
              'if final speed < 0.01 m/s, else still moving). Lowest final centre over all 213 episodes: see the note under the table.')
        print('- Grip limit = the trajectory file\'s gripper_force_limit, beside the arm folder name (OFFn = fixed n N cap, '
              'OFF20 = stock; LAD / REC / SEARCH / OFF3P arms change the force during the episode, so the file\'s value is '
              'their setting at the start or as recorded). Mass multiple from the folder name (m3, m6, x4, …; none = x 1).')
        print('- Left out (reproductions or diagnostics of episodes saved elsewhere): identity checks (CHK*, chk_*, ID_*), cpucheck*, '
              'smoke, scratch, calib, p4_mu; N27-A outside Block I. A redo stage is counted with its cell.\n')
        objs = sorted({e['obj'] for e in E})
        per = ', '.join(f"{o} {sum(e['obj'] == o for e in E)}" for o in objs)
        print(f'Episodes read: {len(E)} ({per}); '
              f'lifted then lost: {len(lost)}; unreadable: {sum(e["outcome"].startswith("unreadable") for e in E)}.\n')
        print('## Per object, mass multiple and grip limit (arms with at least one "lifted then lost")\n')
        print('| object | mass | study | arm (folder) | grip limit, N | arm episodes | successes | lifted then lost | '
              'rise at loss, mm: median; highest | z at loss, mm: median; highest | end: on table at rest / on table moving / left table | '
              'squeeze before loss, N: mean (median; highest) | min in window (median; highest) | not timed |')
        print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        order = {'Egg': 0, 'Strawberry': 1, 'Potato': 2, 'CherryTomato': 3, 'Plum': 4, 'Walnut': 5}
        empty = []
        for (o, mu, st, g), A in sorted(G.items(), key=lambda kv: (order[kv[0][0]], kv[0][1] or 0, kv[0][2], kv[0][3])):
            Lx = [e for e in A if e['outcome'] == 'lifted then lost']
            if not Lx:
                empty.append(f'{o} x {mu:g} {st} {g} ({len(A)} episodes, {sum(e["success"] for e in A)} successes)'); continue
            caps = sorted({e.get('cap_N') for e in A if e.get('cap_N') is not None})
            ok = [e for e in Lx if e.get('loss') == 'ok']
            nt = [e.get('loss') for e in Lx if e.get('loss') != 'ok']
            ends = [sum(e.get('end') == k for e in Lx) for k in ('on the table, at rest', 'on the table, still moving', 'left the table')]
            print(f"| {o} | x {mu:g} | {st} | {g} | {', '.join(f'{c:g}' for c in caps) or '–'} | {len(A)} | {sum(e['success'] for e in A)} | "
                  f"{len(Lx)} | {q([e['h_loss_mm'] for e in ok])} | {q([e['z_loss_mm'] for e in ok])} | {ends[0]} / {ends[1]} / {ends[2]} | "
                  f"{q([e['sq_mean'] for e in ok], 2)} | {q([e['sq_min'] for e in ok], 2)} | "
                  f"{len(nt) if nt else 0}{' (' + ', '.join(sorted(set(nt))) + ')' if nt else ''} |")
        print('\n"not timed" = lifted then lost, but no row where the object was above 20 mm with both pads touching '
              '(lifted some other way), or both pads never reached 0; such episodes have no loss height or squeeze '
              'but are counted in "end".')
        ze = [e['z_end_mm'] for e in lost]
        print(f'Final centre height over all {len(lost)} lifted-then-lost episodes: lowest {min(ze):.1f} mm, median {np.median(ze):.1f} mm, highest {max(ze):.1f} mm (world z).\n')
        print('## Totals by object (all arms above pooled)\n')
        print('| object | lifted then lost | rise at loss, mm: median; highest | z at loss, mm: median; highest | on table at rest / moving / left table | squeeze before loss, N: mean (median; highest) |')
        print('|---|---|---|---|---|---|')
        for o in sorted({e['obj'] for e in lost}, key=order.get):
            Lx = [e for e in lost if e['obj'] == o]; ok = [e for e in Lx if e.get('loss') == 'ok']
            ends = [sum(e.get('end') == k for e in Lx) for k in ('on the table, at rest', 'on the table, still moving', 'left the table')]
            print(f"| {o} | {len(Lx)} | {q([e['h_loss_mm'] for e in ok])} | {q([e['z_loss_mm'] for e in ok])} | {ends[0]} / {ends[1]} / {ends[2]} | {q([e['sq_mean'] for e in ok], 2)} |")
        none = [o for o in order if o not in {e['obj'] for e in lost}]
        if none:
            print(f'\nNo "lifted then lost" episode for: {", ".join(none)}.')
        print('\n## Arms read with no "lifted then lost" episode\n')
        print('\n'.join(f'- {x}' for x in empty) if empty else '- none')
        loaded = sorted(m for m in sys.modules if m.split('.')[0] in SIM)
        print(f'\nSimulator / GPU modules loaded: {", ".join(loaded) if loaded else "none"}. (built in {time.time() - t0:.0f} s)')
    tmp = OUT / 'PART3.md.tmp'
    with open(tmp, 'w') as f:
        f.write(buf.getvalue()); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, OUT / 'PART3.md')
    print(buf.getvalue())


if __name__ == '__main__':
    main()
