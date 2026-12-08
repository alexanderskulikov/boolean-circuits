"""THR_4 via the carries of the lowest column.

Compress the inputs (all of weight 1) with a chain of full adders (best
SUM_3 blocks): the running parity and two new inputs give a new parity and a
carry of weight 2.  With c0 the final parity and S the number of carries,
s = c0 + 2 S, so [s >= 4] = [S >= 2]: the parity itself is not needed, and
THR_4(x) = THR_2(carries).  Cost: about 2.5n + 2(n/2) gates in B2.

Usage: python thr4_carries.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from spec import NMAX  # noqa: E402
from store import best_circuit, save  # noqa: E402


def build(n, basis, fa, ha, th2):
    c = XAIG(n)
    xs = c.inputs()
    par = xs[0]
    carries = []
    i = 1
    while i < n:
        if i + 1 < n:
            s, cy = c.compose(fa, [par, xs[i], xs[i + 1]])[:2]
            i += 2
        else:
            s, cy = c.compose(ha, [par, xs[i]])[:2]
            i += 1
        par = s
        carries.append(cy)
    m = len(carries)
    if m < 2:
        return None
    if m == 2:
        out = c.AND(carries[0], carries[1])
    else:
        t = th2.get(m)
        if t is None:
            return None
        out = c.compose(t, carries)[0]
    c.outputs = [out]
    return c.cleanup()


def main():
    for basis in ('b2', 'u2'):
        fa = best_circuit('sum', basis, 3)
        ha = best_circuit('sum', basis, 2)
        th2 = {m: best_circuit('threshold2', basis, m) for m in range(3, NMAX + 1)}
        for n in range(4, NMAX + 1):
            c = build(n, basis, fa, ha, th2)
            if c is None:
                continue
            src = 'carries of a full-adder chain on the lowest column, then THR_2 of the carries'
            save(c, 'threshold4', basis, n, src)
            if basis == 'u2':
                save(c, 'threshold4', 'b2', n, src)


if __name__ == '__main__':
    main()
