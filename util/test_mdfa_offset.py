"""Independently verify the offset terminal, recurrence, and thresholds."""

import itertools
import unittest

from exact import check_rows
from mdfa_offset import (plus_one_token,build_threshold,column_cost,offset_bound,
                         offset_majority_bound,build_majority,majority_bound)
from mdfa_bounds import majority_bound as previous_bound,leading_ten
from spec import spec
from verify import check_bdd
from xaig import XAIG


class MDFAOffsetTests(unittest.TestCase):
    def test_two_gate_terminal_on_all_codes(self):
        c=XAIG(3);z,xy,x=c.inputs();c.outputs=plus_one_token(c,z,[xy,x])
        rows=[]
        for z,xy,x in itertools.product((0,1),repeat=3):
            state=(z+x+(x^xy)+1)//2
            rows.append(((z,xy,x),frozenset((p,a) for p,a in itertools.product((0,1),repeat=2)
                                            if a+(a^p)==state)))
        self.assertEqual(c.size(),2);self.assertTrue(check_rows(c,rows))

    def test_all_small_thresholds_and_column_shapes(self):
        for n in range(1,21):
            for k in range(1,n+1):
                c=build_threshold(n,k)
                self.assertTrue(check_bdd(c,[[int(s>=k) for s in range(n+1)]])[0],(n,k))
                self.assertLessEqual(c.size(),offset_bound(n,k),(n,k))
        for n in range(2,100001):
            self.assertEqual(offset_bound(n,n//2+1),offset_majority_bound(n),n)

    def test_actual_majorities_and_strict_uniform_refinements(self):
        for n in range(2,65):
            c=build_majority(n)
            self.assertTrue(check_bdd(c,spec('majority',n))[0],n)
            self.assertLessEqual(c.size(),majority_bound(n),n)
            self.assertLessEqual(majority_bound(n),previous_bound(n),n)
            k=n//2+1;z=(k & -k).bit_length()-1
            m=n.bit_length();p=n.bit_count();v=(n & -n).bit_length()-1
            displayed=4*n+n//2-max(m+2*p+2*z+leading_ten(n)+1,5*p+3*v-1)
            self.assertEqual(majority_bound(n),displayed,n)
        for q in range(2,16):
            n=2**q;m=q+1
            self.assertEqual(offset_majority_bound(n),9*n//2-3*m-1)
            self.assertLess(majority_bound(n),previous_bound(n),n)


if __name__=='__main__':unittest.main()
