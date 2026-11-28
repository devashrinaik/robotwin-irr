"""M25-E Part 0 = tools/n25c/move.py copied (N25-C's not edited); changes marked M25-E: items = the queries/ folders
of the finished N25-C and M25-C arms (results/n25c/*/<ARM>/queries, results/m25c/*/<ARM>/queries); log results/m25e/move.log.
N25-C docstring follows.
N25-C Part 0: copy approved folders to the HDD, verify every file's sha256, then remove the source.
A MOVED.md is left at each source path. Any mismatch: keep the source, report. Log: results/n25c/move.log"""
import hashlib, json, os, shutil, sys, time
from pathlib import Path
R = Path('/ssd_4TB/devashri/mpb/results')
DST = Path('/hdd_10tb/devashri/mpb_moved_2026-11-25/results')
LOG = Path('/ssd_4TB/devashri/mpb/results/m25e/move.log')   # M25-E
EXCL = {'PARENT', 'PARENT2'}          # brief: do not move PARENT/PARENT2 (incl. their queries)
items = sorted(d for f in ('n25c', 'm25c') for d in (R / f).glob('*/*/queries')
               if d.is_dir() and not (d / 'MOVED.md').exists())                       # M25-E

def log(m):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}"
    print(line, flush=True)
    with LOG.open('a') as fh: fh.write(line + '\n')

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for c in iter(lambda: fh.read(1 << 22), b''): h.update(c)
    return h.hexdigest()

bad = 0; tot = 0
for src in items:
    if not src.is_dir() or src.is_symlink():
        log(f'SKIP {src}: not a directory'); continue
    rel = src.relative_to(R); dst = DST / rel
    files = [p for p in src.rglob('*') if p.is_file() and not p.is_symlink()]
    links = [p for p in src.rglob('*') if p.is_symlink()]
    if links:
        log(f'KEEP {src}: contains {len(links)} symlinks; not moved'); bad += 1; continue
    size = sum(p.stat().st_size for p in files)
    free = shutil.disk_usage('/hdd_10tb').free
    if free < size + 20 * 2**30:
        log(f'STOP: HDD free {free/2**30:.1f} GB too low for {src}'); sys.exit(3)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        log(f'KEEP {src}: destination exists already ({dst})'); bad += 1; continue
    shutil.copytree(src, dst, symlinks=True, copy_function=shutil.copy2)
    mism = []
    for p in files:
        q = dst / p.relative_to(src)
        if not q.is_file() or sha(p) != sha(q): mism.append(str(p))
    nd = sum(1 for p in dst.rglob('*') if p.is_file())
    if mism or nd != len(files):
        log(f'MISMATCH {src}: {len(mism)} files differ, dst files {nd} vs src {len(files)}; SOURCE KEPT'); bad += 1; continue
    shutil.rmtree(src)
    src.mkdir()
    (src / 'MOVED.md').write_text(
        f'# MOVED (M25-E Part 0, {time.strftime("%Y-%m-%d %H:%M %Z")})\n\n'
        f'The contents of `{src}` ({len(files)} files, {size/2**30:.2f} GiB) were moved to\n`{dst}`.\n'
        f'Method: copy, sha256 of every file compared source vs copy (all {len(files)} equal), then source removed.\n')
    tot += size
    log(f'MOVED {src} -> {dst}: {len(files)} files {size/2**30:.2f} GiB, sha256 all equal')
log(f'DONE moved {tot/2**30:.2f} GiB; problems {bad}')
sys.exit(1 if bad else 0)
