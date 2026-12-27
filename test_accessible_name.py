import copy
import json
from pathlib import Path
import unittest

from replay_accessible_name import verify


class AccessibleNameTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path(__file__).with_name("observed-accessible-name.json").read_text())

    def test_recorded_native_name_controls(self):
        result=verify(self.data["observed"])
        self.assertEqual(result,self.data["verified"])
        self.assertEqual({case for case,row in result.items() if row["same_accessible_name"]},
                         {"correct","missing_reference"})

    def test_geometry_or_accessibility_change_cannot_be_hidden(self):
        for field,value in (("pixel_sha256","0"*64),("geometry",[80,80,239,56]),
                            ("hit","decoy"),("focus",""),("name","Export report"),
                            ("labelRef","label"),("duplicateCount",2),("role","link")):
            with self.subTest(field=field):
                rows=copy.deepcopy(self.data["observed"])
                rows["wrong_target"][field]=value
                with self.assertRaises(ValueError):
                    verify(rows)
        rows=copy.deepcopy(self.data["observed"])
        rows.pop("duplicate_first")
        with self.assertRaises(ValueError):
            verify(rows)


if __name__=="__main__":
    unittest.main()
