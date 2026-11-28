"""N26-F Part 2a: download gs://openpi-assets/checkpoints/pi0_libero (public, anonymous, no token) with openpi's own
openpi.shared.download.maybe_download into $OPENPI_DATA_HOME/openpi-assets/checkpoints/pi0_libero
(= external/openpi_data/openpi-assets/checkpoints/pi0_libero).
FLAG: /usr/bin/gsutil exists; openpi routes openpi-assets through gsutil, which keeps state under ~/.gsutil (/home: not
allowed). So shutil.which('gsutil') is made to return None inside openpi's download module only: openpi then takes its own
documented fallback (gcsfs via fsspec), called with token='anon'.
Parent: starts only if /ssd_4TB free >= 45 GB; polls every 5 s; stops the child (SIGTERM by pid) if free < 30 GB.
On success: size and a file listing -> results/n26f/pi0_download.md.
usage: source env.sh; python3 tools/n26f/download_pi0.py"""
import os, shutil, signal, subprocess, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb'); OUT = MPB / 'results/n26f'
LOG = OUT / 'pi0_download.log'
URL = 'gs://openpi-assets/checkpoints/pi0_libero'
DST = MPB / 'external/openpi_data/openpi-assets/checkpoints/pi0_libero'
CHILD = r'''
import shutil as _s, logging
logging.basicConfig(level=logging.INFO)
from openpi.shared import download as d
_w = _s.which
d.shutil.which = lambda n, *a, **k: None if n == 'gsutil' else _w(n, *a, **k)
p = d.maybe_download("%s", token="anon")
print("LOCAL", p, flush=True)
''' % URL


def ev(m):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}"
    print(line, flush=True)
    with LOG.open('a') as f:
        f.write(line + '\n')


def free():
    return shutil.disk_usage('/ssd_4TB').free / 1e9


if __name__ == '__main__':
    assert os.environ.get('OPENPI_DATA_HOME') == str(MPB / 'external/openpi_data'), 'source env.sh first'
    if free() < 45:
        ev(f'NOT STARTED: /ssd_4TB free {free():.1f} GB < 45 GB'); sys.exit(2)
    env = {k: v for k, v in os.environ.items() if k not in ('HF_TOKEN', 'HF_TOKEN_PATH', 'GOOGLE_APPLICATION_CREDENTIALS')}
    env['HF_HUB_OFFLINE'] = '1'
    ev(f'START free={free():.1f} GB url={URL} dst={DST}')
    p = subprocess.Popen(['nice', '-n', '19', 'ionice', '-c', '3', str(MPB / 'envs/openpi/bin/python'), '-c', CHILD],
                         env=env, stdout=(OUT / 'pi0_download.out').open('a'), stderr=subprocess.STDOUT, start_new_session=True)
    ev(f'child pid {p.pid}')
    while p.poll() is None:
        if free() < 30:
            ev(f'STOP: free {free():.1f} GB < 30 GB -> SIGTERM {p.pid}'); os.kill(p.pid, signal.SIGTERM); p.wait(); sys.exit(3)
        time.sleep(5)
    ev(f'child rc={p.returncode} free={free():.1f} GB')
    if p.returncode != 0 or not DST.exists():
        sys.exit(1)
    files = sorted(f for f in DST.rglob('*') if f.is_file())
    tot = sum(f.stat().st_size for f in files)
    with (OUT / 'pi0_download.md').open('w') as f:
        f.write(f'# pi0_libero download ({time.ctime()})\n\nsource {URL} (anonymous), destination {DST.relative_to(MPB)}\n\n'
                f'**{len(files)} files, {tot / 1e9:.3f} GB ({tot} bytes)**\n\n| file | bytes |\n|---|---|\n')
        for x in files:
            f.write(f'| {x.relative_to(DST)} | {x.stat().st_size} |\n')
    ev(f'DONE {len(files)} files {tot / 1e9:.3f} GB')
