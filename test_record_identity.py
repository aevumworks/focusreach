import copy
import json
from pathlib import Path
import unittest

from replay_record_identity import configure_cases


class RecordIdentityTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path(__file__).with_name("observed-record-identity.json").read_text())

    def test_recorded_actual_two_order_cases(self):
        self.assertEqual(configure_cases(self.data["observed"]),self.data["verified"])
        self.assertEqual(self.data["verified"]["reversed"]["first_dom_record"],"R71")
        self.assertEqual(self.data["verified"]["reversed"]["context_scoped_record"],"R17")

    def test_reject_wrong_context_missing_event_or_changed_geometry(self):
        for key,value in (("scoped_click_record","R71"),("first_click_record","R17"),
                          ("first_tab","preview-17"),("pixel_sha256","0"*64),
                          ("strict_ambiguous_refused",False)):
            with self.subTest(key=key):
                rows=copy.deepcopy(self.data["observed"])
                rows["reversed"][key]=value
                with self.assertRaises(ValueError): configure_cases(rows)
        rows=copy.deepcopy(self.data["observed"])
        rows["reversed"]["rects"]["R17"]["rect"][0]+=1
        with self.assertRaises(ValueError): configure_cases(rows)


if __name__=="__main__":
    unittest.main()
