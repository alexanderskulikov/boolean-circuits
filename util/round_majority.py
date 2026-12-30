"""One-column reduction to smaller stored circuits.

For MAJ or THR4 set k to the required threshold and d = k mod 2.
Then s >= k iff floor((s+d)/2) >= ceil(k/2). On MAJ the smaller
threshold is itself strict majority on floor((n+d)/2) inputs.
For U2 EXACT3, stop before a final half adder when n is even. The
remaining two bits must differ, so their carry can be omitted entirely.
"""
from mdfa_bounds import mdfa
from mdfa_offset import stockmeyer_carry
from mdfa_terminals import carry_plus_one
from partial_sum import full_adder, half_adder, majority_three
from round_counter import _auxiliary
from round_sort import _compose_encoded, _encoded_variant, _pairs
from store import best_circuit
from xaig import XAIG


def _ordered_pair(c, child, carries, rng):
    """Map the last OR3,AND3 to two pins compared by the terminal.

    Since AND3 <= OR3, their AND and OR are available for free. Try
    each comparison of primary inputs, and fold signed versions too.
    """
    hi, lo = carries[-2:]
    plain = carries[:-2]
    tests = {(a >> 1, b >> 1) for _, a, b in child.nodes[child.n+1:]
             if 0 < (a >> 1) < (b >> 1) <= child.n}
    if not tests:
        return c.compose(child, carries)
    rules = {tuple(sorted(pair)): val for pair, val in [
        ((lo, hi), lo), ((lo ^ 1, hi ^ 1), hi ^ 1), ((lo, hi ^ 1), 0)]}
    options = []
    for i, j in sorted(tests):
        for u, v in [(lo, hi), (hi, lo)]:
            normal = iter(plain)
            wires = [0] + [u if k == i else v if k == j else next(normal)
                           for k in range(1, child.n + 1)]
            for kind, a, b in child.nodes[child.n+1:]:
                assert kind == 'AND'
                key = tuple(sorted((wires[a >> 1] ^ (a & 1), wires[b >> 1] ^ (b & 1))))
                wires.append(rules[key] if key in rules else c.AND(*key))
            c.outputs = [wires[o >> 1] ^ (o & 1) for o in child.outputs]
            options.append((c.size(), c.outputs))
    best = min(size for size, _ in options)
    winners = [out for size, out in options if size == best]
    return rng.choice(winners) if rng is not None else winners[0]


def _last_four(c, xs, d):
    """Two ordered carries of floor((a+b+x+y+d)/2) in eight gates."""
    a, b, x, y = xs
    r, s = c.OR(a, b), c.OR(x, y)
    u, v = c.AND(a, b), c.AND(x, y)
    if d:
        # THR1 and THR3
        return c.OR(r, s), c.OR(c.AND(r, v), c.AND(s, u))
    # THR2 and THR4
    return c.OR(c.OR(u, v), c.AND(r, s)), c.AND(u, v)


def aig_column(f, n, rng, four=False):
    c = XAIG(n)
    xs = c.inputs()
    carries = []
    while len(xs) > (4 if four else 3):
        if rng is None or n > 34:
            i = len(xs) - 3
        else:
            i = rng.randrange(len(xs)-2)
        args = xs[i:i+3]
        if rng is not None:
            rng.shuffle(args)
        parity, carry = full_adder(c, *args)
        xs[i:i+3] = [parity]
        carries.append(carry)
    if f == 'exact3':
        if len(xs) == 3:
            parity, carry = full_adder(c, *xs)
            carries.append(carry)
        else:
            parity, _ = half_adder(c, *xs)
        hit, veto = c.compose(_auxiliary(len(carries)), carries)
        c.outputs = [c.AND(parity, c.AND(hit, veto ^ 1))]
    else:
        d = (n//2 + 1) % 2 if f == 'majority' else 0
        if len(xs) == 4:
            carries.extend(_last_four(c, xs, d))
        elif len(xs) == 2:
            carries.append((c.OR if d else c.AND)(*xs))
        elif d:
            a, b, x = xs
            carries.extend((c.OR(c.OR(a,b),x), c.AND(c.AND(a,b),x)))
        else:
            carries.append(majority_three(c, *xs))
        name = f if f == 'majority' else 'threshold2'
        child = best_circuit(name, 'u2', len(carries))
        if len(xs) == 4 or (d and len(xs) == 3):
            c.outputs = _ordered_pair(c, child, carries, rng)
        else:
            if rng is not None and rng.randrange(2):
                carries.reverse()
            c.outputs = c.compose(child, carries)
    return c.cleanup()


def xag_majority(n, rng):
    c = XAIG(n)
    x = c.inputs()
    d = (n//2 + 1) % 2
    z = x[-1] if n % 2 else d
    pairs = [(c.XOR(a,b),a) for a,b in zip(x[::2],x[1::2])]
    encoded, raw = [], []
    if n % 4 == 2:
        first = pairs.pop()
        raw.append(stockmeyer_carry(c, z, first))
        z = first[0]
    while len(pairs) >= 2:
        a, b = pairs.pop(), pairs.pop()
        if n % 4 == 1 and not pairs:
            pair, carry = carry_plus_one(c, z, a, b)
            raw.append(carry)
        else:
            z, pair = mdfa(c, z, a, b)
        encoded.append(pair)
    if pairs:
        raw.append(stockmeyer_carry(c, z, pairs.pop()))
    h = (n+d)//2
    child = best_circuit('majority', 'b2', h)
    if rng is not None:
        child = _encoded_variant(child, rng) or child
    matches = list(_pairs(child))
    if rng is not None:
        rng.shuffle(matches)
    values, tokens = {}, {}
    for i, j in matches:
        if not encoded:
            break
        p, a = encoded.pop()
        values[i] = a
        tokens[min(i,j), max(i,j)] = p, a, i
    for p, a in encoded:
        raw.extend((a, c.XOR(a,p)))
    taken = {v for pair in tokens for v in pair}
    for i in range(1,h+1):
        if i not in taken:
            values[i] = raw.pop()
    assert not raw
    c.outputs = _compose_encoded(c, child, values, tokens)
    return c.cleanup()


def candidates(f, b, n, rng):
    if n < 7:
        return
    for r in [None, rng]:
        if b == 'u2' and f in ('majority', 'threshold4', 'exact3'):
            yield aig_column(f, n, r), 'carry reduction with stored terminal'
            if n % 2 == 0 and f != 'exact3':
                yield aig_column(f, n, r, four=True), 'ordered four-input carries'
        if b == 'b2' and f == 'majority':
            yield xag_majority(n, r), 'MDFA and encoded majority terminal'
