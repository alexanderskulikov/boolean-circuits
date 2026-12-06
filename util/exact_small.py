"""Exact synthesis for small n: find a smallest circuit (or prove lower bounds).

Scans sizes s = 0, 1, ... and stores the first circuit found.  When all
smaller sizes are UNSAT, the size is optimal; this is recorded in
data/exact_small.json as {"f basis n": {"size": s, "optimal": bool,
"lower_bound": lb}}.

Usage: python exact_small.py <nmax> [timeout per SAT call] [functions]
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import spec, FUNCTIONS, is_trivial  # noqa: E402
from exact import synth, symmetric_rows, SAT, UNSAT  # noqa: E402
from store import save, best_size  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'exact_small.json')


def load():
    return json.load(open(DATA)) if os.path.exists(DATA) else {}


def record(key, val):
    d = load()
    d[key] = val
    with open(DATA + '.tmp', 'w') as f:
        json.dump(d, f, indent=1, sort_keys=True)
    os.replace(DATA + '.tmp', DATA)


def run(f, basis, n, timeout):
    key = '%s %s %d' % (f, basis, n)
    prev = load().get(key)
    if prev and prev.get('optimal'):
        return
    tables = spec(f, n)
    rows = symmetric_rows(tables, n)
    lb = prev['lower_bound'] if prev else 0
    best = best_size(f, basis, n)
    s = lb
    while best is None or s < best:
        st, c = synth(n, len(tables), rows, s, basis, timeout)
        print(key, 'size', s, st, flush=True)
        if st == SAT:
            save(c, f, basis, n, 'exact synthesis (SAT)')
            record(key, {'size': s, 'optimal': True, 'lower_bound': s})
            return
        if st == UNSAT:
            lb = s + 1
            record(key, {'size': best, 'optimal': best is not None and lb >= best, 'lower_bound': lb})
            s += 1
        else:
            break
    if best is not None and lb >= best:
        record(key, {'size': best, 'optimal': True, 'lower_bound': best})
    else:
        record(key, {'size': best, 'optimal': False, 'lower_bound': lb})


if __name__ == '__main__':
    nmax = int(sys.argv[1])
    timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    funcs = sys.argv[3].split(',') if len(sys.argv) > 3 else FUNCTIONS
    for n in range(2, nmax + 1):
        for f in funcs:
            if is_trivial(f, n):
                continue
            for b in ('b2', 'u2'):
                run(f, b, n, timeout)
