"""N26-F Part 1: the replay job list (one line per job: SET ARM TASK FORKDIR MASS SRC JSONL SEEDS OUT), split in seed blocks of 25.
usage: python3 tools/n26f/part1_jobs.py > results/n26f/part1/jobs.txt"""
R = '/ssd_4TB/devashri/mpb/results'
FPE = R + '/f2/full/forkpoints'
FPF = lambda f: R + f'/m25c/p1_{f}/forkpoints'
S = [('c_Egg', 'LAD2', 'Egg', FPE, 1, R + '/n26c/p2_Egg', range(100)),
     ('c_Potato', 'LAD2', 'Potato', FPF('Potato'), 1, R + '/n26c/p2_Potato', range(50)),
     ('c_CherryTomatoW30L40', 'LAD2', 'CherryTomatoW30L40', FPF('CherryTomatoW30L40'), 1, R + '/n26c/p2_CherryTomatoW30L40', range(50)),
     ('c_Walnut', 'LAD2', 'Walnut', FPF('Walnut'), 1, R + '/n26c/p2_Walnut', range(10, 50))]
for m in (6, 3):
    for a in ('LAD2', 'LADX'):
        S.append((f'd_m{m}', a, 'Egg', FPE, m, R + f'/n26d/p1_Egg_m{m}', range(50)))
S.append(('d_m1', 'LADX', 'Egg', FPE, 1, R + '/n26d/p1_Egg_m1', range(50)))
S.append(('d_Egg', 'LAD3', 'Egg', FPE, 1, R + '/n26d/p2_Egg', range(100)))
for a in ('LAD2', 'LAD2C2'):
    S.append(('d_Strawberry', a, 'Strawberry', R + '/n26c/p1_Strawberry/forkpoints', 1, R + '/n26d/p2_Strawberry', range(50)))
S.append(('t_Egg', 'OFF3', 'Egg', FPE, 1, R + '/t25d/p1_Egg', range(100)))
for name, arm, task, fp, k, jd, seeds in S:
    seeds = list(seeds)
    for i in range(0, len(seeds), 25):
        b = seeds[i:i + 25]
        print(name, arm, task, fp, k, f'{jd}/{arm}', jd, ','.join(map(str, b)), R + f'/n26f/part1/rep/{name}_{arm}')
