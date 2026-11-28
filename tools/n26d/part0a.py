"""N26-D Part 0a (approved): in results/t25c/assessment/CherryTomatoW30L40_CEN3 delete the solver's temporary case files =
in each cache/<id>/case/ the files NOT listed in that entry's artifacts.json (the arm_done rule of every earlier job).
Entries without artifacts.json (solve unfinished at the T25-C cap) are left whole. Kept: everything listed in
artifacts.json and every file outside case/ (verdict, curve, grasp, provenance, direct_*, inputs.json, ...).
Refuses to run if any process has its cwd or an open file under the folder.
usage: python3 tools/n26d/part0a.py [--delete]   (default: dry run) ; log results/n26d/deletions.log"""
import json, os, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); A = MPB / 'results/t25c/assessment/CherryTomatoW30L40_CEN3'
for p in Path('/proc').iterdir():
    if p.name.isdigit():
        try:
            refs = [os.readlink(p / 'cwd')] + [os.readlink(f) for f in (p / 'fd').iterdir()]
        except (FileNotFoundError, PermissionError, ProcessLookupError, NotADirectoryError):
            continue
        if any(r.startswith(str(A)) for r in refs):
            sys.exit(f'process {p.name} uses {A}; nothing deleted')
dele = '--delete' in sys.argv
nf = nb = keep_entries = 0
for e in sorted((A / 'cache').iterdir()):
    art = e / 'artifacts.json'
    if not art.exists():
        keep_entries += 1; continue
    keep = set(json.loads(art.read_text()))
    case = e / 'case'
    if not case.is_dir():
        continue
    for f in case.iterdir():
        if f.is_file() and f'case/{f.name}' not in keep:
            nb += f.stat().st_size; nf += 1
            if dele:
                os.remove(f)
line = (f"{time.strftime('%Y-%m-%d %H:%M:%S')} {'DELETED' if dele else 'DRY RUN'} {A.relative_to(MPB)}: case/ files not in artifacts.json: "
        f"{nf} files, {nb / 1e9:.2f} GB; entries without artifacts.json left whole: {keep_entries}")
print(line)
if dele:
    (MPB / 'results/n26d').mkdir(exist_ok=True)
    with (MPB / 'results/n26d/deletions.log').open('a') as fh:
        fh.write(line + '\n')
