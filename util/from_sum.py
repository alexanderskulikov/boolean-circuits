"""Derive single-output symmetric functions from the best stored SUM_N circuits.

Take the best SUM_N circuit (N >= n), fix `o` inputs to 1 and N - n - o inputs
to 0: its outputs are now the bits of c + o, where c is the number of ones of
the n remaining inputs.  The target is g(bits) = f(value - o) for values
o..o+n (other values are don't cares); g is found by exact synthesis (often it
is a single bit, e.g. MAJ_n = bit m of c + K with K = 2^m - t).  Gates that do
not feed g are removed.

Usage: python from_sum.py [functions]   (default: majority threshold2
threshold3 exact2 exact3 mod3)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from spec import spec, is_trivial, num_sum_bits, NMAX  # noqa: E402
from store import best_circuit, save  # noqa: E402
from exact import minimize  # noqa: E402

_CACHE = {}


def final(rows_key, m, basis):
    """rows_key: tuple over values 0..2^m-1 of 0/1/None."""
    key = (rows_key, basis)
    if key not in _CACHE:
        rows = [(tuple((v >> j) & 1 for j in range(m)), (t,)) for v, t in enumerate(rows_key) if t is not None]
        s, c, _ = minimize(m, 1, rows, basis, start=10, timeout=20)
        _CACHE[key] = c
    return _CACHE[key]


def derive(f, n, basis, sums):
    table = spec(f, n)[0]
    best = None
    for N in range(n, NMAX + 1):
        S = sums.get(N)
        if S is None:
            continue
        m = num_sum_bits(N)
        for o in range(0, N - n + 1):
            z = N - n - o
            rk = [None] * (1 << m)
            for c in range(n + 1):
                rk[c + o] = table[c]
            # use only the bits that matter: try the exact final function
            g = final(tuple(rk), m, basis)
            if g is None:
                continue
            d = XAIG(n)
            bits = d.compose(S, d.inputs() + [1] * o + [0] * z)
            d.outputs = d.compose(g, bits)
            d = d.cleanup()
            if best is None or d.size() < best[0].size():
                best = (d, 'best SUM_%d (%s) with %d inputs fixed to 1, %d to 0, + exact final function'
                        % (N, basis, o, z))
    return best


def main(funcs):
    for basis in ('b2', 'u2'):
        sums = {N: best_circuit('sum', basis, N) for N in range(2, NMAX + 1)}
        for f in funcs:
            for n in range(2, NMAX + 1):
                if is_trivial(f, n):
                    continue
                r = derive(f, n, basis, sums)
                if r:
                    d, src = r
                    print(f, basis, n, d.size(), src, flush=True)
                    save(d, f, basis, n, src)
                    if basis == 'u2':
                        save(d, f, 'b2', n, src)


if __name__ == '__main__':
    main(sys.argv[1:] or ['majority', 'threshold2', 'threshold3', 'exact2', 'exact3', 'mod3'])
