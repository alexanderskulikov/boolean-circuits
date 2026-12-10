"""Fourth-threshold collision identity and the smaller all-n recurrence."""

import itertools
import unittest

from spec import spec
from uniform_collision import depth
from uniform_collision_four import build, bound, guaranteed_saving, plan
from uniform_multipartite import four_bound
from verify import check_bdd


class CollisionFourTests(unittest.TestCase):
    def test_flag_identity_every_small_assignment(self):
        for n in range(1,13):
            for xs in itertools.product((0,1),repeat=n):
                stage=list(xs);first=[];second=[]
                while len(stage)>1:
                    m=len(stage)//2
                    aa=[stage[2*i]&stage[2*i+1]for i in range(m)]
                    first.append(int(any(aa)));second.append(int(sum(aa)>=2))
                    stage=[stage[2*i]|stage[2*i+1]for i in range(m)]+stage[2*m:]
                three=int(sum(first)>=2)
                four=int(sum(first)>=3 or any(second))
                self.assertEqual(three,int(sum(xs)>=3))
                self.assertEqual(four,int(sum(xs)>=4))
                self.assertEqual(int(three and not four),int(sum(xs)==3))

    def test_complete_compositions(self):
        for n in list(range(1,49))+[63,64,127,128]:
            for basis in ('b2','u2'):
                for function in ('exact3','threshold4','joint34'):
                    c=build(n,function,basis)
                    tables=([spec('exact3',n)[0],spec('threshold4',n)[0]]
                            if function=='joint34'else spec(function,n))
                    self.assertTrue(check_bdd(c,tables)[0],(n,basis,function))
                    self.assertLessEqual(c.size(),bound(n,function))
                    self.assertTrue(basis=='b2'or c.is_aig())

    def test_universal_integer_saving_with_rounding(self):
        # four_bound instantiates O(n^(1/6)) auxiliary macros for counting;
        # 2^60 already exercises exact integers beyond floating precision.
        for n in list(range(5,4097))+[2**q+d for q in (20,40,60)
                                    for d in (-1,0,1,123)]:
            counts=plan(n);ell=depth(n)
            self.assertEqual(len(counts),ell)
            self.assertEqual(sum(counts),n-1)
            self.assertGreaterEqual(four_bound(n)-bound(n,'threshold4'),guaranteed_saving(n))
            self.assertGreaterEqual(guaranteed_saving(n),2*ell-2*depth(ell)+4)


if __name__=='__main__':
    unittest.main()
