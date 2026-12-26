import copy
import json
from pathlib import Path
import unittest
from replay_shadow_focus import verify


class ShadowFocusTests(unittest.TestCase):
    def test_scope_and_click_receipt_is_not_native_browser_replay(self):
        rows=[]
        chains=(("plain",["plain"]),("open",["outer","inner","open-target"]),
                ("closed",["closed-host"]))
        for i,(name,chain) in enumerate(chains):
            before={"name":name,"center":[90+170*i,70],"size":[120,60],
                    "documentHit":chain[0],"publicHitChain":chain,"publicFocusChain":chain,
                    "fixtureLocalHit":True,"fixtureLocalFocus":True,
                    "clicks":{k:int(j<i) for j,(k,_) in enumerate(chains)}}
            after=copy.deepcopy(before)
            after["clicks"][name]=1
            rows.append({"before":before,"after":after})
        result=verify(rows)
        self.assertEqual(result[1]["public_hit_chain"],["outer","inner","open-target"])
        self.assertEqual(result[2]["public_hit_chain"],["closed-host"])
        for key,value in (("publicFocusChain",["outer"]),("documentHit","open-target"),
                          ("clicks",{"plain":1,"open":0,"closed":0})):
            modified=copy.deepcopy(rows)
            modified[1]["after"][key]=value
            with self.assertRaises(ValueError):
                verify(modified)

    def test_recorded_hosted_chrome_observation(self):
        record=json.loads(Path(__file__).with_name("observed-shadow-focus.json").read_bytes())
        self.assertEqual(record["chrome"],"159.0.8154.58")
        self.assertEqual(verify(record["observed"]),record["verified"])
        self.assertEqual([r["native_pointer_click"] for r in record["verified"]],[True]*3)
