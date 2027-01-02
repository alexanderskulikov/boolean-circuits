"""Functional checks for generated circuits and search lifecycle safety.

Run with .venv/bin/python -m unittest discover -s util -p test_night_search.py
"""

from datetime import datetime, timedelta
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from exact import check_rows
from night_search import REPO, ZONE, event, kill_group, make_report
from search_constructions import Constructors, identify_outputs, restrict_inputs
from search_cuts import random_cut, replace
from spec import FUNCTIONS, is_trivial
from store import best_circuit
from verify import check
from xaig import XAIG


class ConstructionTests(unittest.TestCase):
    def test_arithmetic_and_carries(self):
        for basis in ('b2', 'u2'):
            maker = Constructors(basis, 417)
            for n in range(2, 10):
                for f in FUNCTIONS:
                    if is_trivial(f, n):
                        continue
                    for variant in range(6):
                        for method in (maker.arithmetic, maker.carry_split):
                            c = method(f, n, variant)
                            if c is None:
                                continue
                            with self.subTest(basis=basis, f=f, n=n, variant=variant,
                                              method=method.__name__):
                                self.assertTrue(c.topo_ok())
                                if basis == 'u2':
                                    self.assertTrue(c.is_aig())
                                ok, message = check(c, f, n)
                                self.assertTrue(ok, message)

    def test_arbitrary_restrictions_and_duality(self):
        rng = random.Random(31)
        for source in FUNCTIONS:
            c = best_circuit(source, 'b2', 8)
            for _ in range(10):
                fixed = {p: rng.randrange(2) for p in rng.sample(range(8), 3)}
                ones = sum(fixed.values())
                for dual in (False, True):
                    d = restrict_inputs(c, fixed, dual)
                    for fname, candidate in identify_outputs(d, source, 3 - ones, ones, dual):
                        with self.subTest(source=source, f=fname, fixed=fixed, dual=dual):
                            ok, message = check(candidate, fname, 5)
                            self.assertTrue(ok, message)

    def test_constant_outputs_are_removed(self):
        for source in ('sum', 'sort'):
            c = best_circuit(source, 'b2', 8)
            d = restrict_inputs(c, {1: 0, 4: 0, 6: 0})
            matches = dict(identify_outputs(d, source, 3, 0))
            self.assertIn(source, matches)
            self.assertTrue(check(matches[source], source, 5)[0])
        c = best_circuit('sort', 'u2', 8)
        d = restrict_inputs(c, {2: 1, 4: 0, 7: 0}, True)
        matches = dict(identify_outputs(d, 'sort', 2, 1, True))
        self.assertIn('sort', matches)
        self.assertTrue(check(matches['sort'], 'sort', 5)[0])

    def test_cut_truth_tables_and_replacement(self):
        rng = random.Random(729)
        c = best_circuit('majority', 'b2', 7)
        for root in sorted(c.reachable()):
            if root <= c.n:
                continue
            cut = random_cut(c, root, rng, 4)
            if cut is None:
                continue
            leaves, table, _ = cut
            # Extract the original cut using the same leaf boundary.
            d = XAIG(len(leaves))
            mapping = {0: 0, **{v: d.input(i + 1) for i, v in enumerate(leaves)}}

            def visit(v):
                if v not in mapping:
                    kind, a, b = c.nodes[v]
                    x, y = visit(a >> 1) ^ (a & 1), visit(b >> 1) ^ (b & 1)
                    mapping[v] = d.AND(x, y) if kind == 'AND' else d.XOR(x, y)
                return mapping[v]

            d.outputs = [visit(root)]
            rows = [(tuple((r >> j) & 1 for j in range(len(leaves))), ((table >> r) & 1,))
                    for r in range(1 << len(leaves))]
            self.assertTrue(check_rows(d, rows))
            e = replace(c, root, leaves, d)
            self.assertEqual(e.size(), c.size())
            self.assertTrue(check(e, 'majority', 7)[0])


class LifecycleTests(unittest.TestCase):
    def test_report_counts_new_and_improved_targets(self):
        with tempfile.TemporaryDirectory() as directory, patch('night_search.snapshot', return_value={}):
            run = Path(directory)
            (run / 'baseline.json').write_text('{}')
            for before, after in ((None, 8), (8, 6)):
                event(run, kind='improvement', function='sum', basis='b2', n=3,
                      before=before, after=after, method='cuts-test')
            event(run, kind='cleanup-blocked', job_pid=1234)
            make_report(run, {'status': 'stopped', 'until': 'now', 'completed': 2})
            progress = json.loads((run / 'progress.json').read_text())
            self.assertEqual(progress['own_targets'], 1)
            self.assertEqual(progress['own_gates_saved'], 2)
            self.assertEqual(progress['improvements_by_method'], {'cuts': 2})
            self.assertEqual(progress['recent_errors'][0]['kind'], 'cleanup-blocked')

    def test_completed_job_is_not_signalled(self):
        proc = Mock(pid=1234)
        proc.poll.return_value = 0
        with patch('night_search.os.killpg', side_effect=PermissionError) as send:
            self.assertTrue(kill_group(proc))
        send.assert_not_called()

    def test_exit_race_during_cleanup(self):
        proc = Mock(pid=1234)
        proc.poll.side_effect = [None, 0]
        with patch('night_search.os.killpg', side_effect=PermissionError):
            self.assertTrue(kill_group(proc))

    def test_permission_failure_keeps_live_job_pending(self):
        proc = Mock(pid=1234)
        proc.poll.return_value = None
        with patch('night_search.os.killpg', side_effect=PermissionError):
            self.assertFalse(kill_group(proc))

    def test_kills_descendants(self):
        code = ('import subprocess,sys,time; '
                'p=subprocess.Popen([sys.executable,"-c","import time; time.sleep(60)"]); '
                'print(p.pid,flush=True); time.sleep(60)')
        proc = subprocess.Popen([sys.executable, '-c', code], start_new_session=True,
                                stdout=subprocess.PIPE, text=True)
        self.assertTrue(proc.stdout.readline().strip().isdigit())
        self.assertTrue(kill_group(proc))
        # A living descendant would keep the inherited stdout pipe open.
        remaining, _ = proc.communicate(timeout=3)
        self.assertEqual(remaining, '')
        self.assertIsNotNone(proc.returncode)

    def test_detached_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory) / 'run'
            for name in ('logs', 'cuts', 'candidates', 'discoveries', 'scratch'):
                (run / name).mkdir(parents=True, exist_ok=True)
            (run / 'baseline.json').write_text('{}')
            (run / 'config.json').write_text(json.dumps({
                'until': (datetime.now(ZONE) + timedelta(seconds=2)).isoformat(),
                'workers': 1, 'max_workers': 1, 'seed': 41, 'nice': 10}))
            subprocess.run([sys.executable, str(REPO / 'util/night_search.py'),
                            'run', '--run-dir', str(run)], check=True, timeout=15)
            state = json.loads((run / 'state.json').read_text())
            self.assertEqual(state['status'], 'deadline-reached')
            self.assertEqual(state['active'], [])
            self.assertTrue((run / 'REPORT.md').is_file())


if __name__ == '__main__':
    unittest.main()
