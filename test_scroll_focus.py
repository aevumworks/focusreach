import copy
import json
from pathlib import Path
import unittest
from replay_scroll_focus import verify


class ScrollFocusTests(unittest.TestCase):
    def test_fixture_observation_contract_not_native_replay(self):
        rows=[]
        for name,active,scroll,hit in (
            ("initial",False,0,False),("focus_prevent_scroll",True,0,False),
            ("explicit_scroll_while_focused",True,265,True),("reset",False,0,False),
            ("default_focus",True,265,True)):
            rows.append({"name":name,"active":active,"scrollTop":scroll,"pageScrollY":0,
                         "targetRect":[44,324-scroll,164,384-scroll],"clipRect":[24,24,284,154],
                         "viewport":[0,0,900,500],"centerHit":hit})
        r=verify(rows)
        self.assertEqual([x["viewport_only_area"] for x in r],[7200]*5)
        self.assertEqual([x["scrollport_rect_intersection"] for x in r],[0,0,7200,0,7200])
        modified=copy.deepcopy(rows);modified[1]["centerHit"]=True
        with self.assertRaises(ValueError):verify(modified)
        modified=copy.deepcopy(rows);modified[4]["scrollTop"]=0
        with self.assertRaises(ValueError):verify(modified)

    def test_recorded_hosted_chrome_observations(self):
        recorded=json.loads(Path(__file__).with_name("observed-scroll-focus.json").read_bytes())
        self.assertEqual(recorded["chrome"],"159.0.8154.58")
        result=verify(recorded["observed"])
        self.assertEqual(result,recorded["verified"])
        self.assertEqual([r["scrollTop"] for r in result],[0,0,265,0,265])
