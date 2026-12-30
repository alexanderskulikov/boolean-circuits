"""Sort one column of carries and use its parity to fill the missing ranks.

Write the input weight as 2*C+p. Sorting the carry wires gives all even
thresholds, E[k] = [C >= k]. The odd thresholds are

    [2*C+p >= 2*k+1] = E[k+1] OR (p AND E[k]).

This costs n-1 gates in total, since E[0]=1 and E[floor(n/2)+1]=0.
Try stored sorters at *every* stopping point, including non-arithmetic ones.
On B2 an MDFA can pass its encoded carry pair straight into an input XOR of
the next sorter. Thus a slightly larger intermediate sorter can win if its
inputs are well suited to the preceding column.

For U2 the HA/FA column costs 7k gates at n=2k+1, and 7(k-1)+3 at n=2k.
Including interpolation gives S(2k+1) <= S(k)+9k, S(2k) <= S(k)+9k-5.
Both increments agree with F(n)=9n-5*bit_length(n)-4*popcount(n).
The stored sorters of 4,5,6,7 inputs use at most 10,18,24,32 gates,
respectively, so induction gives S(n) <= F(n)-4 for every n >= 4.

This module only constructs candidates. The caller verifies and stores them.
"""

from itertools import combinations

from mdfa_bounds import mdfa, stockmeyer
from partial_sum import full_adder, half_adder
from store import best_circuit
from xaig import XAIG, XOR


def _insert(c, even, p, rng):
    """Interpolate a list of thresholds with one bit of weight one."""
    if rng.getrandbits(1):
        return [c.OR(hi, c.AND(lo, p)) for lo, hi in zip(even, even[1:])]
    return [c.AND(lo, c.OR(hi, p)) for lo, hi in zip(even, even[1:])]


def _interleave(c, sorted_carries, p, rng):
    even = [1] + sorted_carries[::-1] + [0]
    odd = _insert(c, even, p, rng)
    c.outputs = [(odd if k % 2 else even)[k // 2] for k in range(c.n, 0, -1)]
    return c.cleanup()


def _u2_column(n, child, rng, remainder=False):
    """One HA/FA column, optionally stopping when two weight-one bits remain."""
    c = XAIG(n)
    xs = c.inputs()
    carries = []
    if n % 2 or remainder:
        p = xs[0]
        start = 1
    else:
        p, carry = half_adder(c, *xs[:2])
        carries.append(carry)
        start = 2
    for i in range(start, n - 1, 2):
        x, y = xs[i:i + 2]
        if rng.getrandbits(1):
            p, carry = full_adder(c, p, x, y)
        else:
            p, carry = full_adder(c, x, y, p)
        carries.append(carry)
    sorted_carries = c.compose(child, carries)
    if not remainder:
        return _interleave(c, sorted_carries, p, rng)

    # 2*C + p + x >= 2k+1 iff C >= k+1 or (C >= k and (p or x)).
    # For threshold 2k+2 the same identity uses (p and x) in place of OR.
    assert n % 2 == 0
    e = [1] + sorted_carries[::-1] + [0]
    odd = _insert(c, e, c.OR(p, xs[-1]), rng)
    even = _insert(c, e, c.AND(p, xs[-1]), rng)
    c.outputs = [v for pair in zip(odd, even) for v in pair][::-1]
    return c.cleanup()


def _pairs(child):
    """Choose disjoint XOR pairs (x,y) for which y can be omitted entirely.

    Each candidate y has only one possible partner, so overlapping pairs
    form stars. Taking one per star maximizes the number of saved XORs.
    """
    uses = [set() for _ in range(child.n + 1)]
    edges = []
    for kind, a, b in child.nodes[child.n + 1:]:
        i, j = a >> 1, b >> 1
        if i <= child.n:
            uses[i].add(j)
        if j <= child.n:
            uses[j].add(i)
        if kind == XOR and 0 < i < j <= child.n:
            edges.append((i, j))
    for lit in child.outputs:
        if lit >> 1 <= child.n:
            uses[lit >> 1].add(None)
    taken = set()
    for i, j in sorted(edges):
        if i in taken or j in taken:
            continue
        if uses[j] == {i}:
            yield i, j
        elif uses[i] == {j}:
            yield j, i
        else:
            continue
        taken.update((i, j))


def _linear_prefix(child):
    """Represent the input XOR cones by bit masks. Zero marks opaque gates."""
    masks = [0] + [1 << i for i in range(1, child.n + 1)]
    targets, choices, products = set(), set(), []
    for kind, a, b in child.nodes[child.n + 1:]:
        x, y = masks[a >> 1], masks[b >> 1]
        if kind == XOR and x and y and x != y:
            masks.append(x ^ y)
            if (x ^ y).bit_count() == 2:
                choices.add(x ^ y)
        else:
            masks.append(0)
            if kind != XOR and x and y and x != y:
                # The product can consume any two of x, y and x XOR y.
                products.append((x, y))
                if (x ^ y).bit_count() == 2:
                    choices.add(x ^ y)
            else:
                targets.update((x, y))
    targets.update(masks[o >> 1] for o in child.outputs)
    targets.discard(0)
    return masks, targets, sorted(choices), products


def _recode(child, masks, targets, choices, products, rng):
    """Change coordinates in the linear prefix to expose more MDFA inputs.

    Start from a matching of input pairs. Compute required parities directly
    in the basis (x, x XOR y) for each pair and unpaired primary inputs.
    Introduce a helper XOR when it makes one or more targets one gate away.
    Abandon this trial if no remaining target is within one helper.
    """
    d = XAIG(child.n)
    known = {1 << i: 2 * i for i in range(1, child.n + 1)}
    used = 0
    rng.shuffle(choices)
    for pair in choices:
        if pair & used:
            continue
        x = pair & -pair
        y = pair ^ x
        if rng.getrandbits(1):
            x, y = y, x
        if y in targets:
            x, y = y, x
        known[pair] = d.XOR(known[x], known.pop(y))
        used |= pair

    needed = targets.copy()
    for x, y in products:
        # If both inputs are already available, no extra form is needed.
        # Otherwise prefer available or previously requested arguments.
        forms = [x, y, x ^ y]
        if sum(v in known for v in forms) >= 2:
            continue
        if rng.getrandbits(1):
            rng.shuffle(forms)
            forms.sort(key=lambda t: (t in known, t in needed), reverse=True)
        needed.update(forms[:2])
    pending = needed - known.keys()
    while pending:
        before = len(pending)
        for m in sorted(pending):
            x = next((v for v in known if v ^ m in known), None)
            if x is not None:
                known[m] = d.XOR(known[x], known[x ^ m])
                pending.remove(m)
        if len(pending) < before:
            continue
        best, pair = 0, None
        for x, y in combinations(known, 2):
            z = x ^ y
            if z in known:
                continue
            hits = sum((z ^ m) in known for m in pending)
            if hits:
                score = hits + rng.random()
                if score > best:
                    best, pair = score, (x, y)
        if pair is None:
            return None
        x, y = pair
        known[x ^ y] = d.XOR(known[x], known[y])

    # Keep the original nonlinear suffix. Some XORs can disappear when
    # an AND uses two other arguments spanning the same linear forms.
    values = [0] + [known.get(1 << i) for i in range(1, child.n + 1)]
    for v, (kind, a, b) in enumerate(child.nodes[child.n + 1:], child.n + 1):
        if masks[v]:
            values.append(known.get(masks[v]))
        else:
            x, y = values[a >> 1], values[b >> 1]
            if x is None or y is None:
                # Both signed inputs are true iff one is true and the
                # unsigned inputs have the parity specified by the signs.
                parity = known[masks[a >> 1] ^ masks[b >> 1]]
                lit = y ^ (b & 1) if x is None else x ^ (a & 1)
                values.append(d.AND(lit, parity ^ 1 ^ ((a ^ b) & 1)))
            else:
                gate = d.XOR if kind == XOR else d.AND
                values.append(gate(x ^ (a & 1), y ^ (b & 1)))
    d.outputs = [values[o >> 1] ^ (o & 1) for o in child.outputs]
    return d.cleanup()


def _encoded_variant(child, rng):
    """Optimize size *after* absorbing input XORs, with a bounded search."""
    def cost(c):
        return c.size() - len(list(_pairs(c)))

    best = cost(child)
    goal = child.size() - child.n // 2
    if child.n > 16 or best == goal:
        return None
    prefix = _linear_prefix(child)
    result = None
    for _ in range(64):
        other = _recode(child, *prefix, rng)
        if other is None:
            continue
        value = cost(other)
        if value < best:
            best, result = value, other
            if value <= goal:
                break
    return result


def _compose_encoded(c, child, raw, tokens):
    """Consume (x XOR y, x) instead of (x,y) at selected pairs."""
    values = {0: 0, **raw}
    for v, (kind, a, b) in enumerate(child.nodes[child.n + 1:], child.n + 1):
        i, j = a >> 1, b >> 1
        if (i, j) in tokens:
            parity, x, pivot = tokens[i, j]
            if kind == XOR:
                # The XAIG representation normalizes XOR input signs.
                values[v] = parity
            else:
                # x^s AND y^t requires x XOR y == s XOR t.
                s = (a if pivot == i else b) & 1
                values[v] = c.AND(x ^ s, parity ^ 1 ^ ((a ^ b) & 1))
        else:
            gate = c.XOR if kind == XOR else c.AND
            values[v] = gate(values[i] ^ (a & 1), values[j] ^ (b & 1))
    return [values[o >> 1] ^ (o & 1) for o in child.outputs]


def _b2_column(n, child, rng):
    c = XAIG(n)
    xs = c.inputs()
    pairs = list(_pairs(child))
    paired = {i for pair in pairs for i in pair}
    singles = [i for i in range(1, child.n + 1) if i not in paired]
    p = xs.pop(0) if n % 2 else 0
    inputs = ((c.XOR(x, y), x) for x, y in zip(xs[::2], xs[1::2]))
    raw, tokens = {}, {}
    # Use a cheap half-adder before any double full adder when possible.
    if not p and singles:
        p, raw[singles.pop(0)] = stockmeyer(c, 0, next(inputs))
    for i, j in pairs:
        p, (xy, x) = mdfa(c, p, next(inputs), next(inputs))
        raw[i] = x
        tokens[min(i, j), max(i, j)] = xy, x, i
    for i in singles:
        p, raw[i] = stockmeyer(c, p, next(inputs))
    return _interleave(c, _compose_encoded(c, child, raw, tokens), p, rng)


def candidates(f, b, n, rng):
    """Yield the smallest constructions first, with random equivalent wirings."""
    if f != 'sort' or n < 4:
        return
    cache = {}

    def options(k):
        if k not in cache:
            if k == 1:
                one = XAIG(1)
                one.outputs = [2]
                cache[k] = [(one, '1')]
            else:
                stored = best_circuit('sort', b, k)
                cache[k] = [(stored, str(k))] if stored is not None else []
                if b == 'b2' and stored is not None:
                    recoded = _encoded_variant(stored, rng)
                    if recoded is not None:
                        cache[k].append((recoded, 'linear/' + str(k)))
                if k > 2:
                    cache[k].extend(build(k))
                cache[k].sort(key=lambda row: row[0].size())
        return cache[k]

    def build(k):
        if b == 'b2':
            for child, label in options(k // 2):
                yield _b2_column(k, child, rng), 'mdfa/' + label
        else:
            child, label = options(k // 2)[0]
            yield _u2_column(k, child, rng), 'fa/' + label
            if k % 2 == 0 and k <= 16:
                child, label = options(k // 2 - 1)[0]
                yield _u2_column(k, child, rng, remainder=True), 'two-bit/' + label

    for c, label in sorted(build(n), key=lambda row: row[0].size()):
        yield c, 'carry-sort ' + label
