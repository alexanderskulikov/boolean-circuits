"""Time-limited synthesis and simplification in a private circuit store.

Use a copy of the repository under RUN/search. The search uses that copy's
specification, verifier, store and optimizer adapters, plus the round_*.py
modules alongside this file. No network or version control operations.
A RUN/STOP file stops the search. Restart with the same RUN to resume.
Examples:
    .venv/bin/python util/round_search.py RUN --sweep 20261230
    MTX=/path/to/mtx .venv/bin/python util/round_search.py RUN --hours 10
"""
from collections import Counter
import argparse
from datetime import datetime
import fcntl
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


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def save_json(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n')
    tmp.replace(path)


def snapshot():
    from spec import FUNCTIONS, BASES, NS, is_trivial
    from store import best_path
    try:
        from optimality import is_optimal
    except ModuleNotFoundError as e:
        if e.name != 'optimality':
            raise
        # Older stores only mark optima in the small exact-synthesis table.
        import store
        records = json.loads((Path(store.REPO)/'util/data/exact_small.json').read_text())

        def is_optimal(f, b, n, size):
            entry = records.get(f'{f} {b} {n}', {})
            return bool(entry.get('optimal') and entry.get('size') == size)

    result = {}
    for f in FUNCTIONS:
        for b in BASES:
            for n in NS:
                if is_trivial(f, n):
                    continue
                size, path = best_path(f, b, n)
                result[f'{f} {b} {n}'] = dict(size=size, file=Path(path).name,
                                             optimal=is_optimal(f, b, n, size))
    return result


def plan(baseline, rnd, seed):
    """Cover every unproved entry, then give recent successes extra time."""
    rng = random.Random(seed + rnd)
    sweep, focus = [], []
    for key, base in baseline.items():
        if base['optimal']:
            continue
        f, b, ns = key.split()
        n = int(ns)
        fast = ['mt', 'eslim', 'rewrite', 'abc' if b == 'u2' else 'cuts']
        if f == 'sort':
            fast += ['sort', 'sort', 'lift', 'mt-eslim']
            focus.append((f, b, n, rng.choice(['sort', 'lift', 'mt-eslim', 'eslim'])))
        elif f == 'majority' or f.startswith(('threshold', 'exact')):
            fast += ['lift', 'lift', 'cross', 'lift']
            if f in ('majority', 'threshold4', 'exact3'):
                choices = ['lift'] * 3 + ['rewrite', 'mt']
                if f != 'majority' and b == 'b2':
                    choices += ['counter'] * 4
                focus.append((f, b, n, rng.choice(choices)))
        elif f == 'sum':
            fast += ['lift']
        sweep.append((f, b, n, rng.choice(fast)))
    rng.shuffle(sweep)
    rng.shuffle(focus)
    # Interleave the priority queue and broad coverage queue.
    jobs = []
    while sweep or focus:
        if focus:
            jobs.append(focus.pop())
        for _ in range(3):
            if sweep:
                jobs.append(sweep.pop())
    for f, b, n, method in jobs:
        seconds = rng.choice([12, 18, 24]) if rnd == 0 else rng.choice([25, 45, 70])
        if method in ('eslim', 'mt-eslim'):
            seconds *= 2
        if n < 10:
            seconds = min(seconds, 12)
        yield dict(f=f, b=b, n=n, method=method, seed=rng.randrange(1, 2**30), seconds=seconds)


def sweep(baseline, seed):
    """Rebuild the direct constructions in order of increasing arity."""
    import store
    import round_counter
    import round_majority
    import round_majority_b2
    import round_mod
    import round_odd
    import round_rewrite
    import round_sort
    import round_two

    targets = sorted(baseline, key=lambda key: int(key.split()[2]))
    for key in targets:
        if baseline[key]['optimal']:
            continue
        f, b, ns = key.split()
        n = int(ns)
        if n < 4:
            continue
        for generator in (round_counter.candidates, round_majority.candidates, round_majority_b2.candidates,
                          round_mod.candidates, round_odd.candidates, round_sort.candidates, round_two.candidates,
                          round_rewrite.collision_candidates):
            options = list(generator(f, b, n, random.Random(seed+n)))
            if not options:
                continue
            c, name = min(options, key=lambda row: row[0].size())
            if c.size() < store.best_size(f, b, n):
                if store.save(c, f, b, n, f'{name} seed={seed+n}'):
                    # Downstream constructions should see the new terminal.
                    round_counter._stored.cache_clear()
                    round_counter._matchings.cache_clear()
                    round_counter._auxiliary.cache_clear()


def worker(job):
    import store
    import tools
    from spec import output_names
    f, b, n = job['f'], job['b'], job['n']
    method, seed, T = job['method'], job['seed'], job['seconds']
    rng = random.Random(seed)
    c = store.best_circuit(f, b, n)
    before = c.size()
    gains = []
    tried = 0

    def offer(d, tag):
        nonlocal tried
        if d is None:
            return
        tried += 1
        d = d.cleanup()
        d.output_names = output_names(f, n)
        for basis in (['u2', 'b2'] if d.is_aig() else ['b2']):
            if d.size() < store.best_size(f, basis, n):
                desc = f'{tag} T={T} seed={seed}'
                if store.save(d, f, basis, n, desc, verbose=False):
                    gains.append((basis, d.size(), desc))
                    print('saved', f, basis, n, d.size(), desc, flush=True)

    # Older stores predate the mockturtle adapter.
    use_mt = hasattr(tools, 'mockturtle') and os.access(tools.MTX, os.X_OK)
    polish_name = 'mt' if use_mt else 'eSLIM'

    def polish(d, seconds, alt=False):
        if not use_mt:
            return eslim(d, seconds)
        os.environ['MTX_SLACK'] = str(rng.choice([0, 1, 2, 3, 5, 9]))
        return tools.mockturtle(d, b, T=seconds, seed=seed, alt=alt, timeout=seconds+15)

    def eslim(d, seconds):
        extra = ['--size', str(rng.choice((5, 6, 7, 8, 10))),
                 '--limit-inputs', str(rng.choice((6, 8, 10))),
                 '--solverTO', '3', '--relTO', '3']
        if rng.randrange(3) == 0:
            extra += ['--require-reduction']
        return tools.eslim(d, b, T=seconds, seed=seed, extra=extra, timeout=seconds+30)

    # Optional same-size circuits from other constructions can expose
    # different cuts even after the best size has stopped changing.
    source = 'stored'
    if method in ('mt', 'eslim', 'mt-eslim', 'rewrite', 'abc', 'cuts'):
        from spec import file_name
        from xaig import read_bench
        alt = Path(store.REPO).parent/'depth_alternates'/f/file_name(f, b, n, before)
        if alt.is_file() and rng.randrange(3):
            c, source = read_bench(str(alt)), 'shallower'
    start, label = c, source
    if method in ('lift', 'cross') and n >= 7 and rng.random() < 0.45:
        if f == 'majority':
            method = 'majority_b2' if b == 'b2' and rng.randrange(2) else 'majority'
            if b == 'u2' and (n % 8 >= 5 or n in (17, 33, 34, 35)) and rng.randrange(2):
                method = 'odd'
        elif f in ('exact3', 'threshold4'):
            method = 'counter' if b == 'b2' or rng.randrange(2) else 'majority'
        elif f in ('exact2', 'threshold3'):
            method = 'counter'
        elif f == 'threshold2':
            method = 'two'
    if f == 'mod4' and b == 'u2' and n >= 8 and method == 'mt' and rng.randrange(2):
        method = 'mod'
    if method in ('counter', 'sort', 'lift', 'majority', 'majority_b2', 'two', 'odd', 'mod'):
        mod = __import__('round_' + method)
        options = list(mod.candidates(f, b, n, rng))
        for d, tag in options:
            offer(d, tag)
        if options:
            limit = min(x.size() for x, _ in options) + 3
            start, label = rng.choice([e for e in options if e[0].size() <= limit])
            if start.size() > before*1.35 and rng.randrange(5):
                start, label = c, source
        d = polish(start, T)
        label += ' + ' + polish_name
    elif method == 'cross':
        start = store.best_circuit(f, 'u2' if b == 'b2' else 'b2', n)
        label = 'cross + ' + polish_name
        d = polish(start, T)
    elif method == 'mt-eslim':
        start = polish(c, max(2, T//4), alt=True) or c
        offer(start, polish_name)
        label = polish_name + ' + eSLIM'
        d = eslim(start, max(3, 3*T//4))
    elif method == 'rewrite':
        import round_rewrite
        for x, tag in round_rewrite.candidates(c, b, rng, seconds=min(8, T/2)):
            offer(x, tag)
            if x.size() <= start.size():
                start, label = x, tag
        label += ' + ' + polish_name
        d = polish(start, max(2, T//2))
    elif method == 'cuts':
        from search_cuts import optimize_cuts
        label = 'SAT cuts'
        d = optimize_cuts(c, b, rng, Path(tools.WORK), attempts=18, timeout=1)
    elif method == 'abc':
        style = rng.choice(('rs', 'resyn', 'dch', 'deepfast', 'deep'))
        label = 'ABC ' + style
        d = tools.abc_u2(c, style, T=T, seed=seed, timeout=T+20)
        if d is None and style in ('deepfast', 'deep'):
            label = 'ABC resubstitution after ' + style + ' timeout'
            d = tools.abc_u2(c, 'rs', T=T, seed=seed, timeout=15)
    elif method == 'eslim':
        label = 'eSLIM'
        d = eslim(c, T)
    elif method == 'mt':
        label = polish_name
        d = polish(c, T)
    else:
        raise ValueError(method)
    if source == 'shallower' and not label.startswith(source):
        label = source + ' + ' + label
    offer(d, label)
    return dict(before=before, start=start.size(), after=d.size() if d else None,
                label=label, gains=gains, tried=tried)


def summarize(run, baseline, state):
    changes = []
    for key, current in snapshot().items():
        old = baseline[key]['size']
        if current['size'] < old:
            changes.append(dict(target=key, before=old, after=current['size'],
                                saved=old-current['size'], file=current['file']))
    changes.sort(key=lambda c: (-c['saved'], c['target']))
    savings = sum(c['saved'] for c in changes)
    save_json(run/'progress.json', dict(count=len(changes), saved=savings, changes=changes))
    lines = ['# Symmetric circuit search', '',
             f"Updated {now()} · {state['status']} · deadline {state['until']}", '',
             f'{len(changes)} smaller circuits, saving {savings} binary gates in total.',
             '', '| Function, basis, inputs | Before | Now | Saved |', '|---|---:|---:|---:|']
    for a in changes:
        f = a['target'].split()[0]
        lines.append(f"| [{a['target']}](search/{f}/{a['file']}) | {a['before']} | "
                     f"{a['after']} | {a['saved']} |")
    (run/'REPORT.md').write_text('\n'.join(lines)+'\n')


def stop_process(p):
    if p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError:
            if p.poll() is None:
                p.kill()
    p.wait(timeout=5)


def controller(run, hours, workers):
    lock = (run/'controller.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if not (run/'run.json').exists():
        if not (run/'baseline.json').exists():
            save_json(run/'baseline.json', snapshot())
        start = time.time()
        save_json(run/'run.json', dict(start=start, end=start+hours*3600, workers=workers, seed=int(start)))
    config = json.loads((run/'run.json').read_text())
    deadline = config['end']
    baseline = json.loads((run/'baseline.json').read_text())
    path = run/'state.json'
    stats = Counter()
    if path.exists():
        stats.update(json.loads(path.read_text())['stats'])
    state = dict(pid=os.getpid(), status='running', stats=stats,
                 until=datetime.fromtimestamp(deadline).astimezone().isoformat(timespec='seconds'))
    for subdir in ('scratch', 'errors'):
        (run/subdir).mkdir(exist_ok=True)
    job_file = run/'queue.jsonl'
    queue = [json.loads(line) for line in job_file.read_text().splitlines()] if job_file.exists() else []
    running = {}
    last_report = 0

    def stop(sig, frame):
        state['status'] = 'stopping'

    def finish(p, why):
        job, work, start, log = running.pop(p)
        stop_process(p)
        log.close()
        if why == 'done' and (p.returncode != 0 or not (work/'output.json').exists()):
            why = 'error'
        row = dict(time=now(), job=job, elapsed=round(time.monotonic()-start, 2),
                   reason=why, code=p.returncode)
        if why == 'done':
            row.update(json.loads((work/'output.json').read_text()))
            if row['after'] is None:
                stats['no_result'] += 1
        if why != 'done' or 'REJECTED' in (work/'log').read_text(errors='replace'):
            shutil.copyfile(work/'log', run/'errors'/f"{job['id']}.log")
        stats[why] += 1
        with (run/'events.jsonl').open('a') as out:
            print(json.dumps(row), file=out)
        shutil.rmtree(work, ignore_errors=True)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        while time.time() < deadline and state['status'] == 'running' and not (run/'STOP').exists():
            for p, (job, _, start, _) in list(running.items()):
                if p.poll() is not None:
                    finish(p, 'done')
                elif time.monotonic()-start > job['seconds']+70:
                    finish(p, 'timeout')
            slots = json.loads((run/'run.json').read_text())['workers']
            while len(running) < slots and time.time() < deadline - 6:
                if stats['started'] >= len(queue):
                    batch = list(plan(baseline, stats['round'], config['seed']))
                    if not batch:
                        raise ValueError('No unproved sizes in store')
                    stats['round'] += 1
                    with job_file.open('a') as out:
                        for job in batch:
                            job['id'] = len(queue)
                            queue.append(job)
                            print(json.dumps(job), file=out)
                job = dict(queue[stats['started']])
                job['seconds'] = min(job['seconds'], max(2, int(deadline-time.time())-5))
                work = run/'scratch'/str(job['id'])
                work.mkdir(exist_ok=True)
                log = (work/'log').open('w')
                p = subprocess.Popen([sys.executable, '-u', str(Path(__file__).resolve()),
                                      str(run), '--job', json.dumps(job)],
                                     cwd=work, stdout=log, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, start_new_session=True,
                                     env=dict(os.environ, BC_WORK=str(work), TMPDIR=str(work),
                                              OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'))
                running[p] = job, work, time.monotonic(), log
                stats['started'] += 1
            state.update(updated=now(), active=[dict(pid=p.pid, **a[0]) for p, a in running.items()])
            save_json(path, state)
            if time.monotonic()-last_report > 60:
                summarize(run, baseline, state)
                last_report = time.monotonic()
            time.sleep(min(1, max(0, deadline-time.time())))
        state['status'] = 'finished' if time.time() >= deadline else 'stopped'
    except Exception:
        state['status'] = 'error'
        traceback.print_exc()
        raise
    finally:
        for p in list(running):
            finish(p, 'done' if p.poll() is not None else 'cancelled')
        state.update(active=[], updated=now())
        save_json(path, state)
        summarize(run, baseline, state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--hours', type=float, default=10)
    parser.add_argument('--workers', type=int, default=7)
    parser.add_argument('--job')
    parser.add_argument('--sweep', type=int, metavar='SEED',
                        help='run one direct construction pass in an initialized search')
    args = parser.parse_args()
    run = args.run.resolve()
    lib = run/'search'/'util'
    if not (lib/'store.py').is_file():
        parser.error('RUN/search must contain a private copy of the circuit repository')
    sys.path.insert(0, str(lib))
    os.environ.setdefault('MTX', str(run/'buildmt/examples/mtx'))
    if args.job:
        save_json(Path(os.environ['BC_WORK'])/'output.json', worker(json.loads(args.job)))
    elif args.sweep is not None:
        if not (run/'baseline.json').exists():
            save_json(run/'baseline.json', snapshot())
        sweep(json.loads((run/'baseline.json').read_text()), args.sweep)
    else:
        controller(run, args.hours, args.workers)


if __name__ == '__main__':
    main()
