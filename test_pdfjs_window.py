import copy
import hashlib
import json
from pathlib import Path
import unittest
from replay_pdfjs_window import fixture_pdf,verify
class PdfjsWindowTests(unittest.TestCase):
    def test_native_recording_and_page_identity(self):
        r=json.loads(Path(__file__).with_name("observed-pdfjs-window.json").read_text())
        self.assertEqual(r["pdf_sha256"],hashlib.sha256(fixture_pdf()).hexdigest())
        self.assertEqual(verify(r["verified"]),r["verified"])
        wrong=copy.deepcopy(r["verified"]);wrong["rows"]["page_guarded"]["rgb"]=[255,0,0]
        with self.assertRaises(AssertionError):verify(wrong)
        wrong=copy.deepcopy(r["verified"]);wrong["rows"]["zoom_guarded"]["width"]=120
        with self.assertRaises(AssertionError):verify(wrong)
        wrong=copy.deepcopy(r["verified"]);wrong["window"]["after"][0]["page"]=89
        with self.assertRaises(AssertionError):verify(wrong)
