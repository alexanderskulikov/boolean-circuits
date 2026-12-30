"""Completeness and relation-level deduplication for partial cap2 probes."""

from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from low_counter_probe import make_tasks, relation_key


class LowCounterProbeTests(unittest.TestCase):
    def test_partial_codes_only_and_no_duplicate_relations(self):
        tasks=make_tasks()
        self.assertEqual(len(tasks),4224)
        self.assertEqual(len({relation_key(t) for t in tasks}),len(tasks))
        self.assertEqual(Counter(sum(x!=9 for x in t['encoding']) for t in tasks),
                         {3:40,4:264,5:864,6:1544,7:1512})
        for task in tasks:
            self.assertIn(9,task['encoding'])
            self.assertTrue(task['low_counter'])
            self.assertEqual(task['gates'],2*task['k'])
            self.assertEqual(task['attempt'],2)

    def test_previous_relation_excluded_even_with_other_budget_and_campaign(self):
        tasks=make_tasks();previous=dict(tasks[0],budget=1,campaign='old-test')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'queue.json').write_text(json.dumps([dict(task=previous)]))
            fresh=make_tasks(p)
        self.assertEqual(len(fresh),len(tasks)-1)
        self.assertNotIn(relation_key(previous),{relation_key(t) for t in fresh})


if __name__=='__main__':
    unittest.main()
