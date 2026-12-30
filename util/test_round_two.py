"""Verify the reachable-weight decoder and complete incidence circuits."""

import itertools
import random
import unittest

from exact import check_rows
from round_two import _decoder, candidates, emit
from spec import spec
from verify import check_bdd
from xaig import XAIG


class RoundTwoTests(unittest.TestCase):
    def test_existing_wires(self):
        c = XAIG(15)
        xs = c.inputs()
        self.assertEqual(emit(c, []), 0)
        self.assertEqual(emit(c, xs[:1]), 0)
        c.outputs = [emit(c, tuple(reversed(xs)))]
        self.assertEqual(c.size(), 36)
        self.assertTrue(check_bdd(c, spec('threshold2', 15))[0])

    def test_decoders(self):
        for basis, p, size in [('u2', 3, 2), ('u2', 5, 10), ('b2', 5, 9), ('b2', 6, 12)]:
            rows = [(xs, (int(sum(xs) >= 3),)) for xs in itertools.product((0, 1), repeat=p)
                    if sum(xs) != 1]
            for variant in (False, True):
                c = XAIG(p)
                c.outputs = [_decoder(c, c.inputs(), basis, variant)]
                self.assertEqual(c.size(), size)
                self.assertTrue(check_rows(c, rows))

    def test_thresholds(self):
        rng = random.Random(64)
        sizes = {15: 36, 20: 48, 26: 62, 33: 78, 34: 81}
        for basis in ('u2', 'b2'):
            for n in range(2, 64):
                variants = list(candidates('threshold2', basis, n, rng))
                self.assertEqual(len(variants), 2)
                for c, name in variants:
                    self.assertTrue(basis == 'b2' or c.is_aig())
                    self.assertEqual(len(c.outputs), 1)
                    self.assertTrue(check_bdd(c, spec('threshold2', n))[0], (n, basis, name))
                if basis == 'b2' and n in sizes:
                    self.assertLessEqual(variants[0][0].size(), sizes[n])


if __name__ == '__main__':
    unittest.main()
