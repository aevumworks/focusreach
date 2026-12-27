import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from form_intent_receipt import review

APPROVED=[{"case":"enter","submit":{"submitter":"draft","entries":[["title","secret"],["intent","draft"],["tag","a"],["tag","b"]]}},
          {"case":"blocked","submit":None},
          {"case":"program","submit":{"submitter":None,"entries":[["title","other"]]}}]
OBSERVED=[{"case":a["case"],"events":[] if a["submit"] is None else [a["submit"]]} for a in APPROVED]

class FormIntentTests(unittest.TestCase):
    def test_match_and_absence_distinct(self):
        self.assertTrue(review(APPROVED,OBSERVED)["matched"])
        r=review(APPROVED,[OBSERVED[0],OBSERVED[2]])
        self.assertEqual(r["cases"][1]["status"],"missing_observation")
        r=review(APPROVED,[OBSERVED[0],{"case":"blocked","events":[APPROVED[2]["submit"]]},OBSERVED[2]])
        self.assertEqual(r["cases"][1]["status"],"event_count_mismatch")
        self.assertFalse(r["matched"])

    def test_order_identity_and_duplicates(self):
        r=copy.deepcopy(OBSERVED);r[0]["events"][0]["entries"][-2:]=[["tag","b"],["tag","a"]]
        check=review(APPROVED,r)["cases"][0]
        self.assertTrue(check["submitter_matches"]);self.assertFalse(check["ordered_entries_matches"])
        self.assertEqual(check["missing_pair_instances"],0)
        r=copy.deepcopy(OBSERVED);r[0]["events"][0]["submitter"]="preview"
        self.assertFalse(review(APPROVED,r)["matched"])
        r=copy.deepcopy(OBSERVED);r[0]["events"].append(r[0]["events"][0])
        self.assertEqual(review(APPROVED,r)["cases"][0]["status"],"event_count_mismatch")
        with self.assertRaises(ValueError):review(APPROVED,OBSERVED+[OBSERVED[0]])

    def test_cli_pin_redaction_and_no_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"approved.json";q=Path(td)/"observed.json"
            p.write_text(json.dumps(APPROVED));q.write_text(json.dumps(OBSERVED))
            saved=(p.read_bytes(),q.read_bytes())
            cmd=[sys.executable,str(Path(__file__).with_name("form_intent_receipt.py")),str(p),str(q),"--require-approved-sha256"]
            pin=hashlib.sha256(saved[0]).hexdigest()
            r=subprocess.run(cmd+[pin],capture_output=True);self.assertEqual(r.returncode,0)
            for token in (b"secret",b"draft",b"title"):self.assertNotIn(token,r.stdout+r.stderr)
            self.assertEqual(saved,(p.read_bytes(),q.read_bytes()))
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,1)
            q.write_text('[{"case":"enter","case":"blocked","events":[]}]')
            r=subprocess.run(cmd+[pin],capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
