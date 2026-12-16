"""Deterministic, synthetic counterexamples. No browser, network or third-party data."""
from fractions import Fraction
import json

from reach import audit


# All targets are [0, 0, 10, 10), with center (5, 5). Expected areas are
# hand-derived, not results computed with reach's geometry functions.
# id, scene overrides, class, viewport, clipped, covered, open, center open, naive open
CASES = (
    ("overlap_strip", {"occluders": [[0, 0, 6, 10], [2, 0, 8, 10]]},
     "partially_covered", 100, 100, 80, 20, False, 0),
    ("overlap_full", {"occluders": [[0, 0, 6, 10], [4, 0, 10, 10]]},
     "fully_covered", 100, 100, 100, 0, False, 0),
    ("center_window", {"occluders": [[0, 0, 10, 4], [0, 6, 10, 10],
                                     [0, 4, 4, 6], [6, 4, 10, 6]]},
     "partially_covered", 100, 100, 96, 4, True, 4),
    ("nested_clips", {"clips": [[1, 0, 9, 10], [0, 2, 10, 8]],
                      "occluders": [[-1, -1, 4, 12]]},
     "partially_covered", 100, 48, 18, 30, True, 30),
    ("subpixel_gap", {"occluders": [[0, 0, "9.99", 10]]},
     "partially_covered", 100, 100, Fraction(999, 10), Fraction(1, 10),
     False, Fraction(1, 10)),
    ("edge_touch", {"occluders": [[10, 0, 15, 10]]},
     "geometrically_clear", 100, 100, 0, 100, True, 100),
    ("clipped_out", {"clips": [[0, 0, 4, 10], [4, 0, 10, 10]]},
     "clipped_out", 100, 0, 0, 0, False, 0),
    ("outside_viewport", {"viewport": [10, 0, 20, 10]},
     "outside_viewport", 0, 0, 0, 0, False, 0),
)


def baselines(scene):
    """Test the target center and independently subtract every cover, including overlap."""
    bounds = [scene["target"], scene["viewport"], *scene["clips"]]

    def contains_center(box):
        l, t, r, b = map(Fraction, box)
        return l <= 5 < r and t <= 5 < b

    def common_area(boxes):
        left, top, right, bottom = zip(*(map(Fraction, box) for box in boxes))
        return max(0, min(right) - max(left)) * max(0, min(bottom) - max(top))

    covers = scene["occluders"]
    center = all(map(contains_center, bounds)) and not any(map(contains_center, covers))
    naive = common_area(bounds) - sum(common_area(bounds + [box]) for box in covers)
    return center, max(Fraction(0), naive)


def report():
    rows = []
    for name, changes, label, view, clipped, covered, exposed, center, naive in CASES:
        scene = dict(target=[0, 0, 10, 10], viewport=[0, 0, 10, 10], clips=[], occluders=[])
        scene.update(changes)
        expected = dict(classification=label, target_area=100, viewport_overlap_area=view,
                        clipped_area=clipped, clip_loss_area=view - clipped,
                        occluded_area=covered, uncovered_area=exposed)
        result = audit(scene)
        if result != expected:
            raise AssertionError(f"{name}: expected {expected}, got {result}")
        observed = baselines(scene)
        if observed != (center, naive):
            raise AssertionError(f"{name}: baseline mismatch: {observed}")
        rows.append(dict(case=name, scene=scene, result=result,
                         center_exposed=observed[0], naive_uncovered_area=observed[1]))
    return {
        "scope": "Hand-built geometric witnesses, not browser results or prevalence estimates.",
        "case_count": len(rows),
        "center_misses_nonempty": [r["case"] for r in rows
                                   if not r["center_exposed"] and r["result"]["uncovered_area"]],
        "naive_area_mismatches": [r["case"] for r in rows
                                  if r["naive_uncovered_area"] != r["result"]["uncovered_area"]],
        "cases": rows,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True, default=str))
