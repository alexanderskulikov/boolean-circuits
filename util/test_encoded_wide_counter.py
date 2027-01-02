"""Every state code and all input counts in finite-state constructions."""

import tempfile
import unittest
from pathlib import Path

from encoded_wide_counter import embeddings,weighted_encodings,transition_rows,build_family,make_tasks
from exact import check_rows
from spec import spec
from verify import check_bdd
from xaig import XAIG


def unary_control(cap=3):
    encoding=[9]*16
    for state in range(cap+1):encoding[2**state-1]=state
    c=XAIG(5);state=c.inputs()[:4];x=c.inputs()[4]
    c.outputs=[c.OR(state[0],x)]
    c.outputs.extend(c.OR(state[j],c.AND(state[j-1],x)) for j in range(1,cap))
    c.outputs.extend([0]*(4-cap))
    return tuple(encoding),c.cleanup()


class WideCounterTests(unittest.TestCase):
    def test_selected_embeddings_and_conditional_costs(self):
        self.assertEqual(len(embeddings(3)),35)
        self.assertGreaterEqual(len(embeddings(4)),48)
        tasks=make_tasks()
        self.assertEqual(sum(t['campaign']=='four-wire-saturated-counters' for t in tasks),166)
        for task in tasks:
            encoding=task['encoding'];cap=task['cap']
            self.assertEqual(set(encoding)-{9},set(range(cap+1)))
            valid=sum(value!=9 for value in encoding)
            self.assertEqual(valid,16 if 'weights' in task else cap+1)
            self.assertEqual(len(list(transition_rows(encoding,cap,task['k']))),2**task['k']*valid)
            self.assertTrue(task['wide_counter'])
        for cap in (3,4):
            self.assertTrue(weighted_encodings(cap))
            for encoding,weights in weighted_encodings(cap):
                for code,value in enumerate(encoding):
                    self.assertEqual(value,min(cap,sum(w*((code>>j)&1) for j,w in enumerate(weights))))

    def test_complete_repeated_counter_and_zero_padding(self):
        for cap in (3,4):
            encoding,c=unary_control(cap)
            self.assertTrue(check_rows(c,list(transition_rows(encoding,cap,1))))
            # Compose two steps into one to exercise every final partial block.
            pair=XAIG(6);state=pair.inputs()[:4]
            for x in pair.inputs()[4:]:state=pair.compose(c,state+[x])
            pair.outputs=state;pair=pair.cleanup()
            self.assertTrue(check_rows(pair,list(transition_rows(encoding,cap,2))))
            functions=('exact2','threshold3') if cap==3 else ('exact3','threshold4')
            for n in list(range(1,41))+[63,64,127]:
                for function in functions:
                    family=build_family(n,encoding,cap,2,pair,function)
                    self.assertTrue(check_bdd(family,spec(function,n))[0],(n,function))

    def test_genuine_sat_control_is_not_a_uniform_improvement(self):
        import json
        from uniform_research import work
        encoding,c=unary_control()
        task=dict(kind='counter',wide_counter=True,encoding=encoding,cap=3,k=1,
                  basis='u2',gates=c.size(),budget=5)
        with tempfile.TemporaryDirectory() as folder:
            work(task,Path(folder));result=json.loads((Path(folder)/'result.json').read_text())
        self.assertEqual(result['status'],'wide_counter_verified')
        self.assertEqual(result['valid_transition_rows'],8)
        self.assertFalse(result['uniform_bound_beaten'])


if __name__=='__main__':unittest.main()
