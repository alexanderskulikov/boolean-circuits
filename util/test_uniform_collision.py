"""Collision classification, full specifications and exact integer counts."""

import itertools
import unittest

from exact import check_rows
from spec import spec
from uniform_collision import (auxiliary_bound, build, collision_flags, depth,
                               family_bound, front_bound)
from verify import check_bdd
from xaig import XAIG


class CollisionTests(unittest.TestCase):
    def test_every_small_front_assignment(self):
        for n in range(1,13):
            c = XAIG(n)
            c.outputs = collision_flags(c,c.inputs())
            self.assertEqual(len(c.outputs),depth(n))
            self.assertLessEqual(c.size(),front_bound(n))
            rows = []
            for xs in itertools.product((0,1), repeat=n):
                stage = list(xs)
                flags = []
                while len(stage)>1:
                    m = len(stage)//2
                    flags.append(int(any(stage[2*i] and stage[2*i+1] for i in range(m))))
                    stage = [stage[2*i] | stage[2*i+1] for i in range(m)] + stage[2*m:]
                self.assertEqual(int(sum(xs)>=2),int(sum(flags)>=1))
                self.assertEqual(int(sum(xs)>=3),int(sum(flags)>=2))
                rows.append((xs,tuple(flags)))
            self.assertTrue(check_rows(c,rows),n)

    def test_full_compositions(self):
        for n in list(range(1,49))+[63,64,127,128]:
            for basis in ('b2','u2'):
                for function in ('joint23','exact2','threshold3'):
                    c = build(n,function,basis)
                    tables = ([spec('threshold2',n)[0],spec('threshold3',n)[0]]
                              if function=='joint23' else spec(function,n))
                    self.assertTrue(check_bdd(c,tables)[0],(n,basis,function))
                    self.assertLessEqual(c.size(),family_bound(n,function))
                    self.assertTrue(basis=='b2' or c.is_aig())

    def test_rounding_and_large_integer_accounting(self):
        ns = list(range(2,2049))+[2**q+d for q in (31,64,127,256)
                                 for d in (-1,0,1,13)]
        for n in ns:
            stage=n;cost=0;levels=0
            while stage>1:
                m=stage//2
                cost+=3*m-1
                stage-=m
                levels+=1
            self.assertEqual(levels,depth(n))
            self.assertEqual(cost-1,front_bound(n))
            if n>=3:
                self.assertEqual(family_bound(n,'exact2'),front_bound(n)+auxiliary_bound(levels)+1)


if __name__=='__main__':
    unittest.main()
