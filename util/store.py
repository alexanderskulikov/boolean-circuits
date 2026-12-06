"""Keep the smallest verified circuit for every (function, basis, n) in
<repo>/<function>/<function>_<basis>_nNN_sizeS.bench."""

import fcntl
import glob
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import write_bench, read_bench  # noqa: E402
from spec import output_names, file_name, is_trivial  # noqa: E402
from verify import check  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(REPO, 'util', 'history.log')


def best_path(fname, basis, n):
    pat = os.path.join(REPO, fname, '%s_%s_n%02d_size*.bench' % (fname, basis, n))
    best = None
    for p in glob.glob(pat):
        s = int(re.search(r'size(\d+)\.bench$', p).group(1))
        if best is None or s < best[0]:
            best = (s, p)
    return best


def best_size(fname, basis, n):
    b = best_path(fname, basis, n)
    return b[0] if b else None


def best_circuit(fname, basis, n):
    b = best_path(fname, basis, n)
    return read_bench(b[1]) if b else None


def save(c, fname, basis, n, source, verbose=True):
    """Save c if it is a valid and smaller circuit.  Returns True if saved."""
    if is_trivial(fname, n):
        return False
    c = c.cleanup()
    if basis == 'u2' and not c.is_aig():
        return False
    size = c.size()
    cur = best_size(fname, basis, n)
    if cur is not None and cur <= size:
        return False
    ok, msg = check(c, fname, n)
    if not ok:
        print('REJECTED (%s) %s %s n=%d from %s' % (msg, fname, basis, n, source), file=sys.stderr)
        return False
    d = os.path.join(REPO, fname)
    os.makedirs(d, exist_ok=True)
    lock = open(os.path.join(REPO, 'util', '.store.lock'), 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        cur = best_path(fname, basis, n)
        if cur is not None and cur[0] <= size:
            return False
        path = os.path.join(d, file_name(fname, basis, n, size))
        write_bench(c, path, comments=[
            '%s, n = %d, basis %s, size %d (NOT gates are free)' % (fname, n, basis.upper(), size),
            'source: %s' % source],
            output_names=output_names(fname, n))
        if cur is not None:
            os.remove(cur[1])
        with open(LOG, 'a') as f:
            f.write('%s %s %s n=%d %s -> %d  [%s]\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), fname, basis, n,
                                                        cur[0] if cur else '-', size, source))
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    if verbose:
        print('saved %s %s n=%d size %d (was %s) [%s]' % (fname, basis, n, size, cur[0] if cur else '-', source))
    return True
