"""LM-1 inputs (CPU, read only of saved data): for each object, seeds 0-9 of its stock REC arm, the saved policy-input
images (agentview 'img', wrist 'wrist', 224x224 uint8) of the LAST policy query before the first closing command = the
query whose index equals the fork point's q (forkpoints/fp_seedNNN.pkl), and the saved task sentence (queries json).
Images -> /hdd_10tb/devashri/lm1_cache/frames/224/<obj>_s<seed>_{agent,wrist}.png; manifest -> results/lm1/frames.json.
usage: source tools/n26f/jobenv.sh; envs/libero/bin/python -B tools/lm1/frames224.py"""
import json, pickle
from pathlib import Path
import numpy as np
from PIL import Image
MPB = Path('/ssd_4TB/devashri/mpb'); HDD = Path('/hdd_10tb/devashri/mpb_moved_2026-11-25')
OUT = Path('/hdd_10tb/devashri/lm1_cache/frames/224'); OUT.mkdir(parents=True, exist_ok=True)
SRC = {'Egg': 'results/f2/full', 'Potato': 'results/m25c/p1_Potato', 'CherryTomatoW30L40': 'results/m25c/p1_CherryTomatoW30L40',
       'Walnut': 'results/m25c/p1_Walnut', 'Strawberry': 'results/n26c/p1_Strawberry', 'Plum': 'results/n26c/p1_Plum',
       'PaperCup': 'results/n25c/p4_PaperCup', 'PortionCup': 'results/n25c/p4_PortionCup', 'Yakult': 'results/n25c/p4_Yakult'}
man = []
for o, src in SRC.items():
    for s in range(10):
        fp = pickle.load(open(MPB / src / 'forkpoints' / f'fp_seed{s:03d}.pkl', 'rb'))
        qd = MPB / src / 'REC/queries'
        if not (qd / f'q_seed{s:03d}.npz').exists():
            qd = HDD / src / 'REC/queries'
        z = np.load(qd / f'q_seed{s:03d}.npz'); j = json.loads((qd / f'q_seed{s:03d}.json').read_text())
        qi = np.flatnonzero(np.asarray(z['q']) == fp['q'])
        assert len(qi) == 1, (o, s, fp['q'])
        i = int(qi[0])
        assert int(z['t'][i]) == int(fp['t']), (o, s, int(z['t'][i]), fp['t'])
        f = {}
        for k, nm in (('img', 'agent'), ('wrist', 'wrist')):
            p = OUT / f'{o}_s{s}_{nm}.png'; Image.fromarray(np.asarray(z[k][i], dtype=np.uint8)).save(p); f[nm] = str(p)
        assert len(j['prompt']) == 1
        man.append(dict(object=o, seed=s, q=int(fp['q']), t=int(fp['t']), prompt=j['prompt'][0], img224=f, query_file=str(qd / f'q_seed{s:03d}.npz'),
                        forkpoint=str(MPB / src / 'forkpoints' / f'fp_seed{s:03d}.pkl')))
(MPB / 'results/lm1/frames.json').write_text(json.dumps(man, indent=1))
print(len(man), sorted({(m['object'], m['prompt']) for m in man}))
