"""N27-F black box = tools/n27a/blackbox.py copied; only the output path changed.
N27-B black box (3d). Every 30 s append one line to /hdd_10tb/devashri/mpb_n27a/blackbox.tsv and force it to disk
(flush + fsync): time, load averages, MemAvailable, per card temperature / power draw / utilisation / memory used / fan,
CPU package temperatures (coretemp hwmon, the source `sensors` reads), number of our processes (uid = ours).
Stops when the watched pid (the N27-B driver) is gone. Run at nice 19, ionice -c 3.
usage: python3 tools/n27a/blackbox.py --watch PID"""
import argparse, os, subprocess, time
from pathlib import Path

OUT = Path('/hdd_10tb/devashri/mpb_n27f/blackbox.tsv')                         # N27-F: only change
COLS = ['time', 'load1', 'load5', 'load15', 'memavail_gb',
        'g0_temp_c', 'g0_power_w', 'g0_util_pct', 'g0_mem_mib', 'g0_fan_pct',
        'g1_temp_c', 'g1_power_w', 'g1_util_pct', 'g1_mem_mib', 'g1_fan_pct',
        'cpu_pkg_temps_c', 'our_procs', 'note']


def alive(pid):
    try:
        os.kill(pid, 0); return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def gpus():
    try:
        q = subprocess.run(['nvidia-smi', '--query-gpu=index,temperature.gpu,power.draw,utilization.gpu,memory.used,fan.speed',
                            '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20).stdout
        d = {}
        for l in q.strip().splitlines():
            x = [s.strip() for s in l.split(',')]
            d[int(x[0])] = x[1:]
        return [v for i in (0, 1) for v in d.get(i, ['NA'] * 5)], ''
    except Exception as ex:
        return ['NA'] * 10, f'nvidia-smi: {type(ex).__name__}'


def cpu_temps():
    t = []
    for h in sorted(Path('/sys/class/hwmon').glob('hwmon*')):
        try:
            if (h / 'name').read_text().strip() != 'coretemp':
                continue
            for f in sorted(h.glob('temp*_label')):
                if f.read_text().startswith('Package'):
                    t.append(f'{int((h / f.name.replace("_label", "_input")).read_text()) / 1000:.0f}')
        except OSError:
            pass
    return '/'.join(t) or 'NA'


def ours():
    me, n = os.getuid(), 0
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                if p.stat().st_uid == me:
                    n += 1
            except OSError:
                pass
    return n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--watch', type=int, required=True)
    a = ap.parse_args()
    new = not OUT.exists()
    with OUT.open('a') as f:
        if new:
            f.write('\t'.join(COLS) + '\n')
        f.write('\t'.join([time.strftime('%Y-%m-%d %H:%M:%S')] + ['-'] * (len(COLS) - 2) + [f'start watch={a.watch} pid={os.getpid()}']) + '\n')
        f.flush(); os.fsync(f.fileno())
        while alive(a.watch):
            l1, l5, l15 = os.getloadavg()
            ma = int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 1e6
            g, note = gpus()
            f.write('\t'.join([time.strftime('%Y-%m-%d %H:%M:%S'), f'{l1:.2f}', f'{l5:.2f}', f'{l15:.2f}', f'{ma:.1f}']
                              + g + [cpu_temps(), str(ours()), note]) + '\n')
            f.flush(); os.fsync(f.fileno())
            for _ in range(30):
                if not alive(a.watch):
                    break
                time.sleep(1)
        f.write('\t'.join([time.strftime('%Y-%m-%d %H:%M:%S')] + ['-'] * (len(COLS) - 2) + ['stop: watched pid gone']) + '\n')
        f.flush(); os.fsync(f.fileno())


if __name__ == '__main__':
    main()
