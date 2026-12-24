from fractions import Fraction
import random
import unittest

from reach import audit


class FragmentTests(unittest.TestCase):
    def test_bbox_can_leave_only_empty_space(self):
        base = {"viewport": [0, 0, 100, 100],
                "occluders": [[0, 0, 100, 20], [0, 40, 100, 60]]}
        # The target lives in two short disjoint line fragments.
        fragments = audit({**base, "fragments": [[0, 0, 60, 20], [0, 40, 60, 60]]})
        bounds = audit({**base, "target": [0, 0, 60, 60]})
        self.assertEqual(fragments["uncovered_area"], 0)
        self.assertEqual(fragments["classification"], "fully_covered")
        self.assertEqual(bounds["uncovered_area"], 1200)

    def test_overlapping_fragments_not_double_counted(self):
        r = audit({"fragments": [[0, 0, 2, 2], [1, 0, 3, 2], [0, 0, 2, 2]],
                   "viewport": [0, 0, 3, 2], "occluders": [[1, 0, 2, 2]]})
        self.assertEqual(r["target_area"], 6)
        self.assertEqual(r["occluded_area"], 2)
        self.assertEqual(r["uncovered_area"], 4)

    def test_reject_ambiguous_or_empty(self):
        for scene in ({"target": [0, 0, 1, 1], "fragments": [[0, 0, 1, 1]]},
                      {"fragments": []}):
            with self.assertRaises(ValueError):
                audit({**scene, "viewport": [0, 0, 2, 2]})

    def test_maximum_fragment_and_cover_counts_with_known_union(self):
        fragments = [[i, 0, i+512, 10] for i in range(256)]
        covers = [[i, 1, i+512, 9] for i in reversed(range(256))]
        result = audit({"fragments": fragments, "viewport": [0, 0, 767, 10],
                        "occluders": covers})
        self.assertEqual(result["target_area"], 7670)
        self.assertEqual(result["occluded_area"], 6136)
        self.assertEqual(result["uncovered_area"], 1534)
        self.assertEqual(result["classification"], "partially_covered")

    def test_randomized_exact_half_grid_oracle(self):
        rng = random.Random(517)
        def box():
            a, b = sorted(rng.choices(range(-2, 7), k=2))
            c, d = sorted(rng.choices(range(-2, 7), k=2))
            return [a, c, b, d]
        def cells(r):
            return {(x,y) for x in range(r[0],r[2]) for y in range(r[1],r[3])}
        def union(boxes):
            return set().union(*(cells(b) for b in boxes))
        for _ in range(512):
            targets=[box() for i in range(rng.randint(1,4))]
            viewport=box()
            clips=[box() for i in range(rng.randint(0,3))]
            covers=[box() for i in range(rng.randint(0,4))]
            target=union(targets)
            in_view=target & cells(viewport)
            clipped=in_view.copy()
            for c in clips:
                clipped &= cells(c)
            uncovered=clipped-union(covers)
            scaled=lambda r:[Fraction(x,2) for x in r]
            actual=audit({"fragments":list(map(scaled,targets)),
                          "viewport":scaled(viewport),"clips":list(map(scaled,clips)),
                          "occluders":list(map(scaled,covers))})
            expects={"target_area":len(target), "viewport_overlap_area":len(in_view),
                     "clipped_area":len(clipped), "clip_loss_area":len(in_view)-len(clipped),
                     "uncovered_area":len(uncovered), "occluded_area":len(clipped)-len(uncovered)}
            for key,count in expects.items():
                self.assertEqual(actual[key],Fraction(count,4))
