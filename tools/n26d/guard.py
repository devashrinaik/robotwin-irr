"""N26-D Part 0d disk guard (approved): every 5 min, if /ssd_4TB free < 35 GB, move queries/ folders of finished arms to
/hdd_10tb/devashri/mpb_moved_2026-11-25/<path relative to /ssd_4TB/devashri/mpb> the verified way: copy every file,
sha256 of source and copy compared file by file, then (only if all match) remove the source folder and leave
<arm>/MOVED.md naming the destination and the checksum list (<dest>/SHA256SUMS). Oldest arms first, until free >= 40 GB
(FLAG) or nothing is left. Finished arm = a queries/ folder under results/{t25c,t25d,n26c,n26d}/p*_*/<ARM>/ whose part's
launcher has ended (its p<k>/launch.log has '<part> END'); never an arm of a running launch. Exits when the file
results/n26d/DONE.md exists. Log: results/n26d/moves.log.  usage: python3 tools/n26d/guard.py"""
import hashlib, os, shutil, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); DST = Path('/hdd_10tb/devashri/mpb_moved_2026-11-25')
LOG = MPB / 'results/n26d/moves.log'
TRIG, TARGET = 35, 40


def ev(m):
    with LOG.open('a') as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}\n")


def free():
    return shutil.disk_usage('/ssd_4TB').free / 1e9


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ended(job, stage):
    part = stage.split('_')[0]
    f = MPB / 'results' / job / part / 'launch.log'
    if job in ('t25c', 't25d'):                                       # their launches ended on 25 Nov
        return True
    return f.exists() and f' {part} END ' in f.read_text()


def candidates():
    out = []
    for job in ('t25c', 't25d', 'n26c', 'n26d'):
        for q in (MPB / 'results' / job).glob('p*_*/*/queries'):
            if q.is_dir() and not (q.parent / 'MOVED.md').exists() and ended(job, q.parent.parent.name):
                out.append(q)
    return sorted(out, key=lambda q: q.stat().st_mtime)


def move(q):
    rel = q.relative_to(MPB); d = DST / rel
    if shutil.disk_usage('/hdd_10tb').free < 2 * sum(f.stat().st_size for f in q.rglob('*') if f.is_file()) + 20e9:
        ev(f'SKIP {rel}: /hdd_10tb too full'); return False
    d.mkdir(parents=True, exist_ok=True)
    files = sorted(f for f in q.rglob('*') if f.is_file())
    sums = []
    for f in files:
        t = d / f.relative_to(q); t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, t)
        a, b = sha(f), sha(t)
        if a != b:
            ev(f'CHECKSUM MISMATCH {f} -> {t}; source kept, stop'); return False
        sums.append(f'{a}  {f.relative_to(q)}')
    (d / 'SHA256SUMS').write_text('\n'.join(sums) + '\n')
    n = sum(f.stat().st_size for f in files)
    shutil.rmtree(q)
    (q.parent / 'MOVED.md').write_text(f"# queries/ moved ({time.strftime('%Y-%m-%d %H:%M:%S')}, N26-D Part 0d)\n\n"
                                       f"- from: {q}\n- to: {d}\n- {len(files)} files, {n / 1e9:.2f} GB, every file's sha256 compared "
                                       f"after the copy (list: {d / 'SHA256SUMS'}), then the source removed.\n")
    ev(f'MOVED {rel} -> {d}: {len(files)} files, {n / 1e9:.2f} GB, checksums match; free now {free():.1f} GB')
    return True


ev(f'guard START (trigger < {TRIG} GB, target {TARGET} GB); free {free():.1f} GB')
while not (MPB / 'results/n26d/DONE.md').exists():
    if free() < TRIG:
        ev(f'free {free():.1f} GB < {TRIG} GB: moving queries/ of finished arms')
        for q in candidates():
            if free() >= TARGET:
                break
            if not move(q):
                break
        ev(f'pass done; free {free():.1f} GB')
    time.sleep(300)
ev('guard END (DONE.md present)')
