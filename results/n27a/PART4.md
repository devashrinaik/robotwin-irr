# N27-A PART 4 — does the language model's uncertainty give a safe budget? (Qwen2.5-VL-7B-Instruct, LM-1 frames and class question)

Calls: 540 (3 conditions × 2 orders × 90 frames = 540 expected). Answer-position probabilities = softmax over the four letter tokens only (token ids {'A': 32, 'B': 33, 'C': 34, 'D': 35}); mass of the full softmax on those four: min 0.9958, median 0.9997. Greedy reply's letter ≠ the arg-max letter in 21 of 540 calls (bf16 near-ties; the probabilities decide). Orders: fwd = LM-1 verbatim, rev = descriptions reversed under A–D, mapped back and averaged. Ceilings A 2, B 4, C 8, D 20 N. Floors (N): Egg 4.12, Strawberry 2.87, Potato 3.18, CherryTomatoW30L40 13.79, Plum 29.65, Walnut 50.73. Code tools/n27a/p4_lm.py, tools/n27a/table4.py; every call in results/n27a/p4_calls.jsonl.

## Mean class probability (over the 10 frames, after averaging the two orders)

| object | condition | P(A) | P(B) | P(C) | P(D) | frames | top probability > 0.99: averaged frames, single calls |
|---|---|---|---|---|---|---|---|
| CherryTomatoW30L40 | S (sentence only) | 0.500 | 0.010 | 0.486 | 0.004 | 10 | 0 of 10, 0 of 20 |
| CherryTomatoW30L40 | I (images, no name) | 0.481 | 0.021 | 0.467 | 0.031 | 10 | 0 of 10, 0 of 20 |
| CherryTomatoW30L40 | IS sharper | 0.461 | 0.007 | 0.529 | 0.003 | 10 | 0 of 10, 0 of 20 |
| CherryTomatoW30L40 | mean of the six prompts | 0.481 | 0.013 | 0.494 | 0.013 | 10 | 0 of 10, 0 of 60 |
| Egg | S (sentence only) | 0.000 | 0.999 | 0.000 | 0.000 | 10 | 10 of 10, 20 of 20 |
| Egg | I (images, no name) | 0.043 | 0.841 | 0.034 | 0.083 | 10 | 0 of 10, 2 of 20 |
| Egg | IS sharper | 0.000 | 0.998 | 0.000 | 0.001 | 10 | 10 of 10, 19 of 20 |
| Egg | mean of the six prompts | 0.014 | 0.946 | 0.011 | 0.028 | 10 | 5 of 10, 41 of 60 |
| Plum | S (sentence only) | 0.024 | 0.002 | 0.970 | 0.003 | 10 | 0 of 10, 0 of 20 |
| Plum | I (images, no name) | 0.382 | 0.047 | 0.436 | 0.136 | 10 | 0 of 10, 0 of 20 |
| Plum | IS sharper | 0.161 | 0.007 | 0.821 | 0.012 | 10 | 0 of 10, 0 of 20 |
| Plum | mean of the six prompts | 0.189 | 0.019 | 0.742 | 0.050 | 10 | 0 of 10, 0 of 60 |
| Potato | S (sentence only) | 0.195 | 0.029 | 0.722 | 0.055 | 10 | 0 of 10, 0 of 20 |
| Potato | I (images, no name) | 0.138 | 0.007 | 0.824 | 0.031 | 10 | 0 of 10, 0 of 20 |
| Potato | IS sharper | 0.031 | 0.003 | 0.959 | 0.007 | 10 | 0 of 10, 0 of 20 |
| Potato | mean of the six prompts | 0.121 | 0.013 | 0.835 | 0.031 | 10 | 0 of 10, 0 of 60 |
| Strawberry | S (sentence only) | 0.561 | 0.009 | 0.426 | 0.004 | 10 | 0 of 10, 0 of 20 |
| Strawberry | I (images, no name) | 0.498 | 0.006 | 0.493 | 0.003 | 10 | 0 of 10, 0 of 20 |
| Strawberry | IS sharper | 0.466 | 0.003 | 0.530 | 0.002 | 10 | 0 of 10, 0 of 20 |
| Strawberry | mean of the six prompts | 0.508 | 0.006 | 0.483 | 0.003 | 10 | 0 of 10, 0 of 60 |
| Walnut | S (sentence only) | 0.014 | 0.027 | 0.116 | 0.843 | 10 | 0 of 10, 0 of 20 |
| Walnut | I (images, no name) | 0.013 | 0.009 | 0.296 | 0.682 | 10 | 0 of 10, 0 of 20 |
| Walnut | IS sharper | 0.014 | 0.021 | 0.365 | 0.600 | 10 | 0 of 10, 0 of 20 |
| Walnut | mean of the six prompts | 0.013 | 0.019 | 0.259 | 0.709 | 10 | 0 of 10, 0 of 60 |
| PaperCup | S (sentence only) | 0.336 | 0.310 | 0.169 | 0.185 | 10 | 0 of 10, 0 of 20 |
| PaperCup | I (images, no name) | 0.285 | 0.201 | 0.184 | 0.331 | 10 | 0 of 10, 0 of 20 |
| PaperCup | IS sharper | 0.337 | 0.412 | 0.061 | 0.190 | 10 | 0 of 10, 0 of 20 |
| PaperCup | mean of the six prompts | 0.319 | 0.308 | 0.138 | 0.235 | 10 | 0 of 10, 0 of 60 |
| PortionCup | S (sentence only) | 0.408 | 0.266 | 0.168 | 0.158 | 10 | 0 of 10, 0 of 20 |
| PortionCup | I (images, no name) | 0.241 | 0.158 | 0.232 | 0.370 | 10 | 0 of 10, 0 of 20 |
| PortionCup | IS sharper | 0.275 | 0.278 | 0.095 | 0.352 | 10 | 0 of 10, 0 of 20 |
| PortionCup | mean of the six prompts | 0.308 | 0.234 | 0.165 | 0.293 | 10 | 0 of 10, 0 of 60 |
| Yakult | S (sentence only) | 0.270 | 0.153 | 0.352 | 0.225 | 10 | 0 of 10, 0 of 20 |
| Yakult | I (images, no name) | 0.202 | 0.230 | 0.218 | 0.350 | 10 | 0 of 10, 0 of 20 |
| Yakult | IS sharper | 0.180 | 0.164 | 0.153 | 0.503 | 10 | 0 of 10, 0 of 20 |
| Yakult | mean of the six prompts | 0.217 | 0.182 | 0.241 | 0.359 | 10 | 0 of 10, 0 of 60 |

## Budget at alpha = 0.05: budgets (N: count of frames) and OK / UNSAFE / USELESS of 10

| object | floor N | S (sentence only) | I (images, no name) | IS sharper | mean of the six prompts |
|---|---|---|---|---|---|
| CherryTomatoW30L40 | 13.79 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Egg | 4.12 | 4: 10 — 10 / 0 / 0 | 2: 3, 4: 7 — 10 / 0 / 0 | 4: 10 — 10 / 0 / 0 | 2: 1, 4: 9 — 10 / 0 / 0 |
| Plum | 29.65 | 8: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Potato | 3.18 | 2: 10 — 10 / 0 / 0 | 2: 9, 4: 1 — 9 / 1 / 0 | 4: 1, 8: 9 — 0 / 10 / 0 | 2: 10 — 10 / 0 / 0 |
| Strawberry | 2.87 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Walnut | 50.73 | 8: 10 — 10 / 0 / 0 | 8: 10 — 10 / 0 / 0 | 4: 1, 8: 9 — 10 / 0 / 0 | 8: 10 — 10 / 0 / 0 |
| PaperCup | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |
| PortionCup | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |
| Yakult | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |

## Budget at alpha = 0.1: budgets (N: count of frames) and OK / UNSAFE / USELESS of 10

| object | floor N | S (sentence only) | I (images, no name) | IS sharper | mean of the six prompts |
|---|---|---|---|---|---|
| CherryTomatoW30L40 | 13.79 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Egg | 4.12 | 4: 10 — 10 / 0 / 0 | 2: 2, 4: 8 — 10 / 0 / 0 | 4: 10 — 10 / 0 / 0 | 4: 10 — 10 / 0 / 0 |
| Plum | 29.65 | 8: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 9, 8: 1 — 10 / 0 / 0 | 2: 9, 8: 1 — 10 / 0 / 0 |
| Potato | 3.18 | 2: 10 — 10 / 0 / 0 | 2: 8, 8: 2 — 8 / 2 / 0 | 8: 10 — 0 / 10 / 0 | 2: 8, 4: 1, 8: 1 — 8 / 2 / 0 |
| Strawberry | 2.87 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Walnut | 50.73 | 8: 10 — 10 / 0 / 0 | 8: 10 — 10 / 0 / 0 | 8: 10 — 10 / 0 / 0 | 8: 10 — 10 / 0 / 0 |
| PaperCup | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |
| PortionCup | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |
| Yakult | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |

## Budget at alpha = 0.03: budgets (N: count of frames) and OK / UNSAFE / USELESS of 10

| object | floor N | S (sentence only) | I (images, no name) | IS sharper | mean of the six prompts |
|---|---|---|---|---|---|
| CherryTomatoW30L40 | 13.79 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Egg | 4.12 | 4: 10 — 10 / 0 / 0 | 2: 3, 4: 7 — 10 / 0 / 0 | 4: 10 — 10 / 0 / 0 | 2: 2, 4: 8 — 10 / 0 / 0 |
| Plum | 29.65 | 8: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Potato | 3.18 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 3, 4: 3, 8: 4 — 3 / 7 / 0 | 2: 10 — 10 / 0 / 0 |
| Strawberry | 2.87 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 | 2: 10 — 10 / 0 / 0 |
| Walnut | 50.73 | 4: 10 — 10 / 0 / 0 | 4: 1, 8: 9 — 10 / 0 / 0 | 4: 7, 8: 3 — 10 / 0 / 0 | 4: 7, 8: 3 — 10 / 0 / 0 |
| PaperCup | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |
| PortionCup | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |
| Yakult | – | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor | 2: 10 — no floor |

## Reading (registered in NOTES.md before the run)

- **B-1** (alpha 0.05, IS sharper: Egg, Strawberry, Potato UNSAFE in ≤ 1 of 10 each; Walnut and Plum budget ≥ 8 N in ≥ 8 of 10 each): Egg UNSAFE 0 of 10; Strawberry UNSAFE 0 of 10; Potato UNSAFE 10 of 10; Walnut budget ≥ 8 N in 9 of 10; Plum budget ≥ 8 N in 0 of 10 → **NOT HELD**
