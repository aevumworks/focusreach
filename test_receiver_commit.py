import copy
import json
from pathlib import Path
import tempfile
import unittest

from replay_receiver_commit import verify, pinned_companion


class ReceiverCommitTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path(__file__).with_name("observed-receiver-commit.json").read_text())["verified"]

    def test_recorded_native_cases(self):
        self.assertEqual(verify(self.data),self.data)
        self.assertEqual(self.data["wrong_record_success"]["matched_count"],0)
        self.assertTrue(self.data["rolled_back_success"]["browser"]["receipts"][0]["clientAccepted"])
        self.assertFalse(self.data["committed_error"]["browser"]["receipts"][0]["clientAccepted"])

    def test_refuse_unexpected_or_overstated_receipts(self):
        for case,key,value in (
            ("rolled_back_success","settled_count",1),
            ("wrong_record_success","matched_count",1),
            ("committed_error","requests_received",2),
            ("correct","incomplete",{"exactlyOnce":"yes","atLeastOnce":"yes"}),
            ("duplicate_success","complete",{"exactlyOnce":"yes","atLeastOnce":"yes"}),
        ):
            with self.subTest(case=case,key=key):
                r=copy.deepcopy(self.data);r[case][key]=value
                with self.assertRaises(ValueError):verify(r)

    def test_companion_wrong_bytes_fail_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"cli.mjs").write_text("not the pinned program")
            with self.assertRaises(ValueError):pinned_companion(root,root/"out")
            self.assertFalse((root/"out").exists())


if __name__=="__main__": unittest.main()
