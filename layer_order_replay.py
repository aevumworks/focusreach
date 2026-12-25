"""Render a controlled layer-order counterexample with real Inkscape."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile

from pixel_probe_receipt import read_png, receipt

PROBES = {"delta": 0, "probes": [
    {"id": name, "box": [x, y, x+1, y+1], "min_changed": want, "max_changed": want}
    for name, x, y, want in [
        ("outside-left", 2, 2, 1), ("far-overlap", 5, 2, 0),
        ("near-overlap", 10, 2, 1), ("outside-right", 13, 2, 1), ("hud", 6, 0, 0)
    ]
]}


def replay():
    bg = '<rect width="16" height="5" fill="#eeeeee"/>'
    board = '<rect x="4" y="1" width="8" height="3" fill="#545454"/>'
    hud = '<rect x="5" y="0" width="3" height="1" fill="#336600"/>'
    left = '<rect x="1" y="2" width="7" height="1" fill="#00aaff" opacity=".5"/>'
    right = '<rect x="8" y="2" width="7" height="1" fill="#00aaff" opacity=".5"/>'
    cases = {
        "off": board, "correct": left+board+right, "reversed": right+board+left,
        "always_front": board+left+right, "always_behind": left+right+board,
        "missing": board, "hud_changed": left+board+right,
    }
    images = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, parts in cases.items():
            extra = '<rect x="6" y="0" width="1" height="1" fill="#000"/>' if name == "hud_changed" else ""
            svg = root / (name + ".svg")
            png = root / (name + ".png")
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="5">'
                           + bg + parts + hud + extra + "</svg>", encoding="utf-8")
            subprocess.run(["inkscape", str(svg), "--export-filename=" + str(png)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True,
                           timeout=15, env={**os.environ, "XDG_CONFIG_HOME": str(root/"cfg"),
                                            "XDG_CACHE_HOME": str(root/"cache")})
            images[name] = read_png(png)
    result = {name: receipt(images["off"], image, PROBES)
              for name, image in images.items() if name != "off"}
    def histogram(image):
        raw = image.tobytes()
        return Counter(raw[i:i+3] for i in range(0, len(raw), 3))
    histogram_equal = histogram(images["correct"]) == histogram(images["reversed"])
    assert histogram_equal
    assert [r["whole_frame_changed_pixels"] for r in result.values()] == [10, 10, 14, 6, 0, 11]
    assert [r["matched"] for r in result.values()] == [True, False, False, False, False, False]
    return {"correct_reversed_rgb_histograms_equal": histogram_equal, "cases": result}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
