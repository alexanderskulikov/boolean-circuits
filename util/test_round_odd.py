"""Weighted terminal truth table and its composition with odd carry columns."""

from itertools import product
from random import Random
import unittest

from exact import check_rows
from round_odd import build, candidates, weighted_five, weighted_six
from spec import spec
from store import best_size
from verify import check_bdd
from xaig import XAIG


class OddMajorityTests(unittest.TestCase):
    def test_weighted_threshold(self):
        for n, fn, size in [(5, weighted_five, 9), (6, weighted_six, 14)]:
            c = XAIG(n)
            c.outputs = [fn(c, c.inputs()[:-1], c.input(n))]
            rows = [(x, (int(sum(x) + x[-1] >= 4),)) for x in product((0, 1), repeat=n)]
            self.assertTrue(check_rows(c, rows))
            self.assertTrue(c.is_aig())
            self.assertEqual(c.size(), size)

    def test_odd_columns(self):
        for n in range(5, 64):
            if n % 8 < 5:
                continue
            c = build(n)
            t = n // 8
            terminal = 0 if not t else best_size('majority', 'u2', 2 * t + 1)
            self.assertEqual(c.size(), 42 * t + {5: 12, 6: 16, 7: 21}[n % 8] + terminal)
            self.assertTrue(c.is_aig())
            self.assertTrue(check_bdd(c, spec('majority', n))[0], n)
        self.assertTrue(check_bdd(build(23, Random(12)), spec('majority', 23))[0])

    def test_extra_column(self):
        for n in [17, 33, 34, 35, 41, 42, 43, 44, 57, 58, 59, 60]:
            ((c, _),) = candidates('majority', 'u2', n, None)
            if n == 17:
                self.assertEqual(c.size(), 80)
            self.assertTrue(c.is_aig())
            self.assertTrue(check_bdd(c, spec('majority', n))[0], n)


if __name__ == '__main__':
    unittest.main()
