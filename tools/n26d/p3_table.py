"""N26-D scoring table (CPU, read only) -> stdout (PART3.md). = tools/n26c/p3_table.py adapted: queue of tools/n26d/score.py,
preceded by Egg OFF3 (N26-C lane A, results/n26c/assessment/Egg_OFF3); the 45-min rule (stopped solve -> unknown, raw and
coupled); the arms not scored by the brief listed."""
import json, re, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); N = MPB / 'results/n26d'; A = N / 'assessment'; NC = MPB / 'results/n26c'
sys.argv = ['x']; sys.path.insert(0, str(MPB / 'tools/n26d'))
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


def row(i, label, d, state):
    E, kind, n_all = episodes(d)
    if kind != 'final':
        state += ', counts partial'
    ns = sum(stopped(g) for e in E for g in e[2])
    for key, nm in (('raw_verdict', 'raw'), ('verdict', 'coupled')):
        c = counts(E, key)
        print(f"| {i} | {label} (folder {d.relative_to(MPB / 'results')}) | {state} | {len(E)} / {n_all} | {nm} | {c['grasps']} | {c['safe']} / {c['damaged']} / {c['unknown']} | "
              f"{c['successes']} | {c['no_damaged']} | {c['all_safe']} | {ns} |")
    return ns


def main():
    print('# N26-D scoring (CPU; at most two scorers; runtime with timeout_s 2700: a solve past 45 min is stopped)\n')
    lanes = re.findall(r'\[([12])\] N26-D SCORING lane \1 (START|END)', log)
    print('N26-D lanes:', ', '.join(f'{a} {b}' for a, b in lanes) or 'none yet', '\n')
    print('A grasp whose solve was stopped at 45 min is counted **unknown** in both kinds (brief; the benchmark would keep a prefix or donor verdict).\n')
    print('**Not scored (brief):** CherryTomatoW30L40, Plum and Walnut arms that close under a limit (OFF3, LAD2, LAD3, LADX-type arms): '
          'their damage forces (12.8, 30 and 51 N) are far above any limit we apply.\n')
    print('| # | item | state | episodes scored / in arm | verdict | grasps scored | safe / damaged / unknown | successes | successes with no damaged grasp | successes with every grasp safe | solves stopped at 45 min |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    tot = 0
    d = NC / 'assessment/Egg_OFF3'
    if d.exists():
        st = 'checks passed (N26-C lane A)' if (NC / 'assessment/Egg_OFF3.PASSED').exists() else 'N26-C lane A'
        tot += row(0, 'Egg_OFF3', d, st)
    for i, (label, traj, jdir, arm, obj, ready) in enumerate(Q.items(), 1):
        st = Q.state_of(label)
        dirs = sorted([p for p in A.glob(f'{label}*') if p.is_dir() and (p.name == label or p.name.startswith(label + '_r'))], key=lambda p: p.stat().st_mtime)
        if not dirs:
            why = st['state'] if st else ('waiting for its rollouts' if not ready() else 'not started')
            print(f'| {i} | {label} | {why} | | | | | | | | |'); continue
        state = ('checks passed' if (A / f'{label}.PASSED').exists() else (st['state'] if st else '?'))
        tot += row(i, label, dirs[-1], state)
    print(f'\nSolves stopped at 45 min, all items: **{tot}**.')


if __name__ == '__main__':
    main()
