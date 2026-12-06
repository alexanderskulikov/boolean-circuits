"""Circuits from comparator sorting networks (a comparator is AND + OR).

The networks (the smallest known number of comparators for each n) are from
Bert Dobbelaere's list, https://bertdobbelaere.github.io/sorting_networks_extended.html,
stored in data/sorting_networks.json.  A network for m > n inputs is used with
m - n inputs fixed to constants.  Threshold, majority and exact functions use
only the output wires they need (dead comparator halves are removed).

Usage: python networks.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from store import save  # noqa: E402
from spec import is_trivial  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sorting_networks.json')
NETS = {int(k): v for k, v in json.load(open(DATA)).items()}
NETS[2] = [[0, 1]]


def sorted_wires(n, m, ones):
    """Sort n inputs with the m-input network; `ones` of the extra inputs are
    constant 1, the others constant 0.  Returns (circuit, wires ascending of
    the n real inputs)."""
    c = XAIG(n)
    zeros = m - n - ones
    w = [0] * zeros + c.inputs() + [1] * ones
    for a, b in NETS[m]:
        lo, hi = c.AND(w[a], w[b]), c.OR(w[a], w[b])
        w[a], w[b] = lo, hi
    return c, w[zeros:zeros + n]


def candidates(fname, n):
    for m in range(n, 33):
        if m not in NETS:
            continue
        for ones in range(0, m - n + 1):
            c, y = sorted_wires(n, m, ones)
            # y[i] = y_{i+1} = [count >= n - i]
            ge = {n - i: y[i] for i in range(n)}
            if fname == 'sort':
                c.outputs = y
            elif fname == 'majority':
                c.outputs = [ge[n // 2 + 1]]
            elif fname.startswith('threshold'):
                c.outputs = [ge[int(fname[-1])]]
            elif fname.startswith('exact'):
                k = int(fname[-1])
                c.outputs = [c.AND(ge[k], 1 ^ ge[k + 1])] if k < n else [ge[k]]
            else:
                return
            yield c.cleanup(), 'sorting network (%d comparators for %d inputs, %d inputs fixed)' % (
                len(NETS[m]), m, m - n)


def main():
    for fname in ['sort', 'majority', 'threshold2', 'threshold3', 'exact2', 'exact3']:
        for n in range(2, 32):
            if is_trivial(fname, n):
                continue
            best = None
            for c, src in candidates(fname, n):
                if best is None or c.size() < best[0].size():
                    best = (c, src)
            if best:
                save(best[0], fname, 'u2', n, best[1])
                save(best[0], fname, 'b2', n, best[1])


if __name__ == '__main__':
    main()
