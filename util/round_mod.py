"""Balanced MOD4 circuits in U2.

A four-input block emits 00, 01, 11, 10, 00 for weights zero
through four. Swapping the wires negates the residue modulo four.
Hence two groups of four can be compared using two equivalences
and one AND. The total is 12 + 12 + 7 = 31 binary gates.

For even n > 8, k = (n - 8) // 2 full adders leave eight ordinary
bits and k carries of weight two. Only the parity of the carries
matters. The size is 7k + 3(k - 1) + 24 + 6 + 5 = 5n - 8.
This matches the previous bound while giving an alternative circuit
of logarithmic depth. For odd n >= 9, stop at five ordinary bits
and test those with the carry parity in 19 gates, giving 5n - 9.
The strict improvement is at n = 8.
"""

from collections import deque

from xaig import XAIG


def _gray4(c, inputs):
    """Produce the two Gray bits of the sum of four inputs."""
    a, b, d, e = inputs
    a1, a2 = c.OR(a, b), c.AND(a, b)
    b1, b2 = c.OR(d, e), c.AND(d, e)
    # Weight >= 2 requires both pairs occupied or a full pair.
    # Weight >= 3 requires both of these conditions.
    occupied, full = c.AND(a1, b1), c.OR(a2, b2)
    ge1 = c.OR(a1, b1)
    ge2 = c.OR(occupied, full)
    ge3 = c.AND(occupied, full)
    ge4 = c.AND(a2, b2)
    return c.AND(ge2, ge4 ^ 1), c.AND(ge1, ge3 ^ 1)


def _xor(c, a, b):
    return c.OR(c.AND(a, b), c.AND(a ^ 1, b ^ 1)) ^ 1


def _adder(c, a, b, z):
    p = _xor(c, a, b)
    # Both ANDs in the carry are already present in the two XORs.
    return _xor(c, p, z), c.OR(c.AND(a, b), c.AND(p, z))


def _odd_terminal(c, inputs, parity):
    """Test whether five bits plus twice parity are zero modulo four.

    This factors out the last step of the 36-gate nine-input circuit.
    The two pairs have weights i and j. The flags left and right
    indicate i + z odd, distinguishing i even from i odd. The flags
    empty and full indicate j even. For an even total exactly one
    of the four flags is true. Its identity determines the required
    carry parity, with a correction if i is zero instead of two.
    """
    a, b, z, d, e = inputs
    zero = c.OR(a, b) ^ 1
    odd = c.OR(zero, c.AND(a, b)) ^ 1
    left, right = c.AND(odd ^ 1, z), c.AND(odd, z ^ 1)
    empty, full = c.OR(d, e) ^ 1, c.AND(d, e)
    # Reject the case of two flags. Zero flags fail both branches.
    two = c.AND(c.OR(left, right), c.OR(empty, full))
    selector = _xor(c, parity, zero)
    yes = c.AND(selector, c.OR(right, empty))
    no = c.AND(selector ^ 1, c.OR(left, full))
    return c.AND(two ^ 1, c.OR(yes, no))


def build(n, rng=None):
    """Reduce to a constant number of ordinary bits and one carry parity."""
    assert n >= 8
    c = XAIG(n)
    bits = deque(c.inputs())
    carries = deque()
    # Taking the oldest terms first balances both reductions.
    terminal = 5 if n % 2 else 8
    while len(bits) > terminal:
        low, high = _adder(c, bits.popleft(), bits.popleft(), bits.popleft())
        bits.append(low)
        carries.append(high)
    while len(carries) > 1:
        carries.append(_xor(c, carries.popleft(), carries.popleft()))

    xs = list(bits)
    if rng is not None:
        rng.shuffle(xs)
    if n % 2:
        c.outputs = [_odd_terminal(c, xs, carries[0])]
        return c.cleanup()

    a, b = _gray4(c, xs[:4])
    d, e = _gray4(c, xs[4:])
    x, y = _xor(c, a, e), _xor(c, b, d)
    if carries:
        # Adding two complements both Gray bits. Thus both mismatches
        # must equal the parity of the carries.
        t = carries[0]
        result = c.OR(c.AND(c.AND(x, y), t), c.OR(c.OR(x, y), t) ^ 1)
    else:
        result = c.OR(x, y) ^ 1
    c.outputs = [result]
    return c.cleanup()


def candidates(f, b, n, rng):
    if (f, b) != ('mod4', 'u2') or n < 8:
        return
    if n == 8:
        description = 'compare opposite four-input Gray residues'
    else:
        terminal = 'five-bit test' if n % 2 else 'Gray comparison'
        description = f'balanced adders and carry parity with {terminal}'
    yield build(n, rng), description
