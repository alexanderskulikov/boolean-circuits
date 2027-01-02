"""Checkpointed, deadline-limited portfolio search for this repository.

Examples (deadline has an explicit local timezone):
  .venv/bin/python util/night_search.py start --until 2026-12-09T10:00:00+02:00
  .venv/bin/python util/night_search.py status
  .venv/bin/python util/night_search.py stop

Each job runs in a separate process group with a hard wall-clock timeout.
Only verified improvements reach the existing store. No git operations,
network services, or modifications of pre-existing scripts are performed.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import time
import traceback
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
PYTHON = REPO / '.venv/bin/python'
SEARCH_ROOT = REPO / 'work/night_search'
ZONE = ZoneInfo('Asia/Nicosia')
STOPPING = False


def now():
    return datetime.now(ZONE).isoformat(timespec='seconds')


def atomic_json(path, data):
    tmp = path.with_suffix('.%d.tmp' % os.getpid())
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    tmp.replace(path)


def event(run, **data):
    data = {'time': now(), 'pid': os.getpid(), **data}
    with (run / 'events.jsonl').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(data, sort_keys=True) + '\n')
        f.flush()


def snapshot():
    from spec import FUNCTIONS, BASES, NS
    from store import best_path

    result = {}
    for f in FUNCTIONS:
        for b in BASES:
            for n in NS:
                best = best_path(f, b, n)
                if best:
                    result['%s %s %d' % (f, b, n)] = {
                        'size': best[0], 'path': str(Path(best[1]).relative_to(REPO))}
    return result


def load_best(f, b, n):
    from store import best_circuit

    for _ in range(3):
        try:
            return best_circuit(f, b, n)
        except FileNotFoundError:
            # Another search can replace a best file between glob and open.
            pass
    return None


def publish(run, c, f, b, source, seed):
    from store import best_size, save
    from xaig import write_bench

    if c is None:
        return 0
    c = c.cleanup()
    saved = 0
    bases = ('u2', 'b2') if c.is_aig() else ('b2',)
    for basis in bases:
        before = best_size(f, basis, c.n)
        if before is not None and before <= c.size():
            continue
        if save(c, f, basis, c.n, 'night-search %s seed=%d' % (source, seed), verbose=True):
            # Preserve the discovery separately, even if a later search wins.
            name = '%s_%s_n%02d_size%d_%d.bench' % (f, basis, c.n, c.size(), os.getpid())
            write_bench(c, str(run / 'discoveries' / name))
            event(run, kind='improvement', function=f, basis=basis, n=c.n,
                  before=before, after=c.size(), method=source, seed=seed, artifact=name)
            saved += 1
    return saved


def remember(run, c, f, b, source):
    """Keep diverse, nearly competitive starting points for future searches."""
    from store import best_size
    from xaig import write_bench

    if c is None:
        return
    c = c.cleanup()
    best = best_size(f, b, c.n)
    if best is None or c.size() > best + max(5, int(0.08 * best)):
        return
    if b == 'u2' and not c.is_aig():
        return
    key = '%s_%s_n%02d' % (f, b, c.n)
    folder = run / 'candidates' / key
    folder.mkdir(exist_ok=True)
    fingerprint = hashlib.sha256(repr((c.nodes, c.outputs)).encode()).hexdigest()[:16]
    path = folder / ('%04d_%s.bench' % (c.size(), fingerprint))
    if not path.exists():
        tmp = path.with_suffix('.%d.tmp' % os.getpid())
        write_bench(c, str(tmp), comments=[source])
        tmp.replace(path)
    # Bound disk usage; allow a few larger but structurally different starts.
    for old in sorted(folder.glob('*.bench'))[6:]:
        old.unlink(missing_ok=True)


def starting_point(run, f, b, n, rng, diverse=True):
    from xaig import read_bench

    files = list((run / 'candidates' / ('%s_%s_n%02d' % (f, b, n))).glob('*.bench'))
    if diverse and files and rng.random() < 0.4:
        try:
            return read_bench(str(rng.choice(files)))
        except FileNotFoundError:
            pass
    return load_best(f, b, n)


def do_construct(run, task, rng):
    from search_constructions import Constructors
    import tools

    f, b, n, seed = (task[k] for k in ('function', 'basis', 'n', 'seed'))
    maker = Constructors(b, seed)
    candidates = []
    for i in range(task.get('trials', 12)):
        variant = rng.randrange(100000)
        c = maker.arithmetic(f, n, variant)
        candidates.append((c, 'random-counting'))
        d = maker.carry_split(f, n, variant)
        if d is not None:
            candidates.append((d, 'carry-decomposition'))
    # Test the smallest candidates first, and keep structurally different seeds.
    candidates.sort(key=lambda x: x[0].size())
    seen = set()
    for c, method in candidates[:4]:
        signature = repr((c.nodes, c.outputs))
        if signature in seen:
            continue
        seen.add(signature)
        publish(run, c, f, b, method, seed)
        remember(run, c, f, b, method)
    if candidates and task.get('polish'):
        c, method = candidates[0]
        from store import best_size
        if c.size() <= best_size(f, b, n) + 8:
            if b == 'u2':
                d = tools.abc_u2(c, 'rs', T=5, seed=seed, timeout=20)
            else:
                d = tools.eslim(c, b, T=15, seed=seed, timeout=40)
            publish(run, d, f, b, method + '+polish', seed)
            remember(run, d, f, b, method + '+polish')


def do_restrict(run, task, rng):
    from search_constructions import identify_outputs, restrict_inputs
    from spec import FUNCTIONS

    f, b, n, seed = (task[k] for k in ('function', 'basis', 'n', 'seed'))
    sources = [f, 'sort', 'sum', rng.choice(FUNCTIONS)]
    for sf in dict.fromkeys(sources):
        for delta in rng.sample(list(range(0, min(6, 63 - n) + 1)),
                                min(3, 64 - n)):
            c = load_best(sf, b, n + delta)
            if c is None:
                continue
            for _ in range(task.get('trials', 12)):
                positions = rng.sample(range(c.n), delta)
                fixed = {p: rng.randrange(2) for p in positions}
                ones = sum(fixed.values())
                complement = rng.random() < 0.35
                d = restrict_inputs(c, fixed, complement)
                for target, candidate in identify_outputs(d, sf, delta - ones, ones, complement):
                    method = 'restriction-%s-n%d-%s-dual%d' % (sf, c.n, fixed, complement)
                    publish(run, candidate, target, b, method, seed)
                    remember(run, candidate, target, b, method)


def do_exact(run, task, rng):
    from exact import SAT, check_rows, symmetric_rows, synth
    from spec import spec
    from store import best_size

    f, b, n, seed = (task[k] for k in ('function', 'basis', 'n', 'seed'))
    tables = spec(f, n)
    rows = symmetric_rows(tables, n)
    # Input permutations change branching without changing the specification.
    perm = rng.sample(range(n), n)
    rows = [(tuple(x[p] for p in perm), y) for x, y in rows]
    rng.shuffle(rows)
    size = best_size(f, b, n)
    if size is None:
        return
    st, c = synth(n, len(tables), rows, size - 1, b, timeout=task['seconds'])
    event(run, kind='exact-result', function=f, basis=b, n=n, size=size - 1,
          result=st, seed=seed)
    if st == SAT:
        if not check_rows(c, rows):
            raise ValueError('invalid exact-synthesis result')
        publish(run, c, f, b, 'exact-from-scratch', seed)


def worker(run, task):
    from search_cuts import optimize_cuts
    import tools

    # Avoid core dumps; the controller monitors total RSS of each job group.
    import resource
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except (OSError, ValueError):
        pass

    # Isolate all scratch files under this run so timeout cleanup is safe.
    scratch = run / 'scratch' / str(os.getpid())
    scratch.mkdir(parents=True, exist_ok=True)
    tools.WORK = str(scratch)
    os.environ['TMPDIR'] = str(scratch)
    # Keep diagnostic output from tools: a missing output must be inspectable.
    external_run = tools._run

    def logged_run(cmd, cwd, timeout):
        output = external_run(cmd, cwd, timeout)
        print('external:', ' '.join(cmd), flush=True)
        print(output[-8000:] if output is not None else 'external timeout', flush=True)
        return output

    tools._run = logged_run
    rng = random.Random(task['seed'])
    started = time.monotonic()
    event(run, kind='job-start', task=task)
    try:
        method = task['method']
        if method == 'construct':
            do_construct(run, task, rng)
        elif method == 'restrict':
            do_restrict(run, task, rng)
        elif method == 'exact':
            do_exact(run, task, rng)
        else:
            f, b, n, seed = (task[k] for k in ('function', 'basis', 'n', 'seed'))
            c = starting_point(run, f, b, n, rng)
            if c is None:
                return
            if method == 'eslim':
                # Vary cut sizes and allow sideways moves as well as reductions.
                extra = ['--size', str(rng.choice((5, 6, 7, 8, 10))),
                         '--limit-inputs', str(rng.choice((6, 8, 10))),
                         '--solverTO', '3', '--relTO', '3']
                if rng.random() < 0.3:
                    extra += ['--require-reduction']
                d = tools.eslim(c, b, T=task['seconds'], seed=seed, extra=extra,
                                timeout=task['seconds'] + 45)
            elif method == 'abc':
                if b == 'u2':
                    script = rng.choice(('rs', 'resyn', 'dch', 'deepfast', 'deep'))
                    d = tools.abc_u2(c, script, T=task['seconds'], seed=seed,
                                     timeout=task['seconds'] + 30)
                else:
                    script = rng.choice(('dc2; resyn2', 'dch; resyn2rs',
                                         'resyn2; dc2; resub -K 8 -N 3',
                                         '&get -n; &dc2; &syn2; &put'))
                    d = tools.abc_b2(c, script, timeout=task['seconds'] + 30)
            elif method == 'cuts':
                d = optimize_cuts(c, b, rng, run / 'cuts', attempts=12,
                                  timeout=max(1, task['seconds'] // 12))
            elif method == 'ci':
                d = tools.circuit_improvement(c, b, T=task['seconds'],
                                              speed=rng.choice(('easy', 'medium', 'hard')),
                                              timeout=task['seconds'] + 45)
            elif method == 'cross':
                c = load_best(f, 'u2' if b == 'b2' else 'b2', n)
                if c is None:
                    return
                if b == 'u2':
                    d = tools.abc_u2(c, 'deep', T=task['seconds'], seed=seed,
                                     timeout=task['seconds'] + 30)
                else:
                    d = tools.eslim(c, b, T=task['seconds'], seed=seed,
                                    timeout=task['seconds'] + 45)
            else:
                raise ValueError(method)
            publish(run, d, f, b, method, seed)
            remember(run, d, f, b, method)
            event(run, kind='tool-result', function=f, basis=b, n=n, method=method,
                  before=c.size(), after=d.size() if d is not None else None)
        event(run, kind='job-done', task=task, elapsed=round(time.monotonic() - started, 2))
    except Exception:
        event(run, kind='job-error', task=task, error=traceback.format_exc())
        raise
    finally:
        tools._run = external_run
        shutil.rmtree(scratch, ignore_errors=True)


def tasks_for_round(round_number, run, seed):
    from spec import FUNCTIONS, BASES, NS, is_trivial

    rng = random.Random(seed + round_number)
    tasks = []
    optimal = json.loads((REPO / 'util/data/exact_small.json').read_text())
    for f in FUNCTIONS:
        for b in BASES:
            for n in NS:
                if is_trivial(f, n) or load_best(f, b, n) is None:
                    continue
                proven = optimal.get('%s %s %d' % (f, b, n), {}).get('optimal', False)
                if proven:
                    continue
                # Cover all targets in every round, with method diversity.
                choices = ['eslim', 'eslim', 'abc', 'cuts', 'construct', 'restrict', 'cross']
                if n <= 10:
                    choices += ['ci']
                if n <= 6 and load_best(f, b, n).size() <= 24:
                    choices += ['exact']
                # The pre-existing 10-worker campaign covers these this afternoon.
                if f in ('mod4', 'threshold4') and round_number == 0:
                    choices = ['construct', 'restrict', 'cuts']
                method = rng.choice(choices)
                seconds = min(180, 35 + 25 * round_number)
                if method in ('exact', 'ci'):
                    seconds = min(120, seconds)
                if method == 'cuts':
                    seconds = min(48, seconds)
                tasks.append({'function': f, 'basis': b, 'n': n, 'method': method,
                              'seconds': seconds, 'seed': rng.randrange(1, 2**31),
                              'trials': 16, 'polish': True})
    rng.shuffle(tasks)
    # Interleave sizes and functions, and give underexplored constructors a start.
    return tasks


def make_report(run, state):
    baseline = json.loads((run / 'baseline.json').read_text())
    current = snapshot()
    improvements = []
    for key, entry in current.items():
        old = baseline.get(key)
        if old is not None and old['size'] > entry['size']:
            improvements.append({'target': key, 'before': old['size'], **entry})
    improvements.sort(key=lambda x: x['size'] - x['before'])
    own = []
    counts = Counter()
    errors = []
    events_path = run / 'events.jsonl'
    if events_path.exists():
        for line in events_path.read_text().splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            counts[e['kind']] += 1
            if e['kind'] == 'improvement':
                own.append(e)
            if e['kind'] in ('job-error', 'controller-error', 'cleanup-blocked'):
                errors.append(e)
    own_targets = {(e['function'], e['basis'], e['n']) for e in own}
    # The first circuit for a target has no previous size to compare with.
    own_saved = sum(e['before'] - e['after'] for e in own if e['before'] is not None)
    methods = Counter(e['method'].split('-')[0] for e in own)
    atomic_json(run / 'progress.json', {'state': state, 'event_counts': dict(counts),
                'own_improvements': own, 'all_changes_since_start': improvements,
                'own_targets': len(own_targets), 'own_gates_saved': own_saved,
                'improvements_by_method': dict(methods),
                'recent_errors': errors[-10:]})
    lines = ['# Circuit search', '', 'Updated: ' + now(), '',
             'State: **%s**. Deadline: %s.' % (state['status'], state['until']), '',
             'Completed jobs: %d. New verified records found by this search: %d.' % (
                 state['completed'], len(own)), '',
             'This search improved %d distinct circuits and saved %d gates.' % (
                 len(own_targets), own_saved), '',
             'Finished: %s.' % state.get('finished', 'still running'), '',
             'Controller errors: %d. Worker errors: %d.' % (
                 counts['controller-error'], counts['job-error']), '',
             'The following comparison includes changes made by concurrent searches.', '',
             '| Function / basis / n | At start | Now | Saved gates |',
             '|---|---:|---:|---:|']
    for x in improvements:
        lines.append('| %s | %d | %d | %d |' % (
            x['target'], x['before'], x['size'], x['before'] - x['size']))
    if errors:
        lines += ['', 'Errors and cleanup issues: %d; details are in events.jsonl.' % len(errors)]
    (run / 'REPORT.md').write_text('\n'.join(lines) + '\n')


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill_group(proc):
    """Stop a live job group; return False if the OS refuses cleanup.

    poll() reaps exited children. Their process groups can already be gone,
    and signalling such a group on macOS can return EPERM instead of ESRCH.
    An exited child must never make the entire search fail.
    """
    if proc.poll() is not None:
        return True
    try:
        # Signal the entire group at once, before reaping its leader, so that
        # solvers cannot outlive the job through a SIGTERM/reparenting race.
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError:
        # The child can have exited between poll and killpg. Otherwise retain
        # the job in the controller's active set and retry without adding load.
        return proc.poll() is not None
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        return False
    return True


def memory_by_group():
    """RSS in KiB, including external SAT solvers in the worker's group."""
    try:
        result = subprocess.run(['/bin/ps', '-axo', 'pgid=,rss='], text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    groups = defaultdict(int)
    if result.returncode == 0:
        for line in result.stdout.splitlines():
            fields = line.split()
            if len(fields) == 2:
                groups[int(fields[0])] += int(fields[1])
    return groups


def run_controller(args):
    global STOPPING
    run = Path(args.run_dir).resolve()
    config = json.loads((run / 'config.json').read_text())
    deadline = datetime.fromisoformat(config['until']).timestamp()
    try:
        os.nice(config['nice'])
    except PermissionError:
        event(run, kind='priority-unavailable', nice=config['nice'])

    def stop(signum, frame):
        global STOPPING
        STOPPING = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    state = {'pid': os.getpid(), 'started': now(), 'until': config['until'],
             'completed': 0, 'failed': 0, 'timeouts': 0, 'round': 0,
             'status': 'running', 'active': []}
    state_path = run / 'state.json'
    if state_path.exists():
        previous = json.loads(state_path.read_text())
        for field in ('started', 'completed', 'failed', 'timeouts', 'round'):
            if field in previous:
                state[field] = previous[field]
        state['resumed'] = now()
    running = {}
    pending = []
    last_report = 0
    last_memory_check = 0
    memory = {}
    cleanup_warned = set()
    next_job = max((int(p.stem.split('_')[1]) for p in (run / 'logs').glob('job_*.log')),
                   default=-1) + 1
    event(run, kind='controller-start', config=config)
    try:
        while time.time() < deadline and not STOPPING and not (run / 'STOP').exists():
            workers = config['workers']
            watch_pid = config.get('watch_pid')
            if watch_pid and not alive(watch_pid):
                workers = config['max_workers']
            if time.monotonic() - last_memory_check >= 10:
                memory = memory_by_group()
                last_memory_check = time.monotonic()
            for pid, (proc, task, started, out) in list(running.items()):
                code = proc.poll()
                hard_limit = max(90, task['seconds'] + 80)
                if task['method'] == 'restrict':
                    hard_limit = 160
                over_memory = memory.get(pid, 0) > config.get('max_memory_mb', 3072) * 1024
                if code is None and not over_memory and time.monotonic() - started < hard_limit:
                    continue
                timed_out = code is None
                if over_memory:
                    event(run, kind='memory-limit', task=task, rss_kib=memory[pid])
                # Keep the worker slot occupied until cleanup succeeds.
                if not kill_group(proc):
                    if pid not in cleanup_warned:
                        event(run, kind='cleanup-blocked', job_pid=pid, task=task)
                        cleanup_warned.add(pid)
                    continue
                out.close()
                shutil.rmtree(run / 'scratch' / str(pid), ignore_errors=True)
                state['completed'] += 1
                state['failed'] += int(not timed_out and code != 0)
                state['timeouts'] += int(timed_out)
                event(run, kind='job-reaped', task=task, returncode=code, timeout=timed_out)
                del running[pid]
            while len(running) < workers and time.time() < deadline - 3:
                if not pending:
                    pending = tasks_for_round(state['round'], run, config['seed'])
                    state['round'] += 1
                    event(run, kind='round-start', round=state['round'], jobs=len(pending))
                    if not pending:
                        STOPPING = True
                        break
                task = pending.pop()
                job_id = next_job
                next_job += 1
                out = (run / 'logs' / ('job_%06d.log' % job_id)).open('a')
                proc = subprocess.Popen([str(PYTHON), '-u', str(Path(__file__).resolve()),
                    'worker', '--run-dir', str(run), '--task', json.dumps(task)],
                    cwd=REPO, stdin=subprocess.DEVNULL, stdout=out,
                    stderr=subprocess.STDOUT, start_new_session=True)
                running[proc.pid] = proc, task, time.monotonic(), out
            state['active'] = [{'pid': pid, 'task': data[1],
                                'elapsed': round(time.monotonic() - data[2])}
                               for pid, data in running.items()]
            state['updated'] = now()
            state['workers'] = workers
            atomic_json(run / 'state.json', state)
            if time.monotonic() - last_report > 60:
                make_report(run, state)
                last_report = time.monotonic()
            time.sleep(min(2, max(0, deadline - time.time())))
    except Exception:
        state['status'] = 'error'
        event(run, kind='controller-error', error=traceback.format_exc())
        raise
    finally:
        unclean = []
        for proc, task, started, out in running.values():
            cleaned = kill_group(proc)
            out.close()
            if cleaned:
                shutil.rmtree(run / 'scratch' / str(proc.pid), ignore_errors=True)
            else:
                unclean.append({'pid': proc.pid, 'task': task})
                event(run, kind='cleanup-blocked', job_pid=proc.pid, task=task)
        if state['status'] != 'error':
            state['status'] = ('cleanup-blocked' if unclean else
                               'deadline-reached' if time.time() >= deadline else 'stopped')
        state['active'] = unclean
        state['finished'] = now()
        atomic_json(run / 'state.json', state)
        event(run, kind='controller-stop', status=state['status'])
        make_report(run, state)


def resolve_run(value):
    if value:
        return Path(value).resolve()
    latest = SEARCH_ROOT / 'latest.json'
    if not latest.exists():
        raise SystemExit('No search has been started.')
    return Path(json.loads(latest.read_text())['run_dir'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    start = sub.add_parser('start')
    start.add_argument('--until', required=True, help='ISO datetime; default timezone Asia/Nicosia')
    start.add_argument('--workers', type=int, default=2)
    start.add_argument('--max-workers', type=int, default=6)
    start.add_argument('--watch-pid', type=int)
    start.add_argument('--nice', type=int, default=10)
    start.add_argument('--seed', type=int, default=20261208)
    start.add_argument('--max-memory-mb', type=int, default=3072)
    start.add_argument('--run-dir')
    for command in ('status', 'stop', 'resume', 'run', 'worker'):
        p = sub.add_parser(command)
        p.add_argument('--run-dir')
        if command == 'worker':
            p.add_argument('--task', required=True)
    args = parser.parse_args()
    if args.command == 'start':
        until = datetime.fromisoformat(args.until)
        if until.tzinfo is None:
            until = until.replace(tzinfo=ZONE)
        if until.timestamp() <= time.time():
            parser.error('Deadline must be in the future.')
        if not 1 <= args.workers <= args.max_workers:
            parser.error('Require 1 <= workers <= max-workers.')
        if not 0 <= args.nice <= 19:
            parser.error('nice must be between 0 and 19.')
        SEARCH_ROOT.mkdir(parents=True, exist_ok=True)
        latest = SEARCH_ROOT / 'latest.json'
        if latest.exists():
            prev_run = resolve_run(None)
            prev_state_path = prev_run / 'state.json'
            if prev_state_path.exists():
                prev = json.loads(prev_state_path.read_text())
                if prev.get('status') == 'running' and alive(prev['pid']):
                    raise SystemExit('A search is already running: ' + str(prev_run))
        run = Path(args.run_dir).resolve() if args.run_dir else (
            SEARCH_ROOT / datetime.now(ZONE).strftime('%Y%m%d_%H%M%S'))
        run.mkdir(parents=True, exist_ok=False)
        for directory in ('logs', 'cuts', 'candidates', 'discoveries', 'scratch'):
            (run / directory).mkdir()
        config = vars(args).copy()
        config['until'] = until.isoformat()
        atomic_json(run / 'config.json', config)
        atomic_json(run / 'baseline.json', snapshot())
        with (run / 'controller.log').open('a') as out:
            proc = subprocess.Popen([str(PYTHON), '-u', str(Path(__file__).resolve()),
                'run', '--run-dir', str(run)], cwd=REPO, stdin=subprocess.DEVNULL,
                stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        atomic_json(latest, {'run_dir': str(run), 'pid': proc.pid})
        print(json.dumps({'pid': proc.pid, 'run_dir': str(run), 'until': until.isoformat()}, indent=2))
    elif args.command == 'worker':
        worker(Path(args.run_dir), json.loads(args.task))
    elif args.command == 'run':
        run_controller(args)
    else:
        run = resolve_run(args.run_dir)
        if args.command == 'stop':
            (run / 'STOP').touch()
            print('Stop requested: ' + str(run))
        elif args.command == 'resume':
            old = json.loads((run / 'state.json').read_text())
            if old['status'] == 'running' and alive(old['pid']):
                raise SystemExit('The search is still running.')
            config = json.loads((run / 'config.json').read_text())
            if datetime.fromisoformat(config['until']).timestamp() <= time.time():
                raise SystemExit('The deadline has already passed.')
            (run / 'STOP').unlink(missing_ok=True)
            with (run / 'controller.log').open('a') as out:
                proc = subprocess.Popen([str(PYTHON), '-u', str(Path(__file__).resolve()),
                    'run', '--run-dir', str(run)], cwd=REPO, stdin=subprocess.DEVNULL,
                    stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
            atomic_json(SEARCH_ROOT / 'latest.json', {'run_dir': str(run), 'pid': proc.pid})
            print('Resumed search, PID %d: %s' % (proc.pid, run))
        else:
            state_path = run / 'state.json'
            state = json.loads(state_path.read_text()) if state_path.exists() else {'status': 'starting'}
            print(json.dumps({'run_dir': str(run), **state}, indent=2))


if __name__ == '__main__':
    main()
