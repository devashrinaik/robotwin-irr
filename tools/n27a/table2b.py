"""N27-B Part 2 tables = tools/n27a/table2.py (UNCHANGED, read and run here with three textual substitutions):
  1. episodes come from every w*.jsonl (NUL tolerant: the 01:13 crash left a NUL tail in I/w0.jsonl) of <block>, then
     <block>_redo, _redo2, ... ; a row in a later stage replaces the same (arm, mass, seed) of an earlier one (a _redo row
     exists only where the earlier stage's files for that seed do not load, N27-B Step 1);
  2. each episode's files are read from the stage its row came from;
  3. the table lists every episode taken from a _redo stage, and why.
usage: envs/libero/bin/python -I tools/n27a/table2b.py [block]   (writes results/n27a/PART2.md, both blocks)"""
from pathlib import Path

SRC = Path('/ssd_4TB/devashri/mpb/tools/n27a/table2.py').read_text()

OLD_LOAD = SRC[SRC.index('def load(block):'):SRC.index('def extra(')]
NEW_LOAD = '''def load(block):
    out = {}
    for st in [block] + [block + '_redo' + ('' if i == 1 else str(i)) for i in range(1, 6)]:
        for f in sorted((H / st).glob('w*.jsonl')):
            for l in f.read_bytes().replace(b'\\0', b'').decode(errors='replace').splitlines():
                try:
                    r = json.loads(l)
                except ValueError:
                    continue
                if r.get('kind') == 'episode':
                    r['stage'] = st
                    key = (r['arm'], r['mass_scale'], r['seed'])
                    if st != block:
                        REDO.append(f"{block} x{r['mass_scale']:g} seed {r['seed']} {r['arm']}: from stage {st} "
                                    f"(earlier stage's files for this seed did not load after the 01:13 reboot, or were absent with no row)")
                    out[key] = r
    return out


REDO = []


'''
OLD_CALL = "r['x' + a] = extra(blk, k, a, s, fl, ep.get('response'))"
NEW_CALL = "r['x' + a] = extra(ep.get('stage', blk), k, a, s, fl, ep.get('response'))"
OLD_WRITE = "Path('/ssd_4TB/devashri/mpb/results/n27a/PART2.md').write_text("
NEW_WRITE = ("L += ['', '## Episodes run again under a _redo stage (N27-B)\\n'] + ([f'- {x}' for x in REDO] or ['- none'])\n"
             "L += ['', 'Code: tools/n27a/table2.py read through tools/n27a/table2b.py (N27-B); runner tools/n27a/n27b_runner.py from 01:4x on 27 Nov (durable writes), tools/n27a/n27a_runner.py before.']\n"
             + OLD_WRITE)
for a, b in ((OLD_LOAD, NEW_LOAD), (OLD_CALL, NEW_CALL), (OLD_WRITE, NEW_WRITE)):
    assert SRC.count(a) == 1, a[:60]
    SRC = SRC.replace(a, b)
exec(compile(SRC, 'table2.py (via table2b.py)', 'exec'), {'__name__': '__main__'})
