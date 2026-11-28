"""JOB F3 REPORT from results/f3/per_episode.csv (tools/f3/f3_analysis.py) and the scorer source (read-only).
usage: python3 tools/f3/report.py  -> results/f3/REPORT.md
"""
import csv, math
from collections import Counter
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
F3 = MPB / 'results/f3'
AS = MPB / 'ManiPhysicsBench/src/maniphysics/assessment'
ARMS = ['REC', 'REC-b', 'W40', 'HOLD', 'FC3', 'FC3W']
PH = ['settling (wait steps 0-9)', 'approach', 'before first finger contact', 'during closing', 'lift', 'carry', 'place']
Z = 1.959964


def fr(k, n):
    if not n:
        return '0/0'
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return f'{k}/{n} = {p:.3f} [{max(0, c - h):.3f}, {min(1, c + h):.3f}]'


def q(v, f='.3g'):
    v = np.asarray([x for x in v if x is not None], float)
    if not v.size:
        return '-'
    a, b, c = np.percentile(v, [25, 50, 75])
    return f'{b:{f}} [{a:{f}}, {c:{f}}]'


def num(x):
    return None if x in ('', 'None', None) else float(x)


def lines(path, a, b):
    return [f'{i:4d}  {l}' for i, l in enumerate(path.read_text().splitlines()[a - 1:b], a)]


def main(csv_path=F3 / 'per_episode.csv', out=F3 / 'REPORT.md'):
    R = list(csv.DictReader(open(csv_path)))
    by = {a: [r for r in R if r['arm'] == a] for a in ARMS}
    L = ['# JOB F3 - REPORT: the unscored carton presses on the egg', '',
         'Source: F2 logs only (results/f2/full), no simulation, no solver. Definitions and FLAGS: results/f3/NOTES.md.',
         'Unit = episode (PARENT seed), 100 per arm. PARENT = REC (bit-identical, P-2). Per-episode rows: '
         'results/f3/per_episode.csv.', '',
         '## PART 1 - when and why is the egg pressed against the carton', '',
         '### 1.1 Phase of the peak egg-carton force, by arm (all episodes)', '',
         '| arm | ' + ' | '.join(PH) + ' |', '|---|' + '---|' * len(PH)]
    for a in ARMS:
        c = Counter(r['phase'] for r in by[a])
        L.append(f'| {a} | ' + ' | '.join(str(c[p]) for p in PH) + ' |')
    L += ['', '### 1.2 By arm and phase: peak, contact at the peak, arm motion, durations, fork '
          '(median [quartiles]; force N, time s, gap mm, speed m/s)', '',
          '| arm | phase | n | peak N | n > 100 N | pads touching 0 / 1 / 2 | touching: pads / finger side / palm-link / nothing '
          '| grip-site vz, 10 steps before | descending | executed z action, 10 steps | gap at peak | run > 20 N | run > 50 N '
          '| run > 100 N | before fork |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for a in ARMS:
        for p in PH:
            X = [r for r in by[a] if r['phase'] == p]
            if not X:
                continue
            pc = Counter(r['pads_touching'] for r in X)
            tc = Counter(r['touching'] for r in X)
            L.append(f"| {a} | {p} | {len(X)} | {q([num(r['peak_N']) for r in X])} | "
                     f"{sum(num(r['peak_N']) > 100 for r in X)} | {pc['0']} / {pc['1']} / {pc['2']} | "
                     f"{tc['pads']} / {tc['side']} / {tc['palm']} / {tc['nothing']} | "
                     f"{q([num(r['tcp_vz_mean_10']) for r in X], '.3f')} | {sum(int(r['descending']) for r in X)} | "
                     f"{q([num(r['exe_z_mean_10']) for r in X], '.2f')} | {q([num(r['gap_mm']) for r in X], '.1f')} | "
                     + ' | '.join(q([num(r[f'run_s_above_{t}']) for r in X]) for t in (20, 50, 100)) +
                     f" | {sum(int(r['before_fork']) for r in X)} |")
    L += ['', '### 1.3 Episodes with a press above 100 N, by arm', '',
          '| arm | n > 100 N | phase (approach / before contact / closing / lift / carry / place / settling) | '
          '<= 1 pad touching | strict: before first pad touch, or 1 pad | descending | before fork | peak N | '
          'total time > 100 N | finger force at peak: pads N | finger-side bound N | palm-link bound N |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|']
    a1 = {}
    for a in ARMS:
        H = [r for r in by[a] if num(r['peak_N']) > 100]
        c = Counter(r['phase'] for r in H)
        k = sum(int(r['pads_touching']) <= 1 for r in H)
        ks = sum(int(r['strict_before_first_pad']) or int(r['pads_touching']) == 1 for r in H)
        a1[a] = (k, len(H), ks)
        L.append(f"| {a} | {len(H)} | " + ' / '.join(str(c[p]) for p in PH[1:] + PH[:1]) +
                 f" | {fr(k, len(H))} | {fr(ks, len(H))} | {sum(int(r['descending']) for r in H)} | "
                 f"{sum(int(r['before_fork']) for r in H)} | {q([num(r['peak_N']) for r in H])} | "
                 f"{q([num(r['total_s_above_100']) for r in H])} | {q([num(r['pad_N']) for r in H])} | "
                 f"{q([num(r['finger_side_N_ub']) for r in H])} | {q([num(r['palm_link_N_lb']) for r in H])} |")
    k, n, ks = a1['REC']
    H = [r for r in by['REC'] if num(r['peak_N']) > 100]
    two = sum(int(r['pads_touching']) == 2 for r in H)
    desc = sum(int(r['descending']) for r in H)
    L += ['', '### 1.4 One line', '',
          (f"**Set by the arm's descent, not by the closing fingers.** Of {n} REC episodes with a press > 100 N, the peak "
           f"has both pads on the egg in {two}. In {desc}/{n}, the grip site is moving down over the 10 steps before "
           f"it. A gripper-only wrapper cannot change this: the press peaks are nearly identical across arms (table 1.3), "
           f"and {sum(int(r['before_fork']) for r in H)}/{n} come before the fork point.")
          if two <= n / 2 and desc > n / 2 else
          f'**Not arm-dominated by this rule:** {two}/{n} peaks have both pads touching, {desc}/{n} are descending.', '',
          '### 1.5 Registered reading A-1', '',
          f"- **A-1 (unit REC):** {fr(k, n)} of REC episodes with a press > 100 N have the peak with <= 1 pad touching "
          f"(before first finger contact or one finger only). Threshold 0.70 -> **{'HELD' if n and k / n >= 0.70 else 'NOT HELD'}**.",
          f"- Strict temporal variant (peak before the episode's first pad touch, or exactly one pad): {fr(ks, n)}.",
          '- Per arm (descriptive): ' + '; '.join(f'{a} {fr(*a1[a][:2])}' for a in ARMS) + '.', '']
    # ---------------- PART 2
    L += ['## PART 2 - can the benchmark score it? (read-only)', '',
          '### 2a. The load case in the scorer (ManiPhysicsBench db717ec, unchanged)', '',
          '`maniphysics/assessment/core/events.py` (event extraction):', '', '```python']
    L += lines(AS / 'core/events.py', 4, 4) + lines(AS / 'core/events.py', 17, 66)
    L += ['```', '', '`maniphysics/assessment/grasp.py` (0.2 s hold, drift limit for chicken-egg):', '', '```python']
    L += lines(AS / 'grasp.py', 8, 8) + lines(AS / 'grasp.py', 15, 30)
    L += ['```', '', '`maniphysics/assessment/core/reference_contact.py` (the FE case that is solved):', '', '```python']
    L += lines(AS / 'core/reference_contact.py', 9, 22)
    L += ['```', '',
          '**Reading.** The scorer does **not** accept a one-sided or egg-against-surface load.',
          '- The only force it reads is `min(contact_f_L, contact_f_R)`, the smaller of the two pad-vs-egg forces '
          '(events.py line 27). It is zero whenever one pad is off the egg. The carton, palm, finger-side and link '
          'contacts never enter it.',
          '- An event needs both pads on the egg for 0.2 s (`max_sustained` over `ceil(0.2 * 500)` = 100 substeps), '
          'with each pad drifting <= 0.5115 mm and the jaw axis turning <= 5 deg.',
          '- The FE case is two pads closing along their own directions (`prepare` raises "two contacts and closing '
          'directions required" otherwise). No support surface is modelled.',
          '- An episode whose only load is the carton press therefore has no event. It is reported as '
          '`no_eligible_stable_bilateral_grasp` (unknown), whatever the press force.', '',
          '### 2b. Not scored. What would be needed (code changes, so stopped here as the brief says)', '',
          '1. **Recorder:** per-substep contact points, normals and forces for the egg-vs-carton contact and the '
          'egg-vs-robot (palm / finger side / link) contact. Today only the summed normal force per class is logged '
          '(F2 egg/ files), not where it acts.',
          '2. **Event extraction:** a new event type, "robot contact + support contact, sustained", with its own '
          'stability rule. It would replace `min(f_L, f_R)` with the robot-side force and the support reaction.',
          '3. **FE case:** a load case with one indenter (palm or finger-side geometry) pushing the egg onto a support '
          'shaped and stiff like the molded-pulp carton cell. `reference_contact.prepare` accepts only two opposed '
          'pads and no support.',
          '4. **Validation:** damage thresholds for that case are not covered by the current verified ranges, so '
          'results would be `unknown` until the case is validated.', '']
    # ---------------- PART 3
    L += ['## PART 3 - closing time per arm (F2 logs)', '',
          'Stable grasp = start of the scorer\'s first eligible event after the first CLOSING COMMAND (NOTES item 11). '
          'Time in s; median [quartiles].', '',
          '| arm | episodes with a stable grasp | closing time (s) | F1 proxy GRASP time (s), beside | '
          'closing commands / episode | reopened before grasping (>= 1) | reopen count, grasped episodes | '
          'reopen count, no stable grasp |', '|---|---|---|---|---|---|---|---|']
    for a in ARMS:
        X = by[a]
        G = [r for r in X if num(r['closing_time_s']) is not None]
        L.append(f"| {a} | {len(G)}/{len(X)} | {q([num(r['closing_time_s']) for r in G])} | "
                 f"{q([num(r['proxy_grasp_time_s']) for r in X])} | {q([num(r['closing_commands']) for r in X])} | "
                 f"{fr(sum(int(r['reopen_before_grasp']) >= 1 for r in G), len(G))} | "
                 f"{q([num(r['reopen_before_grasp']) for r in G])} | "
                 f"{q([num(r['reopen_before_grasp']) for r in X if num(r['closing_time_s']) is None])} |")
    L.append('')
    out.write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
