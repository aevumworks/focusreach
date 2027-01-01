import hashlib,json,unittest
from collections import Counter
from pathlib import Path
from filter_wrap_receipt import assess

def sample():
    return {"display":"flex","containerLeft":0,"containerRight":100,
            "groupLeft":0,"groupRight":100,"client":100,"scroll":100,
            "items":[{"id":"a","left":0,"right":50,"width":50,"height":20},
                     {"id":"b","left":50,"right":100,"width":50,"height":20}]}
class TestWrap(unittest.TestCase):
    def test_identity(self):
        self.assertEqual(assess(["a","b"],sample())["status"],"pass")
        self.assertEqual(assess(["b","a"],sample())["reason"],"identity_or_order")
        with self.assertRaises(ValueError):assess(["a","a"],sample())
    def test_middle_wrap_border(self):
        g=sample();g["items"][1].update(left=-1,right=49)
        self.assertEqual(assess(["a","b"],g)["outside"],["b"])
        self.assertFalse(assess(["a","b"],g)["horizontal_scroll"])
    def test_scroll_hidden_zero(self):
        g=sample();g["scroll"]=110
        self.assertEqual(assess(["a","b"],g)["status"],"review")
        g["display"]="none"
        self.assertEqual(assess(["a","b"],g)["status"],"unassessed")
        g=sample();g["items"][1]["height"]=0
        self.assertEqual(assess(["a","b"],g)["zero_size"],["b"])
    def test_invalid(self):
        for key,value in [("client",-1),("groupRight",float("nan")),("containerRight",-5)]:
            g=sample();g[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):assess(["a","b"],g)
        g=sample();g["items"][1]["width"]=42
        with self.assertRaises(ValueError):assess(["a","b"],g)
    def test_native_observations(self):
        root=Path(__file__).parent
        pins={"observed-filter-wrap.json":"d9441e9aaa3312ab88c10f94b1480250e589c4ff17a578e9a16efd0ffb2dce6b",
              "observed-filter-wrap-naive.json":"7f2209dae735d95adce280a028d6fd8f9136ebe799bb171851f948b0f2d7ae7b"}
        outcomes=[]
        for name,digest in pins.items():
            raw=(root/name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            rows=json.loads(raw)
            outcomes.append(Counter((r["control"],assess(r["expected"],r["geometry"])["status"]) for r in rows))
        self.assertEqual(outcomes[0],Counter({(True,"pass"):12,(False,"pass"):7,(False,"review"):5,(False,"unassessed"):3,(True,"unassessed"):3}))
        self.assertEqual(outcomes[1],Counter({(True,"pass"):7,(True,"review"):5,(True,"unassessed"):3}))
