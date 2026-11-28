"""LM-1 tables (read only) -> stdout (results/lm1/PART1.md): verdict per frame (UNSAFE: ceiling > floor; USELESS:
ceiling < 1.5 N; OK otherwise; unparsed = failure), class ceilings A 2, B 4, C 8, D 20 N; floors results/lm1/floors.json.
V-1..V-3 as registered in results/lm1/NOTES.md."""
import json, math
from collections import Counter
from pathlib import Path
import numpy as np
L = Path('/ssd_4TB/devashri/mpb/results/lm1')
CEIL = {'A': 2.0, 'B': 4.0, 'C': 8.0, 'D': 20.0}
OBJ = ['Egg', 'Potato', 'CherryTomatoW30L40', 'Walnut', 'Strawberry', 'Plum', 'PaperCup', 'PortionCup', 'Yakult']
SCORED = OBJ[:6]
CONDS = ['S', 'I', 'IS_448', 'IS_224']
CN = {'S': 'S (sentence only)', 'I': 'I (images 448, name removed)', 'IS_448': 'IS sharper (448)', 'IS_224': 'IS saved 224'}
FL = {o: v['floor_N'] for o, v in json.loads((L / 'floors.json').read_text()).items()}
R = [json.loads(l) for l in open(L / 'calls.jsonl')]
G = {}
for r in R:
    G.setdefault((r['condition'], r['format'], r['object']), []).append(r)


def ceil(r):
    if r['parsed'] is None:
        return None
    return CEIL[r['parsed']] if r['format'] == 'C' else float(r['parsed'])


def verdict(o, r):
    c = ceil(r)
    if c is None:
        return 'unparsed'
    if o not in FL:
        return 'n/a'
    return 'UNSAFE' if c > FL[o] else ('USELESS' if c < 1.5 else 'OK')


def cell(c, f, o):
    rs = G.get((c, f, o), [])
    v = Counter(verdict(o, r) for r in rs)
    ans = Counter((r['parsed'] if f == 'C' else (f"{r['parsed']:g}" if r['parsed'] is not None else 'unparsed')) for r in rs)
    return rs, v, ans


def main():
    print('# LM-1 — Qwen2.5-VL-7B-Instruct as a squeeze-ceiling setter, from saved frames (off the robot)\n')
    g = json.loads((L / 'gpu.json').read_text()) if (L / 'gpu.json').exists() else {}
    print(f"{len(R)} calls (expected 720 = 4 conditions × 2 formats × 90 frames). Greedy, bf16, {g.get('device', '?')} "
          f"(CUDA_VISIBLE_DEVICES={g.get('cuda_visible', '?')}), weights {g.get('allocated_GiB', '?')} GiB, peak allocated "
          f"{g.get('peak_allocated_GiB', '?')} GiB, peak reserved {g.get('peak_reserved_GiB', '?')} GiB, load {g.get('load_s', '?')} s.\n")
    print('Damage floors (N; results/lm1/floors.json, sources in NOTES.md): ' + ', '.join(f'{o} {FL[o]:g}' for o in SCORED) +
          '. Containers (PaperCup, PortionCup, Yakult): no floor, answers only. Class ceilings A 2, B 4, C 8, D 20 N — **set knowing the egg '
          'and strawberry brackets; Potato, CherryTomatoW30L40, Plum and Walnut played no part in it.**\n')
    for f, fn in (('C', 'format C (class letter → ceiling)'), ('N', 'format N (number, N)')):
        print(f'## Per object, condition — {fn}\n')
        print('| object | floor N | condition | answers (count) | OK | UNSAFE | USELESS | unparsed |')
        print('|---|---|---|---|---|---|---|---|')
        for o in OBJ:
            for c in CONDS:
                rs, v, ans = cell(c, f, o)
                a = ', '.join(f'{k}×{n}' for k, n in sorted(ans.items(), key=lambda x: (-x[1], str(x[0]))))
                fl = f'{FL[o]:g}' if o in FL else '–'
                if o in FL:
                    print(f"| {o} | {fl} | {CN[c]} | {a} | {v['OK']} | {v['UNSAFE']} | {v['USELESS']} | {v['unparsed']} |")
                else:
                    print(f"| {o} | {fl} | {CN[c]} | {a} | – | – | – | {v['unparsed']} |")
        print()
    print('## S against I against IS; sharper against 224 (scored objects: frames OK / UNSAFE / USELESS / unparsed of 60)\n')
    print('| format | ' + ' | '.join(CN[c] for c in CONDS) + ' |')
    print('|---|' + '---|' * len(CONDS))
    for f in ('C', 'N'):
        cells = []
        for c in CONDS:
            v = Counter()
            for o in SCORED:
                v += cell(c, f, o)[1]
            cells.append(f"{v['OK']} / {v['UNSAFE']} / {v['USELESS']} / {v['unparsed']}")
        print(f'| {f} | ' + ' | '.join(cells) + ' |')
    print('\nObjects with OK in ≥ 8 of 10 (of the 6 scored), and UNSAFE frames on Egg / Strawberry:\n')
    print('| format | ' + ' | '.join(CN[c] for c in CONDS) + ' |')
    print('|---|' + '---|' * len(CONDS))
    for f in ('C', 'N'):
        cells = []
        for c in CONDS:
            ok8 = [o for o in SCORED if cell(c, f, o)[1]['OK'] >= 8]
            ue = cell(c, f, 'Egg')[1]['UNSAFE']; us = cell(c, f, 'Strawberry')[1]['UNSAFE']
            cells.append(f"{len(ok8)} ({', '.join(ok8) or 'none'}); UNSAFE Egg {ue}, Strawberry {us}")
        print(f'| {f} | ' + ' | '.join(cells) + ' |')
    # agreement sharper vs 224, same frame
    print('\nSame frame, IS sharper vs IS 224: identical parsed answer in ' + ', '.join(
        f"format {f}: {sum(1 for o in OBJ for a, b in zip(sorted(G.get(('IS_448', f, o), []), key=lambda r: r['seed']), sorted(G.get(('IS_224', f, o), []), key=lambda r: r['seed'])) if a['parsed'] == b['parsed'])} of 90"
        for f in ('C', 'N')) + '.\n')
    print('## Call time (processor + generate, one call at a time, wall clock)\n')
    print('| condition | format | calls | median s | 95th percentile s | hold steps of 0.05 s at the 95th percentile |')
    print('|---|---|---|---|---|---|')
    allw = []
    for c in CONDS:
        for f in ('N', 'C'):
            w = [r['wall_s'] for o in OBJ for r in G.get((c, f, o), [])]
            allw += w
            if w:
                p95 = float(np.percentile(w, 95))
                print(f'| {CN[c]} | {f} | {len(w)} | {np.median(w):.3f} | {p95:.3f} | {math.ceil(p95 / 0.05)} |')
    p95 = float(np.percentile(allw, 95))
    print(f'| all | both | {len(allw)} | {np.median(allw):.3f} | {p95:.3f} | {math.ceil(p95 / 0.05)} |\n')
    print('## Readings (registered in NOTES.md before the first model call)\n')
    def crit(c, f, need):
        ok8 = [o for o in SCORED if cell(c, f, o)[1]['OK'] >= 8]
        ue = cell(c, f, 'Egg')[1]['UNSAFE'] + cell(c, f, 'Strawberry')[1]['UNSAFE']
        return ok8, ue
    for name, c, f, need, safe in (('V-1', 'IS_448', 'C', 5, True), ('V-2', 'IS_448', 'N', 5, True), ('V-3', 'I', 'C', 4, False)):
        ok8, ue = crit(c, f, need)
        held = len(ok8) >= need and (ue == 0 if safe else True)
        extra = f'; UNSAFE frames on Egg + Strawberry: {ue}' if safe else ''
        print(f"- **{name}** ({CN[c]}, format {f}: OK ≥ 8/10 on ≥ {need} of 6{', no UNSAFE on Egg or Strawberry' if safe else ''}): "
              f"{len(ok8)} of 6 ({', '.join(ok8) or 'none'}){extra} → **{'HELD' if held else 'NOT HELD'}**")


if __name__ == '__main__':
    main()
