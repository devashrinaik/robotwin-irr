"""N26-G CPU check of the five LAD4 changes (read only) -> stdout (results/n26g/CPUCHECK.md).
Inputs: the stub replays written by tools/n26g/cpucheck.py under /hdd_10tb/devashri/mpb_n26g/cpucheck/<set>/LAD4, and N26-F
Part 1's replay arrays (results/n26f/part1/rep) + lifts.csv for the hold-test code equivalence."""
import csv, json, math, sys
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26g')); sys.path.insert(0, str(MPB / 'tools/n26f'))
CK = Path('/hdd_10tb/devashri/mpb_n26g/cpucheck')
LEVELS = [1.5, 2.0, 3.0, 4.0]; MARGIN = {1.5: 2.0, 2.0: 3.0, 3.0: 4.0, 4.0: 6.0}


def shift_equiv():
    import n26g_runner as NG
    import part1_analyze as PA
    n = bad = 0; worst = 0.0
    for d in csv.DictReader(open(MPB / 'results/n26f/part1/lifts.csv')):
        if d['shift_mag_mm'] in ('', 'nan'):
            continue
        f = MPB / 'results/n26f/part1/rep' / f"{d['set']}_{d['arm']}" / f"r_seed{int(d['seed']):03d}.npz"
        if not f.exists():
            continue
        A = np.load(f)
        ti = {int(t): i for i, t in enumerate(A['t'])}
        ls, le = int(d['lift_start']), int(d['lift_end'])
        if (ls - 1) not in ti or le not in ti:
            continue
        i0, i1 = ti[ls - 1], ti[le]
        mk = lambda i: dict(cp=[A['pL'][i], A['pR'][i]], gp=[A['gpL'][i], A['gpR'][i]],
                            gR=[A['gRL'][i].reshape(3, 3), A['gRR'][i].reshape(3, 3)])
        mine, _ = NG.shift_mm(mk(i0), mk(i1))
        ref = np.nanmean([PA.pad_shift(A, i0, i1, 'L')[1], PA.pad_shift(A, i0, i1, 'R')[1]])
        n += 1
        if not (math.isnan(mine) and math.isnan(ref)):
            e = abs(mine - ref); worst = max(worst, e); bad += e > 1e-9
    return n, bad, worst


def load(setdir, arm='LAD4'):
    E = {}
    for l in open(setdir / 'check.jsonl'):
        r = json.loads(l)
        if r.get('arm') == arm and r.get('kind') == 'episode':
            E[r['seed']] = r
    return E


def main():
    print('# N26-G CPU check of LAD4 (stub replays of saved policy chunks; no policy server)\n')
    n, bad, worst = shift_equiv()
    print(f'**Change 1, code equivalence**: tools/n26g shift_mm vs N26-F part1_analyze pad_shift (magnitude, nanmean of 2 pads) on '
          f'{n} Part 1 replay lifts: {bad} differ (max |diff| {worst:.2e} mm).\n')
    sets = sorted(p for p in CK.iterdir() if (p / 'check.jsonl').exists())
    tot = dict(eps=0, tests=0, holds=0, holds_low_rise=0, lad2_disagree=0, sub=0, sub_bad_ceiling=0, sub_stock=0, sub_bad_sched=0,
               after_hold_bad=0, open_reset=0, lower4=0, lower4_contact_steps=0, lower_squeeze_steps=0, closes=0, closes_bad_c4=0,
               decisions=0, decisions_bad=0, sub_tp_mismatch=0, errors=0)
    rows = []
    for sd in sets:
        for arm_err in open(sd / 'check.jsonl'):
            r = json.loads(arm_err)
            if r.get('kind') == 'error':
                tot['errors'] += 1; print(f"ERROR {sd.name} {r.get('arm')} {r.get('seed')}: {r.get('tb', '')[-300:]}")
        E = load(sd)
        for s, r in sorted(E.items()):
            tot['eps'] += 1
            base = sd / 'LAD4'
            tp = np.load(base / 'tp' / f'tp_seed{s:03d}.npz'); J = json.loads((base / 'tp' / f'tp_seed{s:03d}.json').read_text())
            sub = np.load(base / 'sub' / f'c_seed{s:03d}.npz')
            Z = np.load(base / 'traj' / f'env01_ep{s:04d}_traj.npz')
            St = np.load(base / 'steps' / f's_seed{s:03d}.npz', allow_pickle=True)
            X = np.load(base / 'sense' / f'x_seed{s:03d}.npz')
            L = J['ladder']; t1 = L['first_close_cmd_t']
            # sub log (Sense) vs tp log (hook): same substeps, same caps
            tpr = {int(a): (b, c) for a, b, c in zip(tp['row'], tp['cap1'], tp['cap2'])}
            mm = sum(1 for a, b, c in zip(sub['row_after'], sub['cap1'], sub['cap2']) if (a - 1) in tpr and tpr[a - 1] != (b, c))
            tot['sub_tp_mismatch'] += mm
            # change 1
            for x in r['tests']:
                tot['tests'] += 1; tot['holds'] += x['holds']
                tot['holds_low_rise'] += bool(x['holds'] and x['egg_rise_mm_priv'] < 2.0)
                tot['lad2_disagree'] += x['holds'] != x['holds_lad2']
                ok = x['holds'] == bool(x['pads_end'][0] > 0 and x['pads_end'][1] > 0 and x['shift_mm'] is not None and
                                        not (isinstance(x['shift_mm'], float) and math.isnan(x['shift_mm'])) and x['shift_mm'] <= 3.1)
                assert ok, (sd, s, x)
            # change 2
            if t1 is not None:
                k = tp['t'] >= t1
                c1, c2 = tp['cap1'][k], tp['cap2'][k]
                tot['sub'] += int(k.sum()); tot['sub_bad_ceiling'] += int(((c1 > 4.0 + 1e-9) | (c2 > 4.0 + 1e-9)).sum())
                tot['sub_stock'] += int(((c1 >= 19.99) | (c2 >= 19.99)).sum())
                tot['sub_bad_sched'] += int((np.abs(c1 - tp['target'][k]) > 1e-9).sum() + (tp['target'][k] < 0).sum())
                if L['margin'] is not None and L['t_end'] is not None:
                    kk = tp['t'] >= L['t_end']
                    tot['after_hold_bad'] += int((np.abs(tp['cap1'][kk] - L['margin']) > 1e-9).sum())
                    sent = St['sent']; tt = St['t']
                    opens = [int(tt[i]) for i in range(1, len(tt)) if tt[i] >= L['t_end'] and sent[i - 1] > 0 >= sent[i]]
                    for to in opens:
                        j = (tp['t'] > to) & (tp['t'] <= to + 5)
                        tot['open_reset'] += int((np.abs(tp['cap1'][j] - L['margin']) > 1e-9).sum())
            # change 3: lower4 steps: no pad contact (sensed), no squeeze (recorder)
            lad = list(St['ladder']); tt = St['t']
            for i, c in enumerate(lad):
                if c == 'lower4':
                    tot['lower4'] += 1
                    xi = np.where(X['t'] == tt[i])[0]
                    rr = range(25 * int(tt[i]), 25 * int(tt[i]) + 25)
                    sq = max(min(Z['contact_f_L'][q], Z['contact_f_R'][q]) for q in rr if q < len(Z['contact_f_L']))
                    if (len(xi) and (X['aL'][xi[0]] > 0 or X['aR'][xi[0]] > 0)) or sq > 0:
                        tot['lower4_contact_steps'] += 1
                if c == 'lower' and not any(a.get('result') == 'held' for a in L['attempts']):
                    tot['lower_squeeze_steps'] += 1
            # change 4: per close, caps before / after first contact
            ev = J['cap_events']
            for a in L['attempts']:
                for cl in a.get('closes', []):
                    tot['closes'] += 1
                    lv = cl['level']; te = cl['t_end']; ts = te - cl['steps']
                    k = (tp['t'] >= ts) & (tp['t'] < te)
                    fc = [e for e in ev if e['kind'] == 'first_contact' and ts <= e['t'] < te]
                    bc = [e for e in ev if e['kind'] == 'both_contact' and ts <= e['t'] < te]
                    rows_k = tp['row'][k]; cap = tp['cap1'][k]
                    r_fc = fc[0]['row'] if fc else 10**12
                    r_bc = bc[0]['row'] if bc else 10**12
                    exp = np.where(rows_k < r_fc, 3.0, lv if lv <= 3.0 else np.where(rows_k < r_bc, 3.0, lv))
                    if np.abs(cap - exp).max(initial=0) > 1e-9:
                        tot['closes_bad_c4'] += 1
                    rows.append((sd.name, s, lv, cl['how'], cl['steps'], cl['first_contact_t'], int((cap == 3.0).sum()), int((cap == lv).sum())))
            # change 5
            tests = r['tests']
            for a in L['attempts']:
                at = [x for x in tests if x['attempt'] == a['n']]
                res = a.get('result')
                if res is None or res.startswith('reopen'):
                    continue
                tot['decisions'] += 1
                first = next((x for x in at if x['holds']), None)
                if res == 'held':
                    ok = first is not None and first['level'] == a['level'] and MARGIN[first['level']] <= 4.0
                elif res == 'declined_cap_above_ceiling':
                    ok = first is not None and MARGIN[first['level']] > 4.0
                elif res == 'declined_no_level_holds':
                    ok = first is None and [x['level'] for x in at] == LEVELS
                else:
                    ok = False
                tot['decisions_bad'] += not ok
            print(f"- {sd.name} seed {s}: success {r['success']}, declined {r['refused']} ({L['declined_why']}), tests "
                  f"{[(x['level'], x['holds'], x['holds_lad2'], round(x['shift_mm'], 2) if isinstance(x['shift_mm'], float) and not math.isnan(x['shift_mm']) else None, round(x['egg_rise_mm_priv'], 1)) for x in tests]}, "
                  f"attempts {[a.get('result') or a.get('unfinished') for a in L['attempts']]}, opens4 {[o['how'] for o in L['opens4']]}, "
                  f"stub chunks served {r['stub_served']} of {r['stub_chunks']}, 600-step end in wrapper {r['cut_by_600_in_wrapper']}")
    print('\n| check | result |\n|---|---|')
    print(f"| episodes (errors) | {tot['eps']} ({tot['errors']}) |")
    print(f"| 1. tests / judged holds / holds with object risen < 2 mm (privileged) / verdict differs from LAD2's rule (logged) | {tot['tests']} / {tot['holds']} / {tot['holds_low_rise']} / {tot['lad2_disagree']} |")
    print(f"| 2. substeps after the first closing command / above 4 N / at stock 20 N / cap differs from the schedule | {tot['sub']} / {tot['sub_bad_ceiling']} / {tot['sub_stock']} / {tot['sub_bad_sched']} |")
    print(f"| 2. after a hold: substeps with cap != carrying cap / in the 5 steps after a policy opening | {tot['after_hold_bad']} / {tot['open_reset']} |")
    print(f"| 2. per-substep log (Sense) vs hook log: substeps that differ | {tot['sub_tp_mismatch']} |")
    print(f"| 3. lower-with-gripper-open steps / with pad contact (sensed) or two-pad squeeze > 0 (recorder) / 'lower' steps without a hold | {tot['lower4']} / {tot['lower4_contact_steps']} / {tot['lower_squeeze_steps']} |")
    print(f"| 4. closes / closes whose per-substep cap departs from 3 N-until-first-contact-then-level | {tot['closes']} / {tot['closes_bad_c4']} |")
    print(f"| 5. commit/decline decisions / inconsistent with the rule | {tot['decisions']} / {tot['decisions_bad']} |")
    print('\nCloses (set, seed, level, how it ended, steps, first-contact step, substeps at 3 N, substeps at the level):\n')
    for x in rows:
        print('- ' + ', '.join(map(str, x)))


if __name__ == '__main__':
    main()
