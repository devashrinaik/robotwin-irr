"""N26-F block C runner (Amendment 1). Imports tools/n26f/n26f_runner.py (Wrist, child) and tools/n26d/n26d_runner.py
(Mass mixin: body mass and principal inertia x K at the first install_hook after the restore, undone after the episode)
UNCHANGED.  Arms (pi05_libero, stored offset (-20, 0) mm, T25-D's Offset):
  OFF3  = T25-D Offset (3 N from the fork);  OFF2 = the same with CAP3 = 2.0 for the episode (nothing else changed);
  OFF20 = N26-C Offset20 (CAP3 = 20).  All with --mass K (default 1).
usage: envs/libero/bin/python tools/n26f/p5_runner.py --child K --nw 1 --stage S --task T --mode fp:DIR --arms OFF3,OFF2,OFF20
       --seeds .. --port P --mass K"""
import argparse, sys
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26f')); sys.path.insert(0, str(MPB / 'tools/n26d'))
import n26f_runner as NF  # noqa: E402
import n26d_runner as D  # noqa: E402  (unchanged)
R = NF.R


class Offset2(R.Offset):
    """OFF2: T25-D's Offset with CAP3 = 2.0 N for this episode (restored afterwards)."""

    def run(self):
        old = R.CAP3
        R.CAP3 = 2.0
        try:
            return super().run()
        finally:
            R.CAP3 = old


class OFF3(NF.Wrist, D.Mass, R.Offset):
    pass


class OFF2(NF.Wrist, D.Mass, Offset2):
    pass


class OFF20(NF.Wrist, D.Mass, NF.N.Offset20):
    pass


def make(arm, env, client, tools, seed, out, fork):
    return {'OFF3': OFF3, 'OFF2': OFF2, 'OFF20': OFF20}[arm](env, client, tools, seed, arm, out, snap=fork)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--child', type=int, required=True); ap.add_argument('--nw', type=int, required=True)
    ap.add_argument('--stage', required=True); ap.add_argument('--task', required=True); ap.add_argument('--mode', required=True)
    ap.add_argument('--arms', required=True); ap.add_argument('--seeds', required=True)
    ap.add_argument('--port', type=int, required=True); ap.add_argument('--mass', type=float, default=1.0)
    a = ap.parse_args()
    arms = a.arms.split(',')
    assert all(x in ('OFF3', 'OFF2', 'OFF20') for x in arms) and a.mode.startswith('fp:'), (arms, a.mode)
    assert R.CAP3 == 3.0 and NF.R is D.R, (R.CAP3,)
    D.K = a.mass
    NF.make = make
    sys.exit(NF.child(a.child, a.nw, a.stage, a.task, a.mode, arms, [int(x) for x in a.seeds.split(',')], a.port))
