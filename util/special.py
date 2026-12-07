"""Special constructions.

threshold2: the grid construction.  Put the inputs in a grid with r rows and
c columns, compute the OR of every row and of every column.  There are at
least two ones iff at least two rows or at least two columns are nonempty:
  TH2(x) = TH2(row ORs) or TH2(column ORs).
Applied recursively, this gives 2n + O(sqrt n) gates (only AND/OR, so it is a
U2 circuit).  For small m the chain s2 <- s2 | (s1 & x), s1 <- s1 | x is used.

Usage: python special.py
"""

import functools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from store import save  # noqa: E402


@functools.lru_cache(maxsize=None)
def th2_cost(m):
    """(cost, columns or None for the chain)."""
    if m <= 1:
        return 0, None
    if m == 2:
        return 1, None
    best = (3 * m - 5, None)
    for c in range(2, m):
        r = -(-m // c)
        if r < 2:
            continue
        cost = (m - r) + (m - c) + th2_cost(r)[0] + th2_cost(c)[0] + 1
        if cost < best[0]:
            best = (cost, c)
    return best


def or_all(c, lits):
    r = lits[0]
    for l in lits[1:]:
        r = c.OR(r, l)
    return r


def th2(c, lits):
    m = len(lits)
    if m == 2:
        return c.AND(lits[0], lits[1])
    _, cols = th2_cost(m)
    if cols is None:
        s1 = c.OR(lits[0], lits[1])
        s2 = c.AND(lits[0], lits[1])
        for i, x in enumerate(lits[2:]):
            s2 = c.OR(s2, c.AND(s1, x))
            if i < m - 3:
                s1 = c.OR(s1, x)
        return s2
    rows = [lits[i:i + cols] for i in range(0, m, cols)]
    R = [or_all(c, row) for row in rows]
    C = [or_all(c, [row[j] for row in rows if j < len(row)]) for j in range(cols)]
    return c.OR(th2(c, R), th2(c, C))


def main():
    for n in range(3, NMAX + 1):
        c = XAIG(n)
        c.outputs = [th2(c, c.inputs())]
        src = 'grid construction, cost %d' % th2_cost(n)[0]
        save(c, 'threshold2', 'u2', n, src)
        save(c, 'threshold2', 'b2', n, src)


if __name__ == '__main__':
    main()
