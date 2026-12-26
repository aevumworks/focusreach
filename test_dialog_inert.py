import copy
import json
from pathlib import Path
import unittest
from replay_dialog_inert import EXPECTED,TARGETS,verify


class DialogInertTest(unittest.TestCase):
    def rows(self):
        rows=[]
        for name,(modal,wrapper,self_inert,inside,outside) in EXPECTED.items():
            targets={}
            for target,allowed,x in zip(TARGETS,(inside,outside),(332,40)):
                state={"id":target,"rect":[x,60,160,48],"center":[x+80,84],"hit":target if allowed else "panel",
                       "opened":True,"modal":modal,"wrapperInert":wrapper,"dialogInert":self_inert,
                       "targetOwnInert":False,"active":None,"clicks":0,"trusted":0}
                targets[target]={"focus":{"before":dict(state),"after":dict(state,active=target if allowed else None)},
                                 "click":{"before":dict(state),"after":dict(state,clicks=int(allowed),trusted=int(allowed))}}
            rows.append({"name":name,"targets":targets})
        return rows
    def test_predeclared_inert_boundary(self):
        r=verify(self.rows())
        self.assertEqual([(x["targets"]["inside"]["trusted_click"],x["targets"]["outside"]["trusted_click"]) for x in r],
                         [(True,True),(False,True),(True,False),(True,False),(False,False)])
    def test_reject_geometry_focus_hit_or_untrusted_click(self):
        for i,target,kind,phase,key,value in ((3,"inside","focus","after","active",None),
                (0,"outside","click","after","trusted",0),(2,"outside","click","before","hit","outside"),
                (1,"inside","click","after","rect",[331,60,160,48]),
                (4,"outside","focus","before","active","outside")):
            rows=copy.deepcopy(self.rows())
            rows[i]["targets"][target][kind][phase][key]=value
            with self.assertRaises(ValueError):verify(rows)

    def test_archived_native_observations(self):
        data=json.loads(Path(__file__).with_name("observed-dialog-inert.json").read_text(encoding="utf-8"))
        self.assertEqual(verify(data["observed"]),data["verified"])
