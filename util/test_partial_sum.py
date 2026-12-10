"""Verify every retained sum output, and the derived majority bound."""

import itertools
import unittest

from exact import check_rows
from partial_sum import (high_sum, high_sum_bound, build_majority, majority_bound,
                         partial_majority_bound,build_offset_threshold,offset_bound)
from spec import spec
from verify import check_bdd
from xaig import XAIG


class PartialSumTests(unittest.TestCase):
    def test_all_high_sum_bits_and_dropped_column_parities(self):
        for n in range(1,41):
            for drop in range(n.bit_length()):
                c=XAIG(n);c.outputs=high_sum(c,c.inputs(),drop);c=c.cleanup()
                tables=spec('sum',n)[drop:]
                self.assertTrue(c.is_aig())
                self.assertTrue(check_bdd(c,tables)[0],(n,drop))
                self.assertLessEqual(c.size(),high_sum_bound(n,drop),(n,drop))

    def test_majority_and_improved_uniform_bound(self):
        for n in range(2,101):
            c=build_majority(n)
            self.assertTrue(check_bdd(c,spec('majority',n))[0],n)
            self.assertLessEqual(c.size(),majority_bound(n),n)
            m=n.bit_length();p=n.bit_count();k=n//2+1;z=(k & -k).bit_length()-1
            old=7*n-3*m-3*p-z-1
            saving=2*z+(n % (1<<z)).bit_count()
            self.assertEqual(partial_majority_bound(n),old-saving)
            self.assertLessEqual(majority_bound(n),old-saving)
        for m in range(2,12):
            n=2**m-1
            self.assertEqual(majority_bound(n),7*n-10*m+3)

    def test_rounding_cells_and_all_small_constant_thresholds(self):
        for n in range(1,21):
            for k in range(1,n+1):
                c=build_offset_threshold(n,k)
                self.assertTrue(c.is_aig())
                self.assertLessEqual(c.size(),offset_bound(n,k),(n,k))
                table=[[int(s>=k) for s in range(n+1)]]
                self.assertTrue(check_bdd(c,table)[0],(n,k))
        for q in range(1,12):
            n=2**q;m=n.bit_length()
            self.assertEqual(offset_bound(n,n//2+1),7*n-6*m-1)
        for n in range(2,4097):
            v=(n & -n).bit_length()-1
            closed=7*n-3*n.bit_length()-7*n.bit_count()-3*v+3
            self.assertEqual(offset_bound(n,n//2+1),closed,n)
            self.assertEqual(majority_bound(n),closed,n)


if __name__=='__main__':
    unittest.main()
