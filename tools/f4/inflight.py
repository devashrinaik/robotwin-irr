"""D2 item 2: episodes in flight when the 12:59:45 pause began, and how each was re-run (from w<k>.log timestamps).
usage: python3 tools/f4/inflight.py -> results/f4/tables/inflight.md"""
import json, re
from pathlib import Path
F4 = Path('/ssd_4TB/devashri/mpb/results/f4')
PAUSE, RERUN = '12:59:45', '13:04:00'
L = ['# Episodes in flight at the 12:59:45 pause (first full run), and their re-run', '',
     '| worker | episode in flight | first-run result (time) | re-run from fork snapshot |', '|---|---|---|---|']
V = {}
for f in (F4 / 'vd2').glob('w*.jsonl'):
    for l in open(f):
        r = json.loads(l)
        if r.get('kind') == 'episode':
            V[(r['arm'], r['seed'])] = r
cmp = (F4 / 'vd2/compare.md').read_text() if (F4 / 'vd2/compare.md').exists() else ''
for k in range(4):
    R = []
    for l in open(F4 / 'full' / f'w{k}.log'):
        m = re.match(r'(\d\d:\d\d:\d\d) (\{.*\})$', l.strip())
        if m:
            r = json.loads(m.group(2)); r['_ts'] = m.group(1); R.append(r)
    first = [r for r in R if r['_ts'] < RERUN]
    x = next(r for r in first if r['_ts'] >= PAUSE)
    key = (x['arm'], x['seed'])
    if x['kind'] == 'error':
        re_ = [r for r in R if r['_ts'] >= RERUN and r.get('kind') == 'episode' and (r['arm'], r['seed']) == key]
        how = (f"yes, in the D2 rerun at {re_[0]['_ts']} (success={re_[0]['success']}, steps={re_[0]['steps']}); "
               f"the error attempt wrote no files" if re_ else 'NOT YET RE-RUN')
    else:
        v = V.get(key)
        row = next((l for l in cmp.splitlines() if l.startswith(f'| {key[0]} | {key[1]} |')), '')
        how = (f"completed normally after the resume (no query needed); re-run from its snapshot in V-D2 "
               f"(success={v['success']}, steps={v['steps']}); exact match: {'YES' if row.rstrip().endswith('YES |') else 'see compare.md'}"
               if v else 'V-D2 not yet run')
    L.append(f"| {k} | {key[0]} seed {key[1]} | {x['kind']} ({x['_ts']}) | {how} |")
L += ['', 'Episode files are written only when an episode ends (tools/f4/f4_runner.py run(): finalize, steps, queries,',
      'egg, tp after the loop), so an errored attempt leaves no partial result; tables use episode records only.']
(F4 / 'tables').mkdir(exist_ok=True); (F4 / 'tables/inflight.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
