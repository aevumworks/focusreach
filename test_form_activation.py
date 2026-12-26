import copy
import json
from pathlib import Path
import unittest
from replay_form_activation import EXPECTED,verify


class FormActivationTest(unittest.TestCase):
    def rows(self):
        result=[]
        for name,(valid,kind,no_validate,invalid,submits) in EXPECTED.items():
            before={"name":name,"hit":name+"-button","size":[160,48],"inputValid":valid,
                    "buttonType":kind,"authoredNoValidate":no_validate,"clicks":0,"invalid":0,"submits":0,"submitter":None}
            after=dict(before,clicks=1,invalid=invalid,submits=submits,submitter=name+"-button" if submits else None)
            result.append({"before":before,"after":after})
        return result
    def test_oracle_distinguishes_submit_event_from_native_click(self):
        r=verify(self.rows())
        self.assertTrue(all(x["direct_button_click"] for x in r))
        self.assertEqual([x["submit_event"] for x in r],[True,False,True,False,False])
    def test_archived_native_observations(self):
        data=json.loads(Path(__file__).with_name("observed-form-activation.json").read_text(encoding="utf-8"))
        self.assertEqual(verify(data["observed"]),data["verified"])

    def test_reject_wrong_submitter_or_preexisting_events(self):
        for idx,phase,key,value in [(1,"after","submits",1),(0,"after","submitter","other"),
                (4,"after","clicks",0),(2,"before","submits",1),(3,"before","hit","other")]:
            rows=copy.deepcopy(self.rows());rows[idx][phase][key]=value
            with self.assertRaises(ValueError):verify(rows)


if __name__=="__main__":unittest.main()
