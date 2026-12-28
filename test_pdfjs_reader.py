import copy
import json
from pathlib import Path
import unittest
from replay_pdfjs_reader import verify
class PdfjsReaderTests(unittest.TestCase):
    def test_native_reader_controls_and_wrong_page(self):
        r=json.loads(Path(__file__).with_name("observed-pdfjs-reader.json").read_text())
        self.assertEqual(verify(r["observed"]),r["verified"])
        changed=copy.deepcopy(r["observed"]);changed["rapid"]["hitPage"]=50
        with self.assertRaises(AssertionError):verify(changed)
        changed=copy.deepcopy(r["observed"]);changed["wheel"]["pages"][0]["rgb"]=[0,0,0]
        with self.assertRaises(AssertionError):verify(changed)
        changed=copy.deepcopy(r["observed"]);changed["rapid"]["cancelled"]=0
        with self.assertRaises(AssertionError):verify(changed)
