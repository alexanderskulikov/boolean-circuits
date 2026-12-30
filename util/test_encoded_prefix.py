"""A charged prefix is a restricted search, with a full final relation check."""

import unittest

from encoded_adders import macro_rows
from encoded_layers import fallback_macro
from encoded_prefix import evaluate,expose,search,two_wire_tasks,raw_tree_tasks,wide_parity_tasks,xor3
from exact import check_rows,SAT
from chain import deser
from test_encoded_mixed import preparation
from xaig import XAIG


class PrefixTests(unittest.TestCase):
    def test_wiring_only_positive_control_replays_every_original_code(self):
        encoding=(0,1,2,1)
        for basis in ('b2','u2'):
            block=fallback_macro(encoding,basis);prefix=XAIG(5)
            outputs=prefix.compose(block,prefix.inputs());prefix=expose(prefix,outputs[:1])
            rows=list(macro_rows(encoding));status,c=search(rows,prefix,prefix.size(),basis,5)
            self.assertEqual(status,SAT)
            self.assertTrue(check_rows(c,rows))
            self.assertTrue(basis!='u2' or c.is_aig())
            self.assertLessEqual(c.size(),prefix.size())
            status,c=search(rows,prefix,prefix.size()-1,basis,5)
            self.assertEqual(status,'prefix_over_budget');self.assertIsNone(c)

    def test_every_proposed_fixed_parity_matches_the_full_macro(self):
        encodings=((0,1,9,2),(0,1,2,1))
        tasks=two_wire_tasks({e:preparation(e,'u2') for e in encodings},1)
        self.assertEqual(len(tasks),16)
        for task in tasks:
            e=tuple(task['source_encoding']);prefix=deser(task['prefix_circuit'])
            self.assertTrue(prefix.is_aig())
            self.assertEqual(prefix.size(),8 if e==encodings[0] else 6)
            for xs,ys in macro_rows(e):
                self.assertEqual({y[0] for y in ys},{evaluate(prefix,xs)[0]})

    def test_raw_tree_prefixes_match_every_actual_macro_input(self):
        from collections import Counter
        from encoded_wide import macro_rows as wide_rows
        tasks=raw_tree_tasks(1,1)
        self.assertEqual(Counter(t['basis'] for t in tasks),{'u2':616,'b2':11})
        for task in tasks:
            prefix=deser(task['prefix_circuit'])
            self.assertEqual(prefix.size(),18 if task['basis']=='u2' else 6)
            self.assertTrue(task['basis']!='u2' or prefix.is_aig())
            for xs,ys in wide_rows(task['encoding']):
                self.assertEqual({y[0] for y in ys},{evaluate(prefix,xs)[0]})

    def test_partial_wide_prefix_respects_valid_aliases(self):
        from chain import ser
        from encoded_wide import macro_rows as wide_rows
        encoding=(0,1,1,2,9,9,2,3)
        for basis in ('b2','u2'):
            prep=XAIG(3);a,b,c=prep.inputs();prep.outputs=[b,prep.OR(a,c),prep.AND(a,c)]
            decoder=XAIG(3);b,u,a=decoder.inputs();pair=decoder.AND(u,a^1)
            decoder.outputs=[xor3(decoder,b,pair,0) if basis=='u2' else decoder.XOR(b,pair)]
            data=[dict(basis=basis,encoding=encoding,preparation=ser(prep),decoder=ser(decoder))]
            tasks=wide_parity_tasks(data,1)
            self.assertEqual(len(tasks),8 if basis=='u2' else 2)
            for task in tasks:
                prefix=deser(task['prefix_circuit'])
                self.assertEqual(prefix.size(),14 if basis=='u2' else 6)
                for xs,ys in wide_rows(encoding):
                    self.assertEqual({y[0] for y in ys},{evaluate(prefix,xs)[0]})


if __name__=='__main__':unittest.main()
