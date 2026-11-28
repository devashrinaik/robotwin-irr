"""N26-F Part 3 runner. Imports tools/n26f/n26f_runner.py and tools/m25h/m25h_runner.py UNCHANGED.
  SEARCH  M25-H's calibration arm (class Search: touch search over the 17 offsets at the first closing command, 3 N),
          unchanged, with the per-step wrist log (n26f_runner.Wrist); forked from Part 2's pi0 REC fork points.
  OFF3P   T25-D's Offset with pi0's own stored offset (n26f_runner.OFF3P; --offset-json results/n26f/memory_pi0.json).
usage: envs/libero/bin/python tools/n26f/p3_runner.py --child K --nw 1 --stage S --task T --mode fp:DIR --arms SEARCH|OFF3P
       --seeds .. --port P [--offset-json FILE]"""
import argparse, json, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26f')); sys.path.insert(0, str(MPB / 'tools/m25h'))
import n26f_runner as NF  # noqa: E402  (unchanged)
import m25h_runner as H  # noqa: E402  (unchanged)


class SEARCH(NF.Wrist, H.Search):
    pass


_make = NF.make


def make(arm, env, client, tools, seed, out, fork):
    if arm == 'SEARCH':
        return SEARCH(env, client, tools, seed, 'SEARCH', out, snap=fork)
    return _make(arm, env, client, tools, seed, out, fork)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True); ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', required=True); ap.add_argument('--task', required=True); ap.add_argument('--mode', required=True)
    ap.add_argument('--arms', required=True); ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True); ap.add_argument('--offset-json', default=None)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in ('SEARCH', 'OFF3P') for x in arms) and a.mode.startswith('fp:'), (arms, a.mode)
    H.E.TASK = a.task
    NF.make = make
    if 'OFF3P' in arms and not a.offset_json:
        a.offset_json = str(MPB / 'results/n26f/memory_pi0.json')        # Part 3b default: pi0's stored offset
    if a.offset_json:
        NF.OFFP = tuple(float(x) for x in json.loads(Path(a.offset_json).read_text())['offset_mm'])
    assert ('OFF3P' in arms) == (NF.OFFP is not None)
    sys.exit(NF.child(a.child, a.nw, a.stage, a.task, a.mode, arms, [int(x) for x in a.seeds.split(',')], a.port))
