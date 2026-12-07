"""Constructions based on counting: SUM_n as a compressor tree of the best
known SUM_k blocks, and other symmetric functions as SUM_n followed by a
small function of the count bits.

Usage: python sumtree.py [function ...]   (default: all)
"""

import functools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from spec import spec, num_sum_bits, FUNCTIONS, is_trivial, NMAX  # noqa: E402
from store import best_circuit, save  # noqa: E402
from exact import minimize  # noqa: E402

KMAX = 16


class Blocks:
    def __init__(self, basis):
        self.basis = basis
        self.c = {}
        for k in range(2, KMAX + 1):
            c = best_circuit('sum', basis, k)
            if c is not None:
                self.c[k] = c
        self.size = {k: c.size() for k, c in self.c.items()}


def plan_tree(heights, blocks):
    """Best way to compress columns with the given heights (LSB first) to
    one bit per column.  Returns (cost, list of (column, k))."""
    sizes = blocks.size

    @functools.lru_cache(maxsize=None)
    def go(h):
        h = list(h)
        i = 0
        while i < len(h) and h[i] <= 1:
            i += 1
        if i == len(h):
            return 0, ()
        best = None
        for k in range(2, min(h[i], KMAX) + 1):
            if k not in sizes:
                continue
            nh = list(h)
            nh[i] -= k - 1
            for j in range(1, num_sum_bits(k)):
                while len(nh) <= i + j:
                    nh.append(0)
                nh[i + j] += 1
            # finished low columns do not matter: trim to keep the cache small
            cost, steps = go(tuple(nh))
            cost += sizes[k]
            if best is None or cost < best[0]:
                best = (cost, ((i, k),) + steps)
        return best

    return go(tuple(heights))


def compress(c, columns, blocks, order='plan'):
    """columns: list (LSB first) of lists of literals.  Returns one literal per
    column (the binary representation of the weighted sum)."""
    heights = [len(col) for col in columns]
    cost, steps = plan_tree(tuple(heights), blocks)
    cols = [list(col) for col in columns]
    for (i, k) in steps:
        args = cols[i][:k]
        cols[i] = cols[i][k:]
        outs = c.compose(blocks.c[k], args)
        cols[i].append(outs[0])
        for j in range(1, len(outs)):
            while len(cols) <= i + j:
                cols.append([])
            cols[i + j].append(outs[j])
    return [col[0] if col else 0 for col in cols]


def sum_circuit(n, blocks):
    c = XAIG(n)
    bits = compress(c, [c.inputs()], blocks)
    m = num_sum_bits(n)
    bits = (bits + [0] * m)[:m]
    c.outputs = bits
    return c.cleanup()


_FINAL_CACHE = {}


def final_function(table, n, basis):
    """Smallest circuit (exact synthesis) for c -> table[c] given the bits of
    c (LSB first); counts above n are don't cares."""
    m = num_sum_bits(n)
    key = (tuple(table), m, basis)
    if key not in _FINAL_CACHE:
        rows = [(tuple((cnt >> j) & 1 for j in range(m)), (table[cnt],)) for cnt in range(n + 1)]
        s, f, _ = minimize(m, 1, rows, basis, start=14, timeout=30)
        _FINAL_CACHE[key] = f
    return _FINAL_CACHE[key]


def ge_decoder(c, bits, thresholds, n):
    """Literals [count >= j] for j in thresholds, count given by bits (LSB first)."""
    memo = {}

    def ge(level, j):
        # count of bits[0:level] >= j
        if j <= 0:
            return 1
        if j >= (1 << level):
            return 0
        if (level, j) in memo:
            return memo[level, j]
        top = bits[level - 1]
        W = 1 << (level - 1)
        if j == W:
            r = top
        elif j < W:
            r = c.OR(top, ge(level - 1, j))
        else:
            r = c.AND(top, ge(level - 1, j - W))
        memo[level, j] = r
        return r

    return [ge(len(bits), j) for j in thresholds]


def from_sum(fname, n, blocks):
    c = XAIG(n)
    bits = compress(c, [c.inputs()], blocks)
    m = num_sum_bits(n)
    bits = (bits + [0] * m)[:m]
    if fname == 'sum':
        c.outputs = bits
    elif fname == 'sort':
        c.outputs = ge_decoder(c, bits, [n + 1 - i for i in range(1, n + 1)], n)
    else:
        table = spec(fname, n)[0]
        f = final_function(table, n, blocks.basis)
        c.outputs = c.compose(f, bits)
    return c.cleanup()


def from_split_sums(fname, n, blocks, parts):
    """Sum of each part separately, then add the part sums as numbers
    (via the same compressor), then the final function."""
    c = XAIG(n)
    xs = c.inputs()
    cols = []
    pos = 0
    for p in parts:
        bits = compress(c, [xs[pos:pos + p]], blocks)
        pos += p
        for j, b in enumerate(bits):
            while len(cols) <= j:
                cols.append([])
            cols[j].append(b)
    bits = compress(c, cols, blocks)
    m = num_sum_bits(n)
    bits = (bits + [0] * m)[:m]
    if fname == 'sum':
        c.outputs = bits
    elif fname == 'sort':
        c.outputs = ge_decoder(c, bits, [n + 1 - i for i in range(1, n + 1)], n)
    else:
        c.outputs = c.compose(final_function(spec(fname, n)[0], n, blocks.basis), bits)
    return c.cleanup()


def threshold_const(t, n, blocks, where='low'):
    """[c >= t] as the carry out of c + K, K = 2^m - t (constant bits are
    added to the columns of the compressor tree and propagated)."""
    m = num_sum_bits(n)
    K = (1 << m) - t
    c = XAIG(n)
    cols = [list(c.inputs())]
    for j in range(m):
        if (K >> j) & 1:
            while len(cols) <= j:
                cols.append([])
            if where == 'low':
                cols[j].insert(0, 1)
            else:
                cols[j].append(1)
    bits = compress(c, cols, blocks)
    c.outputs = [bits[m] if len(bits) > m else 0]
    return c.cleanup()


def threshold_of(fname, n):
    if fname == 'majority':
        return n // 2 + 1
    if fname.startswith('threshold'):
        return int(fname[-1])
    return None


def main(funcs):
    for basis in os.environ.get('BASES', 'b2,u2').split(','):
        blocks = Blocks(basis)
        for fname in funcs:
            for n in range(2, NMAX + 1):
                if is_trivial(fname, n):
                    continue
                try:
                    c = from_sum(fname, n, blocks)
                except AttributeError:  # no final function found in time
                    c = None
                if c is not None:
                    save(c, fname, basis, n, 'compressor tree of best SUM_k blocks + final function')
                    if basis == 'u2':
                        save(c, fname, 'b2', n, 'U2 compressor tree of best SUM_k blocks + final function')
                t = threshold_of(fname, n)
                if t is not None:
                    for where in ('low', 'high'):
                        c = threshold_const(t, n, blocks, where)
                        save(c, fname, basis, n, 'compressor tree with the constant 2^m - %d added, carry out' % t)
                        if basis == 'u2':
                            save(c, fname, 'b2', n, 'U2 compressor tree with constant, carry out')
            if fname == 'sum':
                blocks = Blocks(basis)  # new blocks may have been saved


if __name__ == '__main__':
    main(sys.argv[1:] or FUNCTIONS)
