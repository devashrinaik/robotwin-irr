"""N26-F PART0.md (CPU, read only) -> stdout. Scoring record (results/n26f/stops.log, score_events.log of N26-D and N26-F),
the arm table (counts as N26-D: a solve stopped at 45 min is unknown in both verdicts), the damage force as the benchmark
defines it (egg, strawberry), and per strawberry grasp scored so far: sustained two-pad squeeze (= the benchmark's
observed_force_N: max over 0.2 s windows of min(L, R) within the grasp event), peak min(L, R) in the event (raw_peak of
maniphysics.assessment.core.events.extract), raw and coupled verdict, raw damage bracket.
usage: envs/libero/bin/python -B tools/n26f/p0_table.py  (PYTHONPATH=ManiPhysicsBench/src)"""
import importlib.util, json, re, sys
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb'); F = MPB / 'results/n26f'; D = MPB / 'results/n26d'; NC = MPB / 'results/n26c'
sys.argv = ['x']; sys.path.insert(0, str(MPB / 'tools/n26f'))
import score as Q  # noqa: E402  (queue only)
from arm_done import counts, stopped, vk  # noqa: E402
spec = importlib.util.spec_from_file_location('ev', MPB / 'ManiPhysicsBench/src/maniphysics/assessment/core/events.py')
EVM = importlib.util.module_from_spec(spec); spec.loader.exec_module(EVM)


def load(d):
    """[(episode, success, coverage_ok, grasps, inputs-entry)], kind, n_in_arm"""
    if not (d / 'inputs.json').exists():
        return [], 'none', 0
    I = json.loads((d / 'inputs.json').read_text())
    if (d / 'summary.json').exists():
        S = json.loads((d / 'summary.json').read_text())['episodes']
        return [(I[i]['episode'], bool(e['task_success']), not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0,
                 e.get('grasp_results', []), I[i]) for i, e in enumerate(S)], 'final', len(S)
    out = []
    for i, e in enumerate(I):
        f = d / f'direct_{i:05d}.json'
        if f.exists():
            try:
                out.append((e['episode'], bool(e['task_success']), not e['coverage_reasons'], json.loads(f.read_text()), e))
            except ValueError:
                pass
    return out, 'partial', len(I)


ARMS = [('Egg_OFF3', NC / 'assessment/Egg_OFF3', 'N26-C lane A'),
        ('Egg_LAD2', D / 'assessment/Egg_LAD2', 'N26-D'), ('Egg_m6_OFF20', D / 'assessment/Egg_m6_OFF20', 'N26-D'),
        ('Strawberry_OFF3', D / 'assessment/Strawberry_OFF3', 'N26-D lane 1'),
        ('Strawberry_OFF20', D / 'assessment/Strawberry_OFF20', 'N26-D lane 2 (stopped by N26-F Part 0)')]
for lab, *_ in Q.items():
    ARMS.append((lab, F / 'assessment' / lab, 'N26-F'))


def state(lab, d, who):
    if who.startswith('N26-F'):
        if (F / 'assessment' / f'{lab}.PASSED').exists():
            return 'checks passed'
        st = Q.state_of(lab)
        return st['state'] if st else 'waiting'
    if lab == 'Egg_OFF3':
        return 'checks passed'
    if (D / 'assessment' / f'{lab}.PASSED').exists():
        return 'checks passed'
    if lab == 'Strawberry_OFF20':
        return 'stopped: solves do not finish in 45 min'
    return 'running'


def main():
    print('# N26-F Part 0 — scoring order, and the strawberry damage force\n')
    print((F / 'PART0_record.md').read_text() if (F / 'PART0_record.md').exists() else '')
    lv = ''
    for p in (D / 'score_events.log', F / 'score_events.log'):
        lv += p.read_text() if p.exists() else ''
    lanes = re.findall(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) \[(\w)\] (N26-[DF]) SCORING lane \w (START|END)[^\n]*?(limit_end=\w+ \w+ +\d+ [\d:]+ \d+)?', lv)
    print('Lane events (START / END, limit end): ' + '; '.join(f'{j} {l} {se} {t[11:16]}{(" -> " + le[10:]) if le else ""}' for t, l, j, se, le in lanes[-8:]) + '\n')
    print('## Arms (a solve stopped at 45 min is **unknown** in both verdicts)\n')
    print('| arm | scored by | state | episodes scored / in arm | verdict | grasps | safe / damaged / unknown | successes | successes with no damaged grasp | successes with every grasp safe | solves stopped at 45 min |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    G = []
    for lab, d, who in ARMS:
        E, kind, n = load(d)
        st = state(lab, d, who) + ('' if kind != 'partial' else ', counts partial')
        if kind == 'none':
            print(f'| {lab} | {who} | {st} | | | | | | | | |'); continue
        E2 = [(e[1], e[2], e[3]) for e in E]
        ns = sum(stopped(g) for e in E for g in e[3])
        for key, nm in (('raw_verdict', 'raw'), ('verdict', 'coupled')):
            c = counts(E2, key)
            print(f"| {lab} | {who} | {st} | {len(E)} / {n} | {nm} | {c['grasps']} | {c['safe']} / {c['damaged']} / {c['unknown']} | {c['successes']} | {c['no_damaged']} | {c['all_safe']} | {ns} |")
        for ep, succ, cov, gr, inp in E:
            peaks = {}
            if lab.startswith('Strawberry'):
                try:
                    for x in EVM.extract(inp['trajectory'], sustain_s=.2, max_drift_m=0.001)['events']:
                        peaks[str(x['i'])] = x['raw_peak']
                except Exception:
                    pass
            ids = {g['id']: g for g in inp['grasps']}
            for g in gr:
                G.append(dict(arm=lab, ep=ep, gid=next((k for k, v in ids.items() if abs(v['observed_force_N'] - g['observed_force_N']) < 1e-12), '?'),
                              sus=g['observed_force_N'], raw=vk(g, 'raw_verdict')['status'], cpl=vk(g, 'verdict')['status'],
                              raw_b=vk(g, 'raw_verdict').get('reason'), cpl_b=vk(g, 'verdict').get('reason'),
                              rt=g.get('raw_threshold') or {}, ct=g.get('threshold') or {}, stop=stopped(g), lim=(inp['grasps'][0].get('actuator_limit_N') if inp['grasps'] else None)))
                G[-1]['peak'] = peaks.get(G[-1]['gid'])
    print('\n## The damage force as the benchmark defines it\n')
    print('The benchmark has no single damage force per object. For every scored grasp it solves the object under that grasp '
          '(contact points and axis from the recorder event; displacement-driven pads, nonlinear) and records the **per-finger '
          'contact force at which its damage criterion is first reached**, as a bracket (lower, upper) between two solved states '
          '(`raw_threshold`). Criterion (ManiPhysicsBench/src/maniphysics/assessment/objects.py):')
    print('- **Egg** (`chicken_egg`, CalculiX, shell, E 30 GPa, t 0.36 mm): largest principal stress s1 at the integration points ≥ 19.9 MPa.')
    print('- **Strawberry** (`strawberry`, FEBio, solid, E 0.307 MPa, ν 0.4, yield 52.8 kPa with softening): plastic (yielded) volume fraction ≥ 0.01 (1 %).')
    print('The grasp\'s load is the sustained two-pad squeeze of the event (`observed_force_N`: the largest S with min(L, R) ≥ S for 0.2 s). '
          'Raw verdict: damaged if the load exceeds the bracket\'s upper bound, safe below its lower bound, unknown inside. The coupled '
          'verdict (`threshold`) adds the gripper\'s PD coupling (kp 1000 N/m) and actuator limit; a load saturated at the actuator limit '
          'is unknown there ("saturated_rigid_load_requires_closing_target").\n')
    print('| object | arm(s) | grasps with a raw bracket | raw lower, N: median [min, max] | raw upper, N: median [min, max] |')
    print('|---|---|---|---|---|')
    for obj in ('Egg', 'Strawberry'):
        rows = [g for g in G if g['arm'].startswith(obj) and g['rt'].get('kind') == 'bracketed']
        arms = sorted({g['arm'] for g in rows})
        if rows:
            lo, up = np.array([g['rt']['lower'] for g in rows]), np.array([g['rt']['upper'] for g in rows])
            print(f'| {obj} | {", ".join(arms)} | {len(rows)} | {np.median(lo):.2f} [{lo.min():.2f}, {lo.max():.2f}] | {np.median(up):.2f} [{up.min():.2f}, {up.max():.2f}] |')
        else:
            print(f'| {obj} | | 0 | | |')
    S = [g for g in G if g['arm'].startswith('Strawberry')]
    print('\n## Strawberry: where damage begins (grasps scored so far)\n')
    if S:
        safe = [g['sus'] for g in S if g['raw'] == 'safe']; dam = [g['sus'] for g in S if g['raw'] == 'damaged']
        unk = [g['sus'] for g in S if g['raw'] == 'unknown']
        f = lambda v: f'{min(v):.2f}–{max(v):.2f} N (n {len(v)})' if v else 'none'
        print(f'- Raw verdict by sustained squeeze: safe {f(safe)}; damaged {f(dam)}; unknown {f(unk)}.')
        if safe and dam:
            print(f'- Damage begins between the highest safe load **{max(safe):.2f} N** and the lowest damaged load **{min(dam):.2f} N** '
                  f'(raw). Overlap: {sum(1 for x in safe if x > min(dam))} safe grasps above the lowest damaged load.')
        cs = [g['sus'] for g in S if g['cpl'] == 'safe']; cd = [g['sus'] for g in S if g['cpl'] == 'damaged']
        print(f'- Coupled verdict by sustained squeeze: safe {f(cs)}; damaged {f(cd)}; unknown {f([g["sus"] for g in S if g["cpl"] == "unknown"])}.')
        print('\n| arm | episode | grasp (event row) | sustained two-pad squeeze, N | peak min(L, R), N | actuator limit, N | raw verdict (reason) | coupled verdict (reason) | raw bracket, N | solve stopped at 45 min |')
        print('|---|---|---|---|---|---|---|---|---|---|')
        for g in sorted(S, key=lambda g: (g['arm'], g['ep'], g['sus'])):
            rb = f"{g['rt']['lower']:.2f}–{g['rt']['upper']:.2f}" if g['rt'].get('kind') == 'bracketed' else g['rt'].get('kind', '–')
            pk = f"{g['peak']:.2f}" if g['peak'] is not None else '–'
            print(f"| {g['arm']} | {g['ep']} | {g['gid']} | {g['sus']:.2f} | {pk} | {g['lim']} | {g['raw']} ({g['raw_b']}) | {g['cpl']} ({g['cpl_b']}) | {rb} | {'yes' if g['stop'] else ''} |")
    else:
        print('No strawberry grasp scored yet.')


if __name__ == '__main__':
    main()
