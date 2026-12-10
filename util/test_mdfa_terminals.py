"""Verify terminal relations and the refined all-n majority construction."""

import itertools
import unittest

from exact import check_rows
from mdfa_terminals import (carry_plus_one,threshold3_two_tokens,threshold3_two_tokens_bit,build_threshold,
                            offset_bound,build_majority,majority_bound)
from mdfa_offset import majority_bound as previous_bound
from spec import spec
from verify import check_bdd
from xaig import XAIG


class MDFATerminalTests(unittest.TestCase):
    def test_all_codes_of_both_terminal_relations(self):
        c=XAIG(5);p,a,q,b,z=c.inputs()
        pair,carry=carry_plus_one(c,z,[p,a],[q,b]);c.outputs=pair+[carry]
        rows=[]
        for xs in itertools.product((0,1),repeat=5):
            p,a,q,b,z=xs;want=(a+(a^p)+b+(b^q)+z+1)//2
            allowed=frozenset(ys for ys in itertools.product((0,1),repeat=3)
                              if ys[1]+(ys[1]^ys[0])+ys[2]==want)
            rows.append((xs,allowed))
        self.assertEqual(c.size(),6);self.assertTrue(check_rows(c,rows))
        c=XAIG(4);p,a,q,b=c.inputs();c.outputs=[threshold3_two_tokens(c,[p,a],[q,b])]
        rows=[((p,a,q,b),(int(a+(a^p)+b+(b^q)>=3),))
              for p,a,q,b in itertools.product((0,1),repeat=4)]
        self.assertEqual(c.size(),5);self.assertTrue(check_rows(c,rows))
        c=XAIG(5);p,a,q,b,z=c.inputs()
        c.outputs=[threshold3_two_tokens_bit(c,z,[p,a],[q,b])]
        rows=[((p,a,q,b,z),(int(a+(a^p)+b+(b^q)+z>=3),))
              for p,a,q,b,z in itertools.product((0,1),repeat=5)]
        self.assertEqual(c.size(),7);self.assertTrue(check_rows(c,rows))

    def test_all_small_thresholds(self):
        for n in range(1,21):
            for k in range(1,n+1):
                c=build_threshold(n,k)
                self.assertTrue(check_bdd(c,[[int(s>=k) for s in range(n+1)]])[0],(n,k))
                self.assertLessEqual(c.size(),offset_bound(n,k),(n,k))

    def test_majorities_and_closed_bitwise_bound(self):
        for n in range(2,81):
            c=build_majority(n)
            self.assertTrue(check_bdd(c,spec('majority',n))[0],n)
            self.assertLessEqual(c.size(),majority_bound(n),n)
        for n in range(2,100001):
            self.assertEqual(offset_bound(n,n//2+1),majority_bound(n),n)
            self.assertLessEqual(majority_bound(n),previous_bound(n),n)
            if n>=3:self.assertLessEqual(majority_bound(n),9*n//2-2*n.bit_length()-5,n)
        for q in range(1,16):
            n=2**q;m=q+1
            self.assertEqual(majority_bound(n),9*n//2-3*m-2)


if __name__=='__main__':unittest.main()
