"""Check predeclared pixel-difference windows in aligned, opaque PNG frames."""
import argparse
import json
from pathlib import Path

MAX_PIXELS = 4_000_000


def read_png(path):
    from PIL import Image
    if not path.is_file() or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("expected a small trusted local PNG")
    try:
        with Image.open(path) as image:
            if (image.format != "PNG" or image.mode not in ("RGB", "RGBA")
                    or image.width * image.height > MAX_PIXELS
                    or getattr(image, "n_frames", 1) != 1):
                raise ValueError("expected bounded single-frame RGB or RGBA PNG")
            if image.mode == "RGBA" and image.getchannel("A").getextrema() != (255, 255):
                raise ValueError("transparent PNG not supported")
            return image.convert("RGB")
    except Image.DecompressionBombError as exc:
        raise ValueError("image size limit") from exc


def receipt(before, after, spec):
    from PIL import ImageChops
    if before.size != after.size or before.mode != "RGB" or after.mode != "RGB":
        raise ValueError("expected equal aligned RGB dimensions")
    if before.width * before.height > MAX_PIXELS:
        raise ValueError("image size limit")
    if not isinstance(spec, dict) or set(spec) != {"delta", "probes"}:
        raise ValueError("expected delta and probes")
    delta, probes = spec["delta"], spec["probes"]
    if type(delta) is not int or not 0 <= delta <= 255:
        raise ValueError("delta must be an integer from 0 to 255")
    if not isinstance(probes, list) or not 1 <= len(probes) <= 256:
        raise ValueError("expected 1–256 probes")
    checked = []
    seen = set()
    for p in probes:
        if not isinstance(p, dict) or set(p) != {"id", "box", "min_changed", "max_changed"}:
            raise ValueError("invalid probe fields")
        name, box = p["id"], p["box"]
        lo, hi = p["min_changed"], p["max_changed"]
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError("expected distinct nonempty probe IDs")
        if not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box):
            raise ValueError("box must contain four integer pixel boundaries")
        x0, y0, x1, y1 = box
        area = (x1 - x0) * (y1 - y0)
        if not (0 <= x0 < x1 <= before.width and 0 <= y0 < y1 <= before.height):
            raise ValueError("probe outside image")
        if type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi <= area:
            raise ValueError("invalid required pixel counts")
        seen.add(name)
        checked.append((name, box, lo, hi))
    if sum((b[2]-b[0])*(b[3]-b[1]) for _, b, _, _ in checked) > 2*MAX_PIXELS:
        raise ValueError("total probe area exceeds bound")
    # Pillow's native channel buffers need not scale with the whole frame.
    # Accumulate disjoint tile intersections so overlapping probes still
    # count their own pixels independently, while the global count is exact.
    tile_width=min(before.width,1024)
    tile_height=max(1,262144//tile_width)
    lookup=[255 if x > delta else 0 for x in range(256)]
    totals=[0]*len(checked)
    whole=0
    for top in range(0,before.height,tile_height):
        bottom=min(top+tile_height,before.height)
        for left in range(0,before.width,tile_width):
            right=min(left+tile_width,before.width)
            tile=(left,top,right,bottom)
            r,g,b=ImageChops.difference(before.crop(tile),after.crop(tile)).split()
            largest=ImageChops.lighter(ImageChops.lighter(r,g),b)
            mask=largest.point(lookup)
            tile_count=mask.histogram()[255]
            whole+=tile_count
            for i,(_,box,_,_) in enumerate(checked):
                x0=max(left,box[0]);y0=max(top,box[1])
                x1=min(right,box[2]);y1=min(bottom,box[3])
                if x0<x1 and y0<y1:
                    if (x0,y0,x1,y1)==tile:
                        totals[i]+=tile_count
                    else:
                        totals[i]+=mask.crop((x0-left,y0-top,x1-left,y1-top)).histogram()[255]
            del r,g,b,largest,mask
    rows = []
    for (name,_,lo,hi),changed in zip(checked,totals):
        rows.append({"id": name, "changed_pixels": changed,
                     "status": "match" if lo <= changed <= hi else "differs"})
    return {"matched": all(row["status"] == "match" for row in rows),
            "whole_frame_changed_pixels": whole, "probes": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("spec", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.spec.stat().st_size > 1024 * 1024:
            raise ValueError("probe spec too large")
        report = receipt(read_png(args.before), read_png(args.after),
                         json.loads(args.spec.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, ImportError):
        parser.exit(2, "unable to compare the pixel probes\n")
    print(json.dumps(report, indent=2))
    return 0 if report["matched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
