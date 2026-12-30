import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
import unittest

from pixel_probe_receipt import receipt

PIL = importlib.util.find_spec("PIL") is not None


@unittest.skipUnless(PIL, "requires Pillow")
class PixelProbeTests(unittest.TestCase):
    def test_threshold_and_windows(self):
        from PIL import Image
        before = Image.new("RGB", (3, 2), (0, 0, 0))
        after = before.copy()
        after.putpixel((0, 0), (5, 0, 0))
        after.putpixel((1, 0), (6, 0, 0))
        spec = {"delta": 5, "probes": [
            {"id": "left", "box": [0, 0, 1, 1], "min_changed": 0, "max_changed": 0},
            {"id": "right", "box": [1, 0, 2, 1], "min_changed": 1, "max_changed": 1}
        ]}
        result = receipt(before, after, spec)
        self.assertTrue(result["matched"])
        self.assertEqual(result["whole_frame_changed_pixels"], 1)
        spec["probes"][0]["box"] = [0, 0, 4, 1]
        with self.assertRaises(ValueError):
            receipt(before, after, spec)

    def test_multitile_probes_match_independent_sparse_pixels(self):
        from PIL import Image
        from random import Random
        rng=Random(82)
        before=Image.new("RGB",(1310,550),(10,20,30))
        after=before.copy()
        changed={}
        for x,y in [(1023,255),(1024,255),(1023,256),(1024,256),(1309,549),
                    *((rng.randrange(1310),rng.randrange(550)) for _ in range(1500))]:
            value=rng.choice(((15,20,30),(10,26,30),(10,20,37),(0,20,30)))
            after.putpixel((x,y),value)
            changed[x,y]=max(abs(a-b) for a,b in zip(value,(10,20,30)))
        boxes=[[0,0,1310,550],[1022,254,1026,258],[1010,240,1300,520],[1309,549,1310,550]]
        for delta in (0,5,6,255):
            expected={xy for xy,d in changed.items() if d>delta}
            probes=[]
            for i,(x0,y0,x1,y1) in enumerate(boxes):
                n=sum(x0<=x<x1 and y0<=y<y1 for x,y in expected)
                probes.append(dict(id=str(i),box=boxes[i],min_changed=n,max_changed=n))
            result=receipt(before,after,dict(delta=delta,probes=probes))
            self.assertTrue(result["matched"])
            self.assertEqual(result["whole_frame_changed_pixels"],len(expected))

    def test_cli_and_nonopaque_unavailable(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = root / "before.png"
            after = root / "after.png"
            spec = root / "spec.json"
            Image.new("RGB", (1, 1), (0, 0, 0)).save(before)
            Image.new("RGB", (1, 1), (1, 0, 0)).save(after)
            spec.write_text(json.dumps({"delta": 0, "probes": [
                {"id": "point", "box": [0,0,1,1], "min_changed": 1, "max_changed": 1}
            ]}))
            args = [sys.executable, str(Path(__file__).with_name("pixel_probe_receipt.py")),
                    str(before), str(after), str(spec)]
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 0)
            Image.new("RGB", (1, 1), (0, 0, 0)).save(after)
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 1)
            Image.new("RGBA", (1, 1), (1, 0, 0, 100)).save(after)
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
            after.write_bytes(b"invalid png")
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)

    @unittest.skipUnless(shutil.which("inkscape"), "requires Inkscape")
    def test_actual_layer_render(self):
        from layer_order_replay import replay
        result = replay()
        self.assertTrue(result["correct_reversed_rgb_histograms_equal"])
        self.assertTrue(result["cases"]["correct"]["matched"])
        self.assertFalse(result["cases"]["reversed"]["matched"])
        self.assertFalse(result["cases"]["hud_changed"]["matched"])
        self.assertEqual(result["cases"]["reversed"]["whole_frame_changed_pixels"], 10)


if __name__ == "__main__":
    unittest.main()
