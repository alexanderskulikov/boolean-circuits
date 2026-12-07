"""Exhaustive verification of a circuit against a symmetric specification.

For n < 26 all 2^n inputs are simulated, 64 per machine word, in chunks of
2^CHUNK inputs.  For larger n (up to 63) the check is exact with BDDs: the
specification of a symmetric function has a BDD of O(n^2) nodes, the BDDs of
the gates are built in order x1..xn and the outputs are compared.

Usage: python verify.py file.bench [file.bench ...]
The function, basis and n are read from the file name
(<function>_<basis>_nNN_sizeS.bench); the size in the name is checked too.
"""

import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG, AND, read_any  # noqa: E402
from spec import spec  # noqa: E402

CHUNK = 22
_POP_CACHE = {}

_PATTERNS = [np.uint64(p) for p in (
    0xAAAAAAAAAAAAAAAA, 0xCCCCCCCCCCCCCCCC, 0xF0F0F0F0F0F0F0F0,
    0xFF00FF00FF00FF00, 0xFFFF0000FFFF0000, 0xFFFFFFFF00000000)]
ONES = np.uint64(0xFFFFFFFFFFFFFFFF)


def _low_popcount(b):
    if b not in _POP_CACHE:
        idx = np.arange(1 << b, dtype=np.uint32)
        pc = np.zeros(1 << b, dtype=np.uint8)
        for j in range(b):
            pc += ((idx >> j) & 1).astype(np.uint8)
        _POP_CACHE[b] = pc
    return _POP_CACHE[b]


def _input_words(i, b, high):
    """Words for input bit i (0-based) on a chunk of 2^b inputs whose high bits
    are `high`."""
    nw = max(1, (1 << b) // 64)
    if i < 6:
        w = np.full(nw, _PATTERNS[i], dtype=np.uint64)
        if b < 6:
            w &= np.uint64((1 << (1 << b)) - 1)
        return w
    if i < b:
        word_idx = np.arange(nw, dtype=np.uint64)
        bit = (word_idx >> np.uint64(i - 6)) & np.uint64(1)
        return np.where(bit == 1, ONES, np.uint64(0)).astype(np.uint64)
    v = (high >> (i - b)) & 1
    return np.full(nw, ONES if v else np.uint64(0), dtype=np.uint64)


def simulate_chunk(c, b, high):
    """Simulate c on inputs (high << b) + [0, 2^b).  Input x_{i+1} is bit i of
    the input index.  Returns list of output word arrays."""
    nw = max(1, (1 << b) // 64)
    live = c.reachable()
    # free memory early: count remaining fanouts
    fan = {}
    for v in range(c.n + 1, len(c.nodes)):
        if v in live:
            _, a, bb = c.nodes[v]
            fan[a >> 1] = fan.get(a >> 1, 0) + 1
            fan[bb >> 1] = fan.get(bb >> 1, 0) + 1
    for l in c.outputs:
        fan[l >> 1] = fan.get(l >> 1, 0) + 1
    val = {0: np.zeros(nw, dtype=np.uint64)}
    for i in range(1, c.n + 1):
        val[i] = _input_words(i - 1, b, high)

    def get(l):
        v = val[l >> 1]
        return ~v if l & 1 else v

    def release(l):
        v = l >> 1
        fan[v] -= 1
        if fan[v] == 0 and v > c.n:
            del val[v]

    for v in range(c.n + 1, len(c.nodes)):
        if v not in live:
            continue
        k, a, bb = c.nodes[v]
        x, y = get(a), get(bb)
        val[v] = (x & y) if k == AND else (x ^ y)
        release(a)
        release(bb)
    res = [get(l) for l in c.outputs]
    if b < 6:
        res = [r & np.uint64((1 << (1 << b)) - 1) for r in res]
    return res


def expected_chunk(table, n, b, high):
    pc = _low_popcount(b).astype(np.int32) + bin(high).count('1')
    t = np.array(table, dtype=np.uint8)
    bits = t[pc]
    if b < 6:
        v = 0
        for j, x in enumerate(bits):
            v |= int(x) << j
        return np.array([v], dtype=np.uint64)
    return np.packbits(bits, bitorder='little').view(np.uint64)


def check_bdd(c, tables):
    """Exact check with BDDs (variable order x1..xn).  A symmetric function
    has a BDD with O(n^2) nodes; the circuit's gates are built one by one and
    the outputs are compared with the specification (canonical BDDs)."""
    from dd.autoref import BDD
    n = c.n
    bdd = BDD()
    names = ['x%d' % i for i in range(1, n + 1)]
    bdd.declare(*names)
    val = {0: bdd.false}
    for i in range(1, n + 1):
        val[i] = bdd.var(names[i - 1])
    live = c.reachable()
    fan = {}
    for v in range(n + 1, len(c.nodes)):
        if v in live:
            _, a, b = c.nodes[v]
            fan[a >> 1] = fan.get(a >> 1, 0) + 1
            fan[b >> 1] = fan.get(b >> 1, 0) + 1
    for l in c.outputs:
        fan[l >> 1] = fan.get(l >> 1, 0) + 1

    def get(l):
        x = val[l >> 1]
        return ~x if l & 1 else x

    for v in range(n + 1, len(c.nodes)):
        if v not in live:
            continue
        k, a, b = c.nodes[v]
        x, y = get(a), get(b)
        val[v] = (x & y) if k == AND else bdd.apply('xor', x, y)
        for l in (a, b):
            w = l >> 1
            fan[w] -= 1
            if fan[w] == 0 and w > n:
                del val[w]
    for j, (l, t) in enumerate(zip(c.outputs, tables)):
        # spec: level i, count so far cnt -> value
        row = [bdd.true if t[cnt] else bdd.false for cnt in range(n + 1)]
        for i in range(n, 0, -1):
            xi = bdd.var(names[i - 1])
            row = [bdd.ite(xi, row[cnt + 1], row[cnt]) for cnt in range(i)]
        if get(l) != row[0]:
            return False, 'output %d differs (BDD)' % j
    return True, 'ok'


BDD_FROM = 26


def check(c, fname, n, verbose=False):
    """True iff c computes fname on n inputs.  Returns (ok, message).
    Exhaustive simulation for n < BDD_FROM, BDDs otherwise."""
    tables = spec(fname, n)
    if c.n != n:
        return False, 'circuit has %d inputs, expected %d' % (c.n, n)
    if len(c.outputs) != len(tables):
        return False, 'circuit has %d outputs, expected %d' % (len(c.outputs), len(tables))
    if n >= BDD_FROM:
        return check_bdd(c, tables)
    b = min(n, CHUNK)
    for high in range(1 << (n - b)):
        got = simulate_chunk(c, b, high)
        for j, (g, t) in enumerate(zip(got, tables)):
            e = expected_chunk(t, n, b, high)
            if not np.array_equal(g, e):
                return False, 'output %d differs (chunk %d)' % (j, high)
    return True, 'ok'


NAME_RE = re.compile(r'(?P<f>[a-z0-9]+)_(?P<basis>b2|u2)_n(?P<n>\d+)_size(?P<size>\d+)\.bench$')


def verify_file(path):
    m = NAME_RE.search(os.path.basename(path))
    if not m:
        return False, 'bad file name'
    fname, basis, n, size = m.group('f'), m.group('basis'), int(m.group('n')), int(m.group('size'))
    c = read_any(path)
    if basis == 'u2' and not c.is_aig():
        return False, 'XOR gate in a U2 circuit'
    # Count the gates as written in the file: every gate but NOT/BUFF.
    with open(path) as f:
        written = sum(1 for line in f if '=' in line and not line.lstrip().startswith('#')
                      and not re.search(r'=\s*(NOT|BUFF)\s*\(', line))
    if written != size:
        return False, 'file has %d binary gates, name says %d' % (written, size)
    if c.size() != size:
        return False, 'circuit simplifies to %d gates, name says %d' % (c.size(), size)
    ok, msg = check(c, fname, n)
    return ok, msg


if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:]:
        ok, msg = verify_file(p)
        print('%s %s %s' % ('PASS' if ok else 'FAIL', p, '' if ok else msg))
        bad += not ok
    sys.exit(1 if bad else 0)
