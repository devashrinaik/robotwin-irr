"""M25-H: memory offset per food = per-axis median of the offsets SEARCH accepted on seeds 0-9 (results/m25h/p1_<food>/w*.jsonl).
No accepted offset on 0-9 -> (0, 0) (FLAG). Writes results/m25h/p1/memory.json; exit 1 if a food has fewer than 10 SEARCH episodes."""
import json, statistics, sys
from pathlib import Path
R = Path('/ssd_4TB/devashri/mpb/results/m25h')
out, bad = {}, False
for f in ('Potato', 'Walnut', 'CherryTomatoW30L40'):
    ep = {}
    for p in (R / f'p1_{f}').glob('w*.jsonl'):
        for l in open(p):
            r = json.loads(l)
            if r.get('kind') == 'episode' and r['arm'] == 'SEARCH' and r['seed'] < 10:
                ep[r['seed']] = r['search']['accepted']
    acc = [a for a in ep.values() if a is not None]
    off = [statistics.median(a[0] for a in acc), statistics.median(a[1] for a in acc)] if acc else [0.0, 0.0]
    out[f] = dict(offset_mm=[float(x) for x in off], accepted=acc, seeds=sorted(ep), n_accepted=len(acc))
    bad |= len(ep) < 10
(R / 'p1').mkdir(exist_ok=True)
(R / 'p1/memory.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: (v['offset_mm'], v['n_accepted'], len(v['seeds'])) for k, v in out.items()}))
sys.exit(1 if bad else 0)
