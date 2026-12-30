"""Exhaustive block checks and full BDD checks for balanced MOD4."""

import unittest
from itertools import product
from random import Random

from exact import check_rows
from round_mod import _adder, _gray4, _odd_terminal, candidates
from spec import spec
from verify import check_bdd
from xaig import XAIG


class ResidueTests(unittest.TestCase):
    def test_gray4(self):
        c = XAIG(4)
        c.outputs = list(_gray4(c, c.inputs()))
        self.assertEqual(c.size(), 12)
        self.assertTrue(c.is_aig())
        codes = [(0, 0), (0, 1), (1, 1), (1, 0)]
        rows = [(x, codes[sum(x) % 4]) for x in product((0, 1), repeat=4)]
        self.assertTrue(check_rows(c, rows))

    def test_adder(self):
        c = XAIG(3)
        c.outputs = list(_adder(c, *c.inputs()))
        self.assertEqual(c.size(), 7)
        self.assertTrue(c.is_aig())
        rows = [(x, (sum(x) % 2, sum(x) // 2)) for x in product((0, 1), repeat=3)]
        self.assertTrue(check_rows(c, rows))

    def test_odd_terminal(self):
        c = XAIG(6)
        c.outputs = [_odd_terminal(c, c.inputs()[:5], c.inputs()[5])]
        self.assertEqual(c.size(), 19)
        self.assertTrue(c.is_aig())
        rows = [(x, (int((sum(x[:5]) + 2 * x[5]) % 4 == 0),))
                for x in product((0, 1), repeat=6)]
        self.assertTrue(check_rows(c, rows))

    def test_mod4_eight(self):
        (c, _), = candidates('mod4', 'u2', 8, None)
        self.assertEqual(c.size(), 31)
        rows = [(x, (int(sum(x) % 4 == 0),)) for x in product((0, 1), repeat=8)]
        self.assertTrue(check_rows(c, rows))

    def test_family(self):
        rng = Random(20261230)
        for n in range(8, 65):
            with self.subTest(n=n):
                (c, _), = candidates('mod4', 'u2', n, rng)
                self.assertEqual(c.size(), 5 * n - 8 - (n == 8 or n % 2 == 1))
                self.assertTrue(c.is_aig() and c.topo_ok())
                self.assertEqual((c.n, len(c.outputs)), (n, 1))
                self.assertTrue(check_bdd(c, spec('mod4', n))[0])


if __name__ == '__main__':
    unittest.main()
