"""N26-F Part 3a: pi0's stored offset = M25-H's rule unchanged (per-axis median of the offsets SEARCH accepted on seeds 0-9;
none accepted -> (0, 0), FLAG as M25-H), from results/n26f/p3_calib_<OBJ>/w*.jsonl -> results/n26f/memory_pi0.json.
usage: python3 tools/n26f/memo_pi0.py OBJ ; exit 1 if fewer than 10 SEARCH episodes (seeds without a fork point counted as
missing; listed)"""
import json, statistics, sys
from pathlib import Path
F = Path('/ssd_4TB/devashri/mpb/results/n26f'); o = sys.argv[1]
ep, nofp = {}, []
for p in (F / f'p3_calib_{o}').glob('w*.jsonl'):
    for l in open(p):
        r = json.loads(l)
        if r.get('kind') == 'episode' and r['arm'] == 'SEARCH' and r['seed'] < 10:
            ep[r['seed']] = r['search']['accepted']
        if r.get('kind') == 'no_fork_point':
            nofp.append(r['seed'])
acc = [a for a in ep.values() if a is not None]
off = [statistics.median(a[0] for a in acc), statistics.median(a[1] for a in acc)] if acc else [0.0, 0.0]
out = dict(calibration_object=o, offset_mm=[float(x) for x in off], accepted=acc, seeds=sorted(ep), n_accepted=len(acc),
           seeds_without_fork_point=sorted(set(nofp)), pi05_offset_mm=[-20.0, 0.0], rule='M25-H: per-axis median of accepted offsets on seeds 0-9')
(F / 'memory_pi0.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out))
sys.exit(1 if len(ep) + len(set(nofp)) < 10 else 0)
