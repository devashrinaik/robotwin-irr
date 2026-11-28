"""N26-C Part 3 table (CPU, read only) -> stdout (PART3.md). = tools/t25c/p2_table.py adapted; N26-C: queue of
tools/n26c/score.py, claims states, and the 45-min rule (a grasp whose solve was stopped counts unknown, raw and coupled).
Finished arm: results/n26c/assessment/<folder>/summary.json. Running / stopped arm: its direct_*.json with inputs.json
(no donor pass: counts partial)."""
import json, re, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n26c'; A = N / 'assessment'
sys.argv = ['x']; sys.path.insert(0, str(MPB / 'tools/n26c'))
import score as Q  # noqa: E402  (queue only; nothing runs on import)
from arm_done import counts, stopped  # noqa: E402
log = (N / 'score_events.log').read_text() if (N / 'score_events.log').exists() else ''


def episodes(d):
    if (d / 'summary.json').exists():
        S = json.loads((d / 'summary.json').read_text())['episodes']
        return [(bool(e['task_success']), not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0, e.get('grasp_results', []))
                for e in S], 'final', len(S)
    if not (d / 'inputs.json').exists():
        return [], 'none', 0
    I = json.loads((d / 'inputs.json').read_text()); out = []
    for i, e in enumerate(I):
        f = d / f'direct_{i:05d}.json'
        if f.exists():
            try:
                out.append((bool(e['task_success']), not e['coverage_reasons'], json.loads(f.read_text())))
            except ValueError:
                pass
    return out, 'partial', len(I)


def main():
    print('# N26-C Part 3 — scoring (CPU; tools/n26c/score.py, runtime tools/n26c/fem45.json: a solve past 45 min is stopped)\n')
    lanes = re.findall(r'\[([AB])\] N26-C SCORING lane \1 (START|END)', log)
    print('Lanes:', ', '.join(f'{a} {b}' for a, b in lanes) or 'none yet', '\n')
    print('A grasp whose solve was stopped at 45 min is counted **unknown** in both kinds (brief; the benchmark would keep a prefix or donor verdict).\n')
    print('| # | item | state | episodes scored / in arm | verdict | grasps scored | safe / damaged / unknown | successes | successes with no damaged grasp | successes with every grasp safe | solves stopped at 45 min |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    tot = 0
    for i, (label, traj, jdir, arm, obj, ready) in enumerate(Q.items(), 1):
        st = Q.state_of(label)
        dirs = sorted([p for p in A.glob(f'{label}*') if p.is_dir() and (p.name == label or p.name.startswith(label + '_r'))], key=lambda p: p.stat().st_mtime)
        if not dirs:
            why = st['state'] if st else ('waiting for its rollouts' if not ready() else 'not started')
            print(f'| {i} | {label} | {why} | | | | | | | | |'); continue
        d = dirs[-1]; E, kind, n_all = episodes(d)
        state = ('checks passed' if (A / f'{label}.PASSED').exists() else (st['state'] if st else '?'))
        if kind != 'final':
            state += ', counts partial'
        ns = sum(stopped(g) for e in E for g in e[2]); tot += ns
        for key, nm in (('raw_verdict', 'raw'), ('verdict', 'coupled')):
            c = counts(E, key)
            print(f"| {i} | {label} (folder {d.name}) | {state} | {len(E)} / {n_all} | {nm} | {c['grasps']} | {c['safe']} / {c['damaged']} / {c['unknown']} | "
                  f"{c['successes']} | {c['no_damaged']} | {c['all_safe']} | {ns} |")
    print(f'\nSolves stopped at 45 min, all items: **{tot}**.')
    print('\nEgg_OFF3 and Egg_OFF-LADDER are T25-D rollouts scored into results/n26c/assessment (separate folders; see NOTES.md).')


if __name__ == '__main__':
    main()
