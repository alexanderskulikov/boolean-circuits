"""Small exact checks for local rewrites and the antichain decoder."""

import random
import unittest

import round_rewrite as rw
from verify import check
from xaig import XAIG


class RewriteTests(unittest.TestCase):
    def test_pivot_relation_and_sat_counterexample(self):
        c = XAIG(3)
        a, b, d = c.inputs()
        p, q = c.AND(a, b), c.AND(a, d)
        c.outputs = [c.XOR(p, q)]
        cols, mask = rw._sample(c, random.Random(1))
        vals = rw._simulate(c, cols, mask)
        pivots = (p >> 1, q >> 1)
        bad = rw._failures(c, vals, mask, pivots)
        self.assertEqual(bad[0], bad[3])
        self.assertEqual(bad[1], bad[2])
        self.assertEqual(bad[0] ^ bad[1], mask)

        affected = set(pivots) | {c.outputs[0] >> 1}
        both = rw._apply(c, pivots, affected, (p ^ 1, q ^ 1))
        self.assertIs(rw._check(both, c.outputs), True)
        one = rw._apply(c, pivots, affected, (p ^ 1, q))
        self.assertIs(type(rw._check(one, c.outputs)), int)

    def test_relation_synthesis(self):
        divs = [(2, 0b1010), (4, 0b1100)]
        xor = [0b0110, 0b1001]
        rng = random.Random(10)
        self.assertIsNone(rw._synthesize(divs, xor, 15, 1, False, rng, {}, 500))
        es = rw._synthesize(divs, xor, 15, 1, True, rng, {}, 500)
        self.assertEqual(es, [(rw.XOR, 2, 4, 0)])

    def test_redundant_product(self):
        for basis in ('b2', 'u2'):
            c = XAIG(3)
            a, b, d = c.inputs()
            c.outputs = [c.OR(c.AND(a, b), c.AND(a, d))]
            variants = list(rw.candidates(c, basis, random.Random(0), seconds=1))
            self.assertTrue(any(x.size() == 2 for x, _ in variants))
            for variant, _ in variants:
                self.assertTrue(variant.topo_ok())
                if basis == 'u2':
                    self.assertTrue(variant.is_aig())
                cols, mask = rw._sample(c, random.Random(4))
                self.assertEqual(_output(c, cols, mask), _output(variant, cols, mask))

    def test_collision_colorings(self):
        self.assertIsNone(rw._split((3, 3, 2)))
        self.assertIsNotNone(rw._split((21, 21, 4, 4, 4, 1)))
        for f, n, bound in [('exact3', 55, 254), ('exact3', 60, 277), ('threshold4', 56, 257)]:
            c, _ = next(rw.collision_candidates(f, 'u2', n))
            self.assertTrue(c.is_aig())
            self.assertLessEqual(c.size(), bound)
            self.assertTrue(check(c, f, n)[0])


def _output(c, cols, mask):
    v = c.outputs[0]
    return rw._simulate(c, cols, mask)[v >> 1] ^ (mask if v & 1 else 0)


if __name__ == '__main__':
    unittest.main()
