"""Check the graph identity, joint outputs and composed symmetric functions."""

import itertools
import unittest

from exact import check_rows
from spec import spec
from uniform_multipartite import (balanced_parts, build, four_bound, joint_bound,
                                  joint_multipartite, multipartite_cost, sixth_root)
from verify import check_bdd
from xaig import XAIG


class MultipartiteTests(unittest.TestCase):
    def test_graph_identity_with_every_small_assignment(self):
        # Force p>=3 even when a smaller grid would win the size comparison.
        for n in range(4,11):
            for p in range(3,min(n,6)+1):
                parts = balanced_parts(n,p)
                c = XAIG(n)
                c.outputs = list(joint_multipartite(c,c.inputs(),parts))
                rows = [(xs,(int(any(xs)),int(sum(xs)>=2)))
                        for xs in itertools.product((0,1),repeat=n)]
                self.assertTrue(check_rows(c,rows),(n,parts))
                self.assertTrue(c.is_aig())

    def test_joint_functions_and_family_bounds(self):
        for n in list(range(1,41))+[63,64,127]:
            for function in ('joint12','joint4','exact3','threshold4'):
                c = build(n,function)
                tables = ([[int(s>=j) for s in range(n+1)] for j in (1,2)] if function=='joint12' else
                          [[int(s>=j) for s in range(n+1)] for j in range(1,5)] if function=='joint4' else
                          spec(function,n))
                self.assertTrue(check_bdd(c,tables)[0],(n,function))
                bound = joint_bound(n)[0] if function=='joint12' else four_bound(n)+(function=='exact3')
                self.assertLessEqual(c.size(),bound,(n,function))
            for function in ('exact3','threshold4'):
                c = build(n,function,'b2')
                self.assertTrue(check_bdd(c,spec(function,n))[0],(n,function,'b2'))

    def test_integer_root_and_unbounded_parameter_choice(self):
        for a in range(1,50):
            self.assertEqual(sixth_root(a**6),a)
            self.assertEqual(sixth_root(a**6-1),a-1)
        # The parameter is allowed to grow, essential for sqrt(2n), rather
        # than extrapolating a construction with a fixed number of parts.
        n = 20**6
        self.assertEqual(sixth_root(n),20)
        self.assertLessEqual(joint_bound(n)[0],multipartite_cost(n,balanced_parts(n,20)))
        # A second growing choice is necessary for the explicit optimal
        # n^(1/3) coefficient in the bootstrapped upper envelope.
        n=2*14**6
        self.assertEqual(sixth_root(n//2),14)
        self.assertLessEqual(joint_bound(n)[0],multipartite_cost(n,balanced_parts(n,14)))


if __name__ == '__main__':
    unittest.main()
