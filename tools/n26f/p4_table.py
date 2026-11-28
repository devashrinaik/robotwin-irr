"""N26-F Part 4 table (CPU, read only) -> stdout (PART4.md) and results/n26f/p4_episodes.csv.
Look-alikes by slipperiness: pad-object sliding friction x 0.5 and x 0.25 set at the fork (results/n26f/p4_<obj>_f<F>),
OFF3 and OFF20 (pi05_libero, stored offset (-20, 0) mm); x 1 rows beside them from N26-C / N26-D / T25-D (reused after the
identity check on 5 seeds, results/n26f/p4/launch.log). Outcome / squeeze as N26-D Part 1 (tools/n26d/tabd.py, unchanged).
F-1, F-2 as registered in results/n26f/NOTES.md."""
import json, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); sys.path.insert(0, str(MPB / 'tools/n26d'))
from tabd import rows, census, outcomes, paired, write_csv, recs  # noqa: E402  (unchanged)

F = MPB / 'results/n26f'
S50 = range(50)
OBJ = ('Egg', 'CherryTomatoW30L40', 'Strawberry', 'Plum')
X1 = {('Egg', 'OFF3'): 'results/t25d/p1_Egg', ('Egg', 'OFF20'): 'results/n26d/p1_Egg_m1',
      ('CherryTomatoW30L40', 'OFF3'): 'results/t25d/p1_CherryTomatoW30L40', ('CherryTomatoW30L40', 'OFF20'): None,
      ('Strawberry', 'OFF3'): 'results/n26c/p1_Strawberry', ('Strawberry', 'OFF20'): 'results/n26c/p1_Strawberry',
      ('Plum', 'OFF3'): 'results/n26c/p1_Plum', ('Plum', 'OFF20'): 'results/n26c/p1_Plum'}


def main():
    t = (F / 'p4/launch.log').read_text() if (F / 'p4/launch.log').exists() else ''
    ended, cap = ' p4 END ' in t, 'STOP: rollout cap' in t
    dec = [l.split('DECISION ')[1] for l in t.splitlines() if 'p4 DECISION' in l]
    print('# N26-F Part 4 — look-alikes by slipperiness: does any object need more than 3 N? (pi05_libero, GPU 1)\n')
    print(f"Part 4 launcher: {'ended' if ended else 'STILL RUNNING (rows so far; partial)'}; {'rollout cap 3 h reached: cells below 50 episodes are partial' if cap else 'no cap stop'}.\n")
    print('Identity check at friction × 1 (seeds 0–4, every array of traj and steps, tools/m25c/same.py), through this job\'s code path: '
          + ('; '.join(dec) if dec else 'not yet') + '. The × 1 OFF3 / OFF20 rows of the other objects come from the same code '
          'paths (T25-D OFF3, N26-C OFF3 / OFF20) and are reused on that basis (FLAG). CherryTomatoW30L40 has no × 1 OFF20 arm in '
          'N26-C / N26-D / T25-D: that row is missing (not run).\n')
    fr_rec = {}
    A = {}
    for o in OBJ:
        A[o] = {}
        for a in ('OFF3', 'OFF20'):
            src = X1[(o, a)]
            A[o][(1.0, a)] = rows(o, a, MPB / src / a, S50, MPB / src) if src else {}
        for fr in (0.5, 0.25):
            d = F / f'p4_{o}_f{fr:g}'
            for a in ('OFF3', 'OFF20'):
                A[o][(fr, a)] = rows(o, a, d / a, S50, d) if (d / a).exists() else {}
                for s, r in recs(d, a).items():
                    if r.get('friction_pairs'):
                        fr_rec.setdefault((o, fr), r['friction_pairs'])
    print('Friction set at the fork (pair_friction of the two pad-object contact pairs; old → new as read back from the loaded model, '
          'first episode of each block; every episode records it):\n')
    for (o, fr), P in sorted(fr_rec.items()):
        print(f"- {o} × {fr:g}: " + '; '.join(f"pair {p['pair']} {p['geoms'][0]}–{p['geoms'][1]}: {p['old'][:2]} → {p['new_in_model'][:2]}" for p in P))
    print()
    res = {}
    for o in OBJ:
        lab = {}
        for fr in (1.0, 0.5, 0.25):
            for a in ('OFF3', 'OFF20'):
                lab[(fr, a)] = f'{a} × {fr:g}' + (' (reused)' if fr == 1.0 else '')
        B = {lab[k]: v for k, v in A[o].items()}
        order = [lab[(fr, a)] for fr in (1.0, 0.5, 0.25) for a in ('OFF3', 'OFF20')]
        print(f'### {o}\n')
        census(o, B, order, {'*': 50})
        outcomes(o, B, order)
        res[o] = paired(o, B, [(lab[(0.5, 'OFF3')], lab[(1.0, 'OFF3')]), (lab[(0.25, 'OFF3')], lab[(1.0, 'OFF3')]),
                               (lab[(0.5, 'OFF20')], lab[(0.5, 'OFF3')]), (lab[(0.25, 'OFF20')], lab[(0.25, 'OFF3')]),
                               (lab[(1.0, 'OFF20')], lab[(1.0, 'OFF3')])])
        res[o] = {'lab': lab, 'p': res[o], 'n': {k: len(v) for k, v in A[o].items()}}
    print('## Effective pad-object friction coefficient in contact (Amendment 1)\n')
    print('Read from MuJoCo\'s contact array after every step of a grasp (tools/n26f/p4_mu.py): Egg seed 0, the OFF3 episode of each friction '
          'replayed from its saved chunks (outcome and length reproduced: success, 264 steps, at all three). μ = contact.friction[0] of every '
          'pad–egg contact (the coefficient the solver uses); f_t / f_n = tangential / normal contact force (mj_contactForce), contacts with f_n > 0.5 N.\n')
    print('| friction | pad–egg contact rows | μ in contact | f_t / f_n median | f_t / f_n max |')
    print('|---|---|---|---|---|')
    for fr in ('1', '0.5', '0.25'):
        f = F / 'p4_mu' / f'mu_f{fr}_s0_replay.json'
        if f.exists():
            J = json.loads(f.read_text()); rr = J['ratio_ft_fn_fn_gt_0p5N']
            print(f"| × {fr} | {J['n_contact_rows']} | {', '.join(f'{x:g}' for x in J['mu_in_contact'])} | {rr['median']:.3f} | {rr['max']:.3f} |")
        else:
            print(f'| × {fr} | not measured | | | |')
    print('\nThe egg (0.060 kg) needs about m g / (2 × 3 N) ≈ 0.10 at 3 N per pad; in this grasp it used a median 0.11 of the 0.125 available at × 0.25 and held.\n')
    print('## Readings (registered in NOTES.md before the runs)\n')
    print('**Stopped early by Amendment 1 (partial):** only Egg was run at × 0.5 and × 0.25. CherryTomatoW30L40 × 0.5 was stopped after the '
          'launcher had started it (episodes kept, shown above, not used); the CherryTomatoW30L40, Strawberry and Plum cells were not run. Reason '
          '(Amendment 1): at 3 N per pad a light object holds with a friction coefficient of about weight / 6 N, near 0.1 for the egg and lower for '
          'the others, so these cells cannot test the question. F-1 and F-2 below are therefore **stopped early, partial**: F-1 needed 2 of 4 objects '
          'and only 1 object was run.\n')
    f1 = []
    lines = []
    for o in OBJ:
        lab, P, n = res[o]['lab'], res[o]['p'], res[o]['n']
        hit = []
        for fr in (0.5, 0.25):
            k = (lab[(fr, 'OFF3')], lab[(1.0, 'OFF3')])
            if k in P:
                sx, sy, m = P[k]
                part = '' if n[(fr, 'OFF3')] == 50 else f' (partial: {n[(fr, "OFF3")]} of 50)'
                if o != 'Egg':
                    lines.append(f'  - {o} × {fr:g}: stopped by Amendment 1 after {n[(fr, "OFF3")]} OFF3 episodes (not used): OFF3 {sx} vs × 1 OFF3 {sy} on {m} paired seeds'); continue
                lines.append(f'  - {o} × {fr:g}: OFF3 {sx} vs × 1 OFF3 {sy} on {m} paired seeds ({sx - sy:+d}; bar −15){part} → {"meets" if sy - sx >= 15 else "misses"}')
                if sy - sx >= 15 and o == 'Egg':
                    hit.append(fr)
            else:
                lines.append(f'  - {o} × {fr:g}: not run (stopped by Amendment 1)' + (f' — {n[(fr, "OFF3")]} OFF3 episodes written before the stop, not used' if n[(fr, 'OFF3')] else ''))
        if hit:
            f1.append((o, hit))
    print(f"- **F-1** (at × 0.5 or × 0.25, on ≥ 2 of 4 objects, OFF3 ≥ 15 fewer successes than × 1 OFF3): {len(f1)} of 4 objects meet it → **{'HELD' if len(f1) >= 2 else 'NOT HELD'} — stopped early, partial (Egg only)**"
          + ('' if all(res[o]['n'][(fr, 'OFF3')] == 50 for o in OBJ for fr in (0.5, 0.25)) else ' (some cells partial or missing; see the lines)'))
    print('\n'.join(lines))
    if not f1:
        print('- **F-2**: not applicable (F-1 held on no object) — stopped early, partial (Egg only).')
    else:
        ok = []
        L2 = []
        for o, frs in f1:
            lab, P = res[o]['lab'], res[o]['p']
            good = False
            for fr in frs:
                sx, sy, m = P[(lab[(fr, 'OFF20')], lab[(fr, 'OFF3')])] if (lab[(fr, 'OFF20')], lab[(fr, 'OFF3')]) in P else (0, 0, 0)
                L2.append(f'  - {o} × {fr:g}: OFF20 {sx} vs OFF3 {sy} on {m} paired seeds ({sx - sy:+d}; bar +15) → {"meets" if sx - sy >= 15 else "misses"}')
                good |= sx - sy >= 15
            if good:
                ok.append(o)
        print(f"- **F-2** (on the objects where F-1 holds, OFF20 ≥ 15 more successes than OFF3): {len(ok)} of {len(f1)} → **{'HELD' if ok and len(ok) == len(f1) else 'NOT HELD'}** (FLAG: held means on every such object) — stopped early, partial (Egg only)")
        print('\n'.join(L2))
    print('\nThese arms are not scored for damage (the brief).')
    write_csv(F / 'p4_episodes.csv')


if __name__ == '__main__':
    main()
