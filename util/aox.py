"""Uniform constructions for AOX = (AND, OR, XOR) of n inputs.

B2, size 2.5n + O(1):  q_i = x_i XOR x_{i+1} (i < n);  E = AND of NOT q_i
("all inputs equal");  AND = E AND x_1,  OR = NOT(E AND NOT x_1);
XOR = q_1 XOR q_3 XOR q_5 ... (and x_n when n is odd).
Size (5n-4)/2 for even n and (5n-3)/2 for odd n.

U2, size 4n + O(1):  every pair gives (a AND b, a OR b, (a OR b) AND NOT(a AND b))
with 3 gates; triples (A, O, X) of blocks are merged with 1 + 1 + 3 gates.

Usage: python aox.py   (stores the constructions for 2 <= n <= 63 if smaller)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from spec import NS, output_names  # noqa: E402


def balanced(c, op, ls):
    ls = list(ls)
    while len(ls) > 1:
        ls = [op(ls[i], ls[i + 1]) if i + 1 < len(ls) else ls[i] for i in range(0, len(ls), 2)]
    return ls[0]


def u2_xor(c, a, b):
    o = c.OR(a, b)
    d = c.AND(a, b)
    return c.AND(o, c.NOT(d)), d, o


def aox_b2(n):
    c = XAIG(n)
    x = c.inputs()
    q = [c.XOR(x[i], x[i + 1]) for i in range(n - 1)]
    e = balanced(c, c.AND, [c.NOT(v) for v in q])
    par = q[0::2] + ([x[-1]] if n % 2 else [])
    c.outputs = [c.AND(e, x[0]), c.NOT(c.AND(e, c.NOT(x[0]))), balanced(c, c.XOR, par)]
    c.output_names = output_names('aox', n)
    return c


def aox_u2(n):
    c = XAIG(n)
    x = c.inputs()
    blocks = []
    for i in range(0, n - 1, 2):
        xr, a, o = u2_xor(c, x[i], x[i + 1])
        blocks.append((a, o, xr))
    if n % 2:
        blocks.append((x[-1], x[-1], x[-1]))
    while len(blocks) > 1:
        nb = []
        for i in range(0, len(blocks), 2):
            if i + 1 == len(blocks):
                nb.append(blocks[i])
                continue
            (a1, o1, x1), (a2, o2, x2) = blocks[i], blocks[i + 1]
            nb.append((c.AND(a1, a2), c.OR(o1, o2), u2_xor(c, x1, x2)[0]))
        blocks = nb
    c.outputs = list(blocks[0])
    c.output_names = output_names('aox', n)
    return c


def formula(basis, n):
    if basis == 'b2':
        return (5 * n - 4) // 2 if n % 2 == 0 else (5 * n - 3) // 2
    return 4 * n - 5 if n % 2 == 0 else 4 * n - 4


if __name__ == '__main__':
    from store import save
    for n in NS:
        for basis, build in (('b2', aox_b2), ('u2', aox_u2)):
            c = build(n)
            assert c.size() == formula(basis, n), (basis, n, c.size())
            save(c, 'aox', basis, n, 'uniform construction (util/aox.py)')
