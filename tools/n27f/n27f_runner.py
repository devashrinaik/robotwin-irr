"""N27-F runner = tools/n27a/n27b_runner.py COPIED (that runner takes neither the cap nor the mass as an argument).
Changed, and only these: (1) run data root OUT = /hdd_10tb/devashri/mpb_n27f; (2) the blocks are N27-F's cells, each
one (cap, mass) pair over fork seeds 0-49 (+ the check CHK: x 6, 3.0 N, seeds 0-4); (3) W only (S and R never run).
Everything below is N27-B's text, unchanged where not marked N27-F.

N27-B Part 2 runner = tools/n27a/n27a_runner.py's child() copied and made durable. The arms (W / S / R, class ARM,
BLOCKS, every rule and log) are imported UNCHANGED from tools/n27a/n27a_runner.py.

Durability (N27-B 3e):
  * each episode writes into its own fresh temporary folder <stage>/_tmp/x<K>_<arm>_s<seed>_<time>/ ;
    afterwards every file is fsync'ed, then renamed to its final name (never onto an existing file), the folders are
    fsync'ed; the recorder's per-arm traj/episodes.jsonl line lands as traj/episodes_seedNNN.jsonl (new name, so the
    old NUL-tailed episodes.jsonl is never appended to);
  * then the episode's row is appended to <stage>/w1.jsonl (w0.jsonl has a NUL tail from the 01:13 crash and is only
    read) with flush + fsync.
  * resume: an (arm, mass, seed) is skipped only if a row exists (any w*.jsonl of the stage, NUL-tolerant) AND all
    nine of its files exist and load. A seed with any file that does not load (or files without a row) is run again
    under the stage <block>_redo (then _redo2, ...), never over the old files; the old files stay where they are.
usage: envs/libero/bin/python tools/n27a/n27b_runner.py --block I|II --port P
"""
import argparse, json, os, pickle, sys, time
from pathlib import Path

sys.path.insert(0, '/ssd_4TB/devashri/mpb/tools/n27a')
import n27a_runner as A  # noqa: E402  (unchanged)

FP, ARM, D = A.FP, A.ARM, A.D
OUT = Path('/hdd_10tb/devashri/mpb_n27f')                                    # N27-F (1)
_C = [('c1', 6.0, 3.5), ('c2', 6.0, 4.0), ('c3', 4.0, 3.5), ('c4', 4.0, 4.0), ('c5', 4.0, 3.0), ('c6', 8.0, 4.0),
      ('c7', 8.0, 3.5), ('c8', 8.0, 3.0)]                                       # N27-F (2): run order
BLOCKS = {n: dict(cap=cap, nxt=cap, items=[(k, s) for s in range(50)]) for n, k, cap in _C}
BLOCKS['CHK'] = dict(cap=3.0, nxt=3.0, items=[(6.0, s) for s in range(5)])  # N27-F: check vs saved N26-D x 6 OFF3
SUBS = {'egg': 'e_seed{s:03d}.npz', 'fl': 'fl_seed{s:03d}.json', 'queries': ('q_seed{s:03d}.json', 'q_seed{s:03d}.npz'),
        'sense': 'x_seed{s:03d}.npz', 'steps': 's_seed{s:03d}.npz', 'sub': 'c_seed{s:03d}.npz',
        'traj': ('env01_ep{s4:04d}_traj.json', 'env01_ep{s4:04d}_traj.npz')}


def expected(stage, k, arm, seed):
    base = OUT / stage / f'x{k:g}' / arm
    out = []
    for sub, pat in SUBS.items():
        for p in (pat if isinstance(pat, tuple) else (pat,)):
            out.append(base / sub / p.format(s=seed, s4=seed))
    return out


def loads(p):
    import numpy as np
    try:
        if p.stat().st_size == 0:
            return False
        if p.suffix == '.npz':
            with np.load(p, allow_pickle=True) as z:
                for f in z.files:
                    z[f]
        elif p.suffix == '.json':
            json.loads(p.read_text())
        return True
    except Exception:
        return False


def rows(stage):
    out = {}
    for f in sorted((OUT / stage).glob('w*.jsonl')):
        for l in f.read_bytes().replace(b'\0', b'').decode(errors='replace').splitlines():
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get('kind') == 'episode':
                out[(r['arm'], r['mass_scale'], r['seed'])] = r
    return out


def fsync_path(p):
    fd = os.open(str(p), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def child(block, port):
    B = BLOCKS[block]
    A.N.set_task('Egg')
    tools = A.E.p2._setup()
    np, gf, image_tools, make_env, make_client, build_element, DUMMY, finalize = tools
    from websockets.exceptions import ConnectionClosed
    client = make_client('127.0.0.1', port)
    stages = [block] + [block + '_redo' + ('' if i == 1 else str(i)) for i in range(1, 6)]
    for s in stages[:2]:
        (OUT / s).mkdir(parents=True, exist_ok=True)
    env = make_env('Egg', log_dir=str(OUT / block / '_scratch'), camera_size=256)
    logs = {}

    def rec(stage, r):
        if stage not in logs:
            (OUT / stage).mkdir(parents=True, exist_ok=True)
            logs[stage] = open(OUT / stage / 'w1.jsonl', 'a')
        f = logs[stage]
        f.write(json.dumps(r, default=float) + '\n'); f.flush(); os.fsync(f.fileno())
        print(time.strftime('%H:%M:%S'), stage, json.dumps(r, default=float)[:400], flush=True)

    R = {s: rows(s) for s in stages}

    def state(stage, arm, k, seed):
        """'ok' (row + files load), 'clean' (no row, no files), 'bad' (anything else)."""
        ex = expected(stage, k, arm, seed)
        have = [p for p in ex if p.exists()]
        row = (arm, k, seed) in R[stage]
        if row and len(have) == len(ex) and all(loads(p) for p in ex):
            return 'ok'
        if not row and not have:
            return 'clean'
        return 'bad'

    def find_ok(arm, k, seed):
        for s in stages:
            if state(s, arm, k, seed) == 'ok':
                return s
        return None

    def run(stage, arm, k, seed, fork):
        nonlocal client
        D.K = k
        ARM.CAP, ARM.NEXT = B['cap'], B['nxt']
        final = OUT / stage / f'x{k:g}' / arm
        for attempt in range(4):
            tmp = OUT / stage / '_tmp' / f'x{k:g}_{arm}_s{seed:03d}_{time.strftime("%Y%m%d%H%M%S")}_{attempt}'
            tmp.mkdir(parents=True, exist_ok=False)
            try:
                ep = ARM(env, client, tools, seed, arm, tmp, snap=fork)
                r = ep.run(); r['block'] = block; r['stage'] = stage
            except ConnectionClosed as ex:
                rec(stage, dict(kind='reconnect', arm=arm, seed=seed, mass_scale=k, attempt=attempt, error=repr(ex)))
                if attempt == 3:
                    rec(stage, dict(kind='error', arm=arm, seed=seed, mass_scale=k, error=repr(ex))); return None
                time.sleep(5); client = make_client('127.0.0.1', port); continue
            except Exception as ex:
                import traceback
                rec(stage, dict(kind='error', arm=arm, seed=seed, mass_scale=k, error=repr(ex), tb=traceback.format_exc()[-1500:]))
                return None
            # durable: fsync every file, then rename into place (never over an existing file), fsync folders
            moved = []
            for p in sorted(x for x in tmp.rglob('*') if x.is_file()):
                fsync_path(p)
                rel = p.relative_to(tmp)
                name = rel.name
                if name == 'episodes.jsonl':
                    name = f'episodes_seed{seed:03d}.jsonl'
                dst = final / rel.parent / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    raise RuntimeError(f'refusing to overwrite {dst}')
                os.rename(p, dst); moved.append(dst)
            for dd in sorted({m.parent for m in moved} | {final, OUT / stage}):
                fsync_path(dd)
            r['trajectory'] = str(r['trajectory']).replace(str(tmp), str(final))
            r['files'] = [str(m) for m in moved]
            rec(stage, r); R[stage][(arm, k, seed)] = r
            return r
        return None

    for k, seed in B['items']:
        okst = {a: find_ok(a, k, seed) for a in ('W', 'S', 'R')}
        w_ok = okst['W']
        need = [] if w_ok else ['W']                                      # N27-F (3): W only, S and R never run
        if not need:
            continue
        # one stage per seed for what is (re)run: the first stage where this seed has no files at all for those arms
        st = next(s for s in stages if all(state(s, a, k, seed) == 'clean' for a in need))
        fork = None
        for arm in need:
            if arm != 'W':
                wst = find_ok('W', k, seed)
                if not (wst and R[wst][('W', k, seed)]['fl'].get('failed')):
                    break                                                 # no failed first lift: S and R not run
            if fork is None:
                with open(FP / f'fp_seed{seed:03d}.pkl', 'rb') as f:
                    fork = pickle.load(f)
            if run(st, arm, k, seed, fork) is None:
                break
    rec(block, dict(kind='block_done', block=block))
    env.close()
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--block', required=True, choices=list(BLOCKS)); ap.add_argument('--port', type=int, required=True)
    a = ap.parse_args()
    sys.exit(child(a.block, a.port))
