"""N25-C Part 0b: results/f5/REPORT.md from results/f5/arm_rows.md, the per-arm CSVs
(results/f5/assessment/<arm>_episodes.csv; F2 FC3, F4 TP46 for the paired rows) and results/f5/a4/ (rollout CSVs).
Verdict used everywhere: raw_verdict (F5's registered kind for every arm; F2 FC3 S&S 31 is raw too)."""
import csv, random, statistics as st, time
from pathlib import Path
M = Path('/ssd_4TB/devashri/mpb/results')
ARMS = ['RC1', 'RCM', 'RC5X', 'FC2+LATCH', 'RCM+LATCH', 'RCM+PAUSE', 'RCM+HS2', 'RCM+HS']
def load(p): return {int(r['seed']): r for r in csv.DictReader(open(p))}
A = {a: load(M / f'f5/assessment/{a}_episodes.csv') for a in ARMS}
A['FC3'] = load(M / 'f2/assessment/FC3_episodes.csv'); A['TP46'] = load(M / 'f4/assessment/TP46_episodes.csv')
def ss(r): return int(r['success'] == '1' and r['verdict_raw'] == 'safe')
def wilson(k, n, z=1.96):
    if n == 0: return float('nan'), float('nan')
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / d
    return c - h, c + h
def boot(x, y, B=10000, seed=0):
    rnd = random.Random(seed); n = len(x); d = []
    for _ in range(B):
        idx = [rnd.randrange(n) for _ in range(n)]; d.append(sum(x[i] - y[i] for i in idx) / n)
    d.sort(); return d[int(.025 * B)], d[int(.975 * B) - 1]
rows = {}
for a in ['FC3', 'TP46'] + ARMS:
    R = A[a]; sg = [r for r in R.values() if r['scored_grasp'] == '1']
    c = {k: sum(r['verdict_raw'] == k for r in sg) for k in ('safe', 'damaged', 'unknown')}
    rows[a] = dict(n=len(R), succ=sum(r['success'] == '1' for r in R.values()), sg=len(sg), **c,
                   ss=sum(ss(r) for r in R.values()))
L = [f'# JOB F5 — final report (host 48)', '',
     f'Written {time.strftime("%Y-%m-%d %H:%M %Z")} by tools/n25c/f5_report.py (N25-C Part 0) from results/f5/arm_rows.md, '
     'the per-arm CSVs in results/f5/assessment/, results/f2/assessment/FC3_episodes.csv, '
     'results/f4/assessment/TP46_episodes.csv and results/f5/a4/. Definitions, amendments and operational forms: '
     'results/f5/NOTES.md. Verdict = raw_verdict for every arm (registered). Intervals: Wilson 95 % for shares, '
     'paired bootstrap 95 % (10,000 resamples, seed 0) for differences.', '',
     'Rollouts: 23-24 Nov, all workers rc 0, gate ALL PASS (records, S-1, S-2, S-4; results/f5/full_checks.txt). '
     'Scoring: 24 Nov 04:32-18:19 CST, all eight arms rc 0, every arm\'s checks passed, solver scratch deleted after '
     'each arm\'s checks (results/f5/deletions.log).', '',
     '## Per arm (100 seeds each, same seeds and fork points as F2 REC)', '',
     '| arm | success | scored grasps | safe / damaged / unknown | PR = safe / scored | success-AND-safe |',
     '|---|---|---|---|---|---|']
for a in ARMS + ['FC3', 'TP46']:
    r = rows[a]; lo, hi = wilson(r['safe'], r['sg']); l2, h2 = wilson(r['ss'], r['n'])
    tag = {'FC3': ' (F2, reference)', 'TP46': ' (F4, reference)'}.get(a, '')
    L.append(f"| {a}{tag} | {r['succ']}/100 | {r['sg']} | {r['safe']} / {r['damaged']} / {r['unknown']} | "
             f"{r['safe']}/{r['sg']} = {r['safe']/r['sg']:.3f} [{lo:.3f}, {hi:.3f}] | {r['ss']}/100 [{l2:.3f}, {h2:.3f}] |")
L += ['', 'The F5 rows match results/f5/arm_rows.md (scored grasps, safe / damaged / unknown, success-AND-safe) '
      'for every arm.' , '']
# check against arm_rows
ar = (M / 'f5/arm_rows.md').read_text()
for a in ARMS:
    r = rows[a]; key = f"## {a} scored"
    seg = ar.split(key)[1].split('\n')[1]
    want = f"scored grasps {r['sg']} | safe / damaged / unknown {r['safe']} / {r['damaged']} / {r['unknown']}"
    assert seg.startswith(want), (a, seg, want)
    assert f"success-AND-safe {r['ss']}/100" in seg, (a, seg)
L += ['## Paired success-AND-safe on the same 100 seeds', '',
      '| A | B | A | B | difference | 95 % bootstrap | A only | B only |', '|---|---|---|---|---|---|---|---|']
pairs = [(a, b) for a in ('RC1', 'RCM', 'RC5X') for b in ('FC3', 'TP46')] + \
        [(a, 'RCM') for a in ('RCM+LATCH', 'RCM+PAUSE', 'RCM+HS', 'RCM+HS2')] + [('FC2+LATCH', 'FC3')]
for a, b in pairs:
    x = [ss(A[a][s]) for s in range(100)]; y = [ss(A[b][s]) for s in range(100)]
    lo, hi = boot(x, y)
    L.append(f"| {a} | {b} | {sum(x)} | {sum(y)} | {(sum(x)-sum(y))/100:+.2f} | [{lo:+.2f}, {hi:+.2f}] | "
             f"{sum(1 for i in range(100) if x[i] and not y[i])} | {sum(1 for i in range(100) if y[i] and not x[i])} |")
L += ['', 'Paired success (rollouts only), discordant counts and the derailment-only version: '
      'results/f5/a4/A4_ROLLOUTS.md (Amendment 4 item 2).', '']
# R-1 from switches.csv
sw = list(csv.DictReader(open(M / 'f5/a4/switches.csv')))
e = [abs(float(r['G_mm']) - 4 - float(r['true_gap_mm'])) for r in sw if r['arm'] == 'RC1' and r['true_gap_mm']]
e1 = st.median(e)
ep = {(r['arm'], int(r['seed'])): r for r in csv.DictReader(open(M / 'f5/a4/episodes.csv'))}
S = {a: sum(int(ep[(a, s)]['success']) for s in range(100)) for a in ('RCM', 'RCM+HS', 'FC2+LATCH', 'RCM+LATCH')}
assert all(S[a] == rows[a]['succ'] for a in S)
def hv(ok): return 'HELD' if ok else 'NOT HELD'
pr = {a: rows[a]['safe'] / rows[a]['sg'] for a in rows}
R = [
 ('R-1', 'RC1 width error (G used - 4 mm, against the true two-sided contact gap), median absolute <= 3 mm',
  f'{e1:.2f} mm over the {len(e)} RC1 episodes with two-sided contact in the switch window', hv(e1 <= 3), 'rollouts'),
 ('R-2', 'PR >= 0.80 for RCM and for RC1', f"RCM {pr['RCM']:.3f}, RC1 {pr['RC1']:.3f}", hv(pr['RCM'] >= .8 and pr['RC1'] >= .8), 'scoring'),
 ('R-3', 'success-AND-safe(RCM) >= success-AND-safe(FC3), same seeds', f"{rows['RCM']['ss']} vs {rows['FC3']['ss']}",
  hv(rows['RCM']['ss'] >= rows['FC3']['ss']), 'scoring'),
 ('R-4', 'RCM median time to stable grasp <= 0.6 x FC3\'s', 'not evaluated here', 'NOT EVALUATED', 'rollouts (step logs)'),
 ('R-5', 'with HS the arm is at rest at first touch in >= 0.80 of episodes', 'not evaluated here', 'NOT EVALUATED', 'rollouts (step logs)'),
 ('R-6', 'RCM+HS success >= RCM success - 0.05', f"{S['RCM+HS']} vs {S['RCM']} - 5 = {S['RCM']-5}", hv(S['RCM+HS'] >= S['RCM'] - 5), 'success alone'),
 ('R-7', 'median peak egg-support force during closing >= 30 % lower for RCM+HS than RCM', 'not evaluated here', 'NOT EVALUATED', 'rollouts (step logs)'),
 ('R-8', 'FC2+LATCH success >= FC2 success (0.07) + 0.25', f"{S['FC2+LATCH']/100:.2f} vs 0.32", hv(S['FC2+LATCH'] >= 32), 'success alone'),
 ('R-9', 'PR(RC5X) >= PR(RC1)', f"{pr['RC5X']:.3f} vs {pr['RC1']:.3f}", hv(pr['RC5X'] >= pr['RC1']), 'scoring'),
 ('R-10', 'arm at rest (< 1 cm/s) at first pad contact in >= 0.80 of RCM+HS2 episodes', 'not evaluated here', 'NOT EVALUATED', 'rollouts (step logs)'),
 ('R-11', 'RCM+LATCH success >= RCM success + 0.05', f"{S['RCM+LATCH']} vs {S['RCM']} + 5 = {S['RCM']+5}", hv(S['RCM+LATCH'] >= S['RCM'] + 5), 'success alone'),
]
L += ['## Registered readings (point estimates decide)', '',
      '| reading | as registered | value | outcome | decided by |', '|---|---|---|---|---|']
L += [f'| {a} | {b} | {c} | **{d}** | {e} |' for a, b, c, d, e in R]
L += ['', '- Decided on success alone (Amendment 4 item 3): R-6, R-8, R-11. Waited for scoring: R-2, R-3, R-9.',
      '- R-1 reads results/f5/a4/switches.csv: width error = (G - 4 mm) - true gap, where G = recorded width + 4 mm and the '
      'true gap is the gap at the first two-sided-contact row in the window of the episode\'s first switch (A4 forms).',
      '- **R-4, R-5, R-7 and R-10 are not evaluated in this report.** They need per-step quantities (time to stable '
      'grasp, arm speed at first touch, egg-support force) from the step and egg logs under results/f5/full/, which '
      'are not among the sources this report was asked to be written from (arm_rows.md and the per-arm CSVs). They are '
      'left open rather than computed with forms that were never written down (conservative choice, N25-C).',
      '', '## Notes', '',
      '- F2 FC3 is the registered R-3 comparator (S&S 31, raw). The paired rows use F2 FC3 and F4 TP46 per seed from '
      'their own episode CSVs (verdict_raw).',
      '- Every failed episode in every arm runs to the 600-step limit (A4_ROLLOUTS.md b).', '']
(M / 'f5/REPORT.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
