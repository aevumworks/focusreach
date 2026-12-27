import json
from pathlib import Path
import unittest
from form_payload_receipt import compare
from replay_form_payload import verify

class FormPayloadTests(unittest.TestCase):
    def test_actual_recorded_receiver_controls(self):
        doc=json.loads(Path("observed-form-payload.json").read_text())
        self.assertEqual(verify(doc["observed"]),doc["verified"])
        selenium=json.loads(Path("observed-form-payload-selenium.json").read_text())
        self.assertEqual(verify(selenium["observed"]),selenium["verified"])
        self.assertEqual(doc["verified"],selenium["verified"])
        self.assertEqual(doc["fixture_response_delay_ms"],200)
        self.assertEqual(selenium["fixture_response_delay_ms"],200)
        self.assertTrue(doc["verified"]["normal"]["matches_approved"])
        self.assertTrue(doc["verified"]["readonly"]["matches_approved"])
        self.assertFalse(doc["verified"]["duplicate_before"]["matches_approved"])
        self.assertTrue(doc["verified"]["duplicate_before"]["receipt"]["last_value_projection_matches"])
        self.assertTrue(doc["verified"]["duplicate_after"]["receipt"]["first_value_projection_matches"])
    def test_intentional_duplicate_order_and_missing(self):
        expected=[["tag","a"],["tag","b"]]
        self.assertTrue(compare(expected,expected)["matches"])
        r=compare(expected,list(reversed(expected)))
        self.assertTrue(r["same_pair_multiset"]);self.assertFalse(r["matches"])
        self.assertEqual(compare(expected,expected[:1])["missing_pair_instances"],1)
        for bad in ({},[["x",2]],[["only"]]):
            with self.assertRaises(ValueError):compare(expected,bad)
