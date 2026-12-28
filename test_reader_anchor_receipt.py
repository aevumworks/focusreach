import copy
import json
from pathlib import Path
import unittest
from reader_anchor_receipt import review
from replay_reader_anchor import summarize
class ReaderAnchorTests(unittest.TestCase):
    def test_actual_native_controls(self):
        r=json.loads(Path(__file__).with_name("observed-reader-anchor.json").read_text())
        self.assertEqual(summarize(r["observed"]),r["verified"])
        self.assertEqual(sum(v["anchor"]["matched"] for v in r["verified"].values()),3)
        self.assertEqual(sum(v["pixel"]["matched"] for v in r["verified"].values()),0)
    def test_counts_without_exact_window_and_clamp_fail(self):
        r=json.loads(Path(__file__).with_name("observed-reader-anchor.json").read_text())["observed"]["zoom_in"]["anchor"]
        changed=copy.deepcopy(r);changed["active_pages"][-1]=99
        self.assertEqual(len(changed["active_pages"]),len(r["active_pages"]))
        self.assertFalse(review(changed,20)["matched"])
        changed=copy.deepcopy(r);changed["clamped"]=True
        self.assertFalse(review(changed,20)["matched"])
        changed=copy.deepcopy(r);changed["marker_error_px"]=3
        self.assertFalse(review(changed,20)["matched"])
        changed=copy.deepcopy(r);changed["active_pages"].append(changed["active_pages"][0])
        with self.assertRaises(ValueError):review(changed,20)
