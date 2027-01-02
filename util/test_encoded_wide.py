"""Check all local codes and the complete three-wire token families."""

import unittest

from encoded_wide import (linear_preparations,preparation_rows,macro_rows,
                          fallback,build_sum,make_tasks,verify_trace)
from exact import check_rows
from spec import spec
from verify import check_bdd
from xaig import xor_to_and


class WideTokenTests(unittest.TestCase):
    def test_preparations_and_macro_fallbacks_on_every_code(self):
        preparations=linear_preparations()
        self.assertEqual(len(preparations),7)
        self.assertEqual(sorted(c.size() for _,c in preparations.values()),[0,1,2,2,2,2,3])
        for encoding,(_,prep) in preparations.items():
            self.assertEqual(sorted(encoding),[0,1,1,1,2,2,2,3])
            self.assertTrue(check_rows(prep,preparation_rows(encoding)))
            for basis in ('b2','u2'):
                c=fallback(encoding,basis)
                self.assertTrue(check_rows(c,list(macro_rows(encoding))))
                self.assertTrue(basis!='u2' or c.is_aig())

    def test_complete_sum_families_for_every_representation(self):
        for encoding,(_,prep0) in linear_preparations().items():
            for basis in ('b2','u2'):
                prep=prep0 if basis=='b2' else xor_to_and(prep0)
                macro=fallback(encoding,basis)
                for n in list(range(1,19))+[31,40,63,64,127]:
                    c=build_sum(n,encoding,prep,macro,basis,audit=True)
                    if n<=31:self.assertTrue(check_bdd(c,spec('sum',n))[0],(encoding,basis,n))
                    self.assertTrue(basis!='u2' or c.is_aig())

    def test_composition_certificate_rejects_changes_to_actual_gates(self):
        import json,tempfile
        from pathlib import Path
        from xaig import XAIG
        encoding,(_,prep)=next(iter(linear_preparations().items()))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'proof.json'
            c=build_sum(17,encoding,prep,fallback(encoding,'b2'),'b2',audit=True,trace_path=path)
            proof=json.loads(path.read_text());raw=XAIG(17)
            raw.nodes.extend(tuple(row) for row in proof['circuit']['nodes']);raw.outputs=proof['circuit']['outputs']
            self.assertTrue(verify_trace(raw,encoding,proof['trace']))
            self.assertEqual(raw.cleanup().nodes,c.nodes)
            raw.outputs[0]^=1
            with self.assertRaises(AssertionError):verify_trace(raw,encoding,proof['trace'])

    def test_conditional_targets_have_correct_cost_accounting(self):
        tasks=make_tasks(1)
        self.assertEqual(len(tasks),14)
        from chain import deser
        for t in tasks:
            self.assertTrue(t['wide_tokens'])
            self.assertEqual(t['kind'],'sum_opt')
            self.assertEqual(deser(t['preparation']).size()+t['gates'],13 if t['basis']=='b2' else 20)

    def test_worker_dispatches_a_wide_positive_and_checks_all_codes(self):
        import json,tempfile
        from pathlib import Path
        from unittest.mock import patch
        from chain import ser
        from uniform_research import work
        from xaig import XAIG
        encoding,(_,prep)=next(iter(linear_preparations().items()))
        macro=fallback(encoding,'b2');lifted=XAIG(8)
        lifted.outputs=lifted.compose(macro,lifted.inputs()[:7])
        task=dict(kind='sum_opt',wide_tokens=True,encoding=encoding,preparation=ser(prep),
                  basis='b2',gates=macro.size(),budget=1,n=7)
        with tempfile.TemporaryDirectory() as folder,patch('encoded_wide.synth',return_value=('sat',lifted)):
            work(task,Path(folder));result=json.loads((Path(folder)/'result.json').read_text())
        self.assertEqual(result['status'],'wide_verified')
        self.assertTrue(result['every_input_code_checked'])
        self.assertEqual(result['coefficient'],'5')
        self.assertFalse(result['uniform_bound_beaten'])


if __name__=='__main__':unittest.main()
