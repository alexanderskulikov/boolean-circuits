"""Exact synthesis with input-symmetry breaking (B2 or U2, NOT gates free).

The encoding follows exact.py (Kojevnikov-Kulikov-Yaroslavtsev) and adds
constraints that every minimum circuit can be transformed to satisfy:

* each gate has exactly one pair of predecessors;
* the last gate is an output and every other gate is used;
* two consecutive gates that do not depend on each other are ordered
  lexicographically by their predecessor pairs (exact.py does this too);
* for interchangeable inputs i < j (all inputs of a symmetric function),
  input j is not used before input i: if some gate among the first g
  gates reads j, then some gate among them reads i.

The last rule is sound because renaming interchangeable inputs preserves
the function and keeps the other constraints. It cuts the search by a
factor up to n! and lets CaDiCaL refute sizes that exact.py leaves open.

Usage:
    python util/sym_exact.py FUNC BASIS N SIZE [--timeout T] [--drat FILE]
An UNSAT answer for SIZE = stored size - 1 proves the stored size optimal.
With --drat, CaDiCaL writes a DRAT proof for the generated CNF, which can be
checked with drat-trim (the CNF is kept next to it).
"""

import argparse
import itertools
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import spec  # noqa: E402
from xaig import XAIG  # noqa: E402

CADICAL = os.environ.get('CADICAL', os.path.expanduser('~/github/cadical/build/cadical'))


def symmetric_table(f, n):
    outs = spec(f, n)
    return {v: tuple(o[sum(v)] for o in outs) for v in itertools.product((0, 1), repeat=n)}


def encode(n, rows, size, basis='b2', classes=None):
    """CNF for a circuit with exactly `size` gates computing `rows`
    (dict input tuple -> tuple of output values, None = don't care)."""
    if classes is None:
        classes = [list(range(n))]
    R = list(rows)
    M = len(next(iter(rows.values())))
    N = n + size
    nv = [0]
    cl = []

    def new():
        nv[0] += 1
        return nv[0]

    val = {}
    for i in range(n):
        for r, x in enumerate(R):
            val[i, r] = bool(x[i])
    for g in range(n, N):
        for r in range(len(R)):
            val[g, r] = new()
    fn = {g: {p: new() for p in (1, 2, 3)} for g in range(n, N)}
    for g in range(n, N):
        a, b, c = fn[g][1], fn[g][2], fn[g][3]
        cl += [[a, b, c], [a, -b, -c], [-a, b, -c]]   # not constant, not a projection
        if basis == 'u2':
            cl.append([-a, -b, c])                     # no XOR
    pairs = {g: list(itertools.combinations(range(g), 2)) for g in range(n, N)}
    sel = {}
    for g in range(n, N):
        for p in pairs[g]:
            sel[g, p] = new()
        cl.append([sel[g, p] for p in pairs[g]])
        for p, q in itertools.combinations(pairs[g], 2):
            cl.append([-sel[g, p], -sel[g, q]])

    def lit(node, r, v):
        x = val[node, r]
        if isinstance(x, bool):
            return x == bool(v)
        return x if v else -x

    def add(c):
        out = []
        for t in c:
            if t is True:
                return
            if t is False:
                continue
            out.append(t)
        cl.append(out)

    for g in range(n, N):
        for (j, k) in pairs[g]:
            s = sel[g, (j, k)]
            for r in range(len(R)):
                for a in (0, 1):
                    for b in (0, 1):
                        la, lb = lit(j, r, 1 - a), lit(k, r, 1 - b)
                        if la is True or lb is True:
                            continue
                        p = 2 * a + b
                        for c in (0, 1):
                            if p == 0:
                                if c:
                                    add([-s, la, lb, -val[g, r]])
                                continue
                            add([-s, la, lb, val[g, r] if c else -val[g, r],
                                 -fn[g][p] if c else fn[g][p]])
    outsel, neg = {}, {}
    for h in range(M):
        neg[h] = new()
        for i in range(N):
            outsel[h, i] = new()
        cl.append([outsel[h, i] for i in range(N)])
        for r, x in enumerate(R):
            v = rows[x][h]
            if v is None:
                continue
            for i in range(N):
                add([-outsel[h, i], neg[h], lit(i, r, v)])
                add([-outsel[h, i], -neg[h], lit(i, r, 1 - v)])
    if size:
        cl.append([outsel[h, N - 1] for h in range(M)])
    for i in range(N - 1):
        c = [sel[g, p] for g in range(max(i + 1, n), N) for p in pairs[g] if i in p]
        if i >= n:
            c += [outsel[h, i] for h in range(M)]
        cl.append(c)
    for g in range(n + 1, N):
        for p in pairs[g]:
            if g - 1 in p:
                continue
            for q in pairs[g - 1]:
                if q > p:
                    cl.append([-sel[g, p], -sel[g - 1, q]])
    used = {}
    for cls in classes:
        for i in cls:
            for g in range(n, N):
                used[i, g] = new()
                reads = [sel[g, p] for p in pairs[g] if i in p]
                prev = [used[i, g - 1]] if g > n else []
                cl.append([-used[i, g]] + prev + reads)
                for t in prev + reads:
                    cl.append([used[i, g], -t])
        for i, j in zip(cls, cls[1:]):
            for g in range(n, N):
                cl.append([-used[j, g], used[i, g]])

    def decode(model):
        c = XAIG(n)
        lits = {i: 2 * (i + 1) for i in range(n)}
        for g in range(n, N):
            j, k = next(p for p in pairs[g] if sel[g, p] in model)
            tt = '0' + ''.join('1' if fn[g][q] in model else '0' for q in (1, 2, 3))
            lits[g] = c.gate_tt(tt, lits[j], lits[k])
        c.outputs = [lits[next(i for i in range(N) if outsel[h, i] in model)] ^ (neg[h] in model)
                     for h in range(M)]
        return c

    return nv[0], cl, decode


def solve(nv, clauses, timeout, drat=None):
    """Returns ('sat', model), ('unsat', None) or ('unknown', None)."""
    fd, path = tempfile.mkstemp(suffix='.cnf')
    with os.fdopen(fd, 'w') as fp:
        fp.write('p cnf %d %d\n' % (nv, len(clauses)))
        for c in clauses:
            fp.write(' '.join(map(str, c)) + ' 0\n')
    cmd = [CADICAL, '-q', '-t', str(timeout), path]
    if drat:
        cmd.append(drat)
        os.replace(path, drat + '.cnf')
        cmd[-2] = path = drat + '.cnf'
    try:
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
    finally:
        if not drat:
            os.unlink(path)
    if 's UNSATISFIABLE' in out:
        return 'unsat', None
    if 's SATISFIABLE' in out:
        return 'sat', {int(t) for line in out.splitlines() if line.startswith('v')
                       for t in line.split()[1:] if int(t) > 0}
    return 'unknown', None


def synth(f, basis, n, size, timeout=3600, drat=None):
    rows = symmetric_table(f, n)
    nv, cl, decode = encode(n, rows, size, basis)
    status, model = solve(nv, cl, timeout, drat)
    circuit = decode(model) if status == 'sat' else None
    if circuit is not None:
        from exact import check_rows
        assert check_rows(circuit, list(rows.items())), 'decoded circuit is wrong'
    return status, circuit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('f')
    ap.add_argument('basis', choices=('b2', 'u2'))
    ap.add_argument('n', type=int)
    ap.add_argument('size', type=int)
    ap.add_argument('--timeout', type=int, default=3600)
    ap.add_argument('--drat')
    a = ap.parse_args()
    t = time.time()
    status, c = synth(a.f, a.basis, a.n, a.size, a.timeout, a.drat)
    print(a.f, a.basis, a.n, a.size, status, '%.1fs' % (time.time() - t), flush=True)
    if c is not None:
        from store import save
        print('saved' if save(c, a.f, a.basis, a.n, 'sym_exact SAT size=%d' % a.size) else 'not saved')


if __name__ == '__main__':
    main()
