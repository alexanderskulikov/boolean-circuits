"""Functional tests for the MDFA carry graph and partial-matchings search."""

import random
import unittest

from round_counter import (_exact3_tail, _grid, _threshold4_tail, _with_tail,
                           build, candidates, multipartite_bound)
from exact import check_rows
from itertools import product
from spec import spec
from verify import check_bdd
from xaig import XAIG


class RoundCounterTests(unittest.TestCase):
    def test_weighted_tail(self):
        c = XAIG(6)
        c.outputs = [_exact3_tail(c, *c.inputs())]
        self.assertEqual(c.size(), 12)
        rows = [(x, (int(sum(x) + x[-1] == 3),)) for x in product((0, 1), repeat=6)]
        self.assertTrue(check_rows(c, rows))
        c = XAIG(5)
        c.outputs = [_threshold4_tail(c, *c.inputs())]
        self.assertEqual(c.size(), 9)
        rows = [(x, (int(sum(x) + x[-1] >= 4),)) for x in product((0, 1), repeat=5)]
        self.assertTrue(check_rows(c, rows))
        for f, start in (('exact3', 13), ('threshold4', 12)):
            for n in range(start, 64, 4):
                c = _with_tail(f, n, None)
                self.assertTrue(check_bdd(c, spec(f, n))[0], n)

    def test_graph_decoders(self):
        rng = random.Random(127)
        for m in range(1, 18):
            for f in ('exact1', 'threshold2'):
                for source in (None, rng):
                    c = XAIG(m)
                    c.outputs = [_grid(c, c.inputs(), f == 'exact1', source)]
                    self.assertTrue(check_bdd(c, spec(f, m))[0], (m, f))

    def test_mdfa_column(self):
        for f in ('threshold4', 'exact3'):
            for n in list(range(3, 20)) + [36, 39, 49, 52, 55, 60, 63]:
                for multipartite in (False, True):
                    c = build(f, n, multipartite=multipartite)
                    self.assertTrue(c.topo_ok())
                    if multipartite:
                        self.assertLessEqual(c.size(), multipartite_bound(f, n))
                    self.assertTrue(check_bdd(c, spec(f, n))[0], (n, f, multipartite))
            self.assertLessEqual(build(f, 63).size(), 223)

    def test_stored_compositions(self):
        rng = random.Random(194)
        for f in ('exact2', 'threshold3', 'exact3', 'threshold4'):
            for b in ('b2', 'u2'):
                for n in (6, 12, 19, 34, 57):
                    variants = list(candidates(f, b, n, rng))
                    self.assertTrue(variants)
                    for c, name in variants:
                        self.assertTrue(b == 'b2' or c.is_aig())
                        self.assertEqual(len(c.outputs), 1)
                        self.assertTrue(check_bdd(c, spec(f, n))[0], (f, b, n, name))


if __name__ == '__main__':
    unittest.main()
