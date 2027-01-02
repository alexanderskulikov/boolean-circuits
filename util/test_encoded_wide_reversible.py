"""Check nonlinear count codes, preparations, inverses and complete sums."""

import unittest

from encoded_wide import (bits,linear_preparations,preparation_rows,macro_rows,
                          fallback,build_sum)
from encoded_wide_reversible import (canonical,all_encodings,reversible_preparations,make_tasks)
from exact import check_rows
from spec import spec
from verify import check_bdd
from xaig import XAIG


class ReversibleEncodingTests(unittest.TestCase):
    def test_all_thirty_count_codes_and_actual_inverse_circuits(self):
        self.assertEqual(len(all_encodings()),30)
        for basis in ('b2','u2'):
            preparations=reversible_preparations(basis)
            self.assertEqual(sorted(preparations),all_encodings())
            for encoding,data in preparations.items():
                prep,inverse=data['preparation'],data['inverse']
                self.assertEqual(canonical(encoding)[0],encoding)
                self.assertTrue(check_rows(prep,preparation_rows(encoding)))
                c=XAIG(3);c.outputs=c.compose(prep,c.compose(inverse,c.inputs()))
                self.assertTrue(check_rows(c,[(bits(i),bits(i)) for i in range(8)]))
                macro=fallback(encoding,basis)
                self.assertTrue(check_rows(macro,list(macro_rows(encoding))))
                self.assertTrue(basis!='u2' or (prep.is_aig() and inverse.is_aig() and macro.is_aig()))
        raw=(0,1,1,2,1,2,2,3)
        self.assertEqual(fallback(raw,'u2').size(),21)

    def test_nonlinear_preparations_in_complete_sum_certificates(self):
        old={canonical(e)[0] for e in linear_preparations()}
        for basis in ('b2','u2'):
            choices=[(e,d) for e,d in reversible_preparations(basis).items() if e not in old]
            choices.sort(key=lambda pair:pair[1]['preparation'].size())
            for encoding,data in (choices[0],choices[-1]):
                for n in list(range(1,19))+[31,63,64,127]:
                    c=build_sum(n,encoding,data['preparation'],fallback(encoding,basis),basis,audit=True)
                    self.assertTrue(basis!='u2' or c.is_aig())
                    if n<=18:self.assertTrue(check_bdd(c,spec('sum',n))[0],(encoding,basis,n))

    def test_targets_use_actual_preparation_cost_and_new_representations(self):
        from chain import deser
        tasks=make_tasks(1);self.assertEqual(len(tasks),46)
        old={canonical(e)[0] for e in linear_preparations()}
        for t in tasks:
            self.assertNotIn(tuple(t['encoding']),old)
            self.assertEqual(deser(t['preparation']).size()+t['gates'],13 if t['basis']=='b2' else 20)

    def test_partial_code_closure_and_exact_full_circuit_certificates(self):
        from encoded_wide import full_adder
        encoding=(0,1,1,2,9,9,2,3)
        prep=XAIG(3);a,b,c=prep.inputs();prep.outputs=[b,prep.OR(a,c),prep.AND(a,c)]
        self.assertTrue(check_rows(prep,preparation_rows(encoding)))
        block=XAIG(7);z,*xs=block.inputs();carries=[]
        for a,b in zip(xs[:3],xs[3:]):
            z,carry=full_adder(block,z,a,b);carries.append(carry)
        block.outputs=[z,carries[0],block.OR(*carries[1:]),block.AND(*carries[1:])]
        self.assertTrue(check_rows(block,list(macro_rows(encoding))))
        self.assertEqual(len(list(macro_rows(encoding))),72)
        for n in list(range(1,19))+[31,63,64,127]:
            c=build_sum(n,encoding,prep,block,'u2',audit=True)
            self.assertTrue(c.is_aig())
            if n<=18:self.assertTrue(check_bdd(c,spec('sum',n))[0],n)


if __name__=='__main__':unittest.main()
