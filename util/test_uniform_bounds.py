"""Functional regression checks for the uniform constructions."""

import itertools
import json
from pathlib import Path
import unittest

from chain import deser
from consequences import block_rows
from exact import check_rows
from spec import spec
from store import REPO
from uniform_bounds import (PERIODIC, build_exact, build_low, build_periodic,
                            compare_constant, exact2_bound, exact2_b2_bound,
                            build_exact2_b2, periodic_certificate,
                            sampled_rows)
from verify import check_bdd
from xaig import XAIG


class UniformBoundsTests(unittest.TestCase):
    def test_joint_thresholds_on_every_small_input(self):
        for n in range(1, 10):
            c = build_low(n, 4)
            rows = [(xs, tuple(int(sum(xs) >= j) for j in range(1, 5)))
                    for xs in itertools.product((0, 1), repeat=n)]
            self.assertTrue(c.is_aig())
            self.assertTrue(check_rows(c, rows), n)

    def test_exact_functions_and_closed_exact2_bound(self):
        for n in range(1, 81):
            for j in (2, 3):
                c = build_exact(n, j)
                self.assertTrue(check_bdd(c, spec('exact%d' % j, n))[0], (n, j))
                if j == 2:
                    self.assertLessEqual(c.size(), exact2_bound(n), n)

    def test_odd_large_sizes_and_critical_weights(self):
        for n in (33, 65, 257):
            c = build_low(n, 4)
            tables = [spec('threshold%d' % j, n)[0] for j in range(1, 5)]
            self.assertTrue(check_rows(c, list(sampled_rows(n, tables))), n)

    def test_xor_terminal_complete_exact2_functions_and_bound(self):
        for n in list(range(1,81))+[127,128,255,256]:
            c=build_exact2_b2(n)
            self.assertTrue(check_bdd(c,spec('exact2',n))[0],n)
            self.assertLessEqual(c.size(),exact2_b2_bound(n),n)
        # The terminal is valid for all possible threshold/flag triples
        # which can arise, including the implication THR3(u)=>THR2(u).
        for u in range(9):
            for a in range(u+1):
                t2,t3,a1=(u>=2),(u>=3),(a>=1)
                self.assertEqual((t2^a1) and not t3,u+a==2,(u,a))

    def test_periodic_seeds_and_full_relations(self):
        for name, (_, formula) in PERIODIC.items():
            cert = periodic_certificate(name)
            f, basis = name.split('_')
            lib = json.loads((Path(REPO) / 'util/blocks' / (name + '.json')).read_text())
            keys = set(cert['cycle'] + [k for s in cert['seeds'] for k in s['keys']])
            for key in keys:
                c = deser(lib[key]['c'])
                self.assertTrue(check_rows(c, list(block_rows(f, key))), (name, key))
                self.assertTrue(basis != 'u2' or c.is_aig())
            for n in range(cert['start'], cert['start'] + 4*cert['period']):
                c = build_periodic(cert, n)
                self.assertLessEqual(c.size(), formula(n))
                self.assertTrue(check_bdd(c, spec(f, n))[0], (name, n))

    def test_comparison_for_all_small_constants(self):
        for m in range(1, 7):
            for threshold in range(1, 1 << m):
                c = XAIG(m)
                c.outputs = [compare_constant(c, c.inputs(), threshold)]
                z = (threshold & -threshold).bit_length() - 1
                self.assertEqual(c.size(), m-z-1)
                rows = [(xs, (int(sum(x << i for i, x in enumerate(xs)) >= threshold),))
                        for xs in itertools.product((0, 1), repeat=m)]
                self.assertTrue(check_rows(c, rows), (m, threshold))


if __name__ == '__main__':
    unittest.main()
