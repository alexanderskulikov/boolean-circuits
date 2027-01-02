"""Saturation induction, aliases and genuine SAT baseline dispatch."""

import tempfile
import json
from pathlib import Path
import unittest

from encoded_low_counter import (build_joint, canonical, encodings, search_task,
                                 verify_family)
from encoded_wide_counter import transition_rows
from exact import check_rows
from xaig import XAIG


class LowCounterTests(unittest.TestCase):
    def test_representation_enumeration(self):
        self.assertEqual(len(encodings(2)),9)
        self.assertEqual(len(encodings(3,True)),204)
        for e in encodings(2)+encodings(3,True):
            self.assertEqual(canonical(e),e)
            self.assertTrue({0,1,2}<=set(e))

    def test_full_baseline_and_aliases(self):
        # Two unary state wires; the third, when present, is a free alias.
        for width in (2,3):
            e=tuple([0,1,9,2]*(2 if width==3 else 1))
            for k in (1,2,3):
                c=XAIG(width+k);u,v=c.inputs()[:2]
                for x in c.inputs()[width:]:
                    v=c.OR(v,c.AND(u,x));u=c.OR(u,x)
                c.outputs=[u,v]+([c.input(3)] if width==3 else [])
                c=c.cleanup()
                self.assertTrue(check_rows(c,list(transition_rows(e,2,k))))
                with tempfile.TemporaryDirectory() as d:
                    checks=verify_family(e,k,c,'u2',Path(d),list(range(1,41))+[63,64,127])
                    self.assertEqual(len(checks),43)
                    self.assertTrue(list(Path(d).glob('joint12_u2_n1_*.json')))

    def test_genuine_sat_baseline_is_not_an_improvement(self):
        from uniform_research import work
        task=dict(kind='counter',low_counter=True,encoding=(0,1,9,2),k=1,basis='u2',gates=3,budget=5)
        with tempfile.TemporaryDirectory() as d:
            work(task,Path(d))
            result=json.loads((Path(d)/'result.json').read_text())
        self.assertEqual(result['status'],'low_counter_verified')
        self.assertEqual(result['ratio'],'3')
        self.assertFalse(result['uniform_bound_beaten'])


if __name__=='__main__':
    unittest.main()
