import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from reach import audit


class FragmentDiagnosticsTests(unittest.TestCase):
    def test_partial_union_hides_complete_fragment(self):
        scene={"viewport":[0,0,100,100],"fragments":[[0,0,10,10],[20,20,60,60]],
               "occluders":[[0,0,10,10]]}
        result=audit(scene,with_fragments=True)
        rows=result.pop("fragment_diagnostics")
        self.assertEqual(result,audit(scene))
        self.assertEqual(result["classification"],"partially_covered")
        self.assertEqual([r["classification"] for r in rows],["fully_covered","geometrically_clear"])
        self.assertEqual([r["uncovered_area"] for r in rows],[0,1600])

    def test_overlap_not_additive_and_clip(self):
        s={"viewport":[0,0,20,20],"clip":[0,0,15,15],
           "fragments":[[0,0,10,10],[5,0,15,10],[20,20,30,30]],
           "occluders":[[0,0,6,10],[0,0,4,9]]}
        r=audit(s,with_fragments=True)
        parts=r["fragment_diagnostics"]
        self.assertEqual([v["classification"] for v in parts],["partially_covered","partially_covered","outside_viewport"])
        self.assertEqual(r["uncovered_area"],90)
        self.assertEqual(sum(x["uncovered_area"] for x in parts),130)

    def test_each_fragment_equals_single_target_oracle(self):
        rng=random.Random(17)
        def box():
            a,b=sorted(rng.choices(range(-4,12),k=2));c,d=sorted(rng.choices(range(-4,12),k=2))
            return [a,c,b,d]
        for _ in range(250):
            frag=[box() for _ in range(4)]
            shared={"viewport":[0,0,10,10],"clips":[box(),box()],"occluders":[box() for _ in range(5)]}
            result=audit({**shared,"fragments":frag},with_fragments=True)
            self.assertEqual(result.pop("fragment_diagnostics"),
                             [{"fragment_index":i,**audit({**shared,"target":f})} for i,f in enumerate(frag)])
            self.assertEqual(result,audit({**shared,"fragments":frag}))

    def test_cli_input_order_and_single_target(self):
        scene={"viewport":[0,0,10,10],"target":[0,0,5,5],"id":"example"}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"scene.json";p.write_text(json.dumps([scene]))
            before=p.read_bytes()
            plain=json.loads(subprocess.check_output([sys.executable,"-S","-B","reach.py",str(p)]))
            richer=json.loads(subprocess.check_output([sys.executable,"-S","-B","reach.py",str(p),"--per-fragment"]))
            row=richer[0].pop("fragment_diagnostics")[0];self.assertEqual(row.pop("fragment_index"),0)
            self.assertEqual(richer,plain)
            self.assertEqual(row,{k:v for k,v in plain[0].items() if k!="id"})
            self.assertEqual(p.read_bytes(),before)
