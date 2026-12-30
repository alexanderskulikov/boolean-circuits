"""Check relational carries and full all-n arithmetic composition."""

import unittest

from chain import ser
from encoded_adders import encodings,macro_rows,preparation_rows,build_sum,prepare
from exact import check_rows,synth
from partial_sum import full_adder
from spec import spec
from store import best_circuit
from verify import check_bdd
from xaig import XAIG


class EncodedAdderTests(unittest.TestCase):
    def test_explicit_synthesis_symmetries(self):
        import itertools
        rows=[(xs+(0,),((sum(xs)&1),(sum(xs)>>1)))
              for xs in itertools.product((0,1),repeat=3)]
        status,c=synth(4,2,rows,5,'b2',timeout=5,first_gate_pair=(0,1))
        self.assertEqual(status,'sat')
        self.assertTrue(check_rows(c,rows))
        rows=[(xs+(0,),frozenset(tuple(v) for v in itertools.product((0,1),repeat=2)
                                if sum(v)==sum(xs)))
              for xs in itertools.product((0,1),repeat=2)]
        status,c=synth(3,2,rows,0,'u2',timeout=5,ordered_outputs=((0,1),))
        self.assertEqual(status,'sat')
        self.assertTrue(check_rows(c,rows))
    def test_preparations_for_all_code_classes(self):
        for maximum in (2,3):
            for encoding in encodings(maximum):
                for basis in ('b2','u2'):
                    c=prepare(encoding,basis)
                    self.assertTrue(check_rows(c,preparation_rows(encoding)),(encoding,basis))
                    self.assertTrue(basis!='u2' or c.is_aig())

    def test_encoded_triples_and_carry_in_addition(self):
        encoding=(0,1,2,3)
        self.assertEqual(len(encodings(3)),3)
        for basis in ('b2','u2'):
            prep=best_circuit('sum',basis,3)
            c=XAIG(5);z,a0,a1,b0,b1=c.inputs()
            if basis=='u2':
                p,carry=full_adder(c,z,a0,b0);q,r=full_adder(c,carry,a1,b1)
            else:
                p,carry=c.compose(prep,[z,a0,b0]);q,r=c.compose(prep,[carry,a1,b1])
            c.outputs=[p,q,r];macro=c.cleanup()
            self.assertTrue(check_rows(macro,list(macro_rows(encoding))))
            for n in list(range(1,34))+[63,64,127]:
                built=build_sum(n,encoding,prep,macro,basis)
                self.assertTrue(check_bdd(built,spec('sum',n))[0],(n,basis))

    def test_raw_pair_double_adder_and_all_sizes(self):
        encoding=(0,1,1,2)
        preparation=XAIG(2);preparation.outputs=preparation.inputs()
        self.assertTrue(check_rows(preparation,preparation_rows(encoding)))
        self.assertEqual(len(encodings()),9)
        for basis in ('b2','u2'):
            c=XAIG(5);z,a,b,d,e=c.inputs()
            if basis=='u2':
                p,q=full_adder(c,z,a,b);p,r=full_adder(c,p,d,e)
            else:
                fa=best_circuit('sum','b2',3)
                p,q=c.compose(fa,[z,a,b]);p,r=c.compose(fa,[p,d,e])
            c.outputs=[p,q,r];macro=c.cleanup()
            self.assertTrue(check_rows(macro,list(macro_rows(encoding))))
            for n in list(range(1,41))+[63,64,127]:
                built=build_sum(n,encoding,preparation,macro,basis)
                self.assertEqual(len(built.outputs),n.bit_length())
                self.assertTrue(check_bdd(built,spec('sum',n))[0],(n,basis))
                self.assertTrue(basis!='u2' or built.is_aig())


if __name__=='__main__':
    unittest.main()
