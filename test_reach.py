"""Independent cell-count oracle and edge cases for reach.audit."""
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from reach import audit, union_area, _grid_scale, _union_sweep


def cells(rect):
    """Each integer cell represents a unit of area, not a sampled point."""
    left, top, right, bottom = rect
    return {(x, y) for x in range(left, right) for y in range(top, bottom)}


def oracle(doc):
    target = cells(doc["target"])
    view = target & cells(doc["viewport"])
    clipped = view.copy()
    for clip in doc.get("clips", ()):
        clipped &= cells(clip)
    clear = clipped.copy()
    for cover in doc.get("occluders", ()):
        clear -= cells(cover)

    if not view:
        label = "outside_viewport"
    elif not clipped:
        label = "clipped_out"
    elif not clear:
        label = "fully_covered"
    elif clear == clipped:
        label = "geometrically_clear"
    else:
        label = "partially_covered"
    return dict(classification=label, target_area=len(target),
                viewport_overlap_area=len(view), clipped_area=len(clipped),
                clip_loss_area=len(view - clipped), occluded_area=len(clipped - clear),
                uncovered_area=len(clear))


class ReachTests(unittest.TestCase):
    def check_grid(self, doc):
        expected = oracle(doc)
        actual = audit(doc)
        self.assertEqual({k: actual[k] for k in expected}, expected, msg=doc)
        return actual

    def test_center_hidden_does_not_imply_covered(self):
        square = [0, 0, 10, 10]
        result = self.check_grid(dict(target=square, viewport=square,
                                      occluders=[[1, 1, 9, 9]]))
        self.assertEqual(result["uncovered_area"], 36)
        self.assertEqual(result["classification"], "partially_covered")

    def test_duplicate_cross_and_disconnected_bands(self):
        covers = [[1, -1, 3, 6], [-2, 1, 5, 3], [0, 5, 6, 6], [1, 2, 2, 3]]
        square = [0, 0, 6, 6]
        for layers in (covers, list(reversed(covers)), covers * 64):
            result = self.check_grid(dict(target=square, viewport=square, occluders=layers))
            self.assertEqual(result["occluded_area"], 22)

    def test_meeting_edges_cover_without_any_single_full_cover(self):
        self.check_grid(dict(target=[-3, -2, 4, 4], viewport=[-5, -5, 5, 5],
                             occluders=[[-3, -2, 0, 4], [0, -2, 4, 1], [0, 1, 4, 4]]))

    def test_viewport_then_clips_then_occlusion(self):
        result = self.check_grid(dict(
            target=[-5, -5, 5, 5], viewport=[-3, -4, 8, 4],
            clips=[[-8, -1, 4, 4], [-2, -7, 8, 2]],
            occluders=[[-6, -6, -2, 2], [1, 0, 10, 7], [3, -4, 4, 2]]))
        self.assertEqual(result["clipped_area"], 18)
        self.assertEqual(result["uncovered_area"], 11)

    def test_zero_area_and_touching_edges(self):
        square = [0, 0, 5, 5]
        for changes in (
            {"target": [1, 0, 1, 4]},
            {"viewport": [0, 1, 1, 1]},
            {"viewport": [5, 1, 8, 3], "clips": [square], "occluders": [square]},
            {"clips": [[1, 1, 1, 1]], "occluders": [square]},
            {"clips": [[0, 0, 2, 5], [2, 0, 5, 5]]},
            {"clips": [[1, 1, 3, 3]], "occluders": [[3, 1, 4, 3], [2, 0, 2, 5]]},
        ):
            with self.subTest(**changes):
                self.check_grid({"target": square, "viewport": square, **changes})

    def test_exact_subpixel_gap_at_large_offset(self):
        x = 2**54
        result = audit(dict(
            target=[x, "-0.1", x + 1, "0.2"],
            viewport=[x, -1, x + 1, 1],
            occluders=[[x, -1, x + Fraction(1, 3), 1],
                       [f"{x}.3334", -1, x + 1, 1]]))
        self.assertEqual(result["classification"], "partially_covered")
        self.assertEqual(result["uncovered_area"], Fraction(1, 50000))
        self.assertEqual(result["occluded_area"], Fraction(14999, 50000))

    def test_inverted_rectangles_rejected_even_outside_view(self):
        for key in ("target", "viewport", "clips", "occluders"):
            for bad in ([2, 0, 1, 3], [0, 2, 1, -1]):
                doc = dict(target=[10, 10, 11, 11], viewport=[0, 0, 3, 3])
                doc[key] = [bad] if key in ("clips", "occluders") else bad
                with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                    audit(doc)

    def test_invalid_input_and_limits(self):
        square = [0, 0, 1, 1]
        for key, bad in (("target", [0, False, 1, 1]), ("target", [0, 0, 1]),
                         ("viewport", [0, 0, 1.1, 1]), ("occluders", [square] * 257),
                         ("clips", [square] * 257), ("clips", None)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit({"target": square, "viewport": square, key: bad})

    def test_seeded_integer_oracle(self):
        rng = random.Random(1040)

        def box():
            x, r = sorted(rng.choices(range(-7, 8), k=2))
            y, b = sorted(rng.choices(range(-7, 8), k=2))
            return [x, y, r, b]

        labels = set()
        for i in range(1000):
            # Alternate arbitrary scenes and overlap-heavy scenes.
            doc = dict(target=box() if i % 2 else [-5, -5, 5, 5],
                       viewport=box() if i % 2 else [-4, -4, 4, 4],
                       clips=[box() for _ in range(i % 3)],
                       occluders=[box() for _ in range(rng.randrange(13))])
            with self.subTest(case=i):
                labels.add(self.check_grid(doc)["classification"])
        self.assertEqual(labels, {"outside_viewport", "clipped_out", "fully_covered",
                                  "partially_covered", "geometrically_clear"})

    def test_separate_integer_grids_and_large_denominator_fallback(self):
        offset=2**54
        boxes=[(Fraction(offset)+Fraction(l,3),Fraction(-7)+Fraction(t,5),
                Fraction(offset)+Fraction(r,3),Fraction(-7)+Fraction(b,5))
               for l,t,r,b in [(0,0,9,7),(3,2,10,10),(3,2,10,10)]]
        expected=Fraction(len(cells([0,0,9,7]) | cells([3,2,10,10])),15)
        self.assertEqual(_grid_scale(boxes,0),3)
        self.assertEqual(_grid_scale(boxes,1),5)
        self.assertEqual(union_area(boxes),expected)
        self.assertEqual(_union_sweep(boxes,Fraction(0)),expected)
        # Large coprime-denominator axes must use the exact rational path.
        a=Fraction(1,5003);b=Fraction(1,5009)
        wide=[(a,Fraction(0),Fraction(2),Fraction(1)),
              (b,Fraction(0),Fraction(1),Fraction(2))]
        self.assertIsNone(_grid_scale(wide,0))
        self.assertEqual(union_area(wide),Fraction(2)-a+2*(1-b)-(1-a))
        self.assertEqual(union_area(wide),_union_sweep(wide,Fraction(0)))
        tall=[(t,l,bot,r) for l,t,r,bot in wide]
        self.assertIsNone(_grid_scale(tall,1))
        self.assertEqual(union_area(tall),union_area(wide))

    def test_cli_preserves_rational_area(self):
        doc = dict(target=[0, 0, "0.1", "0.3"], viewport=[0, 0, 1, 1])
        result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("reach.py"))],
                                input=json.dumps(doc), text=True, capture_output=True, check=True)
        self.assertEqual(Fraction(json.loads(result.stdout)["uncovered_area"]), Fraction(3, 100))


class FixtureInputTests(unittest.TestCase):
    def cli(self, *args, data=None):
        return subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("reach.py")), *args],
            input=data, text=True, capture_output=True,
        )

    def test_original_fixture_clip_must_not_disappear(self):
        old = dict(target=[32, 228, 176, 268], viewport=[0, 0, 1280, 720],
                   clip=[16, 16, 416, 208], occluders=[[16, 16, 416, 80]])
        result = audit(old)
        self.assertEqual(result["classification"], "clipped_out")
        self.assertEqual(result["uncovered_area"], 0)
        self.assertEqual(result["clip_loss_area"], 5760)
        with self.assertRaisesRegex(ValueError, "either clip or clips"):
            audit(dict(old, clips=[]))

    def test_quickstart_file_is_a_named_batch(self):
        result = self.cli(str(Path(__file__).with_name("example.json")))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([(row["id"], row["classification"], row["uncovered_area"])
                          for row in json.loads(result.stdout)], [
                              ("overlapping-covers", "partially_covered", "20"),
                              ("below-scrollport", "clipped_out", "0")])

    def test_fractional_json_keeps_original_decimal_token(self):
        # This decimal is indistinguishable from 1 as a binary float.
        text = '{"target":[0,0,1.000000000000000001,1],"viewport":[0,0,2,2],"clips":[[1,0,2,2]]}'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "my export.json"
            path.write_text(text, encoding="utf-8-sig")
            by_file = self.cli(str(path))
        by_pipe = self.cli(data=text)
        self.assertEqual(by_file.returncode, 0, by_file.stderr)
        self.assertEqual(by_file.stdout, by_pipe.stdout)
        self.assertEqual(json.loads(by_file.stdout)["uncovered_area"], "1/1000000000000000000")

    def test_bad_batch_names_record_and_prints_no_partial_result(self):
        square = [0, 0, 1, 1]
        valid = dict(target=square, viewport=square)
        result = self.cli(data=json.dumps([valid, dict(valid, clips=[None])]))
        self.assertEqual(result.returncode, 2)
        self.assertIn("record 2:", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_identical_geometry_reuses_union_without_changing_stage_evidence(self):
        from unittest.mock import patch
        doc={"viewport":[0,0,20,20],"fragments":[[0,0,8,8],[4,4,12,12]]}
        with patch("reach.union_area", wraps=union_area) as compute:
            report=audit(doc)
            self.assertEqual(compute.call_count,1)
        self.assertEqual(report["target_area"],112)
        self.assertEqual(report["viewport_overlap_area"],112)
        self.assertEqual(report["clipped_area"],112)
        self.assertEqual(report["uncovered_area"],112)
        self.assertEqual(report["classification"],"geometrically_clear")
        clipped=audit(dict(doc,clips=[[0,0,6,6]]))
        self.assertEqual(clipped["clipped_area"],36)
        self.assertEqual(clipped["uncovered_area"],36)


if __name__ == "__main__":
    unittest.main()
