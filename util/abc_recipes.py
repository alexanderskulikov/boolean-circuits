"""Random search over ABC recipes on every stored circuit, in the spirit of
circuit-synthesis/scripts/main_random_search.py.

A trial takes a start circuit for (function, basis, n) -- the stored best one
or a point of the (size, depth) Pareto front found so far -- and applies a
random sequence of ABC commands (the 'hard' command set of
main_random_search.py).  The AIG after every command is written out and
evaluated; for the b2 basis every intermediate AIG is also mapped to 2-input
gates (2-LUTs).  A result replaces the stored circuit if it is smaller, or of
the same size and smaller depth; every replacement is verified exhaustively
(store.check) and must respect the basis (a u2 circuit has no XOR gates).
The Pareto front of (size, depth) of each task is kept in STATE/pareto.

All state lives in STATE (default /mnt/project-files/abc_search), so a run
killed at any moment can be resumed: improved circuits are also copied to
STATE/found and re-imported on the next start.

Usage: python abc_recipes.py --hours H [--jobs J] [--commit-every H]
                             [--funcs ..] [--bases ..] [--nmin a] [--nmax b]
"""

import argparse
import fcntl
import glob
import json
import multiprocessing as mp
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XOR, write_bench, read_bench, read_aiger  # noqa: E402
from spec import FUNCTIONS, BASES, NS, is_trivial, output_names, file_name  # noqa: E402
from verify import check  # noqa: E402
import store  # noqa: E402

UTIL = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(UTIL)
STATE = os.environ.get('ABC_SEARCH_STATE', '/mnt/project-files/abc_search')
ABC = os.environ.get('ABC', os.path.join(STATE, 'bin', 'abc'))
ABC_RC = os.path.join(UTIL, 'abc.rc')
WORK = os.environ.get('BC_WORK', os.path.join(REPO, 'work'))
PARETO_MAX = 8

# The 'hard' command set of main_random_search.py (deepsyn gets a time limit).
COMMANDS = [
    'resyn; resyn',
    'resyn2; resyn2',
    'resyn2a; resyn2a',
    'resyn3; resyn3',
    'orchestrate; b; orchestrate',
    'dc2; b',
    'if -g -K 6 -C 8; b',
    'c2rs; b',
    'r2rs; b',
    'rewire -I 20; b',
    '&get; &deepsyn -I 1 -J 20 -T 20; &put',
]
# extra perturbations (not in main_random_search.py), chosen less often
EXTRA = [
    'dch; b',
    'dch -f; strash; dc2',
    '&get; &synch2; &put',
    '&get; &dc2; &put',
    'compress2rs',
    'if -K 4 -a; strash; dc2',
]
B2_MAPS = ['strash; if -K 2 -a; mfs2 -a; mfs2 -a',
           'strash; if -K 2; mfs2']


# ------------------------------------------------------------------ helpers
def depth(c):
    lev = {}
    best = 0
    live = c.reachable()
    for v in range(c.n + 1, len(c.nodes)):
        if v in live:
            _, a, b = c.nodes[v]
            lev[v] = 1 + max(lev.get(a >> 1, 0), lev.get(b >> 1, 0))
    for l in c.outputs:
        best = max(best, lev.get(l >> 1, 0))
    return best


def task_key(f, b, n):
    return '%s_%s_n%02d' % (f, b, n)


def atomic_json(path, obj):
    tmp = path + '.tmp%d' % os.getpid()
    with open(tmp, 'w') as fh:
        json.dump(obj, fh, indent=0, sort_keys=True)
    os.replace(tmp, path)


def stored(f, b, n):
    """(size, depth, path) of the stored circuit, or None."""
    bp = store.best_path(f, b, n)
    if not bp:
        return None
    return bp[0], depth(read_bench(bp[1])), bp[1]


def save(c, f, b, n, source):
    """Store c if it is smaller, or equally small and shallower, than the
    stored circuit.  Returns (old (size, depth), new (size, depth)) or None."""
    if is_trivial(f, n):
        return None
    c = c.cleanup()
    if b == 'u2' and not c.is_aig():
        return None
    s, d = c.size(), depth(c)
    cur = stored(f, b, n)
    if cur is not None and (cur[0], cur[1]) <= (s, d):
        return None
    ok, msg = check(c, f, n)
    if not ok:
        print('REJECTED (%s) %s %s n=%d from %s' % (msg, f, b, n, source), file=sys.stderr, flush=True)
        return None
    lock = open(os.path.join(UTIL, '.store.lock'), 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        cur = stored(f, b, n)
        if cur is not None and (cur[0], cur[1]) <= (s, d):
            return None
        path = os.path.join(REPO, f, file_name(f, b, n, s))
        comments = ['%s, n = %d, basis %s, size %d (NOT gates are free)' % (f, n, b.upper(), s),
                    'source: %s' % source, 'depth: %d' % d]
        if cur is not None:
            os.remove(cur[2])
        write_bench(c, path, comments=comments, output_names=output_names(f, n))
        os.makedirs(os.path.join(STATE, 'found'), exist_ok=True)
        shutil.copy(path, os.path.join(STATE, 'found', os.path.basename(path)))
        with open(store.LOG, 'a') as fh:
            fh.write('%s %s %s n=%d %s -> %d (depth %s -> %d)  [%s]\n' % (
                time.strftime('%Y-%m-%d %H:%M:%S'), f, b, n, cur[0] if cur else '-', s,
                cur[1] if cur else '-', d, source))
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    return ((cur[0], cur[1]) if cur else None), (s, d)


# ------------------------------------------------------------ Pareto pool
def pareto_dir(key):
    return os.path.join(STATE, 'pareto', key)


def pareto_points(key):
    pts = []
    for p in glob.glob(os.path.join(pareto_dir(key), 's*_d*.bench')):
        m = re.search(r's(\d+)_d(\d+)\.bench$', p)
        pts.append((int(m.group(1)), int(m.group(2)), p))
    return pts


def pareto_add(key, f, n, cands):
    """cands: list of (size, depth, circuit).  Adds the non-dominated ones
    (after verification) to the task's Pareto front."""
    d = pareto_dir(key)
    os.makedirs(d, exist_ok=True)
    lock = open(os.path.join(d, '.lock'), 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        pts = pareto_points(key)
        added = 0
        for s, dep, c in sorted(cands, key=lambda t: (t[0], t[1])):
            if any(ps <= s and pd <= dep for ps, pd, _ in pts):
                continue
            ok, _ = check(c, f, n)
            if not ok:
                continue
            p = os.path.join(d, 's%d_d%d.bench' % (s, dep))
            write_bench(c, p, output_names=output_names(f, n))
            for q in pts:
                if s <= q[0] and dep <= q[1]:
                    os.remove(q[2])
            pts = [q for q in pts if not (s <= q[0] and dep <= q[1])] + [(s, dep, p)]
            added += 1
        # cap: keep the smallest ones
        pts.sort()
        for q in pts[PARETO_MAX:]:
            os.remove(q[2])
        return added
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


# ------------------------------------------------------------------ trial
def run_abc(script, cwd, timeout):
    try:
        p = subprocess.run([ABC, '-c', script], cwd=cwd, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=timeout, text=True)
        return p.stdout
    except subprocess.TimeoutExpired:
        return None


def trial(args):
    f, b, n, length, seed = args
    rnd = random.Random(seed)
    key = task_key(f, b, n)
    t0 = time.time()
    d = tempfile.mkdtemp(dir=WORK, prefix='r_')
    try:
        cur = stored(f, b, n)
        if cur is None:
            return None
        starts = [cur[2]] + [p for _, _, p in pareto_points(key)]
        start = rnd.choice(starts)
        c0 = read_bench(start)
        inp = os.path.join(d, 'in.bench')
        write_bench(c0, inp)
        shutil.copy(ABC_RC, os.path.join(d, 'abc.rc'))
        # rewire builds truth tables of n-variable functions: only for small n
        cmds = COMMANDS if n <= 20 else [c for c in COMMANDS if not c.startswith('rewire')]
        seq = [rnd.choice(cmds) if rnd.random() < 0.8 else rnd.choice(EXTRA) for _ in range(length)]
        run_abc('read_bench in.bench; strash; write_aiger -s s000.aig', d, timeout=120)
        if not os.path.exists(os.path.join(d, 's000.aig')):
            return None
        # ABC's rewire sometimes returns a non-equivalent network, so the
        # sequence is run in segments ending at a rewire, and a rewire step
        # that fails cec is dropped (the next segment starts before it).
        cur_aig, i = 's000.aig', 0
        while i < len(seq):
            j = i
            while j < len(seq) and not seq[j].startswith('rewire'):
                j += 1
            seg = seq[i:j + 1]
            parts = ['read %s' % cur_aig]
            for k, cmd in enumerate(seg, i + 1):
                parts += [cmd, 'strash', 'write_aiger -s s%03d.aig' % k]
            # a step that hangs only loses the steps after it
            run_abc('; '.join(parts), d, timeout=60 * len(seg) + 60)
            last = i + len(seg)
            done = max([k for k in range(i, last + 1) if os.path.exists(os.path.join(d, 's%03d.aig' % k))],
                       default=None)
            if done is None:
                break
            if done < last:  # command done+1 failed or timed out: skip it
                cur_aig = 's%03d.aig' % done
                i = done + 1
                continue
            if seg[-1].startswith('rewire'):
                prev = 's%03d.aig' % (last - 1)
                out = run_abc('cec %s s%03d.aig' % (prev, last), d, timeout=300) or ''
                if 'Networks are equivalent' not in out:
                    os.remove(os.path.join(d, 's%03d.aig' % last))
                    cur_aig = prev
                    i = last
                    continue
            cur_aig = 's%03d.aig' % last
            i = last
        steps = sorted(glob.glob(os.path.join(d, 's*.aig')))
        cands = []
        for p in steps:
            try:
                c = read_aiger(p)
            except Exception:  # noqa: BLE001
                continue
            c.output_names = c0.output_names
            cands.append((c, p))
        if b == 'b2' and cands:
            # map every distinct intermediate AIG to 2-input gates
            mp_parts = []
            for c, p in cands:
                base = os.path.basename(p)[:-4]
                for j, m in enumerate(B2_MAPS):
                    mp_parts += ['read %s' % os.path.basename(p), m, 'write_bench m%d_%s.bench' % (j, base)]
            run_abc('; '.join(mp_parts), d, timeout=30 * len(cands) + 120)
            for p in sorted(glob.glob(os.path.join(d, 'm*.bench'))):
                try:
                    c = read_bench(p)
                except Exception:  # noqa: BLE001
                    continue
                c.output_names = c0.output_names
                cands.append((c, p))
        # evaluate
        evals = []
        for c, p in cands:
            c = c.cleanup()
            if b == 'u2' and not c.is_aig():
                continue
            evals.append((c.size(), depth(c), c))
        if not evals:
            return (f, b, n, cur[0], cur[1], None, None, [], time.time() - t0, start != cur[2])
        # Pareto front of this trial
        evals.sort(key=lambda t: (t[0], t[1]))
        front = []
        for s, dep, c in evals:
            if not front or dep < front[-1][1]:
                front.append((s, dep, c))
        src = 'abc recipes (seed %d): %s' % (seed, ' | '.join(seq))
        saved = []
        bs, bd, bc = front[0]
        r = save(bc, f, b, n, src)
        if r:
            saved.append((b, r))
        if b == 'u2':  # a u2 circuit is also a b2 circuit
            r = save(bc, f, 'b2', n, src)
            if r:
                saved.append(('b2', r))
        # keep the front near the best size for later trials
        lim = max(cur[0], bs) * 1.25 + 2
        pareto_add(key, f, n, [t for t in front if t[0] <= lim])
        return (f, b, n, cur[0], cur[1], bs, bd, saved, time.time() - t0, start != cur[2])
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ driver
def import_found():
    """Re-import circuits found by an earlier (killed) run."""
    k = 0
    for p in sorted(glob.glob(os.path.join(STATE, 'found', '*.bench'))):
        m = re.match(r'(\w+?)_(b2|u2)_n(\d+)_size\d+\.bench$', os.path.basename(p))
        if not m:
            continue
        f, b, n = m.group(1), m.group(2), int(m.group(3))
        src = 'abc recipes'
        for line in open(p):
            if line.startswith('# source:'):
                src = line.split(':', 1)[1].strip()
                break
        if save(read_bench(p), f, b, n, src):
            k += 1
    return k


def _git(*a):
    return subprocess.run(['git'] + list(a), cwd=REPO, stdout=subprocess.PIPE, text=True)


def resolve_merge():
    """Resolve conflicts of a merge with main: generated files (README, plots,
    data) are taken from main and regenerated later, history.log gets the
    union of lines, and for every (function, basis, n) only the smallest
    circuit is kept."""
    try:
        paths = _git('diff', '--name-only', '--diff-filter=U').stdout.split()
        for p in paths:
            if p == 'util/history.log':
                ours = _git('show', ':2:' + p).stdout.splitlines()
                theirs = _git('show', ':3:' + p).stdout.splitlines()
                lines = sorted(set(ours) | set(theirs))
                open(os.path.join(REPO, p), 'w').write('\n'.join(lines) + '\n')
                _git('add', p)
            elif _git('cat-file', '-e', ':3:' + p).returncode == 0:
                _git('checkout', '--theirs', '--', p)
                _git('add', p)
            else:
                _git('rm', '-q', '--', p)
        # one circuit per task: the smallest
        groups = {}
        for p in glob.glob(os.path.join(REPO, '*', '*_n[0-9][0-9]_size*.bench')):
            k = re.sub(r'_size\d+\.bench$', '', p)
            groups.setdefault(k, []).append((int(re.search(r'size(\d+)', os.path.basename(p)).group(1)), p))
        for k, v in groups.items():
            v.sort()
            for _, p in v[1:]:
                _git('rm', '-q', '-f', '--', os.path.relpath(p, REPO))
        if _git('diff', '--name-only', '--diff-filter=U').stdout.strip():
            return False
        return _git('commit', '-qm', 'Merge main into the ABC recipe search branch\n\n'
                    'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>').returncode == 0
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return False


def commit(branch, to_main=True):
    """Commit the improvements; merge the latest main first (so the push is a
    fast-forward), regenerate README and plots, push to the branch and main."""
    lock = open(os.path.join(UTIL, '.store.lock'), 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)  # no circuits are saved meanwhile
    try:
        _commit(branch, to_main)
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


def _commit(branch, to_main):
    py = sys.executable
    subprocess.run(['git', 'add', '-A', '.'], cwd=REPO)
    subprocess.run(['git', 'commit', '-qm', 'ABC recipe search: smaller/shallower circuits\n\n'
                    'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'], cwd=REPO)
    if to_main and subprocess.run(['git', 'fetch', '-q', 'origin', 'main'], cwd=REPO).returncode == 0:
        if subprocess.run(['git', 'merge', '-q', '--no-edit', 'FETCH_HEAD'], cwd=REPO).returncode != 0:
            if not resolve_merge():
                subprocess.run(['git', 'merge', '--abort'], cwd=REPO)
                print('merge with main failed; pushing to the branch only', flush=True)
                to_main = False
    for s in ('plot.py', 'make_readme.py'):
        subprocess.run([py, os.path.join(UTIL, s)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(['git', 'add', '-A', '.'], cwd=REPO)
    subprocess.run(['git', 'commit', '-qm', 'ABC recipe search: regenerate README and plots\n\n'
                    'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'], cwd=REPO)
    refs = ['HEAD:' + branch] + (['HEAD:main'] if to_main else [])
    for i in range(4):
        r = subprocess.run(['git', 'push', '-q', 'origin'] + refs, cwd=REPO)
        if r.returncode == 0:
            break
        time.sleep(15 * 2 ** i)
    print(time.strftime('%Y-%m-%d %H:%M:%S'), 'pushed', refs, r.returncode, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--until', type=float, required=True, help='deadline, unix time')
    ap.add_argument('--jobs', type=int, default=max(1, os.cpu_count()))
    ap.add_argument('--commit-every', type=float, default=3.0, help='hours')
    ap.add_argument('--branch', default='claude/project-thread-vggfy5')
    ap.add_argument('--funcs', default=','.join(FUNCTIONS))
    ap.add_argument('--bases', default=','.join(BASES))
    ap.add_argument('--nmin', type=int, default=2)
    ap.add_argument('--nmax', type=int, default=NS[-1])
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(STATE, exist_ok=True)
    print(time.strftime('%Y-%m-%d %H:%M:%S'), 'start; imported', import_found(), flush=True)

    spath = os.path.join(STATE, 'state.json')
    state = json.load(open(spath)) if os.path.exists(spath) else {}
    tasks = [(f, b, n) for f in a.funcs.split(',') for b in a.bases.split(',')
             for n in range(a.nmin, a.nmax + 1) if not is_trivial(f, n) and store.best_path(f, b, n)]

    def next_jobs(k):
        # fewest trials first; ties broken at random
        order = sorted(tasks, key=lambda t: (state.get(task_key(*t), {}).get('trials', 0), random.random()))
        out = []
        for t in order[:k]:
            st = state.setdefault(task_key(*t), {'trials': 0, 'improved': 0})
            st['trials'] += 1  # counted when scheduled, so resumes spread work evenly
            out.append(t + (random.choice([10, 20, 40]), random.randint(1, 10 ** 9)))
        return out

    last = time.time()
    pool = mp.Pool(a.jobs, maxtasksperchild=20)
    pending = set()
    try:
        while time.time() < a.until:
            while len(pending) < 2 * a.jobs:
                j = next_jobs(1)[0]
                pending.add(pool.apply_async(trial, (j,)))
            time.sleep(2)
            for r in [r for r in pending if r.ready()]:
                pending.discard(r)
                try:
                    res = r.get()
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                    continue
                if not res:
                    continue
                f, b, n, s0, d0, s, dep, saved, dt, from_pareto = res
                st = state.setdefault(task_key(f, b, n), {'trials': 0, 'improved': 0})
                st['best_seen'] = min(st.get('best_seen', 10 ** 9), s if s is not None else 10 ** 9)
                if saved:
                    st['improved'] += 1
                print('%s %s %s n=%d: start %d/%d -> trial best %s/%s (%.0fs)%s%s' % (
                    time.strftime('%H:%M:%S'), f, b, n, s0, d0, s, dep, dt,
                    ' [pareto start]' if from_pareto else '',
                    ''.join(' SAVED %s %s->%s' % (bb, o, nn) for bb, (o, nn) in saved)), flush=True)
                atomic_json(spath, state)
            if time.time() - last > a.commit_every * 3600:
                commit(a.branch)
                last = time.time()
    finally:
        pool.terminate()
        atomic_json(spath, state)
        commit(a.branch)


if __name__ == '__main__':
    main()
