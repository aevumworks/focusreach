import copy
import unittest
from replay_label_activation import EXPECTED, verify


class LabelActivationTest(unittest.TestCase):
    def synthetic(self):
        rows=[]
        for name,(hit,disabled,activates,children) in EXPECTED.items():
            state={"name":name,"control":name,"hit":hit,"size":[160,48],
                   "disabled":disabled,"checked":False,"click":0,"change":0,
                   "childClicks":children-int(name=="nested")}
            after={**state,"checked":activates,"click":int(activates),
                   "change":int(activates),"childClicks":children}
            rows.append({"before":state,"after":after})
        return rows

    def test_receipt_oracle(self):
        result=verify(self.synthetic())
        self.assertEqual([r["control_activated"] for r in result],[True,False,False,False])
        self.assertFalse(any(r["direct_hit_on_control"] for r in result))

    def test_reject_false_activation_or_wrong_control(self):
        for idx,phase,key,value in [(0,"after","checked",False),(1,"after","click",1),
                                   (2,"after","childClicks",0),(3,"after","change",1),
                                   (0,"before","control","wrong")]:
            rows=copy.deepcopy(self.synthetic())
            rows[idx][phase][key]=value
            with self.assertRaises(ValueError):
                verify(rows)


if __name__=="__main__":
    unittest.main()
