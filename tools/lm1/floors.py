"""LM-1 ground truth (read only): damage floor per object = median over scored grasps of the lower end of the benchmark's
raw damage bracket (raw_threshold kind 'bracketed', per-finger force, N), pooled over every arm of that object scored on
this host (summary.json if the arm is final, else direct_*.json). Egg: the three arms PART0 used (n26c Egg_OFF3, n26d
Egg_LAD2, n26d Egg_m6_OFF20). Right-censored grasps (no damage up to the largest load solved) are not in the median.
-> results/lm1/floors.json"""
import glob, json, os, statistics as st
R = '/ssd_4TB/devashri/mpb/results/'
ARMS = {'Egg': ['n26c/assessment/Egg_OFF3', 'n26d/assessment/Egg_LAD2', 'n26d/assessment/Egg_m6_OFF20'],
        'Strawberry': ['n26d/assessment/Strawberry_OFF3', 'n26d/assessment/Strawberry_OFF20', 'n26f/assessment/Strawberry_LAD2'],
        'Potato': ['t25d/assessment/Potato_OFF3', 't25c/assessment/Potato_CEN3', 'm25e/assessment/Potato_CEN20', 'n26d/assessment/Potato_LAD2',
                   'census_mpb/pi05/assessment/Potato'],
        'CherryTomatoW30L40': ['t25c/assessment/CherryTomatoW30L40_CEN3', 'census_mpb/pi05/assessment/CherryTomatoW30L40'],
        'Plum': ['census_mpb/pi05/assessment/Plum'], 'Walnut': ['census_mpb/pi05/assessment/Walnut']}


def grasps(d):
    if os.path.exists(d + '/summary.json'):
        return [g for e in json.load(open(d + '/summary.json'))['episodes'] for g in e.get('grasp_results', [])], 'summary.json'
    G = []
    for f in glob.glob(d + '/direct_*.json'):
        try:
            G += json.load(open(f))
        except ValueError:
            pass
    return G, 'direct_*.json (arm still being scored)'


out = {}
for o, arms in ARMS.items():
    lo, src, kinds = [], [], {}
    for a in arms:
        G, how = grasps(R + a)
        b = [g['raw_threshold']['lower'] for g in G if (g.get('raw_threshold') or {}).get('kind') == 'bracketed']
        for g in G:
            k = (g.get('raw_threshold') or {}).get('kind'); kinds[k] = kinds.get(k, 0) + 1
        lo += b; src.append(dict(path='results/' + a + '/' + how.split(' ')[0], grasps=len(G), bracketed=len(b)))
    out[o] = dict(floor_N=round(st.median(lo), 2), n_bracketed=len(lo), min_lower_N=round(min(lo), 2), max_lower_N=round(max(lo), 2),
                  kinds=kinds, sources=src)
open(R + 'lm1/floors.json', 'w').write(json.dumps(out, indent=1))
for o, v in out.items():
    print(o, v['floor_N'], v['n_bracketed'], v['min_lower_N'], v['max_lower_N'], v['kinds'])
