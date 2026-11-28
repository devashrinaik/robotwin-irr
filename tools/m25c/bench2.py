"""M25-C Part 2a bench = tools/n25c/bench.py copied; changes: caps stock and 2 N (set_cap(2.0)), output results/m25c/bench2, s2 = v_2N / 0.13176.
N25-C Part 1 bench (no policy): free-closing finger speed at stock (20 N) and under the 3 N cap, Egg scene.
Per seed: env.seed(s), reset, 10 DUMMY (open) steps, then 60 steps of a = [0]*6 + [1] (arm still, close).
Finger joint positions are logged every physics substep (wrapper on task._update_observables, as F2's hook).
Per finger: travel = |q(end) - q(command)|; t10 / t90 = first substep at 10 % / 90 % of travel (linear interpolation);
speed = 0.8 * travel / (t90 - t10). Caps are applied with F2's Episode.set_cap / reset_cap (imported, unchanged).
Also logged: any finger contact with a non-finger body during the close (a free close needs none).
usage: envs/libero/bin/python tools/n25c/bench.py  -> results/m25c/bench2/{bench.json, bench.csv}"""
import csv, json, sys, time
from pathlib import Path
MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/f2'))
import f2_runner as f2  # noqa: E402  (unchanged)
import pocg2_run as p2  # noqa: E402
OUT = MPB / 'results/m25c/bench2'; OUT.mkdir(parents=True, exist_ok=True)
SEEDS = list(range(5))

def main():
    tools = p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    env = make_env('Egg', log_dir=str(OUT / '_scratch'), camera_size=64)
    rows = []
    for cap in ('stock', '2N'):
        for s in SEEDS:
            ep = f2.Episode(env, None, tools, s, 'BENCH', OUT)
            env.seed(s); env.reset(); ep.bind(); ep.reset_cap()
            task = env.env
            for _ in range(10):
                env.step(DUMMY)
            if cap == '2N':
                ep.set_cap(2.0)
            fr = [task.sim.model.actuator_forcerange[i].tolist() for i in ep.ids]
            log = []
            orig = type(task)._update_observables
            def hook(force=False, _o=orig):
                _o(task, force=force)
                log.append((float(task.sim.data.time), *ep.fq()))
            task._update_observables = hook
            q0 = ep.fq(); t0 = float(task.sim.data.time)
            for _ in range(60):
                env.step([0.0] * 6 + [1.0])
            task.__dict__.pop('_update_observables', None)
            ep.reset_cap()
            L = np.asarray(log)
            t = L[:, 0] - t0
            for k in range(2):
                q = L[:, 1 + k]; tr = abs(q[-1] - q0[k]); prog = np.abs(q - q0[k]) / tr
                def cross(f):
                    i = int(np.argmax(prog >= f)); 
                    if i == 0: return float(t[0])
                    return float(t[i - 1] + (f - prog[i - 1]) / (prog[i] - prog[i - 1]) * (t[i] - t[i - 1]))
                t10, t90 = cross(.1), cross(.9)
                rows.append(dict(cap=cap, seed=s, finger=k + 1, forcerange=json.dumps(fr[k]), q_cmd=q0[k], q_end=float(q[-1]),
                                 travel_mm=tr * 1e3, t10_s=t10, t90_s=t90, speed_m_s=0.8 * tr / (t90 - t10),
                                 rest_end=float(abs(q[-1] - q[-2])), substeps=len(q)))
                print(rows[-1], flush=True)
    env.close()
    with open(OUT / 'bench.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    import statistics as st
    v = {c: {k: [r['speed_m_s'] for r in rows if r['cap'] == c and r['finger'] == k] for k in (1, 2)} for c in ('stock', '2N')}
    res = {c: {f'finger{k}': dict(mean=st.mean(v[c][k]), min=min(v[c][k]), max=max(v[c][k])) for k in (1, 2)} for c in v}
    for c in v:
        res[c]['both_mean'] = st.mean(v[c][1] + v[c][2])
    res['s2'] = res['2N']['both_mean'] / 0.13176   # M25-C: brief's form, v_2N / 0.13176
    res['s2_vs_this_stock'] = res['2N']['both_mean'] / res['stock']['both_mean']
    res['s2_per_finger'] = [res['2N'][f'finger{k}']['mean'] / res['stock'][f'finger{k}']['mean'] for k in (1, 2)]
    (OUT / 'bench.json').write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
    return 0

if __name__ == '__main__':
    sys.exit(main())
