"""M25-C: which seeds came from the continuation (second) launch of a part.
Second-launch start = the first 'PART START server' line in results/m25c/PART_cont.out (None if no continuation).
A seed counts as second-launch if any of its arm trajectories was written at or after that time."""
import os, re, time
from pathlib import Path
M = Path('/ssd_4TB/devashri/mpb/results/m25c')


def cont_start(part):
    f = M / f'{part}_cont.out'
    if not f.exists():
        return None
    for l in open(f):
        m = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) ' + part + r' START server', l)
        if m:
            return time.mktime(time.strptime(m.group(1), '%Y-%m-%d %H:%M:%S'))
    return None


def second(rows, part, key):
    """rows: dicts with 'trajectory' and the grouping keys; returns {group: sorted seeds from the second launch}."""
    t0 = cont_start(part); out = {}
    if t0 is None:
        return out
    for r in rows:
        if os.path.getmtime(r['trajectory']) >= t0:
            out.setdefault(r[key], set()).add(r['seed'])
    return {k: sorted(v) for k, v in out.items()}
