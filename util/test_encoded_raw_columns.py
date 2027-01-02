"""Larger raw macros and exact complete-SUM composition certificates."""

import tempfile
import unittest
from pathlib import Path

from chain import ser,deser
from encoded_prefix import expose
from encoded_raw_columns import make_tasks
from encoded_wide import preparation_rows,macro_rows,fallback,build_sum,search_task
from exact import check_rows
from spec import spec
from verify import check_bdd
from xaig import XAIG


class RawColumnTests(unittest.TestCase):
    def setUp(self):
        self.encoding=tuple(code.bit_count() for code in range(16))
        self.prep=XAIG(4);self.prep.outputs=self.prep.inputs()

    def test_every_local_code_and_actual_complete_sum(self):
        self.assertTrue(check_rows(self.prep,preparation_rows(self.encoding)))
        self.assertEqual(len(list(macro_rows(self.encoding))),512)
        for basis in ('b2','u2'):
            macro=fallback(self.encoding,basis)
            self.assertEqual(macro.size(),20 if basis=='b2' else 28)
            self.assertTrue(check_rows(macro,list(macro_rows(self.encoding))))
            for n in list(range(1,33))+[40,63,64,127]:
                c=build_sum(n,self.encoding,self.prep,macro,basis,audit=True)
                if n<=18:self.assertTrue(check_bdd(c,spec('sum',n))[0],(basis,n))
                self.assertTrue(basis!='u2' or c.is_aig())

    def test_real_sat_prefix_control_charges_all_twenty_eight_gates(self):
        macro=fallback(self.encoding,'u2');prefix=XAIG(9)
        outputs=prefix.compose(macro,prefix.inputs());prefix=expose(prefix,outputs[:1])
        task=dict(encoding=self.encoding,preparation=ser(self.prep),basis='u2',
                  prefix_circuit=ser(prefix),fixed_outputs=1,gates=28,budget=5)
        with tempfile.TemporaryDirectory() as folder:result=search_task(task,Path(folder))
        self.assertEqual(result['status'],'wide_verified')
        self.assertEqual(result['valid_input_assignments'],512)
        self.assertEqual(result['coefficient'],'7')
        self.assertFalse(result['uniform_bound_beaten'])
        self.assertEqual(deser(result['circuit']).size(),28)

    def test_targets_charge_prefixes_and_keep_all_rows(self):
        tasks=make_tasks()
        self.assertEqual(len(tasks),174)
        self.assertEqual(sum(t['basis']=='u2' for t in tasks),128)
        for task in tasks:
            self.assertTrue(check_rows(deser(task['preparation']),preparation_rows(self.encoding)))
            prefix=deser(task['prefix_circuit'])
            self.assertEqual(prefix.size(),24 if task['basis']=='u2' else 8)
            self.assertEqual(task['conditional_coefficient'],'27/4' if task['basis']=='u2' else '17/4')


if __name__=='__main__':unittest.main()
