"""Full arithmetic rows, q2-to-q3 families and worker routing controls."""

from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from chain import ser
from encoded_adders import prepare
from encoded_batch import batch_rows,build_sum,certify,fallback
from encoded_layers import fallback_macro
from exact import SAT,check_rows
from spec import spec
from verify import check_bdd
from xaig import XAIG


def tail_task(source,target,basis,prep):
    tail=fallback_macro(target,basis)
    return dict(kind='sum_opt',batch_tokens=True,source_encoding=source,
                target_encoding=target,preparation=ser(prep),basis=basis,
                gates=100,budget=1,tail_value=str(tail.size()),tail_cycle_start=0,
                tail_layers=[dict(source=target,target=target,circuit=ser(tail))])


class BatchTests(unittest.TestCase):
    def test_exact_rows_include_every_alias_and_reject_wrong_outputs(self):
        for source in ((0,1,1,2),(0,1,2,1),(0,1,9,2)):
            rows=list(batch_rows(source,(0,1,2,3)))
            self.assertEqual(len(rows),2*sum(v!=9 for v in source)**3)
            for xs,allowed in rows:
                z=xs[0]
                total=z+sum(source[xs[j]+2*xs[j+1]] for j in (1,3,5))
                self.assertEqual(allowed,frozenset([(total%2,(total//2)%2,total//4)]))

    def test_all_sum_outputs_with_padding_and_changed_capacity(self):
        for basis in ('b2','u2'):
            for source in ((0,1,1,2),(0,1,2,1)):
                prep=prepare(source,basis)
                for target in ((0,1,2,3),(0,2,3,1)):
                    macro=fallback(source,target,basis);tail=fallback_macro(target,basis)
                    self.assertTrue(check_rows(macro,list(batch_rows(source,target))))
                    for n in list(range(1,26))+[31,32,63,64,127]:
                        c=build_sum(n,source,prep,macro,target,[(target,target,tail)],0,basis)
                        self.assertTrue(check_bdd(c,spec('sum',n))[0],(n,basis,source,target))
                        self.assertTrue(basis=='b2' or c.is_aig())

    def test_actual_worker_dispatch_preserves_full_relation_and_tail_value(self):
        from uniform_research import work
        source=(0,1,1,2);target=(0,1,2,3);basis='u2'
        prep=prepare(source,basis);macro=fallback(source,target,basis)
        task=tail_task(source,target,basis,prep)
        padded=XAIG(8);padded.outputs=padded.compose(macro,padded.inputs()[:7]);padded=padded.cleanup()
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            # Synthesis has a deterministic checked witness here; exercise
            # the real worker routing, independent row check and accounting.
            with patch('encoded_batch.synth',return_value=(SAT,padded)):
                work(task,folder)
            result=json.loads((folder/'result.json').read_text())
            self.assertEqual(result['status'],'batch_verified')
            self.assertTrue(result['every_input_code_checked'])
            expected=(3*prep.size()+macro.size()+Fraction(task['tail_value']))/6
            self.assertEqual(Fraction(result['coefficient']),expected)
            self.assertFalse(result['uniform_bound_beaten'])
            certify(task,result,folder,ns=[1,2,5,6,7,31,32])
            self.assertTrue((folder/'certificate.json').exists())


if __name__=='__main__':
    unittest.main()
