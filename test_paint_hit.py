import importlib.util
import unittest

from replay_paint_hit import compare, EXPECTED


@unittest.skipUnless(importlib.util.find_spec("PIL"), "optional Pillow dependency")
class PixelContractTest(unittest.TestCase):
    def test_comparison_oracle(self):
        # Synthetic RGB image tests the comparison logic, not browser behavior.
        from PIL import Image
        im = Image.new("RGB", (4,1))
        cases = []
        for x,(key,(hit,pixel)) in enumerate(EXPECTED.items()):
            cases.append({"id":key,"x":x,"y":0,"hit":hit})
            im.putpixel((x,0),pixel)
        observed = {"dpr":1,"viewport":[4,1],"cases":cases}
        rows = compare(observed,im)
        self.assertEqual([r["target_hit"] for r in rows],[True,True,False,False])
        self.assertEqual([r["center_green"] for r in rows],[True,False,True,False])
        im.putpixel((1,0),(0,128,0))
        with self.assertRaises(ValueError):
            compare(observed,im)
        with self.assertRaises(ValueError):
            compare({**observed,"dpr":2},im)
