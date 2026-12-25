import importlib.util
import unittest
from replay_clip_path import observe, EXPECTED, GREEN, WHITE


@unittest.skipUnless(importlib.util.find_spec("PIL"), "optional Pillow")
class ClipPathObservationTests(unittest.TestCase):
    def test_independent_expected_pixel_and_hit_controls(self):
        from PIL import Image
        image = Image.new("RGB", (900, 700), WHITE)
        image.putpixel((4, 4), (255, 0, 255))
        image.putpixel((699, 119), (0, 255, 255))
        cases = []
        for key, left in (("clear", 40), ("partial", 200), ("clipped", 360)):
            samples = []
            for (x,y), expected in zip(((left+20,55),(left+100,105)), EXPECTED[key]):
                if expected:
                    image.putpixel((x,y), GREEN)
                samples.append({"x": x, "y": y, "hit": key if expected else key+"-scene"})
            cases.append({"id": key, "active": key, "rect": [left,40,left+120,120],
                          "samples": samples})
        measured = {"dpr": 1, "viewport": [900,700], "cases": cases}
        self.assertEqual([x["box_only_uncovered_area"] for x in observe(measured, image)], [9600]*3)
        image.putpixel((380,55), GREEN)
        with self.assertRaisesRegex(ValueError, "unexpected hit or paint"):
            observe(measured, image)
