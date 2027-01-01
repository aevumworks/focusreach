"""Exact rectangle-coverage diagnostics, not a general browser paint auditor."""
from fractions import Fraction
from math import gcd

EMPTY=(Fraction(0),)*4

def rect(row):
    if not isinstance(row,(tuple,list)) or len(row)!=4:
        raise ValueError("rectangle must contain [left, top, right, bottom]")
    if any(type(x) not in (int,Fraction,str) for x in row):
        raise ValueError("coordinates must be exact integers or rational strings")
    r=tuple(map(Fraction,row))
    if r[0]>r[2] or r[1]>r[3]:
        raise ValueError("inverted rectangle")
    return r

def area(r):
    return (r[2]-r[0])*(r[3]-r[1])

def intersection(a,b):
    l,t,r,bot=max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])
    return (l,t,r,bot) if l<r and t<bot else EMPTY

_MAX_GRID_DENOMINATOR = 1 << 24

def _grid_scale(boxes, axis):
    # Use one bounded common denominator per axis; uncommon rational
    # grids keep the original Fraction sweep rather than expanding an LCM.
    scale = 1
    for box in boxes:
        for value in (box[axis], box[axis+2]):
            denominator = value.denominator
            scale = scale // gcd(scale, denominator) * denominator
            if scale > _MAX_GRID_DENOMINATOR:
                return None
    return scale

def union_area(rectangles):
    boxes = [r for r in rectangles if r[0] < r[2] and r[1] < r[3]]
    if not boxes:
        return Fraction(0)
    if len(boxes) == 1:
        return Fraction(area(boxes[0]))
    xscale = _grid_scale(boxes, 0)
    yscale = _grid_scale(boxes, 1)
    if xscale is not None and yscale is not None:
        def scaled(value, scale):
            return value.numerator * (scale // value.denominator)
        integers = [(scaled(l, xscale), scaled(t, yscale),
                     scaled(r, xscale), scaled(b, yscale)) for l,t,r,b in boxes]
        return Fraction(_union_sweep(integers, 0), xscale * yscale)
    return _union_sweep(boxes, Fraction(0))

def _union_sweep(boxes, zero):
    # Coordinate-compressed y interval sweep, with exact integer or rational
    # lengths. Multiplicity prevents double counting.
    ys = sorted({y for r in boxes for y in (r[1], r[3])})
    index = {y: i for i, y in enumerate(ys)}
    events = sorted((x, sign, index[t], index[b])
                    for l, t, r, b in boxes for x, sign in ((l, 1), (r, -1)))
    n = len(ys) - 1
    counts = [0] * (4 * n)
    lengths = [zero] * (4 * n)

    def update(node, lo, hi, start, stop, sign):
        if start <= lo and hi <= stop:
            counts[node] += sign
        else:
            mid = (lo + hi) // 2
            if start < mid:
                update(node * 2, lo, mid, start, stop, sign)
            if mid < stop:
                update(node * 2 + 1, mid, hi, start, stop, sign)
        if counts[node]:
            lengths[node] = ys[hi] - ys[lo]
        elif hi - lo == 1:
            lengths[node] = zero
        else:
            lengths[node] = lengths[node * 2] + lengths[node * 2 + 1]

    total = zero
    previous = events[0][0]
    for x, sign, start, stop in events:
        total += (x - previous) * lengths[1]
        update(1, 0, n, start, stop, sign)
        previous = x
    return total

def audit(document, *, with_fragments=False):
    if not isinstance(document,dict):
        raise ValueError("expected a JSON object")
    v=rect(document["viewport"])
    def read(key):
        rows=document.get(key,[])
        if not isinstance(rows,(list,tuple)) or len(rows)>256:
            raise ValueError(f"{key} must be an array of at most 256 rectangles")
        return tuple(rect(row) for row in rows)
    if "fragments" in document:
        if "target" in document:
            raise ValueError("supply either target or fragments, not both")
        targets=read("fragments")
        if not targets:
            raise ValueError("fragments must contain at least one rectangle")
    else:
        targets=(rect(document["target"]),)
    # The original HTML fixture emitted one "clip". Never silently
    # discard it or guess which field takes precedence.
    if "clip" in document:
        if "clips" in document:
            raise ValueError("supply either clip or clips, not both")
        clips = (rect(document["clip"]),)
    else:
        clips = read("clips")
    occluders = read("occluders")
    in_view=tuple(intersection(t,v) for t in targets)
    clip_region=v
    for box in clips:
        clip_region=intersection(clip_region,box)
    clipped=tuple(intersection(t,clip_region) for t in targets)
    target_area=union_area(targets)
    viewport_overlap=target_area if in_view==targets else union_area(in_view)
    clipped_area=(viewport_overlap if clipped==in_view else
                  target_area if clipped==targets else union_area(clipped))
    # |T \ O| = |T union O| - |O|. No pairwise intersection expansion
    # or double-counting overlapping target fragments is needed.
    if len(clipped)==1:
        # Preserve the inexpensive original single-target calculation.
        covers=[r for box in occluders if area(r:=intersection(clipped[0],box))]
        covered=union_area(covers)
        remaining=clipped_area-covered
    elif clipped_area and occluders:
        # Every nonempty clipped fragment lies in this bounding rectangle.
        # Cover outside it cannot affect T minus O; removing that area
        # from both union terms preserves the exact difference.
        nonempty = [r for r in clipped if r != EMPTY]
        bounds = (min(r[0] for r in nonempty), min(r[1] for r in nonempty),
                  max(r[2] for r in nonempty), max(r[3] for r in nonempty))
        covers=tuple(r for box in occluders if (r:=intersection(bounds,box)) != EMPTY)
        remaining=union_area(clipped+covers)-union_area(covers) if covers else clipped_area
        covered=clipped_area-remaining
    else:
        remaining=clipped_area
        covered=Fraction(0)
    if not viewport_overlap:
        label="outside_viewport"
    elif not clipped_area:
        label="clipped_out"
    elif not remaining:
        label="fully_covered"
    elif covered:
        label="partially_covered"
    else:
        label="geometrically_clear"
    result=dict(classification=label,target_area=target_area,viewport_overlap_area=viewport_overlap,
                clipped_area=clipped_area,clip_loss_area=viewport_overlap-clipped_area,
                occluded_area=covered,uncovered_area=remaining)
    if with_fragments:
        rows=[]
        for ordinal,(target,visible,clipped_fragment) in enumerate(zip(targets,in_view,clipped)):
            if len(targets)==1:
                row=dict(result)
            else:
                total=area(target);overlap=area(visible);clip=area(clipped_fragment)
                cover=union_area(intersection(clipped_fragment,b) for b in occluders) if clip else Fraction(0)
                remaining=clip-cover
                state=("outside_viewport" if not overlap else "clipped_out" if not clip
                       else "fully_covered" if not remaining else "partially_covered" if cover
                       else "geometrically_clear")
                row=dict(classification=state,target_area=total,viewport_overlap_area=overlap,
                         clipped_area=clip,clip_loss_area=overlap-clip,
                         occluded_area=cover,uncovered_area=remaining)
            rows.append({"fragment_index":ordinal,**row})
        result["fragment_diagnostics"]=rows
    return result

def audit_input(data, *, with_fragments=False):
    """Keep fixture labels and ordering, without mixing metadata into audit()."""
    def one(scene):
        result = audit(scene,with_fragments=with_fragments)
        if "id" in scene:
            result["id"] = scene["id"]
        return result

    if not isinstance(data, list):
        return one(data)
    results = []
    for index, scene in enumerate(data, start=1):
        try:
            results.append(one(scene))
        except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
            raise ValueError(f"record {index}: {exc}") from exc
    return results


def main():
    import argparse
    import json
    from pathlib import Path
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", default="-",
                        help="JSON object or array of scenes (default: stdin)")
    parser.add_argument("--per-fragment",action="store_true",help="include separately measured fragment areas in input order (not additive)")
    args = parser.parse_args()
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
        # Parse the decimal token itself, not its inexact binary float.
        result = audit_input(json.loads(text, parse_float=str),with_fragments=args.per_fragment)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=str, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
