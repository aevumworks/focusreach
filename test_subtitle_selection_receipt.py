import json
from pathlib import Path
import unittest
from subtitle_selection_receipt import review
class SubtitleOwnershipTests(unittest.TestCase):
    def test_actual_records(self):
        rows=json.loads(Path(__file__).with_name('subtitle-selection-observed.json').read_text())
        r=review(rows)
        self.assertEqual(r['cases'],{'native':10,'guarded':10})
        self.assertEqual(r['failures'],{'native':6,'guarded':0})
    def test_selection_label_not_enough(self):
        rows=json.loads(Path(__file__).with_name('subtitle-selection-observed.json').read_text())
        old=next(r for r in rows if r['mode']=='native' and not r['matches'])
        self.assertEqual(old['selected'],old['expectedSelected'])
        self.assertNotEqual(old['visible'],old['expected'])
