"""N27-A Part 0b: in every arm folder with a <arm>.PASSED marker (all checks passed), delete, in each cache/<id>/case/ and
cache/<id>/febio/, the files NOT listed in that entry's artifacts.json (the rule of N26-D's scorer and tools/n26d/part0a.py).
Entries without artifacts.json are left whole. Everything listed in artifacts.json and every file outside case/ and febio/
is kept. Refuses an arm that any process has open as cwd/cmdline. usage: python3 tools/n27a/p0b.py [--delete]"""
import json, os, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
dele = '--delete' in sys.argv
refs = []
for p in Path('/proc').iterdir():
    if p.name.isdigit():
        try:
            refs.append(os.readlink(p / 'cwd')); refs.append((p / 'cmdline').read_bytes().decode(errors='replace'))
        except OSError:
            pass
tot_f = tot_b = 0
lines = []
for m in sorted(MPB.glob('results/*/assessment/*.PASSED')):
    A = m.with_suffix('')
    if not (A / 'cache').is_dir():
        continue
    if any(str(A) in r for r in refs):
        lines.append(f'{A.relative_to(MPB)}: in use by a process, skipped'); continue
    nf = nb = keep = 0
    for e in sorted((A / 'cache').iterdir()):
        art = e / 'artifacts.json'
        if not art.exists():
            keep += 1; continue
        listed = set(json.loads(art.read_text()))
        for sub in ('case', 'febio'):
            d = e / sub
            if d.is_dir():
                for f in d.iterdir():
                    if f.is_file() and f'{sub}/{f.name}' not in listed:
                        nb += f.stat().st_size; nf += 1
                        if dele:
                            os.remove(f)
    tot_f += nf; tot_b += nb
    lines.append(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {'DELETED' if dele else 'DRY RUN'} {A.relative_to(MPB)}: "
                 f"case/ and febio/ files not in artifacts.json: {nf} files, {nb / 1e9:.2f} GB; entries without artifacts.json left whole: {keep}")
lines.append(f"TOTAL {'deleted' if dele else 'would delete'}: {tot_f} files, {tot_b / 1e9:.2f} GB")
print('\n'.join(lines))
if dele:
    with open(MPB / 'results/n27a/deletions.log', 'a') as f:
        f.write('\n'.join(lines) + '\n')
