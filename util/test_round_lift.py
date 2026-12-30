"""Small exhaustive checks for the carry and pin substitution methods."""
import random
import unittest

import round_lift
import round_majority
from spec import spec
from store import best_circuit
from verify import check, check_bdd


class RoundTests(unittest.TestCase):
    def test_substitutions(self):
        rng = random.Random(72)
        for f in ('majority', 'sort', 'sum', 'threshold2', 'threshold3', 'threshold4',
                  'exact2', 'exact3'):
            for source in ([f] if f in ('sort', 'sum') else [f, 'sort', 'sum']):
                for b in ('b2', 'u2'):
                    for n in (7, 8, 11):
                        with self.subTest(f=f, n=n, b=b, source=source):
                            for c, name in round_lift.candidates(f, b, n, rng, source, 8):
                                self.assertTrue(check(c, f, n)[0], name)
                                self.assertTrue(b == 'b2' or c.is_aig())

    def test_live_pair(self):
        # x1 and its complement in two extra pins add exactly one.
        for src in ('sort', 'sum'):
            base = best_circuit(src, 'b2', 10)
            for dual in (0, 1):
                for f in ('exact3', 'majority', 'threshold4', 'exact2'):
                    c = round_lift.build(src, base, f, 8, dual, [(2, 2), (7, 3)])
                    self.assertTrue(check(c, f, 8)[0])

    def test_carry_rounding(self):
        rng = random.Random(100)
        for n in list(range(7, 18)) + [25, 26, 27, 28]:
            for f, b in [('majority', 'u2'), ('majority', 'b2'),
                         ('exact3', 'u2'), ('threshold4', 'u2')]:
                rows = list(round_majority.candidates(f, b, n, rng))
                self.assertGreaterEqual(len(rows), 2)
                for c, name in rows:
                    with self.subTest(f=f, n=n, b=b, name=name):
                        self.assertEqual((c.n, len(c.outputs)), (n, 1))
                        self.assertTrue(check_bdd(c, spec(f, n))[0])
                        self.assertTrue(b == 'b2' or c.is_aig())


if __name__ == '__main__':
    unittest.main()
