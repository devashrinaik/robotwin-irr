"""Census orchestrator (restart, prereg Amendment 2): pi05-LIBERO rollouts via the MPB launcher, one task
(100 episodes, seeds 0..99) per batch, then MPB batch scoring behind them.

Meant to run detached:  setsid nohup python src/census_run.py >> logs/census_<date>.log 2>&1 < /dev/null &

Host standing clause (never changes a limit):
  GPU line as clarified in prereg Amendment 3:
  (a) our process is capped at 0.55 of the card by XLA_PYTHON_CLIENT_MEM_FRACTION (runtime, unchanged); our
      processes' measured use on the card going past 0.55 * total -> HALT (our jobs stopped, reported);
  (b) a batch launches on a card only if total card use + NEED_MIB < 0.8 * total (DECISIONS 48 B);
  (c) at every batch boundary, a card whose total use is above 0.8 * total is not eligible, and a card in use by us above 0.8 * total is a hard limit (DECISIONS 48 B).
  Among eligible cards the one with the most free memory is picked. If none: WAIT, log, re-check every 300 s.
  Never kills or displaces another user's process.
  - One policy server at a time (batches are sequential; each launcher starts and stops its own server).
  - free disk on /ssd_4TB < 100 GB -> HALT (nothing deleted); MemAvailable < 16 GB -> HALT.
  - Scoring (prereg Amendment 5, superseding A4): nice 19, one batch at a time, own session, 12 active workers.
    If 1-min load > 40 the active count drops to 4 until load < 30, then returns to 12. "Active" = pool workers
    not SIGSTOPped by us that are busy (have a solver child, or used >= 1 s CPU since the last ~5 s tick). Busy workers above
    the target are SIGSTOPped (newest first, with their solvers); stopped workers are SIGCONTed (oldest first)
    whenever fewer than the target are busy, so a stopped worker's episode is never stranded. New batches are
    launched with --workers 12. 1-min load > 1.5 * cores -> SIGSTOP the whole scoring tree; SIGCONT when it falls.
  - Resume (A4): `--resume [--adopt TASK:PID]` skips tasks whose rollouts are complete / whose scoring has a
    summary.json, and adopts an already-running scoring process instead of restarting it.
  - Resources logged before every launch and every 60 s -> logs/census_resources.log.
Milestones/halts/waits -> logs/census_events.log. Reports are written automatically at 300 scored episodes
and at the end (results/census_mpb/pi05/report_300.md, report_600.md).
"""
import json, os, shutil, signal, subprocess, sys, time
from pathlib import Path

MPB = Path('/ssd_4TB/devashri/mpb')
OUT = MPB / 'results/census_mpb/pi05'
RUN = OUT / 'run'                      # per-task launcher outputs: RUN/<task>/rollouts/<task>
TASKS = ['Walnut', 'Egg', 'CherryTomatoW30L40', 'Potato', 'Strawberry', 'Plum']
EPISODES = 100
GPUS = [0, 1]
NEED_MIB = 10240                       # pi05 server + runner; measured 9175 MiB above baseline on 2026-10-31
WAIT_S = 300
PROC_FRAC, LAUNCH_FRAC, BUSY_FRAC = 0.55, 0.8, 0.8   # DECISIONS 48 B (2026-11-04): 0.8 launch, 0.8 ceiling
DISK_MIN_GB, RAM_MIN_GB, LOAD_MULT, WORKERS = 100, 16, 1.5, 12
THROTTLE_HI, THROTTLE_LO, THROTTLED_WORKERS, ACTIVE = 40, 30, 4, 12
BUSY_TICKS = 100   # >= 1 s CPU per ~5 s tick without a solver child = busy in Python (idle pool workers use ~0)
RES_LOG, EV_LOG = MPB / 'logs/census_resources.log', MPB / 'logs/census_events.log'
NCPU = os.cpu_count()
FEM = f'source ~/miniconda3/etc/profile.d/conda.sh && conda activate {MPB}/envs/fem && '


def now():
    return time.strftime('%Y-%m-%d %H:%M:%S')


OUR_PIDS = set()   # pid tree of the running rollout batch (set in main)


def gpus():
    q = subprocess.run(['nvidia-smi', '--query-gpu=index,uuid,memory.used,memory.total', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True, check=True).stdout.strip().splitlines()
    apps = subprocess.run(['nvidia-smi', '--query-compute-apps=gpu_uuid,pid,used_memory', '--format=csv,noheader,nounits'],
                          capture_output=True, text=True).stdout.strip().splitlines()
    ours = {}
    for a in apps:
        try:
            u, pid, m = (x.strip() for x in a.split(','))
            if int(pid) in OUR_PIDS:
                ours[u] = ours.get(u, 0) + int(m)
        except ValueError:
            pass
    out = {}
    for line in q:
        i, uuid, used, total = (x.strip() for x in line.split(','))
        used, total = int(used), int(total)
        out[int(i)] = dict(used_mib=used, total_mib=total, free_mib=total - used, ours_mib=ours.get(uuid, 0),
                           proc_cap_mib=int(PROC_FRAC * total), launch_lim_mib=int(LAUNCH_FRAC * total),
                           busy_lim_mib=int(BUSY_FRAC * total))
    return out


def resources():
    mem = dict(l.split(':') for l in Path('/proc/meminfo').read_text().splitlines())
    return dict(load1=round(os.getloadavg()[0], 2), ncpu=NCPU,
                ram_avail_gb=round(int(mem['MemAvailable'].split()[0]) / 2**20, 1),
                disk_free_gb=round(shutil.disk_usage('/ssd_4TB').free / 2**30, 1),  # GiB (stricter than GB)
                gpus=gpus())


def log_res(tag, r=None):
    r = r or resources()
    with RES_LOG.open('a') as f:
        f.write(json.dumps(dict(time=now(), tag=tag, **r)) + '\n')
    return r


def event(msg):
    line = f'{now()} {msg}'
    print(line, flush=True)
    with EV_LOG.open('a') as f:
        f.write(line + '\n')


def tree(pid):
    kids = {}
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                ppid = int((p / 'stat').read_text().rsplit(')', 1)[1].split()[1])
                kids.setdefault(ppid, []).append(int(p.name))
            except (OSError, IndexError, ValueError):
                pass
    out, stack = [], [pid]
    while stack:
        x = stack.pop(); out.append(x); stack.extend(kids.get(x, []))
    return out


def signal_tree(proc, sig):
    if proc is None or proc.poll() is not None:
        return
    for p in tree(proc.pid):
        try:
            os.kill(p, sig)
        except ProcessLookupError:
            pass


def stop(proc):
    if proc is None or proc.poll() is not None:
        return
    signal_tree(proc, signal.SIGCONT)
    signal_tree(proc, signal.SIGTERM)
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        signal_tree(proc, signal.SIGKILL); proc.wait()


def hard_limits(r, gpu_in_use):
    bad = []
    if r['disk_free_gb'] < DISK_MIN_GB:
        bad.append(f"disk_free {r['disk_free_gb']} GB < {DISK_MIN_GB} GB")
    if r['ram_avail_gb'] < RAM_MIN_GB:
        bad.append(f"ram_avail {r['ram_avail_gb']} GB < {RAM_MIN_GB} GB")
    if gpu_in_use is not None:
        g = r['gpus'][gpu_in_use]
        if g['ours_mib'] > g['proc_cap_mib']:
            bad.append(f"gpu{gpu_in_use} our processes use {g['ours_mib']} MiB > 0.55 cap {g['proc_cap_mib']} MiB")
        if g['used_mib'] > g['busy_lim_mib']:   # DECISIONS 48 B: 0.8 ceiling on the whole card while ours runs
            bad.append(f"gpu{gpu_in_use} card use {g['used_mib']} MiB > 0.8 ceiling {g['busy_lim_mib']} MiB")
    return bad


def pick_gpu(r):
    ok = [i for i in GPUS if r['gpus'][i]['used_mib'] <= r['gpus'][i]['busy_lim_mib']
          and r['gpus'][i]['used_mib'] + NEED_MIB < r['gpus'][i]['launch_lim_mib']]
    return max(ok, key=lambda i: r['gpus'][i]['free_mib']) if ok else None


class Adopted:
    """A scoring process started by an earlier orchestrator (not our child): poll via /proc, verdict via outputs."""
    def __init__(self, pid, outdir):
        self.pid, self.outdir, self.returncode = pid, Path(outdir), None

    def poll(self):
        if self.returncode is None and not Path(f'/proc/{self.pid}').exists():
            ok = (self.outdir / 'summary.json').exists() and not list(self.outdir.glob('error_*.json'))
            self.returncode = 0 if ok else 1
        return self.returncode

    def wait(self, timeout=None):
        t0 = time.time()
        while self.poll() is None:
            if timeout is not None and time.time() - t0 > timeout:
                raise subprocess.TimeoutExpired('adopted', timeout)
            time.sleep(0.5)
        return self.returncode


def pool_workers(proc):
    """Direct children of the scoring python process = ProcessPoolExecutor workers, oldest first."""
    kids = []
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                f = (p / 'stat').read_text().rsplit(')', 1)[1].split()
                if int(f[1]) == proc.pid:
                    kids.append((int(f[19]), int(p.name)))
            except (OSError, IndexError, ValueError):
                pass
    return [pid for _, pid in sorted(kids)]


def cpu_ticks(pid):
    try:
        f = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        return int(f[11]) + int(f[12])
    except (OSError, IndexError, ValueError):
        return None


def has_children(pid):
    return len(tree(pid)) > 1   # tree() walks /proc processes only, so threads are not counted


def signal_pids(pids, sig):
    for root in pids:
        for x in tree(root):
            try:
                os.kill(x, sig)
            except ProcessLookupError:
                pass


def bash(cmd, log, nice=False):
    full = ['bash', '-c', f'source {MPB}/env.sh; ' + cmd]
    if nice:
        full = ['nice', '-n', '19'] + full
    return subprocess.Popen(full, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                            start_new_session=True, cwd=MPB / 'ManiPhysicsBench')


def write_report(tasks, tag):
    md = OUT / f'report_{tag}.md'
    args = ' '.join(f'{t}={OUT}/assessment/{t}' for t in tasks)
    rc = subprocess.run(['nice', '-n', '19', 'bash', '-c',
                         f'source {MPB}/env.sh; {FEM} PYTHONPATH=src python {MPB}/src/census_report.py {md} {args}'],
                        cwd=MPB / 'ManiPhysicsBench', stdout=(MPB / 'logs/census_report.log').open('a'),
                        stderr=subprocess.STDOUT).returncode
    event(f'REPORT_{tag} written={md} rc={rc}')


def rollouts_complete(task):
    m = RUN / task / 'rollouts' / task / 'traj' / task / 'episodes.jsonl'
    st = RUN / task / 'launcher' / 'status.json'
    return (m.exists() and len([l for l in m.read_text().splitlines() if l.strip()]) == EPISODES
            and st.exists() and json.loads(st.read_text()).get('state') == 'completed')


def main():
    resume = '--resume' in sys.argv
    adopt = sys.argv[sys.argv.index('--adopt') + 1].split(':') if '--adopt' in sys.argv else None
    OUT.mkdir(parents=True, exist_ok=True)
    if not resume and RUN.exists() and any(RUN.iterdir()):
        event(f'HALT preflight: {RUN} exists and is not empty; refusing to overwrite'); return 2
    RUN.mkdir(parents=True, exist_ok=True)
    event(f'ORCHESTRATOR_START pid={os.getpid()} pgid={os.getpgid(0)} sid={os.getsid(0)} tasks={TASKS} '
          f'episodes={EPISODES} gpus={GPUS} need_mib={NEED_MIB} proc/launch/busy={PROC_FRAC}/{LAUNCH_FRAC}/{BUSY_FRAC} '
          f'workers={WORKERS} active={ACTIVE} throttle>{THROTTLE_HI}->{THROTTLED_WORKERS} until<{THROTTLE_LO} resume={resume} adopt={adopt}')
    roll = score = None
    roll_task = roll_gpu = None
    todo, queue, done_scoring = list(TASKS), [], []
    scoring_task, paused, peak, last_log, last_wait = None, False, {}, 0, 0.0
    throttled = []   # pool-worker pids currently SIGSTOPped by the A5 cap (oldest first)
    low, ticks = False, {}   # A5: load-40 mode; last CPU ticks per pool worker
    if resume:
        todo = [t for t in TASKS if not rollouts_complete(t)]
        if todo and todo != TASKS[len(TASKS) - len(todo):]:
            event(f'HALT resume: incomplete rollouts are not a suffix of the task order: {todo}'); return 2
        for t in [t for t in TASKS if t not in todo]:
            if (OUT / 'assessment' / t / 'summary.json').exists():
                done_scoring.append(t)
            elif adopt and adopt[0] == t:
                score, scoring_task = Adopted(int(adopt[1]), OUT / 'assessment' / t), t
                if score.poll() is not None:
                    event(f'HALT resume: adopted scoring pid {adopt[1]} for {t} is not running'); return 2
                signal_tree(score, signal.SIGCONT)   # clear any SIGSTOP left by the previous orchestrator
            else:
                queue.append(t)
        event(f'RESUME_STATE rollouts_todo={todo} scored={done_scoring} adopted={scoring_task} queue={queue}')

    def halt(reason):
        event(f'HALT {reason}')
        log_res('halt')
        stop(roll); stop(score)

    while True:
        r = resources()
        if roll is not None:
            OUR_PIDS.clear(); OUR_PIDS.update(tree(roll.pid))
        if roll_gpu is not None:
            peak[roll_task] = max(peak.get(roll_task, 0), r['gpus'][roll_gpu]['ours_mib'])
        if time.time() - last_log >= 60:
            log_res(f'tick rollout={roll_task}@gpu{roll_gpu} scoring={scoring_task} paused={paused}', r)
            last_log = time.time()
        bad = hard_limits(r, roll_gpu)
        if bad:
            halt('; '.join(bad)); return 3

        # ---- scoring: A5 active-worker cap (12; 4 while load > 40 until < 30)
        if score is not None and score.poll() is None and not paused:
            if not low and r['load1'] > THROTTLE_HI:
                low = True
                event(f'THROTTLE scoring {scoring_task}: load1 {r["load1"]} > {THROTTLE_HI}; active target {THROTTLED_WORKERS}')
                log_res('throttle', r)
            elif low and r['load1'] < THROTTLE_LO:
                low = False
                event(f'UNTHROTTLE scoring {scoring_task}: load1 {r["load1"]} < {THROTTLE_LO}; active target {ACTIVE}')
                log_res('unthrottle', r)
            target = THROTTLED_WORKERS if low else ACTIVE
            ws = pool_workers(score)
            throttled = [w for w in throttled if w in ws]
            busy = []
            for w in ws:
                if w in throttled:
                    continue
                t = cpu_ticks(w)
                if has_children(w) or (t is not None and t - ticks.get(w, t) >= BUSY_TICKS):
                    busy.append(w)
                if t is not None:
                    ticks[w] = t
            if len(busy) > target:
                extra = busy[target:]           # newest first stopped (busy is oldest-first)
                signal_pids(extra, signal.SIGSTOP); throttled += extra
                event(f'CAP scoring {scoring_task}: stopped {len(extra)} busy workers; active {target}, stopped {len(throttled)}')
            elif len(busy) < target and throttled:
                back = throttled[:target - len(busy)]
                signal_pids(back, signal.SIGCONT); throttled = throttled[len(back):]
                for w in back:
                    ticks.pop(w, None)
                event(f'CAP scoring {scoring_task}: resumed {len(back)} stopped workers ({len(busy)} busy < {target}); stopped {len(throttled)}')
        # ---- scoring pause/resume on load (1.5 x cores)
        if score is not None and score.poll() is None:
            if not paused and r['load1'] > LOAD_MULT * NCPU:
                signal_tree(score, signal.SIGSTOP); paused = True
                event(f'PAUSE scoring {scoring_task}: load1 {r["load1"]} > {LOAD_MULT * NCPU}'); log_res('pause', r)
            elif paused and r['load1'] <= LOAD_MULT * NCPU:
                signal_tree(score, signal.SIGCONT); paused = False
                if throttled:   # keep the load-40 rule in force after a full pause
                    signal_pids(throttled, signal.SIGSTOP)
                event(f'RESUME scoring {scoring_task}: load1 {r["load1"]}'); log_res('resume', r)

        # ---- rollout batch finished?
        if roll is not None and roll.poll() is not None:
            rc = roll.returncode
            event(f'ROLLOUTS_EXIT {roll_task} gpu={roll_gpu} rc={rc} peak_ours_mib={peak.get(roll_task)}')
            if rc == 0:
                queue.append(roll_task)
            else:
                event(f'FAILED rollouts {roll_task} rc={rc} (see {RUN}/{roll_task}/launcher); no further rollouts launched')
                todo = []
            roll, roll_task, roll_gpu = None, None, None

        # ---- launch next rollout batch (pre-flight on both cards)
        if roll is None and todo and time.time() - last_wait >= WAIT_S:
            r = log_res(f'preflight_rollouts {todo[0]}')
            bad = hard_limits(r, None)
            if bad:
                halt('preflight: ' + '; '.join(bad)); return 2
            g = pick_gpu(r)
            if g is None:
                last_wait = time.time()
                event('WAIT no eligible card (need used+{} < 0.8 and used <= 0.8): {}; re-check in {} s'.format(
                    NEED_MIB, ', '.join(f"gpu{i} used {v['used_mib']}/{v['total_mib']} MiB" for i, v in r['gpus'].items()), WAIT_S))
            else:
                roll_task, roll_gpu = todo.pop(0), g
                py = MPB / 'envs/libero/bin/python'
                cmd = (f"exec {py} -c \"import sys; sys.path.insert(0,'src'); from maniphysics.evaluation.models import main; "
                       f"sys.argv=['models','libero/pi05','--runtime','{MPB}/runtime_pi05.json','--tasks','{roll_task}',"
                       f"'--episodes','{EPISODES}','--gpu','{g}','--output','{RUN / roll_task}']; main()\"")
                roll = bash(cmd, (MPB / f'logs/census_rollouts_{roll_task}.log').open('a'))
                v = r['gpus'][g]
                event(f'START rollouts {roll_task} pid={roll.pid} gpu={g} card_before={v["used_mib"]}/{v["total_mib"]} MiB free={v["free_mib"]} MiB other_card={ {i: x["used_mib"] for i, x in r["gpus"].items() if i != g} }')

        # ---- scoring
        if score is not None and score.poll() is not None:
            rc = score.returncode
            event(f'SCORED {scoring_task} rc={rc}')
            if rc != 0:
                event(f'FAILED scoring {scoring_task} rc={rc}')
            else:
                done_scoring.append(scoring_task)
                if len(done_scoring) == 3 and done_scoring == TASKS[:3]:
                    event(f'MILESTONE_300 scored tasks={done_scoring}')
                    write_report(done_scoring, '300')
            score, scoring_task, paused, throttled, low, ticks = None, None, False, [], False, {}
        if score is None and queue and r['load1'] <= LOAD_MULT * NCPU:
            r = log_res(f'preflight_scoring {queue[0]}')
            bad = hard_limits(r, roll_gpu)
            if bad:
                halt('preflight scoring: ' + '; '.join(bad)); return 3
            scoring_task = queue.pop(0)
            cmd = (f"{FEM} exec python -m maniphysics.evaluation.batch {RUN}/{scoring_task}/rollouts/{scoring_task} "
                   f"--runtime runtime/fem.json --output {OUT}/assessment/{scoring_task} --workers {WORKERS}")
            score = bash(cmd, (MPB / f'logs/census_score_{scoring_task}.log').open('a'), nice=True)
            event(f'START scoring {scoring_task} pid={score.pid} workers={WORKERS} nice=19')

        if roll is None and score is None and not queue and not todo:
            if len(done_scoring) == len(TASKS):
                event('DONE all 6 tasks scored')
                write_report(done_scoring, '600')
            else:
                event(f'STOPPED scored={done_scoring}')
                if done_scoring:
                    write_report(done_scoring, f'partial{len(done_scoring) * EPISODES}')
            log_res('end')
            return 0
        time.sleep(5)


if __name__ == '__main__':
    sys.exit(main())
