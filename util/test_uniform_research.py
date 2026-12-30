"""Check state relations, repeated circuits, and the hard-stop controller."""

from datetime import datetime, timedelta, timezone
import itertools
import json
import os
from pathlib import Path
import signal
import tempfile
import time
import unittest
from unittest.mock import patch

from chain import ser
from exact import check_rows
from spec import spec
from store import best_circuit
import uniform_research as research
from xaig import XAIG


def unary_edge(source_mask=0, target_mask=0):
    def encoding(mask):
        e = [9]*8
        for state, code in enumerate((0, 1, 3, 7)):
            e[code ^ mask] = state
        return e
    c = XAIG(4)
    a, b, d = [c.input(i+1) ^ ((source_mask >> i) & 1) for i in range(3)]
    x = c.input(4)
    ys = [c.OR(a, x), c.OR(b, c.AND(a, x)), c.OR(d, c.AND(b, x))]
    c.outputs = [y ^ ((target_mask >> i) & 1) for i, y in enumerate(ys)]
    c = c.cleanup()
    return {'cap': 3, 'basis': 'u2', 'k': 1, 'source': encoding(source_mask),
            'target': encoding(target_mask), 'size': c.size(), 'circuit': ser(c)}


class ResearchTests(unittest.TestCase):
    def test_encoding_classes_and_redundant_codes(self):
        for cap, expected in ((3, 38), (4, 140)):
            singles, extras = research.encodings(cap, redundant=8)
            self.assertEqual(len(singles), expected)
            self.assertEqual(len(extras), 8)
            for e in singles+extras:
                self.assertEqual(set(e)-{9}, set(range(cap+1)))
                for transform in research.TRANSFORMS[::7]:
                    moved = [9]*8
                    for i, j in enumerate(transform):
                        moved[j] = e[i]
                    self.assertEqual(research.canonical(moved), e)

    def test_transition_and_zero_padded_cycle(self):
        edges = [unary_edge(0, 5), unary_edge(5, 0)]
        for edge in edges:
            research.verify_counter_result(edge)
        for function in ('exact2', 'threshold3'):
            for n in range(1, 11):
                c = research.build_counter_cycle(edges, n, function)
                tables = spec(function, n)
                rows = [(xs, (tables[0][sum(xs)],))
                        for xs in itertools.product((0, 1), repeat=n)]
                self.assertTrue(c.is_aig())
                self.assertTrue(check_rows(c, rows), (function, n))

    def test_modular_three_wire_cycles_and_padding(self):
        from chain import deser
        from store import REPO
        from verify import check_bdd
        library=json.loads((Path(REPO)/'util/blocks/mod3_u2.json').read_text())
        edges=[]
        for key in ('MID1_-012_0121','MID1_0121_-012'):
            _,source,target=key.split('_')
            source=[9 if ch=='-' else int(ch) for ch in source]+[9]*4
            target=[9 if ch=='-' else int(ch) for ch in target]+[9]*4
            c=XAIG(4)
            c.outputs=c.compose(deser(library[key]['c']),[c.input(1),c.input(2),c.input(4)])+[0]
            c=c.cleanup()
            edge=dict(cap=2,modulus=3,basis='u2',k=1,source=source,target=target,
                      size=c.size(),circuit=ser(c))
            research.verify_counter_result(edge)
            edges.append(edge)
        for n in range(1,21):
            c=research.build_counter_cycle(edges,n,'mod3')
            self.assertTrue(check_bdd(c,spec('mod3',n))[0],n)
        # A wrap-around transition must never be treated as saturation.
        wrong=dict(edges[0]);wrong.pop('modulus')
        with self.assertRaises(AssertionError):
            research.verify_counter_result(wrong)
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);(run/'jobs').mkdir();(run/'found').mkdir()
            for i,edge in enumerate(edges):
                folder=run/'jobs'/str(i);folder.mkdir()
                research.atomic(folder/'result.json',dict(edge,status='sat'))
            research.analyze_cycles(run)
            cert=json.loads((run/'cycles.json').read_text())[0]
            self.assertEqual(cert['modulus'],3)
            self.assertEqual(cert['ratio'],'11/2')
            self.assertFalse(cert['uniform_bound_beaten'])

    def test_worker_handles_sandbox_priority_restrictions(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = dict(kind='counter', cap=3, k=1, basis='u2', budget=1, gates=0,
                        source=unary_edge()['source'], target=unary_edge()['target'])
            with patch.object(research.os, 'nice', side_effect=PermissionError), \
                    patch.object(research, 'synth', return_value=('unknown', None)):
                research.work(task, Path(tmp))
            result = json.loads((Path(tmp)/'result.json').read_text())
            self.assertEqual(result['status'], 'unknown')

    def test_arithmetic_macro_families_and_padding(self):
        from verify import check_bdd
        macro = best_circuit('sum', 'b2', 5)
        for n in range(1, 25):
            for function in ('exact3', 'threshold4', 'sum'):
                c = (research.build_sum_family(macro, n, 'b2') if function == 'sum'
                     else research.build_clipped_family(macro, n, function))
                tables = spec(function, n)
                self.assertEqual(len(c.outputs), len(tables))
                self.assertTrue(check_bdd(c, tables)[0], (n, function))

    def test_direct_sum_synthesis_and_unsat_result(self):
        from chain import deser
        from verify import check_bdd
        with tempfile.TemporaryDirectory() as tmp:
            task = dict(kind='sum_opt',method='sat',n=3,basis='b2',gates=5,budget=5)
            result = research.optimize_task(task,Path(tmp))
            self.assertEqual(result['status'],'verified')
            self.assertTrue(check_bdd(deser(result['circuit']),spec('sum',3))[0])
            task['gates']=0
            self.assertEqual(research.optimize_task(task,Path(tmp))['status'],'unsat')

    def test_clipped_optimizer_replaces_full_sum_output_names(self):
        from chain import deser
        from verify import check_bdd
        with tempfile.TemporaryDirectory() as tmp:
            for basis in ('b2','u2'):
                task=dict(kind='clip_opt',method='abc',n=8,basis=basis,budget=1,seed=1729)
                result=research.optimize_task(task,Path(tmp))
                self.assertEqual(result['status'],'verified',basis)
                c=deser(result['circuit'])
                tables=[[v%2 for v in range(9)],[(v//2)%2 for v in range(9)],
                        [int(v>=4) for v in range(9)]]
                self.assertEqual(len(c.outputs),3)
                self.assertTrue(check_bdd(c,tables)[0],basis)

    def test_clipped_overflow_dont_cares_and_composition(self):
        from verify import check_bdd
        macro=best_circuit('sum','b2',5)
        p,q,h=macro.outputs
        # Deliberately wrong low bits after overflow; those rows must be
        # ignored locally and must still give correct complete functions.
        macro.outputs=[macro.OR(p,h),macro.OR(q,h),h]
        macro=macro.cleanup()
        research.verify_clipped_macro(macro,True)
        with self.assertRaises(AssertionError):
            research.verify_clipped_macro(macro,False)
        for n in range(1,34):
            for f in ('exact3','threshold4'):
                c=research.build_clipped_family(macro,n,f)
                self.assertTrue(check_bdd(c,spec(f,n))[0],(n,f))

    def test_pair_front_family_and_padding(self):
        from verify import check_bdd
        for b in (2, 3):
            macro = XAIG(2*b)
            xs = macro.inputs()
            us = [macro.OR(xs[2*i],xs[2*i+1]) for i in range(b)]
            flag = 0
            for i in range(b):
                flag = macro.OR(flag,macro.AND(xs[2*i],xs[2*i+1]))
            macro.outputs = us+[flag]
            self.assertTrue(check_rows(macro,list(research.pair_front_rows(b))))
            for n in range(1,33):
                for function in ('exact2','threshold3'):
                    c = research.build_pair_front_family(macro,n,function)
                    self.assertTrue(check_bdd(c,spec(function,n))[0],(b,n,function))

    def test_front_logarithmic_gain_does_not_claim_a_linear_gain(self):
        critical=research.front_improvement(5,2,8)
        self.assertEqual(critical['ratio'],'3')
        self.assertTrue(critical['uniform_bound_beaten'])
        self.assertTrue(critical['logarithmic_bound_beaten'])
        self.assertFalse(critical['linear_bound_beaten'])
        self.assertEqual(critical['improvement_kind'],'logarithmic')
        self.assertEqual(critical['logarithmic_coefficient'],'1/log2(5/2)')
        self.assertEqual(critical['logarithmic_remainder'],'O(sqrt(log n))')
        self.assertFalse(research.front_improvement(4,2,5)['uniform_bound_beaten'])
        self.assertFalse(research.front_improvement(5,2,9)['uniform_bound_beaten'])
        self.assertTrue(research.front_improvement(5,2,7)['linear_bound_beaten'])

    def test_saturated_front_relation_composes(self):
        # Verify every aggregate choice for three groups, including the
        # important 2+1, 1+1+1 and 2+2 cases. The proof extends by induction.
        for b,k in ((2,5),(3,7)):
            allowed={}
            for xs,ys in research.pair_front_rows(b,'saturated',k):
                allowed[sum(xs)]={(sum(y[:-1]),y[-1]) for y in ys}
            for weights in itertools.product(range(k+1),repeat=3):
                for choices in itertools.product(*(allowed[s] for s in weights)):
                    u=sum(v[0] for v in choices)
                    a=any(v[1] for v in choices)
                    observed=(u>=2 or a,u>=3 or (u>=2 and a))
                    self.assertEqual(observed,(sum(weights)>=2,sum(weights)>=3))
        from uniform_bounds import joint_low
        from verify import check_bdd
        macro=XAIG(5)
        macro.outputs=joint_low(macro,macro.inputs(),3)[1:]
        self.assertTrue(check_rows(macro,list(research.pair_front_rows(2,'saturated',5))))
        for n in range(1,41):
            for function in ('exact2','threshold3'):
                c=research.build_pair_front_family(macro,n,function)
                self.assertTrue(check_bdd(c,spec(function,n))[0],(n,function))

    def test_singleton_partitions_and_admission(self):
        self.assertEqual(list(research.singleton_partitions(5,2)),[(5,0),(4,1),(3,2)])
        for partition in research.singleton_partitions(7,3):
            rows=list(research.pair_front_rows(3,'saturated',7,partition))
            routes=[next(iter(ys))[:-1].index(1) for xs,ys in rows if sum(xs)==1]
            self.assertEqual(sorted(routes),[i for i,n in enumerate(partition) for _ in range(n)])
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);(run/'inbox').mkdir()
            task={'kind':'pair_front','pairs':2,'gates':4,'basis':'b2',
                  'budget':1,'priority':0,'attempt':0}
            research.atomic(run/'inbox/one.json',[task,task])
            queue=[]
            research.receive_tasks(run,queue)
            self.assertEqual(len(queue),1)
            self.assertTrue((run/'inbox/one.done').exists())
            self.assertEqual(json.loads((run/'queue.json').read_text()),queue)

    def test_counter_with_constant_state_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = [0,1,9,2,9,9,9,3]
            target = [0,1,2,3,9,9,9,9]
            c = XAIG(5)
            a,b,d,x,z = c.inputs()
            one = c.OR(a,x)
            two = c.OR(b,c.AND(a,x))
            three = c.OR(d,c.AND(b,x))
            c.outputs = [c.OR(c.XOR(one,two),three),two,z]
            task = dict(kind='counter',cap=3,k=1,basis='b2',budget=1,gates=7,
                        source=source,target=target)
            with patch.object(research,'synth',return_value=('sat',c)):
                research.work(task,Path(tmp))
            result=json.loads((Path(tmp)/'result.json').read_text())
            self.assertEqual(result['status'],'sat')
            self.assertIn('bench_omitted',result)

    def test_hard_deadline_kills_only_managed_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run/'jobs').mkdir()
            (run/'found').mkdir()
            dummy = run/'sleeper.py'
            dummy.write_text('import time\ntime.sleep(60)\n')
            task = {'kind': 'counter', 'budget': 30, 'priority': 0, 'attempt': 0}
            ident = research.task_id(task)
            research.atomic(run/'queue.json', [{'id': ident, 'status': 'pending', 'task': task}])
            research.atomic(run/'config.json', {'jobs': 1, 'until':
                (datetime.now(timezone.utc)+timedelta(seconds=6)).isoformat()})
            old = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
            before = time.monotonic()
            try:
                with patch.object(research, 'SCRIPT', dummy):
                    research.controller(run)
            finally:
                for sig, handler in old.items():
                    signal.signal(sig, handler)
            self.assertLess(time.monotonic()-before, 12)
            status = json.loads((run/'status.json').read_text())
            self.assertFalse(status['running'])
            self.assertEqual(status['reason'], 'deadline')
            queued = json.loads((run/'queue.json').read_text())[0]
            self.assertEqual(queued['status'], 'stopped_at_deadline')
            with self.assertRaises(ProcessLookupError):
                os.kill(queued['pid'], 0)


if __name__ == '__main__':
    unittest.main()
