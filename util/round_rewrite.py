"""Resubstitution of *pairs* of internal signals using output don't cares.

For two pivots r, s simulate all four forced values 00, 01, 10, 11.
Keep a bitset for each pair indicating which input patterns it serves. An
expression for r is viable if its projection covers every pattern. With
that choice fixed, s becomes a single incompletely specified function.
This allows changes that would be incorrect at either pivot in isolation.

We try to delete a gate by redesigning its two consumers together. A second
source of opportunities is to move logic between a gate and a consumer.
Divisors include nearby gates outside the two cones. A joint SAT miter
certifies each move and supplies counterexamples for later simulations.
A second walk synthesizes connected windows of up to eight gates by SAT.

The separate collision_candidates generator redesigns the upper part of
U2 THR4/EXACT3 circuits by assigning collision signals to antichains.
"""

from functools import lru_cache, reduce
from itertools import combinations, islice, product
from time import monotonic

from pysat.solvers import Solver

from xaig import XAIG, AND, XOR


def _simulate(c, cols, mask, forced=None):
    vals = list(cols)
    for i in range(c.n + 1, len(c.nodes)):
        if forced and i in forced:
            vals.append(forced[i])
            continue
        op, a, b = c.nodes[i]
        x, y = vals[a >> 1], vals[b >> 1]
        if a & 1:
            x ^= mask
        if b & 1:
            y ^= mask
        vals.append(x & y if op == AND else x ^ y)
    return vals


def _sample(c, rng):
    n = c.n
    if n <= 11:
        m = 1 << n
        mask = (1 << m) - 1
        return [0] + [mask // ((1 << (1 << i)) + 1) << (1 << i)
                      for i in range(n)], mask
    # In a symmetric specification the relevant Hamming weights can be
    # identified on a single chain. Sample both sides of each transition.
    mask = (1 << (n + 1)) - 1
    cols = [0] + [mask ^ ((1 << i) - 1) for i in range(1, n + 1)]
    vals = _simulate(c, cols, mask)
    changes = 0
    for o in c.outputs:
        word = vals[o >> 1]
        changes |= word ^ (word >> 1)
    weights = [j for i in range(n) if (changes >> i) & 1 for j in (i, i + 1)]
    if not weights:
        weights = list(range(n + 1))
    # A new bit position is one test. Keep all singletons and their duals.
    full = (1 << n) - 1
    rows = [0, full] + [r for i in range(n) for r in (1 << i, full ^ (1 << i))]
    for j in range(1800):
        k = rng.choice(weights) if j % 4 else rng.randrange(n + 1)
        if k <= n // 2:
            rows.append(sum(1 << i for i in rng.sample(range(n), k)))
        else:
            rows.append(full ^ sum(1 << i for i in rng.sample(range(n), n - k)))
    rows = list(dict.fromkeys(rows))
    return _columns(n, rows), (1 << len(rows)) - 1


def _columns(n, rows):
    return [0] + [sum(((r >> i) & 1) << j for j, r in enumerate(rows)) for i in range(n)]


def _failures(c, vals, mask, pair):
    """For each forced state, input patterns on which it is forbidden."""
    bad = []
    for i in range(1 << len(pair)):
        forced = {v: mask if (i >> j) & 1 else 0 for j, v in enumerate(reversed(pair))}
        test = _simulate(c, vals[:c.n + 1], mask, forced)
        diff = 0
        for o in c.outputs:
            diff |= test[o >> 1] ^ vals[o >> 1]
        bad.append(diff)
    return bad


def _topology(c, include_inputs):
    fan = [set() for _ in c.nodes]
    nbr = [set() for _ in c.nodes]
    gates = list(range(c.n + 1, len(c.nodes)))
    for v in gates:
        _, a, b = c.nodes[v]
        for x in (a >> 1, b >> 1):
            fan[x].add(v)
            if include_inputs or x > c.n:
                nbr[x].add(v)
                nbr[v].add(x)
    for o in c.outputs:
        fan[o >> 1].add(-1)
    return gates, fan, nbr


def _fanout(pivots, fan):
    affected = set(pivots)
    stack = list(pivots)
    while stack:
        for w in fan[stack.pop()]:
            if w >= 0 and w not in affected:
                affected.add(w)
                stack.append(w)
    return affected


def _windows(c, rng):
    gates, fan, nbr = _topology(c, True)
    seen = set()
    windows = []
    for v in gates:
        windows.append((v,))
        live = fan[v] - {-1}
        if len(live) == 2:
            windows.append(tuple(live))
        for w in live:
            windows.append((v, w))
        if len(live) > 2:
            windows.append(tuple(rng.sample(sorted(live), 2)))
    rng.shuffle(windows)
    for pivots in windows:
        key = tuple(sorted(pivots))
        if key in seen:
            continue
        seen.add(key)
        affected = _fanout(pivots, fan)
        # Repeatedly dereference the pivots' fanins. Everything in 'dead'
        # goes away if all replacement expressions use external divisors.
        dead = set(pivots)
        stack = list(pivots)
        while stack:
            v = stack.pop()
            for l in c.nodes[v][1:]:
                x = l >> 1
                if x > c.n and x not in dead and fan[x] <= dead:
                    dead.add(x)
                    stack.append(x)
        banned = dead | affected
        divs = []
        seen_local = set(pivots)
        fringe = set(pivots)
        while fringe and len(divs) < 30:
            fringe = set.union(*(nbr[x] for x in fringe)) - seen_local
            seen_local.update(fringe)
            xs = sorted(fringe - banned)
            rng.shuffle(xs)
            divs.extend(xs)
        if len(divs) < 30:
            avail = sorted(set(range(1, len(c.nodes))) - banned - seen_local)
            divs.extend(rng.sample(avail, min(len(avail), 30 - len(divs))))
        # For a large cone prefer the frontier plus a few of its internals.
        if len(dead) > len(pivots) and rng.randrange(2):
            within = sorted(dead - affected)
            rng.shuffle(within)
            divs = within[:12] + divs
        yield pivots, affected, len(dead), divs[:32]


# Expressions are XAIG literals or tuples (op, x, y, complement).
def _invert(e):
    if isinstance(e, int):
        return e ^ 1
    op, x, y, p = e
    return (op, x, y, p ^ 1)


def _choices(divs, on, off, mask, xor, cost):
    """Generate expressions costing exactly zero or one satisfying a partial spec."""
    if cost == 0:
        if not on:
            yield 0, 0
        if not off:
            yield 1, mask
        for e, v in divs:
            if not (v & off or ~v & on):
                yield e, v
            if not (v & on or ~v & off):
                yield _invert(e), v ^ mask
        return
    for invert, ones, zeros in [(0, on, off), (1, off, on)]:
        possible = []
        for e, v in divs:
            if not ~v & ones:
                possible.append((e, v))
            if not v & ones:
                possible.append((_invert(e), v ^ mask))
        for (x, a), (y, b) in combinations(possible, 2):
            word = a & b
            if word & zeros or word == a or word == b or not word:
                continue
            yield (AND, x, y, invert), word ^ (mask if invert else 0)
    if xor:
        care = on | off
        idx = {}
        for e, v in divs:
            key = v & care
            for inv, target in ((0, on), (1, off)):
                for x, u in idx.get(key ^ target, ()):
                    yield (XOR, x, e, inv), u ^ v ^ (mask if inv else 0)
            idx.setdefault(key, []).append((e, v))


def _solutions(divs, bad, mask, xor, budget):
    if len(bad) == 2:
        for cost in range(min(1, budget) + 1):
            for e, v in _choices(divs, *bad, mask, xor, cost):
                yield (e,)
        if budget >= 2:
            # One intermediate followed by a gate with a single divisor.
            for op in (AND, XOR) if xor else (AND,):
                for a, va in divs:
                    for inv, on, off in ((0, *bad), (1, *reversed(bad))):
                        if op == AND:
                            for x, vx in ((a, va), (_invert(a), va ^ mask)):
                                if on & ~vx:
                                    continue
                                for y, _ in _choices(divs, on, off & vx, mask, xor, 1):
                                    yield ((AND, x, y, inv),)
                        else:
                            care = on | off
                            goal = on ^ (va & care)
                            for y, _ in _choices(divs, goal, goal ^ care, mask, xor, 1):
                                yield ((XOR, a, y, inv),)
        return
    b00, b01, b10, b11 = bad
    need_one, need_zero = b00 & b01, b10 & b11
    for cost in range(min(1, budget) + 1):
        for x, v in islice(_choices(divs, need_one, need_zero, mask, xor, cost), 160):
            on = (b00 & ~v) | (b10 & v)
            off = (b01 & ~v) | (b11 & v)
            extended = divs + [(x, v)] if cost else divs
            for other in range(min(1, budget - cost) + 1):
                for y, _ in _choices(extended, on, off, mask, xor, other):
                    yield x, y


def _apply(c, pivots, affected, expressions):
    # The replacement can use unrelated nodes that appear after the pivot.
    # Append its changed fanout, retaining the original circuit for the miter.
    d = XAIG(c.n)
    d.nodes = c.nodes.copy()
    d.strash = c.strash.copy()
    d.output_names = c.output_names

    def build(e):
        if isinstance(e, int):
            return e
        op, x, y, p = e
        return (d.AND if op == AND else d.XOR)(build(x), build(y)) ^ p

    mapping = {v: build(e) for v, e in zip(pivots, expressions)}

    def lit(l):
        return mapping.get(l >> 1, l & ~1) ^ (l & 1)

    for v in sorted(affected - set(pivots)):
        op, a, b = c.nodes[v]
        mapping[v] = (d.AND if op == AND else d.XOR)(lit(a), lit(b))
    d.outputs = [lit(o) for o in c.outputs]
    return d


def _check(d, orig):
    """Return True on proof, False on conflict limit, or a falsifying assignment."""
    # Use node index + 1 as the CNF variable; node 0 is constant false.
    def literal(l):
        v = (l >> 1) + 1
        return -v if l & 1 else v

    diff = [d.XOR(x, y) for x, y in zip(orig, d.outputs) if x != y]
    if not diff:
        return True
    with Solver(name='mgh') as solver:
        solver.add_clause([-1])
        for i in range(d.n + 1, len(d.nodes)):
            op, a, b = d.nodes[i]
            x, y, z = literal(a), literal(b), i + 1
            if op == AND:
                solver.add_clause([-z, x])
                solver.add_clause([-z, y])
                solver.add_clause([z, -x, -y])
            else:
                solver.add_clause([-z, x, y])
                solver.add_clause([-z, -x, -y])
                solver.add_clause([z, -x, y])
                solver.add_clause([z, x, -y])
        solver.add_clause([literal(l) for l in diff])
        solver.conf_budget(3000)
        sat = solver.solve_limited()
        if sat is None:
            return False
        if not sat:
            return True
        return sum(1 << (x - 2) for x in solver.get_model() if 2 <= x <= d.n + 1)


def _relations(divs, bad, mask):
    """For every tuple of divisor values intersect the valid pivot assignments."""
    parts = {0: mask}
    for i, (_, col) in enumerate(divs):
        nxt = {}
        for x, word in parts.items():
            pos = word & col
            if pos:
                nxt[x | (1 << i)] = pos
            if pos != word:
                nxt[x] = word ^ pos
        parts = nxt
    return {x: sum(1 << i for i, failed in enumerate(bad) if word & failed)
            for x, word in parts.items()}


def _synthesize(divs, bad, mask, k, xor, rng, stats, budget):
    """SAT synthesis with two one-hot selectors per gate, using sampled care rows."""
    rows = _relations(divs, bad, mask)
    n = len(divs)
    m = (len(bad) - 1).bit_length()
    if not rows or k < m or n < 2:
        return
    full = (1 << len(bad)) - 1
    if full in rows.values():
        return
    essential = [j for j in range(n) if any((v | rows.get(i ^ (1 << j), 0)) == full
                                             for i, v in rows.items())]
    if len(essential) > k + m:
        return
    # If two distinct assignments of one input force a different bit at
    # the same pivot, that bit must depend on this input.
    required = [[] for _ in range(m)]
    for h in range(m):
        pos = sum(1 << i for i in range(len(bad)) if (i >> (m - h - 1)) & 1)
        neg = pos ^ full
        for j in essential:
            if any(v & pos == pos and rows.get(i ^ (1 << j), 0) & neg == neg
                   for i, v in rows.items()):
                required[h].append(j)
    # Output positions are fixed in the latter part of the window. Try
    # feeding some earlier output to a later internal gate at random.
    positions = [k - 1]
    if m > 1:
        positions = sorted(rng.sample(range(max(0, k - m - 1), k - 1), m - 1)) + positions
        if rng.randrange(3):
            positions = list(range(k - m, k))
    output_order = list(range(m))
    if m > 1 and rng.randrange(2):
        rng.shuffle(output_order)
    outpos = [positions[h] for h in output_order]
    if any(len(req) > outpos[h] + 2 for h, req in enumerate(required)):
        return
    idx = 1
    clauses = [[1]]

    def new():
        nonlocal idx
        idx += 1
        return idx

    def choose(length):
        variables = [new() for _ in range(length)]
        clauses.append(variables)
        clauses.extend([-a, -b] for a, b in combinations(variables, 2))
        return variables

    # Complemented edges let us assume each gate maps 00 to 0.
    # The other three truth values exclude constants and projections.
    a, b, tt = [], [], []
    for i in range(k):
        a.append(choose(n + i - 1))
        b.append([None] + choose(n + i - 1))
        for x in range(n + i - 1):
            for y in range(1, x + 1):
                clauses.append([-a[i][x], -b[i][y]])
        # Sort independent consecutive gates by their larger input, except
        # at fixed output positions.
        if i and i not in positions and i - 1 not in positions:
            for x in range(1, n + i - 1):
                for y in range(1, x):
                    clauses.append([-b[i - 1][x], -b[i][y]])
        u, v, w = new(), new(), new()
        tt.append((-1, u, v, w))
        clauses.extend(([u, v, w], [u, -v, -w], [-u, v, -w]))
        if not xor:
            clauses.append([-u, -v, w])
    sources = [[] for _ in range(n + k)]
    for i in range(k):
        for switches in (a[i], b[i]):
            for x, s in enumerate(switches):
                if s:
                    sources[x].append(s)
    for x in essential:
        clauses.append(sources[x])
    for i in range(k):
        if i not in positions:
            clauses.append(sources[n + i])
    inv = [new() for _ in range(m)]
    for row, forbidden in rows.items():
        if not forbidden:
            continue
        vs = [1 if (row >> j) & 1 else -1 for j in range(n)]
        for i in range(k):
            x, y, z = new(), new(), new()
            for switches, val in ((a[i], x), (b[i], y)):
                for j, s in enumerate(switches):
                    if s:
                        u = vs[j]
                        if abs(u) == 1:
                            clauses.append([-s, val if u == 1 else -val])
                        else:
                            clauses.extend(([-s, -u, val], [-s, u, -val]))
            for bits, t in enumerate(tt[i]):
                p, q = (-x if bits & 2 else x), (-y if bits & 1 else y)
                clauses.extend(([p, q, -t, z], [p, q, t, -z]))
            vs.append(z)
        outputs = []
        for i, j in enumerate(outpos):
            x, y, z = vs[n + j], inv[i], new()
            clauses.extend(([x, y, -z], [-x, -y, -z], [x, -y, z], [-x, y, z]))
            outputs.append(z)
        for t in range(len(bad)):
            if (forbidden >> t) & 1:
                clauses.append([-v if (t >> j) & 1 else v for j, v in enumerate(reversed(outputs))])
    stats['sat_calls'] = stats.get('sat_calls', 0) + 1
    with Solver(name='mgh', bootstrap_with=clauses) as solver:
        solver.conf_budget(budget)
        result = solver.solve_limited()
        if result is None:
            stats['budget'] = stats.get('budget', 0) + 1
            return
        if not result:
            return
        model = set(solver.get_model())
    stats['models'] = stats.get('models', 0) + 1
    expr = [e for e, _ in divs]
    for i in range(k):
        x = expr[next(j for j, s in enumerate(a[i]) if s in model)]
        y = expr[next(j for j, s in enumerate(b[i]) if s in model)]
        _, u, v, w = tt[i]
        if u in model and v in model:
            if w in model:
                e = (AND, _invert(x), _invert(y), 1)
            else:
                e = (XOR, x, y, 0)
        else:
            e = (AND, _invert(x) if u in model else x, _invert(y) if v in model else y, 0)
        expr.append(e)
    return [_invert(expr[n + j]) if inv[h] in model else expr[n + j] for h, j in enumerate(outpos)]


def _rel_windows(c, rng):
    roots, fan, nbr = _topology(c, False)
    rng.shuffle(roots)
    for root in roots:
        k = rng.choice((4, 5, 5, 6, 6, 7, 8))
        region = {root}
        fringe = set(nbr[root])
        while fringe and len(region) < k:
            # Encourage reconvergence by penalizing additional boundary wires.
            def score(v):
                return len(nbr[v] & region) + int(fan[v] <= region) + 1.8 * rng.random()
            v = max(fringe, key=score)
            region.add(v)
            fringe.update(nbr[v])
            fringe -= region
        pivots = tuple(sorted(v for v in region if fan[v] - region))
        if not pivots or len(pivots) > 3 or len(region) < 3:
            continue
        affected = _fanout(pivots, fan)
        leaves = {l >> 1 for v in region for l in c.nodes[v][1:]} - region
        if leaves & affected or len(leaves) > 7:
            continue
        if len(leaves) < 6 and rng.randrange(3) == 0:
            more = {x for v in leaves for x in nbr[v]} - region - leaves - affected
            if more:
                leaves.add(rng.choice(sorted(more)))
        pool = sorted(leaves)
        rng.shuffle(pool)
        yield pivots, affected, len(region), pool


def _walk(c, b, rng, deadline, stats, relation):
    cols, mask = _sample(c, rng)
    walks = 0
    visited = set()
    windows = _rel_windows if relation else _windows
    mode = 'relation' if relation else 'joint-ODC'
    while monotonic() < deadline and walks < 40:
        visited.add((tuple(c.nodes), tuple(c.outputs)))
        vals = _simulate(c, cols, mask)
        changed = False
        current_size = c.size()
        for pivots, affected, savings, pool in windows(c, rng):
            if monotonic() >= deadline:
                break
            stats[mode] = stats.get(mode, 0) + 1
            allow_equal = rng.random() < (0.18 if relation else 0.11)
            limit = savings - int(not allow_equal)
            if len(pivots) == 2 and rng.randrange(2):
                pivots = pivots[::-1]
            bad = _failures(c, vals, mask, pivots)
            divs = [(2 * v, vals[v]) for v in pool]
            if relation:
                budget = rng.choice((200, 600, 2000, 5000))
                solution = _synthesize(divs, bad, mask, limit, b == 'b2', rng, stats, budget)
                if solution is None:
                    continue
                choices = [solution]
            else:
                choices = islice(_solutions(divs, bad, mask, b == 'b2', limit), 32)
            for es in choices:
                d = _apply(c, pivots, affected, es)
                size = d.size()
                if size > current_size - int(not allow_equal):
                    continue
                new = d.cleanup()
                if (tuple(new.nodes), tuple(new.outputs)) in visited:
                    continue
                stats['checks'] = stats.get('checks', 0) + 1
                ok = _check(d, c.outputs)
                if ok is False:
                    continue
                if ok is not True:
                    stats['cex'] = stats.get('cex', 0) + 1
                    shift = mask.bit_length()
                    if shift < 7000:
                        extra = [ok] + [ok ^ (1 << j) for j in range(c.n)]
                        cols = [x | y << shift for x, y in zip(cols, _columns(c.n, extra))]
                        mask = (1 << (shift + len(extra))) - 1
                        vals = _simulate(c, cols, mask)
                    break
                walks += 1
                stats['moves'] = stats.get('moves', 0) + 1
                changed = True
                if size < current_size:
                    yield new, '%s pivots=%d walk=%d' % (mode, len(pivots), walks)
                c = new
                break
            if changed:
                break
        if not changed:
            break
    return c


def candidates(c, b, rng, seconds=4.0, stats=None):
    """Yield strict reductions and an equal-cost seed after a bounded walk.

    Verify the returned circuit against the specification before storing it.
    All steps are equivalent to the supplied circuit, whose input function
    is not otherwise assumed. A running SAT call can finish past the deadline.
    """
    if stats is None:
        stats = {}
    deadline = monotonic() + seconds
    c = c.cleanup()
    if b == 'u2' and not c.is_aig():
        return
    initial = c
    first = bool(rng.randrange(2))
    for relation, until in [(first, deadline - seconds/2), (not first, deadline)]:
        if monotonic() >= until:
            continue
        c = yield from _walk(c, b, rng, until, stats, relation)
    if c is not initial and c.size() == initial.size():
        yield c, 'joint-ODC and relation walk=%d' % stats['moves']


@lru_cache(maxsize=1024)
def _split(counts):
    """Split color multiplicities between children of a full binary tree.

    Internal nodes of one color must be incomparable. The root therefore
    consumes an entire singleton class. Colorings below it are independent.
    """
    if not counts:
        return ()
    if counts[-1] != 1:
        return None
    n = 1 + sum(counts)
    # The union of i antichains can contract n leaves by at most 2**i.
    if any((n - sum(counts[:i])) * (1 << i) < n for i in range(1, len(counts) + 1)):
        return None
    sizes = counts[:-1]
    if not sizes:
        return ((), ())
    options = [sorted(range(s + 1), key=lambda j: abs(s - 2 * j)) for s in sizes]
    options[0] = [j for j in options[0] if j <= sizes[0] // 2]
    for left in product(*options):
        right = tuple(a - b for a, b in zip(sizes, left))
        if (any(left) and 1 not in left) or (any(right) and 1 not in right):
            continue
        a = tuple(sorted(filter(None, left), reverse=True))
        b = tuple(sorted(filter(None, right), reverse=True))
        if _split(a) is not None and _split(b) is not None:
            return left, right
    return None


def _colored_collision(counts, terminal, blocks, exact, rng=None):
    """OR-pairing with collision flags grouped by antichains instead of depth.

    There are s-1 collisions for s>0. Two collisions of the same color
    force a third at their lowest common ancestor, so they already certify
    s>=4. Otherwise, count the occupied colors using EXACT2 or THR3.
    """
    n = 1 + sum(counts)
    c = XAIG(n)
    inputs = iter(c.inputs())
    flags = [[] for _ in counts]

    def tree(labels, root=False):
        if not labels:
            return next(inputs)
        labels.sort(key=lambda t: -t[0])
        left, right = _split(tuple(size for size, _ in labels))
        branches = [left, right]
        if rng is not None:
            rng.shuffle(branches)
        a, b = [tree([(size, lab) for size, (_, lab) in zip(part, labels) if size])
                for part in branches]
        flags[labels[-1][1]].append(c.AND(a, b))
        if not root:
            return c.OR(a, b)

    tree([(size, i) for i, size in enumerate(counts)], True)
    hit, veto = [], []
    for group in flags:
        if len(group) == 1:
            hit.append(group[0])
        else:
            if rng is not None:
                rng.shuffle(group)
            first, second = c.compose(blocks[len(group)], group)
            hit.append(first)
            veto.append(second)
    if rng is not None:
        rng.shuffle(hit)
        rng.shuffle(veto)
    answer = c.compose(terminal, hit)[0]
    bad = reduce(c.OR, veto, 0)
    c.outputs = [c.AND(answer, bad ^ 1) if exact else c.OR(answer, bad)]
    return c.cleanup()


def collision_candidates(f, b, n, rng=None):
    """Optimize the six color classes of the large U2 low-threshold circuits."""
    if b != 'u2' or f not in ('threshold4', 'exact3') or not 33 <= n <= 63:
        return
    # Reuse the two-output THR2 blocks from the matching construction.
    # Their first output need only distinguish zero from one hit because
    # their second output vetoes any higher weight in the same class.
    from round_counter import _auxiliary, _stored
    terminal = _stored('threshold3' if f == 'threshold4' else 'exact2', b, 6)
    plans = []
    blocks = {i: _auxiliary(i) for i in range(2, n // 2 + 1)}
    if terminal is None or None in blocks.values():
        return
    cost = {i: block.size() + 1 for i, block in blocks.items()}
    cost[1] = 0

    # For six classes the OR tree, its ANDs and the terminal cost the
    # same for every plan. Each nonsingleton adds its block and one veto.
    def search(rem, cap, prefix, score):
        k = 6 - len(prefix)
        if k == 1:
            if rem == 2:
                plans.append((score, prefix + (1,)))
            return
        for size in range((rem - 2) // k + 1, min(cap, rem - k) + 1):
            if (rem - size) * (1 << (7 - k)) >= n:
                search(rem - size, size, prefix + (size,), score + cost[size])

    search(n, n // 2, (), 0)
    for _, counts in sorted(plans):
        if _split(counts) is not None:
            c = _colored_collision(counts, terminal, blocks, f == 'exact3', rng)
            yield c, 'U2 collision antichains %s' % (counts,)
            return
