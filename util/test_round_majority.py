"""Exhaustive carry checks and composition with the current stored terminals."""

import unittest
from itertools import product
from random import Random

from exact import check_rows
from round_majority import _last_four, candidates
from spec import spec
from verify import check_bdd
from xaig import XAIG


class CarryColumnTests(unittest.TestCase):
    def test_ordered_carries(self):
        for offset in (0, 1):
            c = XAIG(4)
            c.outputs = list(_last_four(c, c.inputs(), offset))
            rows = []
            for x in product((0, 1), repeat=4):
                w = sum(x) + offset
                rows.append((x, (int(w >= 2), int(w >= 4))))
            self.assertTrue(check_rows(c, rows))
            self.assertTrue(c.is_aig())
            self.assertEqual(c.size(), 8)

    def test_stored_terminals(self):
        rng = Random(221)
        for f, b in [('majority', 'b2'), ('majority', 'u2'),
                     ('threshold4', 'u2'), ('exact3', 'u2')]:
            # Randomly permuted terminals can have very large intermediate
            # BDDs. Check each remainder here and verify large records on disk.
            for n in list(range(7, 16)) + [17, 20, 23, 24]:
                variants = list(candidates(f, b, n, rng))
                self.assertTrue(variants)
                for c, label in variants:
                    with self.subTest(f=f, b=b, n=n, label=label):
                        self.assertTrue(c.topo_ok())
                        self.assertTrue(b == 'b2' or c.is_aig())
                        self.assertTrue(check_bdd(c, spec(f, n))[0])


if __name__ == '__main__':
    unittest.main()
