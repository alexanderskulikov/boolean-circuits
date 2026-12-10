"""Check MDFA arithmetic, every dropped-bit position and the all-n costs."""

import itertools
import unittest

from exact import check_rows
from mdfa_bounds import (mdfa,stockmeyer,sum_bound,high_sum_bound,build_sum,
                        leading_ten,majority_bound,build_majority)
from spec import spec
from verify import check_bdd
from xaig import XAIG


class MDFABoundTests(unittest.TestCase):
    def test_local_arithmetic_on_every_code(self):
        c=XAIG(5);z,xy1,x1,xy2,x2=c.inputs()
        p,w=mdfa(c,z,[xy1,x1],[xy2,x2]);c.outputs=[p]+w
        rows=[]
        for xs in itertools.product((0,1),repeat=5):
            zz,a,x,b,y=xs;total=zz+x+(x^a)+y+(y^b)
            allowed=frozenset((total%2,xy,xx) for xy,xx in itertools.product((0,1),repeat=2)
                              if xx+(xx^xy)==total//2)
            rows.append((xs,allowed))
        self.assertEqual(c.size(),8);self.assertTrue(check_rows(c,rows))
        c=XAIG(3);z,xy,x=c.inputs();c.outputs=list(stockmeyer(c,z,[xy,x]))
        rows=[((z,xy,x),((z+x+(x^xy))%2,(z+x+(x^xy))//2))
              for z,xy,x in itertools.product((0,1),repeat=3)]
        self.assertEqual(c.size(),4);self.assertTrue(check_rows(c,rows))

    def test_each_retained_word_and_special_leading_ten_column(self):
        for n in range(1,65):
            for drop in range(n.bit_length()):
                c=build_sum(n,drop)
                self.assertTrue(check_bdd(c,spec('sum',n)[drop:])[0],(n,drop))
                self.assertLessEqual(c.size(),high_sum_bound(n,drop),(n,drop))
        for n in range(2,100001):
            p=n//2;column_cost=0;single=n%2
            while p:
                if p==1 and not single:column_cost+=1
                else:column_cost+=4*p-2*(not single)
                single=p%2;p//=2
            self.assertEqual(n//2+column_cost,sum_bound(n),n)

    def test_majority_and_stronger_displayed_bound(self):
        for n in range(2,161):
            c=build_majority(n)
            self.assertTrue(check_bdd(c,spec('majority',n))[0],n)
            self.assertLessEqual(c.size(),majority_bound(n),n)
            m=n.bit_length();k=n//2+1;z=(k & -k).bit_length()-1
            self.assertLess(majority_bound(n),4.5*n-m-z-1,n)
            if n>=3:
                self.assertEqual(majority_bound(n),4*n+n//2-m-2*n.bit_count()-2*z-leading_ten(n)-1)
        for m in range(2,12):
            n=2**m-1
            self.assertEqual(2*sum_bound(n),9*n-8*m-1)
            self.assertEqual(2*majority_bound(n),9*n-10*m+1)


if __name__=='__main__':unittest.main()
