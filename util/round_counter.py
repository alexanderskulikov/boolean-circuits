"""Synthesis of small thresholds and exact-weight predicates.

The generator uses an MDFA column and edge incidences for THR4/EXACT3
over B2. It also searches partial matchings for these predicates over U2
and for THR3/EXACT2 over either basis, using stored circuits as terminals.

An MDFA carry token (p, x) represents p + 2 * (x AND NOT p).
An ordinary carry is the special case (p, 0).  Hence two units of carry
are present iff some token is worth two or at least two p's are true.
Exactly one unit requires exactly one true p and no token worth two.

For EXACT3, leave the last raw input out of the column.  It must differ
from the low parity of the column, so there is no further carry to count.
For THR4 we discard the low parity completely.

The p's can be placed at distinct cells of any grid.  Two occupied cells
differ in a row or column.  For EXACT1 it suffices to have exactly one
occupied row and at most one occupied column.  Both predicates cost at
most 3m-5 gates on m >= 2 bits over B2 before grid decomposition.

An all-n bound follows by using the existing joint multipartite decoder
instead of the grid (build(..., multipartite=True)).  Write N = n for
THR4 and N = n-1 for EXACT3. With k = floor((N-1)/4) the first column
has k MDFAs, costing at most 10k gates including token preparation, and
at most one ordinary full adder and one half adder. The k vetoes and the final
test cost at most 2k + O(1).  There are m = k + O(1) carry parities.
The OR and THR2 of these m bits suffice for either test.  Their cost
from uniform_multipartite.md is at most

    2m + sqrt(2m) + 3 * 2^(-1/3) m^(1/3) + O(m^(5/18)).

Substituting k = n/4 + O(1) gives both functions B2 circuits of size

    3.5n + sqrt(n/2) + (3/2) n^(1/3) + O(n^(5/18)).
"""

from functools import lru_cache, reduce
from itertools import combinations

from mdfa_bounds import mdfa, stockmeyer
from xaig import XAIG


@lru_cache(maxsize=None)
def grid_plans(m):
    """Cost and width of possible grids. Width zero denotes a chain."""
    plans = [(max(0, 3 * m - 5), 0)]
    for cols in range(2, m):
        rows = (m + cols - 1) // cols
        cost = (2 * m - rows - cols + grid_plans(rows)[0][0]
                + grid_plans(cols)[0][0] + 1)
        plans.append((cost, cols))
    return tuple(sorted(plans))


def _chain(c, xs, exact, rng):
    if len(xs) < 2:
        return xs[0] if xs and exact else 0
    flags = []
    todo = list(xs)
    while len(todo) > (3 if exact else 2):
        a = todo.pop()
        b = todo.pop()
        flags.append(c.AND(a, b))
        # If both are true the collision has already been recorded.
        hit = (c.OR if rng is None or rng.randrange(2) else c.XOR)(a, b)
        if rng is None:
            todo.append(hit)
        else:
            todo.insert(rng.randrange(len(todo) + 1), hit)
    a, b = todo[:2]
    if exact:
        hit = c.XOR(a, b)
        if len(todo) == 3:
            # Mask the third bit on 11 before computing parity.
            hit = c.XOR(hit, c.AND(todo[2], c.AND(a, b) ^ 1))
        return c.AND(hit, reduce(c.OR, flags, 0) ^ 1)
    return reduce(c.OR, flags, c.AND(a, b))


def _five_parts(c, xs, exact):
    """K5 or K6 minus one or two edges, using the 9-gate 5-bit cores.

    One active edge hits exactly two vertices. Two distinct edges hit at
    least three vertices. In the K6 case we merge the final two nonadjacent
    vertices and explicitly veto both being hit.
    """
    m = 5 if len(xs) == 10 else 6
    incidence = [[] for _ in range(m)]
    edges = [(i, j) for i in range(m) for j in range(i + 1, m)]
    for (i, j), x in zip(edges, xs):
        incidence[i].append(x)
        incidence[j].append(x)
    hits = [reduce(c.OR, row) for row in incidence]
    veto = 0
    if m == 6:
        u, v = hits.pop(), hits.pop()
        veto = c.AND(u, v)
        hits.append(c.OR(u, v))
    a, b, d, e, h = hits
    ab = c.XOR(a, b)
    same = c.OR(ab, c.XOR(b, d)) ^ 1
    p = c.XOR(ab, d)
    if exact:
        s = c.XOR(same, c.AND(e, p ^ 1))
        parity = c.XOR(c.XOR(e, p), h)
        return c.OR(c.OR(s, parity), veto) ^ 1
    t = c.OR(c.XOR(e, p), c.XOR(e, h)) ^ 1
    return c.OR(c.XOR(p, c.OR(same, t) ^ 1), veto)


def _grid(c, xs, exact, rng):
    if not exact and len(xs) == 15:
        from round_two import emit
        return emit(c, xs, 'b2', rng)
    if len(xs) in (10, 13, 14):
        return _five_parts(c, xs, exact)
    plans = grid_plans(len(xs))
    if rng is None:
        _, width = plans[0]
    else:
        _, width = rng.choice([plan for plan in plans if plan[0] == plans[0][0]])
    if not width:
        return _chain(c, xs, exact, rng)
    rows = [reduce(c.OR, xs[i:i + width]) for i in range(0, len(xs), width)]
    cols = [reduce(c.OR, xs[i::width]) for i in range(width)]
    if rng is not None and rng.randrange(2):
        rows, cols = cols, rows
    r = _grid(c, rows, exact, rng)
    s = _grid(c, cols, False, rng)
    return c.AND(r, s ^ 1) if exact else c.OR(r, s)


def _column(c, xs, rng):
    """Return parity, token parities and flags identifying double carries."""
    bits = list(xs)
    ps, doubles = [], []

    def pair(a, b):
        return c.XOR(a, b), a

    # Open an even column with a half adder.  For 4k bits this replaces
    # one 8-gate zero-start MDFA by the half adder and a final full adder
    # (2 + 5 gates).  This also drops one double-carry test and adds one
    # ordinary bit to the graph, saving a gate when its marginal cost is 2.
    if len(bits) % 2 == 0:
        z, carry = stockmeyer(c, 0, pair(bits.pop(), bits.pop()))
        ps.append(carry)
        bits.append(z)
    while len(bits) >= 5:
        # Keep each intermediate supported on one interval of inputs.
        # Nonlocal interleaving can be expensive in the BDD verifier.
        i = len(bits) - 5 if rng is None else rng.randrange(len(bits) - 4)
        a, b, d, e, z = bits[i:i + 5]
        z, (p, x) = mdfa(c, z, pair(a, b), pair(d, e))
        ps.append(p)
        doubles.append(c.AND(x, p ^ 1))
        bits[i:i + 5] = [z]
    if len(bits) == 3:
        z, carry = stockmeyer(c, bits[2], pair(bits[0], bits[1]))
        ps.append(carry)
    else:
        z = bits[0]
    return z, ps, doubles


def multipartite_bound(f, n):
    """Integer gate bound for build(f, n, multipartite=True)."""
    from uniform_multipartite import joint_bound
    if f not in ('threshold4', 'exact3') or n < 3:
        raise ValueError((f, n))
    exact = f == 'exact3'
    count = n - exact
    k = (count - 1) // 4
    half = int(count % 2 == 0)
    full = int(count % 4 in (0, 3))
    decoder = joint_bound(k + half + full)[0]
    return 12 * k + 2 * half + 5 * full + decoder + 3 * exact


def build(f, n, rng=None, *, multipartite=False):
    """Build one deterministic circuit or a randomized variant of equal cost."""
    if f not in ('threshold4', 'exact3') or n < 3:
        raise ValueError((f, n))
    exact = f == 'exact3'
    c = XAIG(n)
    bits = c.inputs()
    if exact:
        last = bits.pop()
    z, ps, doubles = _column(c, bits, rng)
    if rng is not None:
        rng.shuffle(ps)
        rng.shuffle(doubles)
    if multipartite:
        from uniform_multipartite import joint_multipartite
        one, two = joint_multipartite(c, ps)
        test = c.AND(one, two ^ 1) if exact else two
    else:
        test = _grid(c, ps, exact, rng)
    if exact:
        test = c.AND(test, c.XOR(z, last))
        out = c.AND(test, reduce(c.OR, doubles, 0) ^ 1)
    else:
        out = reduce(c.OR, doubles, test)
    c.outputs = [out]
    return c.cleanup()


@lru_cache(maxsize=None)
def _stored(f, b, n):
    from store import best_circuit
    for _ in range(3):
        try:
            c = best_circuit(f, b, n)
            if c is not None:
                return c
        except FileNotFoundError:
            # Another worker may be replacing this file.
            continue
    return None


@lru_cache(maxsize=None)
def _auxiliary(m, basis='u2'):
    """Get a circuit for THR2 and, only when THR2 is false, OR.

    On the zero input and all m unit vectors, normalize each wire to zero
    on the first input.  Two wires covering the unit vectors give a valid
    first output using one extra OR gate.  Their values on larger weights
    are irrelevant since the second output vetoes those assignments.
    """
    c = _stored('threshold2', basis, m)
    if c is None:
        return None
    c = c.cleanup()
    mask = (1 << (m + 1)) - 1
    words = [0] + [1 << i for i in range(1, m + 1)]

    def word(lit):
        return words[lit >> 1] ^ (mask if lit & 1 else 0)

    for kind, a, b in c.nodes[m + 1:]:
        words.append(word(a) & word(b) if kind == 'AND' else word(a) ^ word(b))
    literals = {w ^ (mask if w & 1 else 0): 2 * i + (w & 1)
                for i, w in enumerate(words)}
    goal = mask ^ 1
    if goal in literals:
        one = literals[goal]
    else:
        for a, b in combinations(literals, 2):
            if a | b == goal:
                one = c.OR(literals[a], literals[b])
                break
        else:
            one = reduce(c.OR, c.inputs())
    c.outputs = [one, c.outputs[0]]
    return c.cleanup()


def _exact3_tail(c, z, a, b, d, e, p):
    """Test z+a+b+d+e+2p=3 in 12 gates, adapted from the stored B2 EXACT3_13.

    Force odd total weight. With d!=e the triple has weight 0 or 2,
    so unanimity must agree with p. With d=e the triple has weight
    1 or 3, so exactly one of unanimity, p and d must be set.
    """
    ab, de = c.XOR(a, b), c.XOR(d, e)
    odd = c.XOR(z, c.XOR(ab, de))
    same = c.OR(ab, c.XOR(a, z)) ^ 1
    flip = c.AND(de ^ 1, c.OR(d ^ 1, c.AND(same, p)))
    return c.AND(odd, c.XOR(c.XOR(same, p), flip) ^ 1)


def _threshold4_tail(c, a, b, d, e, p):
    """Test a+b+d+e+2p >= 4 in nine gates.

    With d != e the result is p AND (a OR b). With d = e, this
    result must change to e precisely when p differs from a AND b.
    """
    initial = c.AND(p, c.OR(a, b))
    switch = c.XOR(p, c.AND(a, b))
    change = c.AND(c.XOR(d, e) ^ 1, c.XOR(e, initial))
    return c.XOR(initial, c.AND(switch, change))


def _with_tail(f, n, rng):
    """Pass the low parity, up to four fresh inputs and a carry to the tail."""
    c = XAIG(n)
    xs = c.inputs()
    exact = f == 'exact3'
    fresh = 4 if exact else 3
    z, ps, doubles = _column(c, xs[:-fresh], rng)
    if rng is not None:
        rng.shuffle(ps)
    aux = min((_auxiliary(len(ps), b) for b in ('b2', 'u2')), key=lambda a: a.size())
    one, two = c.compose(aux, ps)
    veto = reduce(c.OR, doubles, two)
    if exact:
        hit = _exact3_tail(c, z, *xs[-4:], one)
        c.outputs = [c.AND(hit, veto ^ 1)]
    else:
        if rng is not None and rng.randrange(2):
            # The monotone MAJ terminal computes the same threshold.
            from round_odd import weighted_five
            hit = weighted_five(c, [z] + xs[-3:], one)
        else:
            hit = _threshold4_tail(c, z, *xs[-3:], one)
        c.outputs = [c.OR(hit, veto)]
    return c.cleanup()


@lru_cache(maxsize=None)
def _matchings(f, b, n):
    """Best smaller terminal or compressed suffix for each matching size."""
    opts = []
    for m in range(2, n // 2 + 1):
        remaining = n - m + 1
        if f in ('exact3', 'threshold4'):
            aux = _auxiliary(m)
            if aux is None:
                continue
            extra = 2 * m + aux.size() + 1
        else:
            extra = 3 * m - 1
        terminal = _stored(f, b, remaining)
        if terminal is not None:
            opts.append((extra + terminal.size(), (m,)))
        suffix = _matchings(f, b, remaining)
        if suffix:
            cost, plan = suffix[0]
            opts.append((extra + cost, (m,) + plan))
    return tuple(sorted(opts))


def _partial(f, b, n, plan, rng):
    """Fold partial matchings into a smaller instance of the same function.

    Replace m disjoint pairs by their ORs and one bit indicating if a pair
    had two ones. This preserves weight provided at most one pair was full.
    Two full pairs force weight at least four, which settles THR4/EXACT3
    through a veto. For THR3/EXACT2 we need no veto since even the reduced
    list still has at least three ones. Each new matching can use the
    previous indicator as an ordinary bit.
    """
    c = XAIG(n)
    xs = c.inputs()
    vetoes = []
    for m in plan:
        start = 0 if rng is None else rng.randrange(len(xs) - 2 * m + 1)
        pairs = list(zip(xs[start:start + 2 * m:2], xs[start + 1:start + 2 * m:2]))
        xs[start:start + 2 * m] = [c.OR(a, b) for a, b in pairs]
        collisions = [c.AND(a, b) for a, b in pairs]
        if f in ('exact3', 'threshold4'):
            one, two = c.compose(_auxiliary(m), collisions)
            vetoes.append(two)
        else:
            one = reduce(c.OR, collisions)
        xs.insert(len(xs) if rng is None else rng.randrange(len(xs) + 1), one)
    if rng is not None:
        rng.shuffle(vetoes)
    [hit] = c.compose(_stored(f, b, len(xs)), xs)
    veto = reduce(c.OR, vetoes, 0)
    c.outputs = [c.AND(hit, veto ^ 1) if f == 'exact3' else c.OR(hit, veto)]
    return c.cleanup()


def candidates(f, b, n, rng):
    """Yield a deterministic seed and a variant with a different tree or matching."""
    if f not in ('threshold4', 'exact3', 'threshold3', 'exact2') or n < 4:
        return
    if b == 'b2' and f in ('threshold4', 'exact3'):
        yield build(f, n), 'MDFA carry graph'
        yield build(f, n, rng), 'MDFA carry graph, randomized tree'
        if 12 <= n <= 63 and n % 4 == int(f == 'exact3'):
            name = '12-gate weighted EXACT3' if f == 'exact3' else '9-gate weighted THR4'
            yield _with_tail(f, n, None), 'MDFA with ' + name
            yield _with_tail(f, n, rng), 'MDFA with ' + name + ', varied'
    elif n <= 63 and (options := _matchings(f, b, n)):
        best, plan = options[0]
        yield _partial(f, b, n, plan, None), 'partial matchings %s' % (plan,)
        _, plan = rng.choice([v for v in options if v[0] <= best + 1])
        yield _partial(f, b, n, plan, rng), 'partial matchings %s, varied' % (plan,)
