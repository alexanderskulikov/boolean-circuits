"""Exact cutoff and exponent algebra of the uniform-depth expansion."""

from decimal import Decimal,localcontext
from fractions import Fraction
import unittest

from multipartite_expansion import cutoff,exponent,normalized_profile


class ExpansionTests(unittest.TestCase):
    def test_exact_integer_cutoff(self):
        for n in list(range(1,4097))+[2**(3**r+d) for r in range(1,8) for d in (-1,0,1)]:
            r=cutoff(n)
            self.assertLessEqual(3**r,n.bit_length())
            self.assertLess(n.bit_length(),3**(r+1))

    def test_recurrence_of_every_explicit_exponent(self):
        self.assertEqual(exponent(0),Fraction(1,3))
        for j in range(20):
            self.assertEqual(exponent(j+1),Fraction(1,6)+exponent(j)/3)
            self.assertGreater(exponent(j),Fraction(1,4))

    def test_profile_precision_and_large_integer_inputs(self):
        for q in (16,64,256,1024,4096):
            n=2**q
            a,b=normalized_profile(n,70),normalized_profile(n,100)
            self.assertLess(abs(a-b)/b,Decimal('1e-68'))
        with localcontext() as context:
            context.prec=90
            n=2**64;logn=(Decimal(n)/2).ln()
            direct=sum((3*(logn/Decimal(12*3**j)).exp() for j in range(cutoff(n))),Decimal(0))
            context.prec=70
            self.assertEqual(normalized_profile(n),+direct)


if __name__=='__main__':
    unittest.main()
