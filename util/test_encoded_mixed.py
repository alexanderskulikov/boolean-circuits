"""Check unequal encodings, zero padding and complete mixed SUM families."""

from fractions import Fraction
import unittest

from chain import ser
from encoded_adders import preparation_rows
from encoded_layers import (fallback_macro,fallback_graph,encode_binary)
from encoded_mixed import mixed_rows,mixed_fallback,build_sum,tail_data,search_task
from exact import check_rows
from spec import spec
from store import best_circuit
from verify import check_bdd
from xaig import XAIG,xor_to_and


def preparation(encoding,basis):
    q=max(x for x in encoding if x!=9);c=XAIG(q)
    if q==2 and tuple(encoding)==(0,1,1,2):c.outputs=c.inputs()
    elif q==2 and tuple(encoding)==(0,1,2,1):
        a,b=c.inputs();c.outputs=[c.XOR(a,b),a]
    else:
        low,high=c.compose(best_circuit('sum',basis,q),c.inputs())
        c.outputs=encode_binary(c,[low,high],encoding)
    if basis=='u2':c=xor_to_and(c)
    c=c.cleanup();assert check_rows(c,preparation_rows(encoding))
    return c


class MixedEncodingTests(unittest.TestCase):
    def test_positive_worker_checks_its_witness_and_keeps_a_distinct_status(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        raw=(0,1,1,2);mdfa=(0,1,2,1);macro=mixed_fallback(raw,mdfa,mdfa,'b2')
        lifted=XAIG(6);lifted.outputs=lifted.compose(macro,lifted.inputs()[:5])
        task=dict(source_encoding=raw,other_source_encoding=mdfa,target_encoding=mdfa,
                  basis='b2',preparation=ser(preparation(raw,'b2')),
                  other_preparation=ser(preparation(mdfa,'b2')),gates=9,budget=1,
                  tail_value='8',tail_cycle_start=0,tail_layers=[dict(source=mdfa,target=mdfa,
                      circuit=ser(fallback_macro(mdfa,'b2')))])
        with tempfile.TemporaryDirectory() as folder,patch('encoded_mixed.synth',return_value=('sat',lifted)):
            result=search_task(task,Path(folder))
        self.assertEqual(result['status'],'mixed_verified')
        self.assertEqual(result['solver_status'],'sat')
        self.assertEqual(result['coefficient'],'9/2')
        self.assertFalse(result['uniform_bound_beaten'])

    def test_asymmetric_specification_is_not_a_homogeneous_edge(self):
        raw=(0,1,1,2);mdfa=(0,1,2,1)
        self.assertFalse(check_rows(fallback_macro(mdfa,'b2'),list(mixed_rows(raw,mdfa,mdfa))))
        for basis in ('b2','u2'):
            for a,b,target in [(raw,mdfa,mdfa),(mdfa,raw,raw),
                                ((0,1,2,3),(0,2,3,1),(0,1,2,3))]:
                c=mixed_fallback(a,b,target,basis)
                self.assertTrue(check_rows(c,list(mixed_rows(a,b,target))))
                self.assertTrue(basis!='u2' or c.is_aig())
        self.assertEqual(mixed_fallback(raw,mdfa,mdfa,'b2').size(),9)

    def test_full_sums_for_both_bases_and_both_token_maxima(self):
        for basis in ('b2','u2'):
            for a,b,target in [((0,1,1,2),(0,1,2,1),(0,1,2,1)),
                                ((0,1,2,3),(0,2,3,1),(0,2,3,1))]:
                pa,pb=preparation(a,basis),preparation(b,basis)
                macro=mixed_fallback(a,b,target,basis)
                layers=[(target,target,fallback_macro(target,basis))]
                for n in list(range(1,25))+[31,63,64,127]:
                    c=build_sum(n,a,b,pa,pb,macro,target,layers,0,basis)
                    self.assertTrue(check_bdd(c,spec('sum',n))[0],(n,basis,a))
                    self.assertTrue(basis!='u2' or c.is_aig())

    def test_periodic_tail_after_mixed_bottom_has_the_correct_phase(self):
        raw=(0,1,1,2);mdfa=(0,1,2,1);other=(0,2,9,1)
        graph=fallback_graph('b2',2)
        layers=[(mdfa,other,graph[mdfa,other]),(other,mdfa,graph[other,mdfa])]
        value=Fraction(2*layers[0][2].size()+layers[1][2].size(),3)
        task=dict(basis='b2',target_encoding=mdfa,tail_cycle_start=0,tail_value=str(value),
                  tail_layers=[dict(source=a,target=b,circuit=ser(c)) for a,b,c in layers])
        self.assertEqual(tail_data(task)[2],value)
        for n in range(1,42):
            c=build_sum(n,raw,mdfa,preparation(raw,'b2'),preparation(mdfa,'b2'),
                        mixed_fallback(raw,mdfa,mdfa,'b2'),mdfa,layers,0,'b2')
            self.assertTrue(check_bdd(c,spec('sum',n))[0],n)


if __name__=='__main__':unittest.main()
