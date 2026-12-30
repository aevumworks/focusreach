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

    def test_dense_fractional_scenes_against_independent_bitset_oracle(self):
        # Every integer grid cell is one bit; coordinates are subsequently
        # scaled by a non-dyadic rational. This does not use a geometric sweep.
        width = 192
        height = 192
        def mask(boxes):
            rows = [0] * height
            for left, top, right, bottom in boxes:
                bits = ((1 << (right-left)) - 1) << left
                for y in range(top, bottom):
                    rows[y] |= bits
            return rows
        def count(rows):
            # bin/count is available on Python 3.8 as well.
            return sum(bin(r).count('1') for r in rows)
        rng = random.Random(77828)
        for n in (32, 64, 128, 256):
            for denominator in (3, 7):
                def make_box():
                    l, r = sorted(rng.choices(range(width), k=2))
                    t, b = sorted(rng.choices(range(height), k=2))
                    return [l, t, r, b]
                targets = [make_box() for _ in range(n)]
                covers = [make_box() for _ in range(n)]
                viewport = [5, 7, 185, 181]
                clips = [[9, 3, 190, 180], [0, 13, 183, 187]]
                target, view, cover = mask(targets), mask([viewport]), mask(covers)
                overlap = [a & b for a, b in zip(target, view)]
                clipped = overlap[:]
                for clip in clips:
                    clipped = [a & b for a, b in zip(clipped, mask([clip]))]
                uncovered = [a & ~b for a, b in zip(clipped, cover)]
                unit = Fraction(1, denominator * denominator)
                scale = lambda box: [Fraction(v-32, denominator) for v in box]
                result = audit({"fragments": list(map(scale, targets)),
                                "viewport": scale(viewport), "clips": list(map(scale, clips)),
                                "occluders": list(map(scale, covers))})
                expected = {"target_area": count(target), "viewport_overlap_area": count(overlap),
                            "clipped_area": count(clipped), "clip_loss_area": count(overlap)-count(clipped),
                            "occluded_area": count(clipped)-count(uncovered), "uncovered_area": count(uncovered)}
                with self.subTest(n=n, denominator=denominator):
                    for key, value in expected.items():
                        self.assertEqual(result[key], value * unit)
                    label = ("outside_viewport" if not expected["viewport_overlap_area"] else
                             "clipped_out" if not expected["clipped_area"] else
                             "fully_covered" if not expected["uncovered_area"] else
                             "partially_covered" if expected["occluded_area"] else "geometrically_clear")
                    self.assertEqual(result["classification"], label)

    def test_irrelevant_covers_partial_covers_and_empty_fragments(self):
        from unittest.mock import patch
        from reach import union_area
        # 2 separated fragments, one fully clipped away. A huge cover
        # intersects only the first fragment, and far-away covers never
        # reach the remaining fragment bounding rectangle.
        scene = {"viewport": [-100, -100, 100, 100],
                 "clips": [[0, 0, 100, 100]],
                 "fragments": [[-8, -8, -5, -5], [2, 3, 4, 5], [6, 3, 8, 5]],
                 "occluders": [[-100, 0, 3, 100], [8, 0, 40, 100],
                               [5, 3, 6, 5], [10, 10, 80, 80]]}
        with patch("reach.union_area", wraps=union_area) as calls:
            r = audit(scene)
        self.assertEqual(r, {"classification":"partially_covered","target_area":17,
                             "viewport_overlap_area":17,"clipped_area":8,
                             "clip_loss_area":9,"occluded_area":2,"uncovered_area":6})
        # Cover rectangle in the gap is retained, but remote/touch-only
        # covers are excluded; the far-away empty fragment adds no bounds.
        self.assertEqual(calls.call_args_list[-1].args[0],
                         ((2,3,3,5),(5,3,6,5)))
        with patch("reach.union_area", wraps=union_area) as calls:
            r = audit({**scene, "clips":[[90,90,100,100]]})
        self.assertEqual(r["classification"],"clipped_out")
        self.assertEqual(r["occluded_area"],0)
        self.assertEqual(calls.call_count,2)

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
