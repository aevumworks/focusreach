import copy
import json
from pathlib import Path
import unittest
from form_payload_receipt import compare
from replay_formdata_preflight import verify

ROOT=Path(__file__).resolve().parent

class FormDataPreflightTests(unittest.TestCase):
    def test_native_recording_and_receiver_contract(self):
        rows=json.loads((ROOT/"observed-formdata-preflight.json").read_text())["verified"]
        self.assertEqual(verify(rows),rows)
        approved=[["title","Demo"],["intent","draft"],["sample","1"]]
        for name in ("native","passive","preflight","submit_listener"):
            self.assertEqual(len(rows[name]["requests"]),1)
            receipt=compare(approved,rows[name]["requests"][0])
            self.assertEqual(receipt["matches"],name in ("native","passive"))
        for name in ("preflight","submit_listener"):
            self.assertTrue(compare(approved,rows[name]["observed"])["matches"])
            self.assertFalse(compare(approved,rows[name]["requests"][0])["matches"])
        for name in ("constructor_only","cancel"):
            self.assertEqual(rows[name]["requests"],[])

    def test_duplicate_request_or_projection_not_valid(self):
        rows=json.loads((ROOT/"observed-formdata-preflight.json").read_text())["verified"]
        altered=copy.deepcopy(rows)
        altered["preflight"]["requests"].append(altered["preflight"]["requests"][0])
        with self.assertRaises(AssertionError): verify(altered)
        altered=copy.deepcopy(rows)
        altered["preflight"]["requests"]=[altered["preflight"]["observed"]]
        with self.assertRaises(AssertionError): verify(altered)
