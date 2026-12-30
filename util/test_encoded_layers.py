"""Check changing count codes and the discounted arithmetic certificate."""

from fractions import Fraction
import unittest

from encoded_adders import encodings,macro_rows,preparation_rows,build_sum
from encoded_layers import (fallback_macro,discounted_routes,periodic_route,
                            binary_to_triple_gray,reachable_limits,code_conversion,fallback_graph)
from exact import check_rows
from spec import spec
from store import best_circuit
from verify import check_bdd
from xaig import XAIG,xor_to_and


class EncodedLayerTests(unittest.TestCase):
    def test_recoding_bridges_preserve_all_valid_codes_and_full_sums(self):
        for basis in ('b2','u2'):
            for q in (2,3):
                graph=fallback_graph(basis,q)
                for (a,b),macro in graph.items():
                    self.assertTrue(check_rows(macro,list(macro_rows(a,b))))
                    self.assertTrue(basis!='u2' or macro.is_aig())
        raw=(0,1,1,2);mdfa=(0,1,2,1)
        self.assertEqual(fallback_graph('b2',2)[raw,mdfa].size(),10)
        self.assertEqual(code_conversion((0,2,9,1),mdfa,'b2').size(),0)
        self.assertEqual(code_conversion(raw,(0,1,2,9),'u2').size(),3)
        prep=XAIG(2);prep.outputs=prep.inputs();macro=fallback_graph('b2',2)[raw,mdfa]
        layers=[(raw,mdfa,macro),(mdfa,mdfa,fallback_macro(mdfa,'b2'))]
        for n in list(range(2,20))+[31,63]:
            c=build_sum(n,raw,prep,macro,'b2',layers=layers)
            self.assertTrue(check_bdd(c,spec('sum',n))[0],n)

    def test_internal_state_limits_retain_an_exact_prefix_certificate(self):
        from math import ceil
        a=(0,2,3,1);b=(0,1,2,3)
        initial={a:Fraction(19,2),b:Fraction(17,2)}
        edges={(a,b):10,(b,a):9}
        propagated=reachable_limits(initial,edges)
        self.assertEqual(propagated[b][0],9)
        self.assertEqual(propagated[b][1],a)
        for state,(limit,start,path) in propagated.items():
            computed=initial[start];current=start
            for source,target,cost in path:
                self.assertEqual(source,current)
                self.assertEqual(edges[source,target],cost)
                computed=2*computed-cost;current=target
            self.assertEqual(current,state);self.assertEqual(computed,limit)
        self.assertEqual(ceil(2*initial[b]-10)-1,6)
        self.assertEqual(ceil(2*propagated[b][0]-10)-1,7)

    def test_stored_triple_witnesses_on_all_input_codes(self):
        import json
        from pathlib import Path
        from chain import deser
        data=json.loads((Path(__file__).parent/'data/encoded_triple_blocks.json').read_text())
        for item in data['preparations']:
            c=deser(item['circuit']);self.assertEqual(c.size(),item['size'])
            self.assertTrue(check_rows(c,preparation_rows(item['encoding'])))
        for item in data['macros']:
            c=deser(item['circuit']);self.assertEqual(c.size(),item['size'])
            self.assertTrue(check_rows(c,list(macro_rows(item['source'],item['target']))))

    def test_fixed_xor_prefix_is_composed_on_every_original_input_code(self):
        import tempfile
        from pathlib import Path
        from chain import deser
        from encoded_layers import search_task
        e=(0,2,3,1)
        task=dict(source_encoding=e,target_encoding=e,basis='b2',gates=10,budget=10,
                  xor_prefix=[[2,4],[0,5],[0,2],[1,3],[5,8]])
        with tempfile.TemporaryDirectory() as folder:
            result=search_task(task,Path(folder))
        self.assertEqual(result['status'],'sat')
        self.assertLessEqual(result['size'],10)
        self.assertTrue(check_rows(deser(result['circuit']),list(macro_rows(e))))

    def test_partitioning_first_gate_type_preserves_its_specification(self):
        import itertools
        from exact import synth
        rows=[((a,b,0),(a&b,)) for a,b in itertools.product((0,1),repeat=2)]
        status,c=synth(3,1,rows,1,'u2',timeout=2,first_gate_pair=(0,1),first_gate_tt='0001')
        self.assertEqual(status,'sat');self.assertTrue(check_rows(c,rows))
        status,_=synth(3,1,rows,1,'u2',timeout=2,first_gate_pair=(0,1),first_gate_tt='0111')
        self.assertEqual(status,'unsat')

    def test_all_fallback_relations_and_baseline_controls(self):
        for basis in ('b2','u2'):
            for q in (2,3):
                for e in encodings(q):
                    macro=fallback_macro(e,basis)
                    self.assertTrue(check_rows(macro,list(macro_rows(e))))
                    self.assertTrue(basis!='u2' or macro.is_aig())
        self.assertEqual(fallback_macro((0,1,2,1),'b2').size(),8)
        self.assertEqual(fallback_macro((0,1,1,2),'u2').size(),14)
        self.assertEqual(fallback_macro((0,2,3,1),'b2').size(),10)
        back=binary_to_triple_gray()
        self.assertEqual(back.size(),9)
        self.assertTrue(check_rows(back,list(macro_rows((0,1,2,3),(0,2,3,1)))))

    def test_alternating_binary_and_gray_layers_and_leftovers(self):
        binary=(0,1,2,3);gray=(0,1,3,2)
        for basis in ('b2','u2'):
            prep=best_circuit('sum',basis,3)
            base=fallback_macro(binary,basis)
            c=XAIG(5);p,lo,hi=c.compose(base,c.inputs())
            c.outputs=[p,c.XOR(lo,hi),hi]
            if basis=='u2':c=xor_to_and(c)
            transition=c.cleanup()
            self.assertTrue(check_rows(transition,list(macro_rows(binary,gray))))
            layers=[(binary,gray,transition),(gray,gray,fallback_macro(gray,basis))]
            for n in list(range(1,34))+[63,64,127]:
                built=build_sum(n,binary,prep,base,basis,layers=layers)
                self.assertTrue(check_bdd(built,spec('sum',n))[0],(n,basis))
                self.assertTrue(basis!='u2' or built.is_aig())
            back=XAIG(5);z,a0,a1,b0,b1=back.inputs()
            back.outputs=back.compose(base,[z,back.XOR(a0,a1),a1,back.XOR(b0,b1),b1])
            if basis=='u2':back=xor_to_and(back)
            back=back.cleanup()
            self.assertTrue(check_rows(back,list(macro_rows(gray,binary))))
            cycle=[(binary,gray,transition),(gray,binary,back)]
            for n in list(range(1,21))+[31,63]:
                built=build_sum(n,binary,prep,base,basis,layers=cycle,cycle_start=0)
                self.assertTrue(check_bdd(built,spec('sum',n))[0],(n,basis))

    def test_discounted_route_certificate_is_exactly_achieved(self):
        class Cost:
            def __init__(self,n):self.n=n
            def size(self):return self.n
        a=(0,1,1,2);b=(0,1,2,1)
        edges={(a,a):Cost(10),(b,b):Cost(8),(a,b):Cost(9),(b,a):Cost(6)}
        routes=discounted_routes((a,b),edges)
        for source,(value,path) in routes.items():
            self.assertEqual(path[0][0],source)
            self.assertEqual(path[-1][0],path[-1][1])
            cost=Fraction(edges[path[-1]].size())
            for index in range(len(path)-2,-1,-1):
                self.assertEqual(path[index][1],path[index+1][0])
                cost=(edges[path[index]].size()+cost)/2
            self.assertEqual(cost,value)
        self.assertLess(routes[a][0],Fraction(9))
        value,path,start=periodic_route(routes[a][1],edges)
        self.assertEqual(value,Fraction(8))
        self.assertEqual(start,0)
        self.assertEqual(path,[(a,b),(b,a)])

    def test_local_optimizer_checks_achieved_size_against_relation(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from chain import ser
        from encoded_layers import search_task
        e=(0,1,2,3);macro=fallback_macro(e,'u2')
        task=dict(source_encoding=e,target_encoding=e,basis='u2',method='abc',
                  seed_circuit=ser(macro),seed=1,budget=1,gates=macro.size()-1)
        with tempfile.TemporaryDirectory() as folder,patch('tools.abc_u2',return_value=macro):
            result=search_task(task,Path(folder))
        self.assertEqual(result['status'],'sat')
        self.assertEqual(result['size'],macro.size())

    def test_stored_pair_token_blocks_and_discounted_baseline(self):
        import json
        from pathlib import Path
        from chain import deser
        library=json.loads((Path(__file__).parent/'data/encoded_layer_blocks.json').read_text())
        edges={};preps={}
        for item in library['preparations']:
            e=tuple(item['encoding']);c=deser(item['circuit'])
            self.assertEqual(c.size(),item['size']);self.assertTrue(c.is_aig())
            self.assertTrue(check_rows(c,preparation_rows(e)));preps[e]=c
        for item in library['macros']:
            a,b=tuple(item['source']),tuple(item['target']);c=deser(item['circuit'])
            self.assertEqual(c.size(),item['size']);self.assertTrue(c.is_aig())
            self.assertTrue(check_rows(c,list(macro_rows(a,b))));edges[a,b]=c
        raw=(0,1,1,2);other=(0,2,9,1)
        edges[raw,raw]=fallback_macro(raw,'u2')
        routes=discounted_routes(preps,edges)
        value,path,start=periodic_route(routes[other][1],edges)
        self.assertEqual((value+preps[other].size())/2,Fraction(7))


if __name__=='__main__':
    unittest.main()
