"""Exact regression checks for the carry-column sorter."""

import random
import unittest

from round_sort import _compose_encoded, _pairs, candidates
from spec import spec
from store import best_size
from verify import check_bdd, simulate_chunk
from xaig import XAIG


class CarrySortTests(unittest.TestCase):
    def test_all_polarities_of_a_paired_input(self):
        # A parity and all four signed conjunctions use both x and y.
        # A further use of x forces the pivot, in both possible orders.
        for pivot in (1, 2):
            child = XAIG(2)
            x, y = child.inputs()
            child.outputs = [child.input(pivot), child.XOR(x, y)] + [
                child.AND(x ^ s, y ^ t) for s in (0, 1) for t in (0, 1)]
            self.assertEqual(list(_pairs(child)), [(pivot, 3 - pivot)])
            c = XAIG(2)
            p = c.XOR(x, y)
            c.outputs = _compose_encoded(c, child, {pivot: c.input(pivot)},
                                         {(1, 2): (p, c.input(pivot), pivot)})
            # Compare the truth tables of every signed conjunction.
            self.assertEqual([int(a[0]) for a in simulate_chunk(c, 2, 0)],
                             [int(a[0]) for a in simulate_chunk(child, 2, 0)])

    def test_multiple_stopping_points(self):
        rng = random.Random(88)
        for b in ('b2', 'u2'):
            for n in (4, 5, 6, 9, 10, 13, 16, 18, 19, 20, 22, 24, 28, 29):
                rows = list(candidates('sort', b, n, rng))
                self.assertTrue(rows)
                self.assertEqual(rows[0][0].size(), min(d.size() for d, _ in rows))
                for c, label in rows:
                    with self.subTest(basis=b, n=n, label=label):
                        self.assertEqual((c.n, len(c.outputs)), (n, n))
                        self.assertTrue(b == 'b2' or c.is_aig())
                        self.assertTrue(check_bdd(c, spec('sort', n))[0])

    def test_two_weight_one_inputs(self):
        rows = list(candidates('sort', 'u2', 10, random.Random(7)))
        self.assertLessEqual(rows[0][0].size(), 56)

    def test_u2_bound_from_small_sorters(self):
        rng = random.Random(17)
        for n in range(4, 64):
            bound = 9*n - 5*n.bit_length() - 4*n.bit_count() - 4
            if n < 8:
                size = best_size('sort', 'u2', n)
            else:
                size = next(candidates('sort', 'u2', n, rng))[0].size()
            self.assertLessEqual(size, bound, n)


if __name__ == '__main__':
    unittest.main()
