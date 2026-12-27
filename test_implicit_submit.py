"""Oracle controls only; native measurements are required separately."""
import copy
import unittest
from replay_implicit_submit import EXPECTED,GESTURES,verify

def synthetic():
    rows=[]
    for variant,(order,kind,disabled,intents) in EXPECTED.items():
        for gesture,intent in zip(GESTURES,intents):
            before={"variant":variant,"domOrder":order,"events":[],
                    "buttons":[{"id":name,"label":name.title(),"box":[176+i*176,16,160,48],
                                "center":[280+i*176,64],"hit":name,
                                "type":kind if i==0 else "submit","disabled":disabled if i==0 else False}
                               for i,name in enumerate(("draft","preview"))]}
            after=copy.deepcopy(before)
            after["events"]=[] if intent is None else [{"submitter":intent,"withoutSubmitter":None,
                                                       "withSubmitter":intent,"title":"Demo"}]
            rows.append({"gesture":gesture,"before":before,"after":after})
    return rows

class ImplicitSubmitTest(unittest.TestCase):
    def test_expected_oracle_not_browser_evidence(self):
        out=verify(synthetic())
        self.assertEqual(len(out),12)
        self.assertEqual([r["submitter"] for r in out if r["gesture"]=="enter"],["draft","preview",None,"preview"])
    def test_wrong_default_same_geometry(self):
        rows=synthetic();rows[3]["after"]["events"]=rows[0]["after"]["events"]
        with self.assertRaises(ValueError):verify(rows)
    def test_missing_submitter_and_layout(self):
        rows=synthetic();rows[0]["after"]["events"][0]["withSubmitter"]=None
        with self.assertRaises(ValueError):verify(rows)
        rows=synthetic();rows[3]["before"]["buttons"][0]["box"][0]+=1
        with self.assertRaises(ValueError):verify(rows)
