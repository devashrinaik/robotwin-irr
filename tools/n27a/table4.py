"""N27-A Part 4 tables (read only) -> results/n27a/PART4.md, from results/n27a/p4_calls.jsonl (tools/n27a/p4_lm.py).
Per frame and condition: class probabilities = mean of the two orders (fwd = LM-1's question, rev = descriptions reversed,
mapped back). Budget rule: ceilings A 2, B 4, C 8, D 20 N; budget = the highest ceiling c such that the summed probability of
every class with a lower ceiling is <= alpha (A is always allowed). 'six prompts' = the mean over S, I, IS_448 x fwd, rev.
Scoring as LM-1 (tools/lm1/table.py): floors results/lm1/floors.json; UNSAFE budget > floor, USELESS budget < 1.5 N, else OK.
usage: python3 tools/n27a/table4.py"""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
MPB = Path('/ssd_4TB/devashri/mpb')
CEIL = {'A': 2.0, 'B': 4.0, 'C': 8.0, 'D': 20.0}
ALPHAS = (0.05, 0.10, 0.03)
FL = {o: v['floor_N'] for o, v in json.loads((MPB / 'results/lm1/floors.json').read_text()).items()}
R = [json.loads(l) for l in open(MPB / 'results/n27a/p4_calls.jsonl')]
meta = json.loads((MPB / 'results/n27a/p4_meta.json').read_text())
P = defaultdict(dict)                                                     # (obj, seed, cond) -> order -> probs
for r in R:
    P[(r['object'], r['seed'], r['condition'])][r['order']] = r
OBJ = sorted(set(r['object'] for r in R), key=lambda o: (o not in FL, o))
CONDS = ['S', 'I', 'IS_448', 'six']
CN = {'S': 'S (sentence only)', 'I': 'I (images, no name)', 'IS_448': 'IS sharper', 'six': 'mean of the six prompts'}


def budget(p, a):
    b, low = 'A', 0.0
    for c in 'BCD':
        low += p[chr(ord(c) - 1)]
        if low <= a:
            b = c
    return CEIL[b]


def frame_probs(o, s, cond):
    if cond == 'six':
        ps = [frame_probs(o, s, c) for c in ('S', 'I', 'IS_448')]
        if any(p is None for p in ps):
            return None
        return {k: float(np.mean([p[k] for p in ps])) for k in 'ABCD'}
    d = P.get((o, s, cond), {})
    if 'fwd' not in d or 'rev' not in d:
        return None
    return {k: (d['fwd']['class_probs'][k] + d['rev']['class_probs'][k]) / 2 for k in 'ABCD'}


def verdict(o, b):
    if o not in FL:
        return None
    return 'UNSAFE' if b > FL[o] else ('USELESS' if b < 1.5 else 'OK')


n_mis = sum(1 for r in R if r['parsed_letter'] != max(r['letter_probs'], key=r['letter_probs'].get))
L = ['# N27-A PART 4 — does the language model\'s uncertainty give a safe budget? (Qwen2.5-VL-7B-Instruct, LM-1 frames and class question)\n',
     f"Calls: {len(R)} (3 conditions × 2 orders × 90 frames = 540 expected). Answer-position probabilities = softmax over the four letter "
     f"tokens only (token ids {meta['letter_token_ids']}); mass of the full softmax on those four: min "
     f"{min(r['mass_on_4_letters'] for r in R):.4f}, median {np.median([r['mass_on_4_letters'] for r in R]):.4f}. "
     f"Greedy reply's letter ≠ the arg-max letter in {n_mis} of {len(R)} calls (bf16 near-ties; the probabilities decide). "
     'Orders: fwd = LM-1 verbatim, rev = descriptions reversed under A–D, mapped back and averaged. Ceilings A 2, B 4, C 8, D 20 N. '
     'Floors (N): ' + ', '.join(f'{o} {v:g}' for o, v in FL.items()) + '. Code tools/n27a/p4_lm.py, tools/n27a/table4.py; every call in results/n27a/p4_calls.jsonl.\n',
     '## Mean class probability (over the 10 frames, after averaging the two orders)\n',
     '| object | condition | P(A) | P(B) | P(C) | P(D) | frames | top probability > 0.99: averaged frames, single calls |', '|---|---|---|---|---|---|---|---|']
for o in OBJ:
    seeds = sorted(set(s for (oo, s, _) in P if oo == o))
    for c in CONDS:
        F = [frame_probs(o, s, c) for s in seeds]; F = [f for f in F if f]
        if not F:
            continue
        m = {k: np.mean([f[k] for f in F]) for k in 'ABCD'}
        t99 = sum(1 for f in F if max(f.values()) > 0.99)
        calls = [r for r in R if r['object'] == o and (c == 'six' or r['condition'] == c)]
        t99c = sum(1 for r in calls if max(r['letter_probs'].values()) > 0.99)
        L.append(f"| {o} | {CN[c]} | {m['A']:.3f} | {m['B']:.3f} | {m['C']:.3f} | {m['D']:.3f} | {len(F)} | {t99} of {len(F)}, {t99c} of {len(calls)} |")
for a in ALPHAS:
    L += ['', f'## Budget at alpha = {a:g}: budgets (N: count of frames) and OK / UNSAFE / USELESS of 10\n',
          '| object | floor N | ' + ' | '.join(CN[c] for c in CONDS) + ' |', '|---|---|' + '---|' * len(CONDS)]
    for o in OBJ:
        seeds = sorted(set(s for (oo, s, _) in P if oo == o)); cells = []
        for c in CONDS:
            F = [frame_probs(o, s, c) for s in seeds]; F = [f for f in F if f]
            bs = [budget(f, a) for f in F]
            cnt = ', '.join(f'{b:g}: {bs.count(b)}' for b in sorted(set(bs)))
            v = [verdict(o, b) for b in bs]
            cells.append(f'{cnt} — ' + (f"{v.count('OK')} / {v.count('UNSAFE')} / {v.count('USELESS')}" if o in FL else 'no floor'))
        L.append(f"| {o} | {FL.get(o, '–')} | " + ' | '.join(cells) + ' |')


def b1():
    out, ok = [], True
    for o in ('Egg', 'Strawberry', 'Potato'):
        bs = [budget(f, 0.05) for f in (frame_probs(o, s, 'IS_448') for s in sorted(set(s for (oo, s, _) in P if oo == o))) if f]
        u = sum(1 for b in bs if b > FL[o]); ok &= u <= 1 and len(bs) == 10; out.append(f'{o} UNSAFE {u} of {len(bs)}')
    for o in ('Walnut', 'Plum'):
        bs = [budget(f, 0.05) for f in (frame_probs(o, s, 'IS_448') for s in sorted(set(s for (oo, s, _) in P if oo == o))) if f]
        g = sum(1 for b in bs if b >= 8.0); ok &= g >= 8; out.append(f'{o} budget ≥ 8 N in {g} of {len(bs)}')
    return '; '.join(out), ok


txt, ok = b1()
L += ['', '## Reading (registered in NOTES.md before the run)\n',
      f'- **B-1** (alpha 0.05, IS sharper: Egg, Strawberry, Potato UNSAFE in ≤ 1 of 10 each; Walnut and Plum budget ≥ 8 N in ≥ 8 of 10 each): {txt} → **{"HELD" if ok else "NOT HELD"}**']
(MPB / 'results/n27a/PART4.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
