"""Exhaustive block checks and size accounting for the shared-phase construction."""

import unittest
from itertools import product
from random import Random

from exact import check_rows
from mdfa_terminals import majority_bound as old_bound
from round_majority_b2 import _double, _end, _five_or_seven, _mixed, build, majority_bound
from spec import spec
from verify import check_bdd
from xaig import XAIG


def _weight(p, x):
    return x + (x ^ p)


class SharedPhaseTests(unittest.TestCase):
    def test_end(self):
        c = XAIG(5)
        z, p, x, q, y = c.inputs()
        t, token, phase = _end(c, z, (p, x), (q, y))
        c.outputs = [t, *token, phase]
        self.assertEqual(c.size(), 6)
        rows = []
        for xs in product((0, 1), repeat=5):
            z, p, x, q, y = xs
            v = p ^ z
            t = (_weight(p, x) + z) // 2
            flag = q | (y ^ v)
            phase = t ^ v
            total = _weight(p, x) + _weight(q, y) + z + 1
            self.assertEqual(t + _weight(flag, y), total // 2)
            self.assertTrue(flag or phase == (t ^ y))
            rows.append((xs, (t, flag, y, phase)))
        self.assertTrue(check_rows(c, rows))

    def test_double_with_shared_phase(self):
        c = XAIG(6)
        z, p, x, q, y, phase = c.inputs()
        bit, token = _double(c, z, (p, x), (q, y), phase)
        c.outputs = [bit, *token]
        self.assertEqual(c.size(), 7)
        rows = []
        for xs in product((0, 1), repeat=6):
            z, p, x, q, y, phase = xs
            if p or phase == (x ^ z):
                total = _weight(p, x) + _weight(q, y) + z
                rows.append((xs, {(total % 2, a, b)
                                  for a, b in product((0, 1), repeat=2)
                                  if _weight(a, b) == total // 2}))
        self.assertTrue(check_rows(c, rows))

    def test_encoded_terminals(self):
        for n, gates in [(5, 7), (7, 13), (9, 20), (13, 34)]:
            for shared in (False, True):
                with self.subTest(n=n, shared=shared):
                    c = XAIG(n + shared)
                    wires = c.inputs()
                    phase = wires.pop() if shared else None
                    bits = 1 if n < 9 else 3
                    pairs = list(zip(wires[bits::2], wires[bits + 1::2]))
                    if n < 9:
                        c.outputs = [_five_or_seven(c, pairs, wires[0], phase)]
                    else:
                        c.outputs = [_mixed(c, pairs, wires[:bits], phase)]
                    self.assertEqual(c.size(), gates - shared)
                    rows = []
                    for xs in product((0, 1), repeat=c.n):
                        if shared and not xs[bits] and xs[-1] != xs[bits + 1] ^ xs[0]:
                            continue
                        total = sum(xs[:bits]) + sum(_weight(xs[i], xs[i + 1])
                                                     for i in range(bits, n, 2))
                        rows.append((xs, (total > n // 2,)))
                    self.assertTrue(check_rows(c, rows))

    def test_column_charges(self):
        def cost(n):
            return majority_bound(n) - n // 2

        for h in range(9, 10001):
            d = (h // 2 + 1) % 2
            child = (h + d) // 2
            self.assertEqual(cost(h) - cost(child), 2 * h - (3, 5, 4, 3)[h % 4], h)

    def test_family(self):
        for n in [*range(2, 129), 255, 256, 511, 512, 1000, 1024]:
            c = build(n)
            self.assertTrue(c.topo_ok())
            self.assertEqual((c.n, len(c.outputs)), (n, 1))
            self.assertLessEqual(c.size(), majority_bound(n) - (n in (9, 13)), n)
            self.assertLessEqual(majority_bound(n), old_bound(n), n)
            if n <= 32 or n in (48, 49, 63):
                self.assertTrue(check_bdd(c, spec('majority', n))[0], n)

    def test_large_boundaries(self):
        rng = Random(20261230)
        for n in (255, 256, 511, 512, 1000, 1024):
            c = build(n)
            for weight in range(n // 2 - 1, n // 2 + 3):
                bits = [1] * weight + [0] * (n - weight)
                for _ in range(4):
                    rng.shuffle(bits)
                    self.assertTrue(check_rows(c, [(bits, (weight > n // 2,))]), (n, weight))


if __name__ == '__main__':
    unittest.main()
