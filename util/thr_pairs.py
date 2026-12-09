"""Threshold functions by pairing (the monotone 2 log2(k) n construction).

Pair the inputs: u_i = x_{2i-1} OR x_{2i}, a_i = x_{2i-1} AND x_{2i} (an odd
input goes to u).  Then s(x) = s(u) + s(a) and a_i <= u_i, so s(u) >= s(a) and

    T_j(x) = OR_{b=0}^{ceil(j/2)-1} [T_b(a) AND T_{j-b}(u)]  OR  T_{ceil(j/2)}(a)

(T_b = [s >= b], T_0 = 1): if s(a) >= j/2 then s(u) >= s(a) >= j - s(a).  For
THR_4 this needs T_1..T_4 of u and T_1, T_2 of a, which gives 4n + o(n) gates
(Sergeev 2020, monotone circuits).  A dynamic program over (set of
thresholds, n) mixes this with other decompositions and with the best stored
single-output circuits:
  * pairing as above;
  * an arbitrary split into two parts, T_j = OR_b T_b(A) AND T_{j-b}(B);
  * for T_1, T_2 only: a p x q grid (row ORs and column ORs; T_2 holds iff
    two rows or two columns are hit, Sergeev's 2n + O(sqrt n));
  * the best stored circuit for a single threshold (OR chain for T_1).

Usage: python thr_pairs.py [basis ...]   (default u2 b2)
"""

import functools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from store import best_circuit, save  # noqa: E402

NMAX = 63
BASIS = 'u2'


def ckt_size(c):
    return c.size()


@functools.lru_cache(maxsize=None)
def db_single(j, n):
    """Best stored circuit for T_j on n inputs (u2 or b2)."""
    if j == 1:
        c = XAIG(n)
        xs = c.inputs()
        o = xs[0]
        for x in xs[1:]:
            o = c.OR(o, x)
        c.outputs = [o]
        return c
    f = {2: 'threshold2', 3: 'threshold3', 4: 'threshold4'}[j]
    c = best_circuit(f, BASIS, n)
    if c is None:
        return None
    if BASIS == 'u2' and not c.is_aig():
        return None
    return c


def trivial(j, n):
    """Constant / trivial cases: returns a builder or None."""
    return j == 0 or j > n or n == 1


def emit(c, xs, S, plan):
    """Build the outputs T_j (j in S) on input literals xs into c following
    plan; returns dict j -> literal."""
    n = len(xs)
    out = {}
    rest = []
    for j in S:
        if j == 0:
            out[j] = 1
        elif j > n:
            out[j] = 0
        elif n == 1:
            out[j] = xs[0]
        elif j == n:
            o = xs[0]
            for x in xs[1:]:
                o = c.AND(o, x)
            out[j] = o
        else:
            rest.append(j)
    if not rest:
        return out
    S = tuple(rest)
    kind = plan[0]
    if kind == 'db':
        res = {}
        for j in S:
            d = db_single(j, n)
            res[j] = c.compose(d, xs)[0]
        out.update(res)
    elif kind == 'pair':
        h = n // 2
        us = [c.OR(xs[2 * i], xs[2 * i + 1]) for i in range(h)]
        as_ = [c.AND(xs[2 * i], xs[2 * i + 1]) for i in range(h)]
        if n % 2:
            us.append(xs[-1])
        Su, Sa = pair_needs(S)
        tu = emit(c, us, Su, best(Su, len(us))[1])
        ta = emit(c, as_, Sa, best(Sa, len(as_))[1])
        tu[0] = ta[0] = 1
        for j in S:
            t = (j + 1) // 2
            o = ta.get(t, 0) if t <= h else 0
            for b in range(t):
                o = c.OR(o, c.AND(ta[b], tu[j - b]))
            out[j] = o
    elif kind == 'carry':
        fa, ha = db_sum(3), db_sum(2)
        par = xs[0]
        cs = []
        i = 1
        while i < n:
            if i + 1 < n:
                par, cy = c.compose(fa, [par, xs[i], xs[i + 1]])[:2]
                i += 2
            else:
                par, cy = c.compose(ha, [par, xs[i]])[:2]
                i += 1
            cs.append(cy)
        Sc = carry_needs(S)
        tc = emit(c, cs, Sc, best(Sc, len(cs))[1])
        tc[0] = 1
        for j in S:
            h = j // 2
            g = lambda t: tc.get(t, 0) if t <= len(cs) else 0
            if j % 2 == 0:
                out[j] = g(h)
            else:
                out[j] = c.OR(g(h + 1), c.AND(par, g(h)))
    elif kind == 'split':
        p = plan[1]
        A, B = xs[:p], xs[p:]
        k = max(S)
        SA = tuple(range(1, min(k, len(A)) + 1))
        SB = tuple(range(1, min(k, len(B)) + 1))
        ta = emit(c, A, SA, best(SA, len(A))[1])
        tb = emit(c, B, SB, best(SB, len(B))[1])
        for j in S:
            o = 0
            for b in range(0, j + 1):
                x = ta.get(b, 0) if b <= len(A) else 0
                y = tb.get(j - b, 0) if j - b <= len(B) else 0
                if b == 0:
                    x = 1
                if j - b == 0:
                    y = 1
                o = c.OR(o, c.AND(x, y))
            out[j] = o
    elif kind == 'grid':
        p = plan[1]  # number of rows; row r holds xs[r::p]
        rows = [xs[r::p] for r in range(p)]
        q = len(rows[0])
        cols = [[xs[i] for i in range(len(xs)) if (i // p) == col] for col in range(q)]

        def orall(ls):
            o = ls[0]
            for x in ls[1:]:
                o = c.OR(o, x)
            return o
        R = [orall(r) for r in rows]
        need = (1, 2) if 2 in S else (1,)
        tr = emit(c, R, need, best(need, p)[1])
        res = {1: tr[1]}
        if 2 in S:
            C = [orall(cl) for cl in cols]
            tcol = emit(c, C, (2,), best((2,), q)[1])
            res[2] = c.OR(tr[2], tcol[2])
        for j in S:
            out[j] = res[j]
    return out


@functools.lru_cache(maxsize=None)
def db_sum(n):
    return best_circuit('sum', BASIS, n)


def carry_needs(S):
    r = set()
    for j in S:
        r.add(j // 2)
        if j % 2:
            r.add(j // 2 + 1)
    r.discard(0)
    return tuple(sorted(r))


def pair_needs(S):
    Su, Sa = set(), set()
    for j in S:
        t = (j + 1) // 2
        Sa.add(t)
        for b in range(t):
            Su.add(j - b)
            Sa.add(b)
    Su.discard(0)
    Sa.discard(0)
    return tuple(sorted(Su)), tuple(sorted(Sa))


def build(S, n, plan):
    c = XAIG(n)
    out = emit(c, c.inputs(), S, plan)
    c.outputs = [out[j] for j in S]
    return c.cleanup()


@functools.lru_cache(maxsize=None)
def best(S, n):
    """(size, plan) of the best circuit for outputs T_j, j in S, on n inputs."""
    S = tuple(j for j in S if 0 < j < n and n > 1)
    if not S:
        return (0, ('none',))
    plans = []
    if all(db_single(j, n) is not None for j in S):
        plans.append(('db',))
    if n >= 3:
        plans.append(('pair',))
        plans.append(('carry',))
    if len(S) > 1 or True:
        for p in range(1, n // 2 + 1):
            plans.append(('split', p))
    if set(S) <= {1, 2} and n >= 4:
        for p in range(2, n // 2 + 1):
            plans.append(('grid', p))
    bestv = None
    for pl in plans:
        try:
            sz = build(S, n, pl).size()
        except RecursionError:
            continue
        if bestv is None or sz < bestv[0]:
            bestv = (sz, pl)
    return bestv


def main():
    global BASIS
    bases = sys.argv[1:] or ['u2', 'b2']
    sys.setrecursionlimit(10000)
    for basis in bases:
        BASIS = basis
        db_single.cache_clear()
        db_sum.cache_clear()
        best.cache_clear()
        for n in range(4, NMAX + 1):
            for j, f in ((2, 'threshold2'), (3, 'threshold3'), (4, 'threshold4')):
                if j >= n:
                    continue
                sz, plan = best((j,), n)
                c = build((j,), n, plan)
                cur = best_circuit(f, basis, n)
                cs = cur.size() if cur else None
                if cs is None or c.size() < cs:
                    print(basis, f, n, c.size(), 'db', cs, plan, flush=True)
                    if not os.environ.get('DRY'): save(c, f, basis, n, 'thr_pairs.py: pairing u=x|y, a=x&y (Sergeev 2020) + DP, plan %s' % (plan,))


if __name__ == '__main__':
    main()
