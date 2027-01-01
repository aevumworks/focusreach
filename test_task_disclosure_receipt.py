import json
from pathlib import Path
import unittest
from task_disclosure_receipt import review
class TaskDisclosureTests(unittest.TestCase):
    def test_actual_capture(self):
        data=json.loads(Path(__file__).with_name('task-disclosure-observed.json').read_text())
        r=review(data)
        self.assertEqual(r['pairs'],12)
        self.assertEqual(r['compact_controls_reachable'],12)
        self.assertEqual(r['reset_count'],12)
        self.assertTrue(all(x['saved_pixels']==110 for x in r['rows'] if x['lines']>1))
        self.assertTrue(any(x['saved_pixels']<0 for x in r['rows']))
    def test_missing_pair(self):
        data=json.loads(Path(__file__).with_name('task-disclosure-observed.json').read_text())
        with self.assertRaises(ValueError):review(data[:-1])
