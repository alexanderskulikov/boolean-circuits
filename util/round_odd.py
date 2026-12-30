"""Combine the last four or five low bits with a weight-two bit for U2 MAJ.

For n=8t+7, stop the first full-adder column with five bits left. The
carries form an odd second column, reduced to one bit and more carries.
The six remaining signals have total weight at most seven. Their carry
of weight four is a single weighted threshold, implemented in 14 gates.
This saves one gate over a full adder followed by two MAJ3s. The
compression costs 7(4t+1) + 7(2t) + 14 = 42t+21 gates, followed
by the stored U2 majority on 2t+1 inputs.

For n=8t+6 the same construction stops at four low bits. Its terminal
specializes the fifth input to zero, reducing the cost to 42t+16 gates
before the final majority. For n=8t+5 fix one input in the first
full adder to one, saving four more gates.

At n=17 a different reduction to nine inputs provides an already
sorted triple to a majority circuit built from three sorted triples.
"""

from partial_sum import full_adder, half_adder, majority_three
from store import best_circuit
from xaig import XAIG


def weighted_six(c, low, z):
    """Return [sum(low) + 2*z >= 4], with five inputs in low.

    A and B say the first pair has weight at least 1 and 2, respectively.
    C and D do the same for the second pair. Found by enumerating monotone
    formulas on the 3*3*2*2 input states with a shared subexpression r.

    With z=0 the result simplifies to BD or x(AD or BC), detecting four
    of the five low bits. With z=1 it simplifies to B or D or AC or
    x(A or C), detecting two of them.
    """
    a, b, d, e, x = low
    A, B = c.OR(a, b), c.AND(a, b)
    C, D = c.OR(d, e), c.AND(d, e)
    r = c.AND(A, c.OR(D, z))
    p = c.OR(B, c.AND(C, z))
    q = c.OR(D, c.OR(r, c.AND(C, x)))
    return c.OR(c.AND(x, r), c.AND(p, q))


def weighted_five(c, low, z):
    """Return [sum(low) + 2*z >= 4], with four inputs in low.

    With z=0 this is BD. With z=1 it is (B or C)(D or A), which
    simplifies to B or D or AC because B implies A and D implies C.
    """
    a, b, d, e = low
    A, B = c.OR(a, b), c.AND(a, b)
    C, D = c.OR(d, e), c.AND(d, e)
    return c.AND(c.OR(B, c.AND(C, z)), c.OR(D, c.AND(A, z)))


def _compress(c, bits, keep, rng, bias=False):
    # Process both columns in input order to keep the BDDs small.
    bits = list(reversed(bits))
    carries = []
    if bias:
        # a+b+1 has low bit XNOR(a,b) and carry OR(a,b).
        a, b = bits[-2:]
        parity, neither = half_adder(c, a ^ 1, b ^ 1)
        bits[-2:] = [parity ^ 1]
        carries.append(neither ^ 1)
    while len(bits) > keep:
        i = len(bits) - 3
        group = bits[i:]
        if rng is not None:
            rng.shuffle(group)
        parity, carry = full_adder(c, *group)
        bits[i:] = [parity]
        carries.append(carry)
    return bits, carries


def build(n, rng=None):
    residue = n % 8
    if residue < 5 or n < 5:
        raise ValueError(n)
    c = XAIG(n)
    keep = 5 if residue == 7 else 4
    low, middle = _compress(c, c.inputs(), keep, rng, bias=(residue == 5))
    (z,), high = _compress(c, middle, 1, rng)
    if rng is not None:
        rng.shuffle(low)
    if residue == 7:
        dual = int(rng is not None and rng.randrange(2))
        # With total weight seven the weighted threshold is self-dual.
        high.append(weighted_six(c, [x ^ dual for x in low], z ^ dual) ^ dual)
    else:
        high.append(weighted_five(c, low, z))
    # floor((sum+bias)/4) is the sum of these 2t+1 bits. The required
    # threshold (4t+4)/4 = t+1 is their strict majority.
    if len(high) == 1:
        c.outputs = high
    else:
        child = best_circuit('majority', 'u2', len(high))
        c.outputs = c.compose(child, high)
    return c.cleanup()


def _sort_three(c, bits):
    a, b, x = bits
    hi, lo = c.OR(a, b), c.AND(a, b)
    return c.OR(hi, x), c.OR(lo, c.AND(hi, x)), c.AND(lo, x)


def _odd_thresholds(c, bits):
    """Return THR1, THR3, THR5 on five bits in fourteen gates."""
    a, b, d, e, x = bits
    A, B = c.OR(a, b), c.AND(a, b)
    C, D = c.OR(d, e), c.AND(d, e)
    mid = majority_three(c, c.AND(A, C), c.OR(B, D), x)
    return c.OR(c.OR(A, C), x), mid, c.AND(c.AND(B, D), x)


def _seventeen():
    """Save six gates by sorting only two of the three triples in MAJ9."""
    c = XAIG(17)
    low, middle = _compress(c, c.inputs(), 5, None)
    # ceil(sum(low)/2) equals the sum of its odd-numbered thresholds.
    groups = [_sort_three(c, middle[:3]), _sort_three(c, middle[3:]),
              _odd_thresholds(c, low)]
    (a, b, d), twos, (x, y, z) = zip(*groups)
    # Five total votes are equivalent to at least two of these events:
    # all groups nonempty, two groups with >=2 votes, one full group.
    # Any pair gives five votes. Conversely, if only one event holds,
    # the maximum total is four.
    all_nonempty = c.AND(a, c.AND(b, d))
    two_doubles = majority_three(c, *twos)
    one_full = c.OR(x, c.OR(y, z))
    c.outputs = [majority_three(c, all_nonempty, two_doubles, one_full)]
    return c.cleanup()


def _prepend(n):
    """Reduce one more column without waiting for the child to be stored.

    With k = floor(n/2)+1 and bias = k mod 2, the predicate on the
    first column is a strict majority of floor((n+bias)/2) carries.
    Ordered carries remove a comparison in the first child adder.
    """
    from round_majority import _last_four, _ordered_pair

    c = XAIG(n)
    bias = (n // 2 + 1) % 2
    low, middle = _compress(c, c.inputs(), 3 if n % 2 else 4, None)
    if len(low) == 4:
        middle.extend(_last_four(c, low, bias))
    elif bias:
        a, b, x = low
        middle.extend((c.OR(c.OR(a, b), x), c.AND(c.AND(a, b), x)))
    else:
        middle.append(majority_three(c, *low))
    child = _seventeen() if len(middle) == 17 else build(len(middle))
    if len(low) == 4 or bias:
        c.outputs = _ordered_pair(c, child, middle, None)
    else:
        c.outputs = c.compose(child, middle)
    return c.cleanup()


def candidates(f, b, n, rng):
    if f != 'majority' or b != 'u2':
        return
    if n == 17:
        yield _seventeen(), 'MAJ9 with three sorted triples'
    elif n in (33, 34, 35):
        yield _prepend(n), 'extra column before MAJ17 with sorted triples'
    elif n >= 5 and n % 8 >= 5:
        desc = '14-gate weighted six' if n % 8 == 7 else '9-gate weighted five'
        if n % 8 == 5:
            desc += ' with initial XNOR'
        yield build(n), desc
        if rng is not None:
            yield build(n, rng), desc + ', varied'
    elif n >= 41 and n % 16 in (9, 10, 11, 12):
        yield _prepend(n), 'extra column before the weighted five'
