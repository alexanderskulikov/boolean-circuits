"""Check optional selector normalization independently and on real synthesis."""

import itertools
import json
from pathlib import Path
import tempfile
import unittest

from pysat.solvers import Solver

from exact import (_at_most_one, _Vars, SELECTION_ONEHOT, check_rows, synth,
                   SAT, UNSAT)


class SelectionTests(unittest.TestCase):
    def test_sequential_cardinality_on_every_assignment(self):
        for n in range(1,9):
            variables=_Vars();lits=[variables.new() for _ in range(n)];clauses=[]
            _at_most_one(clauses,variables,lits)
            with Solver(name='g3',bootstrap_with=clauses) as solver:
                for values in itertools.product((0,1),repeat=n):
                    assumptions=[l if b else -l for l,b in zip(lits,values)]
                    self.assertEqual(solver.solve(assumptions=assumptions),sum(values)<=1)

    def test_actual_symmetric_and_relational_synthesis(self):
        parity=[(xs,(sum(xs)%2,))for xs in itertools.product((0,1),repeat=3)]
        relation=[(xs,frozenset((a,b)for a,b in itertools.product((0,1),repeat=2)
                               if a+b==sum(xs)))
                  for xs in itertools.product((0,1),repeat=2)]
        for onehot in (False,True):
            for basis,size in (('b2',2),('u2',6)):
                status,c=synth(3,1,parity,size,basis,timeout=5,selection_onehot=onehot)
                self.assertEqual(status,SAT)
                self.assertTrue(check_rows(c,parity))
                self.assertTrue(basis=='b2' or c.is_aig())
            self.assertEqual(synth(3,1,parity,1,'b2',timeout=5,selection_onehot=onehot)[0],UNSAT)
            status,c=synth(2,2,relation,2,'u2',timeout=5,selection_onehot=onehot)
            self.assertEqual(status,SAT)
            self.assertTrue(check_rows(c,relation))

    def test_worker_context_and_encoder_provenance(self):
        from uniform_research import work
        task=dict(kind='counter',low_counter=True,encoding=(0,1,9,2),k=1,basis='u2',
                  gates=3,budget=5,selection_onehot=True)
        original=SELECTION_ONEHOT.get()
        with tempfile.TemporaryDirectory() as d:
            work(task,Path(d));result=json.loads((Path(d)/'result.json').read_text())
        self.assertEqual(result['status'],'low_counter_verified')
        self.assertFalse(result['uniform_bound_beaten'])
        self.assertEqual(len(result['synthesis_encoder_sha256']),64)
        self.assertEqual(SELECTION_ONEHOT.get(),original)


if __name__=='__main__':
    unittest.main()
