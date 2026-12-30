"""Majority in B2 with a reused signal between successive carry columns.

Let m=bit_length(n) and p=popcount(n).  For every n >= 5 the construction
uses at most

    4*n + floor(n/2) - 3*m - 2*p - [n is even]

binary gates. In particular this is at most floor(9*n/2) - 3*m - 3,
with equality in the bound at powers of two. See _reduce for the proof.

Compared to mdfa_terminals.majority_bound the saving for n >= 5 is

    m - p - v + 1 + [p=1] - 2*e + [n is even],

where v counts trailing zeros and e indicates a binary prefix 10.
This is nonnegative since e=1 and p>1 imply a nontrailing zero.
This compares the repository's constructions, without a claim about
the literature or optimality.

The generator is independent of the current circuit database. Tests
verify the small terminals on every assignment, including both aliases
for value 1 of an encoded pair.
"""

from mdfa_bounds import mdfa, stockmeyer
from mdfa_offset import plus_one_token, stockmeyer_carry
from mdfa_terminals import build_majority as small_majority
from xaig import XAIG


def majority_bound(n):
    """Include the original circuits of sizes 1, 4, 7 for n = 2, 3, 4."""
    assert n >= 2
    return (4 * n + n // 2 - 3 * n.bit_length() - 2 * n.bit_count()
            - (n % 2 == 0) + (n < 5))


def _token(c, a, b):
    return c.XOR(a, b), a


def _triple(c, pair, z, phase=None):
    """Return parity and unanimity. When p=0, phase must equal x XOR z."""
    p, x = pair
    delta = c.XOR(x, z) if phase is None else phase
    return c.XOR(p, z), c.OR(p, delta) ^ 1


def _double(c, z, a, b, phase):
    """MDFA whose first triple can reuse the previous column's phase."""
    if phase is None:
        return mdfa(c, z, a, b)
    t, equal = _triple(c, a, z, phase)
    left = equal ^ 1
    right = c.AND(b[0] ^ 1, c.XOR(b[1], t))
    return c.XOR(t, b[0]), (c.XOR(left, right), c.XOR(left, t))


def _end(c, z, a, b):
    """Output floor((value(a)+value(b)+z+1)/2) as a bit t and a token.

    The first adder has low bit v and carry t. Its internal signal phase
    is t XOR v. The offset token (Q,x) satisfies Q = b[0] OR (x XOR v).
    Thus Q=0 implies x=v and hence phase=x XOR t. This saves one gate
    in the next column's first triple, with no restriction when Q=1.
    """
    v, equal = _triple(c, a, z)
    phase = equal ^ 1
    return c.XOR(v, phase), plus_one_token(c, v, b), phase


def _five_or_seven(c, pairs, z, phase):
    """Five-input MDFA terminal and Wilson's MAJ7 with the final pair encoded."""
    t, eq = _triple(c, pairs[0], z, phase)
    q, y = pairs[1]
    left = eq ^ 1
    right = c.OR(q, c.XOR(y, t))
    majority = c.XOR(t, c.AND(left, right))
    if len(pairs) == 2:
        return majority
    # The flag is the XOR of the two carries, hence weight 2 or 3.
    near = c.XOR(q, c.XOR(left, right))
    r, x = pairs[2]
    flip = c.AND(near, c.AND(r ^ 1, c.XOR(x, majority)))
    return c.XOR(majority, flip)


def _six(c):
    """The repository's eSLIM MAJ6 witness, regrouped into a triple and a correction."""
    a, b, z, u, v, t = c.inputs()
    low, equal = _triple(c, _token(c, a, b), z)
    q = c.XOR(low, t)
    veto = c.AND(c.OR(u, v) ^ 1, q)
    high = c.OR(q, c.XOR(t, c.AND(u, v))) ^ 1
    return c.AND(veto ^ 1, c.XOR(low, c.OR(equal, high) ^ 1))


def _mixed(c, pairs, bits, phase=None):
    """Mixed MAJ9 and MAJ13 witnesses, with three ordinary inputs each.

    Adapted from majority_b2_n09_size23.bench (circuit_improvement) and
    majority_b2_n13_size39.bench (Zachary Wilson) in this repository.
    Exposing the first unanimity test enables _end.
    """
    z, t, last = bits
    u, A = _triple(c, pairs[0], z, phase)
    p, x = pairs[1]
    v, C = _triple(c, pairs[2], t)
    if len(pairs) == 3:
        # Three adders leave low bits u XOR p, v, last. Their carries
        # are u XOR !A, u XOR B, v XOR !C, with parity "pivot".
        # Left tests unanimity of the carries. Right tests agreement
        # of all three low bits with pivot. For 0 or 3 carries the
        # answer is pivot. For 1 or 2 it is pivot only on agreement.
        B = c.AND(p ^ 1, c.XOR(x, u))
        edge = c.XOR(A, B)
        both = c.XOR(edge, C)
        pivot = c.XOR(both, v)
        delta = c.XOR(u, pivot)
        left = c.AND(edge, c.XOR(B, delta) ^ 1)
        right = c.AND(both ^ 1, c.OR(c.XOR(p, delta), c.XOR(last, pivot)) ^ 1)
        return c.XOR(pivot, c.OR(left, right) ^ 1)
    B = c.OR(p, c.XOR(x, u)) ^ 1
    w, D = _triple(c, pairs[3], last)
    q, y = pairs[4]
    E = c.AND(q ^ 1, c.XOR(y, w))
    a, b = c.XOR(u, v), c.XOR(v, w)
    edge = c.XOR(D, E)
    mid = c.XOR(edge, c.AND(c.XOR(p, a) ^ 1, c.XOR(q, b)))
    h, k = c.XOR(mid, a), c.XOR(mid, C)
    left = c.AND(edge, c.XOR(D, c.XOR(b, mid)) ^ 1)
    right = c.AND(k ^ 1, c.XOR(c.OR(A, B) ^ 1, h))
    veto = c.AND(c.AND(A, B), k)
    return c.XOR(u, c.OR(veto, c.XOR(h, c.OR(left, right) ^ 1)) ^ 1)


def _base_even(c, pairs):
    """Handle 16 or 24 inputs using one extra wire in the second column.

    Defer the unit offset to _end. The 9 or 13 resulting wires have
    the same majority threshold as 8 or 12 wires. A half adder, 2 or
    4 MDFAs, one Stockmeyer adder and _end cost 27 or 43 gates. The
    mixed terminal contributes 23-3-1=19 or 39-5-1=33 gates.
    """
    p, x = pairs[0]
    first = c.AND(x, p ^ 1)
    z = p
    carries = []
    for i in range(1, len(pairs) - 3, 2):
        z, token = mdfa(c, z, pairs[i], pairs[i + 1])
        carries.append(token)
    z, second = stockmeyer(c, z, pairs[-3])
    t, token, phase = _end(c, z, *pairs[-2:])
    return _mixed(c, [token] + carries, (t, second, first), phase)


def _reduce(c, pairs, z, phase=None):
    """Majority on h=2*len(pairs)+[z present] encoded inputs.

    Put k=floor(h/2)+1 and d=k mod 2. Then s>=k iff floor((s+d)/2)
    is at least ceil(k/2), the strict majority threshold at height
    floor((h+d)/2). A pair (p,x) has weight x+(x XOR p).
    The number of gates excluding the input XORs is at most
    F(h)=4h-3*bit_length(h)-2*popcount(h)-[h even], less one for an
    incoming phase. The odd bases 5,7 cost 7,13 and the even bases
    16,24 cost 46,76. Each other column costs F(h)-F(next), as follows.

      h mod 4   next       charged cost before any incoming phase saving
          0     h/2        2h-3     (constant start and unused final sum)
          1     (h+1)/2    2h-5     (2h-4 gates, one saved in the next column)
          2     h/2        2h-4     (one-gate start and unused final sum)
          3     (h-1)/2    2h-3     (carry-only final adder)

    For 4k+1 >= 9, use k-1 double adders and _end (six gates), passing
    the saved phase to the next odd height. For 4k+3, use k double
    adders and a three-gate carry. For 4k or 4k+2 only the last low sum
    bit is dead. Starting the former with constant 1 saves two gates on
    its first double adder. The latter starts with a one-gate carry.
    The double adders always cost eight gates before these savings.

    This covers every odd h>=5 and every even h>=10 except 12.
    Indeed, an odd height always yields another odd height and the only
    even heights reaching 8 or 12 by halving are the two even bases.
    At the top level add floor(n/2) gates for the pair parities.
    The separate witnesses for 6,8,12 use 13,21,37 gates in total.
    For 9 and 13 unencoded inputs _mixed beats the bound by one gate.
    """
    h = 2 * len(pairs) + (z is not None)
    assert h >= 5 and h not in (6, 8, 12)
    if h in (5, 7):
        return _five_or_seven(c, pairs, z, phase)
    if h in (16, 24):
        return _base_even(c, pairs)
    carries = []
    single = next_phase = None
    if h % 4 == 2:
        p, x = pairs[0]
        single = c.AND(x, p ^ 1)
        z = p
        pairs = pairs[1:]
    elif h % 4 == 0:
        z = 1
    stop = len(pairs) - (2 if h % 4 == 1 else h % 2)
    for i in range(0, stop, 2):
        z, token = _double(c, z, pairs[i], pairs[i + 1], phase if i == 0 else None)
        carries.append(token)
    if h % 4 == 1:
        single, token, next_phase = _end(c, z, *pairs[-2:])
        carries.insert(0, token)
    elif h % 4 == 3:
        single = stockmeyer_carry(c, z, pairs[-1])
    return _reduce(c, carries, single, next_phase)


def build(n):
    """Construct strict majority without consulting the repository store."""
    assert n >= 2
    if n < 5:
        return small_majority(n)
    c = XAIG(n)
    xs = c.inputs()
    if n == 6:
        result = _six(c)
    elif n in (8, 9, 12, 13):
        # Fixing a zero in an odd majority gives the required even one.
        if n % 2 == 0:
            xs.insert(0, 0)
        pairs = [_token(c, a, b) for a, b in zip(xs[3::2], xs[4::2])]
        result = _mixed(c, pairs, xs[:3])
    else:
        z = xs.pop(0) if n % 2 else None
        pairs = [_token(c, a, b) for a, b in zip(xs[::2], xs[1::2])]
        result = _reduce(c, pairs, z)
    c.outputs = [result]
    return c.cleanup()


def candidates(f, b, n, rng):
    """Expose the uniform construction to the round runner."""
    if f == 'majority' and b == 'b2' and n >= 5:
        yield build(n), 'MDFA with shared phase across columns'
