"""THR_2 by the multipartite construction of Krapivin, Przybocki, Subercaseaux,
"Near-Optimal Encodings of Cardinality Constraints", arXiv:2603.28954 (2026),
Theorem 6 (2n + sqrt(2n) + O(n^{1/3}) gates); the grid construction is its
case of two parts.

Put the inputs on distinct edges of a multipartite graph with parts
P_1..P_p (no edges inside a part).  For a vertex i let y_i be the OR of the
inputs on its edges, and for a part let (z_k, w_k) = (OR, THR_2) of its y's.
Two ones lie on two distinct edges, which cover at least three vertices: two
of them in one part (w_k = 1) or three parts are hit (THR_3(z) = 1).  One
edge hits two vertices in two parts.  So
    THR_2(x) = OR_k w_k  OR  THR_3(z_1, ..., z_p).
For p = 2 the THR_3 term is 0 (the grid).  Every part is handled
recursively (the best of the chain, the grid and this construction, chosen by
a dynamic program over the part sizes); THR_3 uses the best stored circuit.

Usage: python th2_multipartite.py
"""

import functools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from store import best_circuit, save  # noqa: E402
from spec import NMAX  # noqa: E402

PMAX = 7
TH3 = {}


def th3_cost(p, basis):
    if p < 3:
        return 0
    if (p, basis) not in TH3:
        c = best_circuit('threshold3', basis, p)
        TH3[p, basis] = c
    return TH3[p, basis].size()


def partitions(V, p, qmax=None):
    """Nonincreasing p-tuples of positive ints summing to V."""
    if qmax is None:
        qmax = V
    if p == 1:
        if 1 <= V <= qmax:
            yield (V,)
        return
    for q in range(min(qmax, V - p + 1), 0, -1):
        if q * p < V:
            break
        for rest in partitions(V - q, p - 1, q):
            yield (q,) + rest


def feasible(m, Q):
    V = sum(Q)
    E = (V * V - sum(q * q for q in Q)) // 2
    # every vertex of the largest part needs its own edge if that part is
    # larger than all the others together
    cover = max((V + 1) // 2, Q[0] if Q[0] >= V - Q[0] else 0)
    return cover <= m <= E


@functools.lru_cache(maxsize=None)
def cost(m, need_or, basis):
    """Best (cost, plan) for (OR if need_or, THR_2) of m inputs."""
    if m == 1:
        return (0, ('one',))
    if m == 2:
        return (2 if need_or else 1, ('chain',))
    best = (3 * m - 4 if need_or else 3 * m - 5, ('chain',))
    for p in range(2, PMAX + 1):
        for V in range(p, 2 * m + 1):
            for Q in partitions(V, p, m - 1):
                if not feasible(m, Q):
                    continue
                c = 2 * m - V
                if p == 2:
                    c += cost(Q[0], need_or, basis)[0] + cost(Q[1], False, basis)[0] + 1
                    # OR of all inputs = z_1 (OR of part 1)
                else:
                    c += sum(cost(q, True, basis)[0] for q in Q)
                    c += sum(1 for q in Q if q >= 2) - 1  # OR of the nonzero w's
                    c += th3_cost(p, basis) + 1
                    if need_or:
                        c += p - 2  # OR of z_1..z_{p-1}
                if c < best[0]:
                    best = (c, ('multi', Q))
    return best


def or_all(c, lits):
    r = lits[0]
    for l in lits[1:]:
        r = c.OR(r, l)
    return r


def edges_for(m, Q):
    """m distinct edges between different parts covering all vertices."""
    parts = []
    v = 0
    for q in Q:
        parts.append(list(range(v, v + q)))
        v += q
    part_of = {x: k for k, P in enumerate(parts) for x in P}
    V = v
    edges = []
    used = set()
    uncovered = set(range(V))

    def add(a, b):
        e = (min(a, b), max(a, b))
        if e in used or part_of[a] == part_of[b]:
            return False
        used.add(e)
        edges.append(e)
        uncovered.discard(a)
        uncovered.discard(b)
        return True

    while uncovered:
        # vertex of the part with most uncovered vertices
        k = max(range(len(parts)), key=lambda k: sum(1 for x in parts[k] if x in uncovered))
        a = next(x for x in parts[k] if x in uncovered)
        others = [x for x in uncovered if part_of[x] != k]
        if others:
            b = max(others, key=lambda x: sum(1 for y in parts[part_of[x]] if y in uncovered))
        else:
            b = next(x for x in range(V) if part_of[x] != k and (min(a, x), max(a, x)) not in used)
        add(a, b)
    for a in range(V):
        for b in range(a + 1, V):
            if len(edges) >= m:
                break
            add(a, b)
    assert len(edges) >= m, (m, Q)
    return edges[:m], parts


def build(c, lits, need_or, basis):
    """Returns (or_lit or None, th2_lit)."""
    m = len(lits)
    _, plan = cost(m, need_or, basis)
    if plan[0] == 'one':
        return lits[0], 0
    if plan[0] == 'chain':
        s1 = c.OR(lits[0], lits[1])
        s2 = c.AND(lits[0], lits[1])
        for x in lits[2:]:
            s2 = c.OR(s2, c.AND(s1, x))
            s1 = c.OR(s1, x)
        return s1, s2
    Q = plan[1]
    edges, parts = edges_for(m, Q)
    inc = {}
    for x, (a, b) in zip(lits, edges):
        inc.setdefault(a, []).append(x)
        inc.setdefault(b, []).append(x)
    y = {v: or_all(c, inc[v]) for v in inc}
    p = len(Q)
    if p == 2:
        z1, w1 = build(c, [y[v] for v in parts[0]], need_or, basis)
        _, w2 = build(c, [y[v] for v in parts[1]], False, basis)
        return z1, c.OR(w1, w2)
    zs, ws = [], []
    for P in parts:
        z, w = build(c, [y[v] for v in P], True, basis)
        zs.append(z)
        ws.append(w)
    t3 = c.compose(TH3[p, basis], zs)[0] if p >= 3 else 0
    out = t3
    for w in ws:
        out = c.OR(out, w)
    return (or_all(c, zs[:-1]) if need_or else None), out


def main():
    for basis in ('b2', 'u2'):
        for n in range(3, NMAX + 1):
            co, plan = cost(n, False, basis)
            c = XAIG(n)
            _, t = build(c, c.inputs(), False, basis)
            c.outputs = [t]
            c = c.cleanup()
            print(basis, n, co, c.size(), plan, flush=True)
            src = 'multipartite construction (arXiv:2603.28954, Thm 6), plan %s' % (plan,)
            save(c, 'threshold2', basis, n, src)
            if basis == 'u2':
                save(c, 'threshold2', 'b2', n, src)


if __name__ == '__main__':
    main()
