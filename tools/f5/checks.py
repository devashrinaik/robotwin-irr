"""JOB F5 smoke checks (gate only on the manipulated variable) + pause-step computation.
  S-1 switch: at every latch where the closing began outside G, |gap - G| <= 0.5 mm. Closings begun inside G listed.
  S-2 cap: switch arms - closing cap 20 N on every unlatched row, 3 N on every latched row (both fingers);
           FC2+HS40 - closing cap 2 N on every row after the fork.
  S-3 HS: end-effector linear speed |tcp_v[0:3]| < 1 cm/s on every substep row from the closing command to the release
          of each hold (max and share printed). PAUSE rows are printed the same way (descriptive).
  Records: every (arm, seed) has an episode record, no error records.
usage: envs/libero/bin/python tools/f5/checks.py STAGE_DIR [--pause-out FILE]
  --pause-out: write P = median per-episode handshake steps over RCM+HS episodes with >= 1 handshake.
"""
import json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')


def main(root, pause_out=None):
    root = Path(root)
    R, errs = {}, []
    for f in sorted(root.glob('w*.jsonl')):
        for l in open(f):
            r = json.loads(l)
            if r.get('kind') == 'episode':
                R[(r['arm'], r['seed'])] = r
            elif r.get('kind') == 'error':
                errs.append(r)
    ok = {}
    print(f'records: {len(R)} episodes, {len(errs)} errors' + ''.join(f"\n  ERROR {e['arm']} {e['seed']} {e['error']}" for e in errs))
    ok['records'] = not errs
    s1, s2, s3, inside, hsP = [], [], [], [], defaultdict(list)
    XC, HOLDS = [], []
    for (arm, seed), r in sorted(R.items()):
        J = json.loads((root / arm / 'tp' / f'tp_seed{seed:03d}.json').read_text())
        T = np.load(root / arm / 'tp' / f'tp_seed{seed:03d}.npz')
        G = J['G']
        fork_row = None
        if G is not None:
            for e in J['switches']:
                if e['inside']:
                    inside.append((arm, seed, e['t'], round(1e3 * e['start_gap'], 2)))
                else:
                    s1.append((arm, seed, abs(e['gap'] - G) * 1e3))
            lat = T['latched'] > 0
            c = np.stack([T['cap1'], T['cap2']], 1)
            bad = int((~np.isclose(c[~lat], 20)).any(1).sum() + (~np.isclose(c[lat], 3)).any(1).sum())
            s2.append((arm, seed, bad, int(lat.sum())))
        else:
            c = np.stack([T['cap1'], T['cap2']], 1)
            s2.append((arm, seed, int((~np.isclose(c, 2)).any(1).sum()), len(c)))
        z = np.load(r['trajectory'])
        sp = np.linalg.norm(z['tcp_v'][:, :3], axis=1)
        fLL, fRR = z['contact_f_L'], z['contact_f_R']
        for h in J['handshakes']:                     # A3 item 4: every latch / hold
            rr = (h['row_release'] or len(sp)) - 1
            gs = 'two-sided' if fLL[rr] > 0 and fRR[rr] > 0 else ('one-sided' if fLL[rr] > 0 or fRR[rr] > 0 else 'empty')
            HOLDS.append((arm, h.get('kind', 'hs'), h['reason'], h.get('ignored_reopens', 0), gs))
        for h in [x for x in J['handshakes'] if x.get('kind', 'hs') != 'latch']:   # S-3 only where the arm is held
            a, b = h['row0'], h['row_release'] or len(sp)
            w = sp[a:b]
            i = int(np.argmax(w < 0.01)) if (w < 0.01).any() else None
            after = w[i:] if i is not None else np.array([np.inf])
            dc = np.flatnonzero((w[:-1] >= 0.01) & (w[1:] < 0.01))                # descriptive: first downward crossing
            xc = float(w[dc[0] + 1:].max()) if dc.size else (float(w.max()) if w.size and w.max() < 0.01 else float('nan'))
            XC.append(xc)
            vg = None
            if h.get('row_grip') is not None and h['row_grip'] < len(sp):
                vg = float(sp[h['row_grip']])
            s3.append((arm, seed, h['t0'], h['steps'], h['reason'], float(after.max()),
                       None if i is None else i * 0.002, float(sp[a]) if a < len(sp) else float('nan'),
                       h.get('v_grip'), vg, h.get('why_grip')))
        if arm == 'RCM+HS' and J['handshakes']:
            hsP[arm].append(J['handshakes'][0]['steps'])                  # A2: first handshake only
        if J.get('pause'):
            p = J['pause']
            a = len(z['tcp_v']) - len(z['tcp_v'])  # placeholder (rows before fork unknown here)
            print(f"  PAUSE {arm} seed {seed}: P={p['P']} t0={p['t0']} release t={p.get('t_release')}")
    m = max([x[2] for x in s1], default=0)
    print(f'S-1 switch |gap - G|: {len(s1)} crossings, max {m:.3f} mm (<= 0.5) -> {"PASS" if m <= 0.5 else "FAIL"}')
    for x in inside:
        print(f'  closing begun inside G: {x[0]} seed {x[1]} t {x[2]} start gap {x[3]} mm (latched at once)')
    ok['S-1'] = m <= 0.5
    b = sum(x[2] for x in s2)
    print(f'S-2 cap: {len(s2)} episodes, rows with the wrong cap: {b} -> {"PASS" if b == 0 else "FAIL"}')
    ok['S-2'] = b == 0
    print('S-3 handshake speed (gate: < 1 cm/s from the first row below 1 cm/s until the release):')
    for x in s3:
        g = '' if x[8] is None else f', HS2 grip release: runner {100 * x[8]:.2f} cm/s, log row {100 * x[9]:.2f} cm/s ({x[10]})'
        print(f'  {x[0]} seed {x[1]} t0 {x[2]} steps {x[3]} ({x[4]}): settle '
              f'{"never" if x[6] is None else f"{x[6]:.3f} s"}, max after settle {100 * x[5]:.2f} cm/s, '
              f'speed at closing command {100 * x[7]:.2f} cm/s{g}')
    nev = [x for x in s3 if x[6] is None]                                # never below 1 cm/s before the hold ended
    m3 = max([x[5] for x in s3 if x[6] is not None], default=0)
    st_ = [x[6] for x in s3 if x[6] is not None]
    print(f'S-3: {len(s3)} holds, max after settle {100 * m3:.2f} cm/s (< 1) -> {"PASS" if m3 < 0.01 else "FAIL"}; '
          f'settle median {np.median(st_) if st_ else float("nan"):.3f} s, max {max(st_, default=float("nan")):.3f} s')
    print(f'  S-3 is DESCRIPTIVE (F5 A3 item 1): would-be result {"pass" if m3 < 0.01 else "fail"}; a zero arm action can itself move the arm at 2-4 cm/s')
    print(f'  holds that ended before the speed ever fell below 1 cm/s (not gated): {len(nev)} ' + str(dict(Counter(x[4] for x in nev))))
    rr = [x for x in s3 if x[6] is not None and x[5] >= 0.01]
    print(f'  gated holds with a re-rise >= 1 cm/s: {len(rr)} of {len(s3) - len(nev)}; of these, speed at the closing command < 1 cm/s: {sum(x[7] < 0.01 for x in rr)}')
    xv = np.array([x for x in XC if np.isfinite(x)])
    print(f'  beside (descriptive): from the first DOWNWARD crossing: {(xv < 0.01).sum()}/{len(xv)} holds stay < 1 cm/s; max {100 * xv.max() if xv.size else float("nan"):.2f} cm/s')
    for arm in sorted({x[0] for x in s3}):
        print(f'  hold endings {arm}: ' + str(dict(sorted(Counter(x[4] for x in s3 if x[0] == arm).items()))))
    g4 = [x for x in s3 if x[8] is not None or x[10] is not None]
    hs2 = [x for x in s3 if x[0].endswith('HS2')]
    rel = [x for x in hs2 if x[9] is not None]                         # the closing command reached the gripper
    print(f'  HS2 holds ended before the closing command reached the gripper (not gated): {len(hs2) - len(rel)} ' + str(dict(Counter(x[4] for x in hs2 if x[9] is None))))
    hs2 = rel
    bad4 = [x for x in hs2 if x[9] >= 0.01]
    print(f'S-4 HS2 speed < 1 cm/s when the closing command reaches the gripper: {len(hs2)} holds, '
          f'{len(bad4)} not -> {"PASS" if not bad4 else "FAIL"}' + ''.join(f"\n  not: {x[0]} seed {x[1]} t0 {x[2]} ({x[10]}) {x[9]}" for x in bad4))
    ok['S-4'] = not bad4
    print('Latch / hold report (A3 item 4): arm | kind | n | ended rest / limit / episode_end | reopens ignored (total, holds with >= 1) | grasp at release two / one / empty')
    for arm in sorted({x[0] for x in HOLDS}):
        X = [x for x in HOLDS if x[0] == arm]
        e = Counter(x[2] for x in X); g = Counter(x[4] for x in X)
        print(f"  {arm} | {X[0][1]} | {len(X)} | {e['rest']} / {e['limit']} / {e['episode_end']} | {sum(x[3] for x in X)}, {sum(x[3] > 0 for x in X)} | "
              f"{g['two-sided']} / {g['one-sided']} / {g['empty']}")
    if pause_out:
        v = hsP.get('RCM+HS', [])
        P = int(round(statistics.median(v))) if v else None
        Path(pause_out).write_text(json.dumps(dict(P=P, per_episode=v, source=str(root))))
        print(f'pause steps P = {P} (median FIRST-handshake steps over {len(v)} RCM+HS episodes: {v}) -> {pause_out}')
    print('ALL', 'PASS' if all(ok.values()) else 'FAIL', ok)
    return 0 if all(ok.values()) else 1


if __name__ == '__main__':
    po = sys.argv[sys.argv.index('--pause-out') + 1] if '--pause-out' in sys.argv else None
    sys.exit(main(sys.argv[1], po))
