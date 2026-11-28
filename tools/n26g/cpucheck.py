"""N26-G CPU check: run an N26-G arm (tools/n26g/n26g_runner.py make(), unchanged) from saved fork points with a stub client
that serves the SAVED action chunks of an earlier rollout (SRC/queries/q_seedNNN.npz, q >= fork q, in order; = N26-F
part1_replay's Stub). For LAD2 the replay must reproduce the saved rollout exactly (same wrapper decisions); for LAD4 the
wrapper diverges from the saved rollout, the chunks then are only plausible policy actions (when they run out the last
chunk is repeated: FLAG, CPU check only). Everything is written under OUTDIR (on /hdd_10tb).
usage (via tools/n26g/cpurun.sh): cpucheck.py ARM TASK FORKDIR MASS SRC_ARM_DIR SEEDS OUTDIR"""
import pickle, sys, json, time
from pathlib import Path
import numpy as np

MPB = Path('/ssd_4TB/devashri/mpb')
sys.path.insert(0, str(MPB / 'tools/n26g'))
import n26g_runner as NG  # noqa: E402


class Stub:
    def __init__(self, chunks):
        self.chunks, self.i = list(chunks), 0

    def infer(self, el):
        c = self.chunks[min(self.i, len(self.chunks) - 1)]; self.i += 1
        return dict(actions=np.asarray(c), noise_sha='replay')


def main(arm, task, fpd, mass, src, seeds, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    NG.D.K = mass; NG.N.set_task(task)
    tools = NG.E.p2._setup()
    env = tools[3](task, log_dir=str(out / '_scratch'), camera_size=256)
    log = (out / 'check.jsonl').open('a')
    for seed in seeds:
        qp = Path(src) / 'queries' / f'q_seed{seed:03d}.npz'
        if not qp.exists():
            qp = Path('/hdd_10tb/devashri/mpb_moved_2026-11-25') / qp.relative_to(MPB)
        q = np.load(qp, allow_pickle=True)
        fork = pickle.load(open(Path(fpd) / f'fp_seed{seed:03d}.pkl', 'rb'))
        chunks = [q['chunk'][i] for i in range(len(q['q'])) if int(q['q'][i]) >= int(fork['q'])]
        st = Stub(chunks)
        t0 = time.time()
        try:
            r = NG.make(arm, env, st, tools, seed, out / arm, fork).run()
        except Exception:
            import traceback
            r = dict(kind='error', arm=arm, seed=seed, tb=traceback.format_exc()[-2000:])
        r.update(stub_chunks=len(chunks), stub_served=st.i, stub_repeated=max(0, st.i - len(chunks)), check_wall_s=round(time.time() - t0, 1))
        log.write(json.dumps(r, default=float) + '\n'); log.flush()
        print(arm, task, mass, seed, 'success', r.get('success'), 'refused', r.get('refused'), 'steps', r.get('steps'),
              'served', st.i, 'of', len(chunks), 'err', r.get('kind') == 'error', flush=True)
    env.close()


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], float(a[3]), a[4], [int(x) for x in a[5].split(',')], a[6])
