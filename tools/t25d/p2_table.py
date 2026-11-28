"""T25-D: = tools/t25c/p2_table.py copied (not edited); paths results/t25d, queue of tools/t25d/score.py.
T25-C Part 2 table (CPU, read only): per queue item, state and counts, raw and coupled verdicts.
Finished arm: results/t25c/assessment/<folder>/summary.json (after the scorer's donor pass). Running / stopped arm:
its direct_*.json files with inputs.json (no donor pass yet: counts marked partial).
Per arm and verdict kind: grasps scored; per-grasp safe / damaged / unknown; episodes with >= 1 scored grasp;
successes with no damaged grasp; successes with every grasp safe (needs >= 1 grasp and complete coverage, as the
benchmark's aggregate)."""
import json, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); A = MPB / 'results/t25d/assessment'
sys.argv = ['x']; sys.path.insert(0, str(MPB / 'tools/t25d'))
import score as Q  # noqa: E402  (QUEUE only; nothing runs on import)
log = (MPB / 'results/t25d/score_events.log').read_text() if (MPB / 'results/t25d/score_events.log').exists() else ''


def episodes(d):
    """[(success, coverage_ok, [(raw status, coupled status), ...] or None if not scored yet)]"""
    if (d / 'summary.json').exists():
        S = json.loads((d / 'summary.json').read_text())['episodes']
        return [(bool(e['task_success']), not e['coverage_reasons'] and e.get('unassessed_grasps', 0) == 0,
                 [(g['raw_verdict']['status'], g['verdict']['status']) for g in e.get('grasp_results', [])]) for e in S], 'final'
    if not (d / 'inputs.json').exists():
        return [], 'none'
    I = json.loads((d / 'inputs.json').read_text()); out = []
    for i, e in enumerate(I):
        f = d / f'direct_{i:05d}.json'
        G = [(g['raw_verdict']['status'], g['verdict']['status']) for g in json.loads(f.read_text())] if f.exists() else None
        out.append((bool(e['task_success']), not e['coverage_reasons'], G))
    return out, 'partial'


def counts(E, k):
    sc = [x for x in E if x[2] is not None]
    g = [s[k] for x in sc for s in x[2]]
    nd = sum(1 for x in sc if x[0] and not any(s[k] == 'damaged' for s in x[2]))
    al = sum(1 for x in sc if x[0] and x[2] and x[1] and all(s[k] == 'safe' for s in x[2]))
    return (f"{len(g)} | {g.count('safe')} / {g.count('damaged')} / {g.count('unknown')} | {sum(1 for x in sc if x[2])} | "
            f"{nd} | {al}"), len(sc), sum(x[0] for x in sc)


print('| # | arm | state | episodes scored / in arm | successes (scored eps) | verdict | grasps scored | grasps safe / damaged / unknown | episodes with a scored grasp | successes with no damaged grasp | successes with every grasp safe |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for i, (label, *_r) in enumerate(Q.QUEUE, 1):
    dirs = sorted([p for p in A.glob(f'{label}*') if p.is_dir() and (p.name == label or p.name.startswith(label + '_r'))], key=lambda p: p.stat().st_mtime)
    if not dirs:
        print(f'| {i} | {label} | not started | | | | | | | | |'); continue
    d = dirs[-1]; E, kind = episodes(d)
    st = ('checks passed' if (A / f'{label}.PASSED').exists() else
          ('finished, checks NOT passed' if kind == 'final' else ('running' if f'START {d.name} ' in log and f'{d.name} rc=' not in log and f'CAP {d.name}' not in log and f'HALT {d.name}' not in log else 'stopped (partial)')))
    for k, nm in ((0, 'raw'), (1, 'coupled')):
        c, n, s = counts(E, k)
        print(f"| {i} | {label} (folder {d.name}) | {st}{'' if kind == 'final' else ', counts partial'} | {n} / {len(E)} | {s} | {nm} | {c} |")
