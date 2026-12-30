"""THR2 via multipartite graphs with a decoder defined only on reachable inputs.

The graph construction follows Krapivin, Przybocki and Subercaseaux
(arXiv:2603.28954, Theorem 6), as in th2_multipartite.py. Here the
last gate network need only agree with THR3 on the reachable weights.

Each input occupies a distinct edge of a complete multipartite graph.
The OR of the inputs incident to a vertex indicates whether it was hit.
If any part has two hit vertices, two distinct inputs must have been set.
Otherwise the part indicators count precisely the hit vertices. Their
weight is zero or at least two, so the final decoder may give an arbitrary
answer on every singleton. A single set input hits two parts. Two or more
set inputs hit at least three vertices since the graph is simple.

For six parts the B2 decoder uses just 12 gates. In each of two triples,
compute P = parity and Q = not all equal, in four gates. Let D = Q1 AND Q2.
The output is (P1 XOR D) OR (P2 XOR D). When D = 1, each triple has
weight one or two, so the output is false precisely for 1+1. When D = 0
at least one weight is zero or three. Odd parity of either triple then
suffices, since total weight one cannot occur. This saves one gate over
using the full THR3 of six signals in the same graph.

With v vertices in six balanced parts, the construction gives
2n-v + 3(v-6) + 12 = 2n+2v-6 gates. At v = 6, 7, 8, 9 it handles
n = 15, 20, 26, 33 respectively. One more input can be folded into
the graph by replacing a pair by its OR and vetoing their AND.
"""

from functools import lru_cache, reduce
from itertools import combinations

from xaig import XAIG


def _triple(c, a, b, d):
    ab = c.XOR(a, b)
    return c.XOR(ab, d), c.OR(ab, c.XOR(b, d))


def _decoder(c, xs, basis, variant=False):
    """Test weight >= 3, with weight one unspecified."""
    if len(xs) == 3:
        return reduce(c.AND, xs)
    if len(xs) == 6 and not variant:
        p, q = _triple(c, *xs[:3])
        r, s = _triple(c, *xs[3:])
        d = c.AND(q, s)
        return c.OR(c.XOR(p, d), c.XOR(r, d))
    a, b, d, e, h = xs[:5]
    if basis == 'u2':
        # Among the first four bits the weight is >=2 iff t or u holds
        # and >=3 iff both hold. The fifth bit breaks ties.
        t = c.AND(c.OR(a, b), c.OR(d, e))
        u = c.OR(c.AND(a, b), c.AND(d, e))
        return c.OR(c.AND(t, u), c.AND(h, c.OR(t, u)))
    p, q = _triple(c, a, b, d)
    eh = c.XOR(e, h)
    s = c.OR(eh, c.XOR(e, p))
    five = c.XOR(p, c.AND(q, s))
    if len(xs) == 5:
        return five
    # Alternative six-part decoder. If the sixth part is hit and the
    # first five have weight below three, they have weight one or two.
    parity = c.XOR(p, eh)
    return c.OR(five, c.AND(xs[5], parity ^ 1))


def _parts(p, v):
    return tuple(i % p for i in range(v))


def _edges(parts):
    return [(i, j) for i, j in combinations(range(len(parts)), 2)
            if parts[i] != parts[j]]


def _merge(c, xs):
    """Return whether a part is hit and whether at least two vertices are hit."""
    hit, two = xs[0], 0
    for x in xs[1:]:
        two = c.OR(two, c.AND(hit, x))
        hit = c.OR(hit, x)
    return hit, two


@lru_cache(maxsize=None)
def _plans(basis, n):
    """Compare graph sizes and folding one more input into a smaller graph."""
    options = [(3 * n - 5, n, 0, 0)]
    decoders = [(2, 0), (3, 2), (5, 10 if basis == 'u2' else 9)]
    if basis == 'b2':
        decoders.append((6, 12))
    for p, decoder_cost in decoders:
        v = p
        while len(_edges(_parts(p, v))) < n:
            v += 1
        if v <= 2 * n:
            # 2n-v incidence ORs. Expanding one part by one vertex costs
            # three additional gates including the veto combined at the end.
            cost = 2 * n - v + 3 * (v - p) + decoder_cost
            if p == 2:
                # Only row and column collisions matter in a grid. The
                # final OR of each part and one output gate disappear.
                if v < 4:
                    continue
                cost -= 3
            options.append((cost, n, p, v))
    if n > 2:
        cost, smaller, p, v = _plans(basis, n - 1)[0]
        options.append((cost + 3, smaller, p, v))
    return tuple(sorted(options))


def emit(c, xs, basis='b2', rng=None):
    """Make a THR2 literal on existing wires using the lowest-cost plan."""
    if basis not in ('u2', 'b2'):
        raise ValueError(basis)
    if len(xs) < 2:
        return 0
    return _emit(c, list(xs), basis, _plans(basis, len(xs))[0], rng)


def _emit(c, xs, basis, plan, rng):
    _, m, p, v = plan
    vetoes = []
    while len(xs) > m:
        i = len(xs) - 2 if rng is None else rng.randrange(len(xs) - 1)
        a, b = xs[i:i + 2]
        vetoes.append(c.AND(a, b))
        xs[i:i + 2] = [c.OR(a, b)]
    if not p:
        _, hit = _merge(c, xs)
    else:
        parts = _parts(p, v)
        edges = _edges(parts)
        if rng is not None:
            rng.shuffle(edges)
        incident = [[] for _ in range(v)]
        for x, (i, j) in zip(xs, edges):
            incident[i].append(x)
            incident[j].append(x)
        by_part = [[] for _ in range(p)]
        for i, bits in enumerate(incident):
            by_part[parts[i]].append(reduce(c.OR, bits, 0))
        labels = []
        for row in by_part:
            one, two = _merge(c, row)
            labels.append(one)
            vetoes.append(two)
        if rng is not None:
            rng.shuffle(labels)
        hit = 0 if p == 2 else _decoder(c, labels, basis, variant=rng is not None)
    return reduce(c.OR, vetoes, hit)


def candidates(f, b, n, rng):
    """Return the deterministic best plan and a random plan near its cost."""
    if f != 'threshold2' or b not in ('u2', 'b2') or not 2 <= n <= 63:
        return
    plans = _plans(b, n)
    alternatives = [x for x in plans if x[0] <= plans[0][0] + 1]
    for plan, source in ((plans[0], None), (rng.choice(alternatives), rng)):
        _, m, p, v = plan
        c = XAIG(n)
        c.outputs = [_emit(c, c.inputs(), b, plan, source)]
        label = ('THR2 incidence graph m=%d parts=%d vertices=%d' % (m, p, v)
                 if p else 'THR2 pair chain')
        yield c.cleanup(), label
