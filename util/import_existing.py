"""Import existing circuits (.ckt/.bench/.blif/.aig) from other repositories.

Each file is tried against every function with the same number of inputs and
outputs, with the outputs as given and reversed.  Valid circuits are stored
(as B2, and as U2 if they have no XOR).

Usage: python import_existing.py <dir or file> ...
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import read_any  # noqa: E402
from spec import FUNCTIONS, spec, NMAX  # noqa: E402
from verify import check  # noqa: E402
from store import save  # noqa: E402

EXTS = ('.ckt', '.bench', '.blif', '.aig', '.aag')


def identify(c):
    """Yield (fname, circuit with outputs in the right order)."""
    n = c.n
    for f in FUNCTIONS:
        if n < 2 or n > NMAX:
            continue
        m = len(spec(f, n))
        if m != len(c.outputs):
            continue
        orders = [list(c.outputs)]
        if m > 1:
            orders.append(list(reversed(c.outputs)))
        for outs in orders:
            d = c.cleanup()
            d.outputs = outs
            if check(d, f, n)[0]:
                yield f, d
                break


def save_both(c, f, n, source):
    r = False
    if c.is_aig():
        r |= save(c, f, 'u2', n, source)
    r |= save(c, f, 'b2', n, source)
    return r


def import_path(path):
    try:
        c = read_any(path)
    except Exception as e:  # noqa: BLE001
        print('skip %s: %s' % (path, e), file=sys.stderr)
        return
    if not 2 <= c.n <= NMAX or c.size() > 2000:
        return
    for f, d in identify(c):
        save_both(d, f, c.n, os.path.relpath(path, os.path.expanduser('~/github')))


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        if os.path.isdir(arg):
            for root, _, files in os.walk(arg):
                for fn in sorted(files):
                    if fn.endswith(EXTS):
                        import_path(os.path.join(root, fn))
        else:
            import_path(arg)
