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
