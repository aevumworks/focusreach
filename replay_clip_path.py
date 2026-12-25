"""Measure unchanged browser layout boxes but different clipping and paint."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from reach import audit
from replay_browser_fragments import Extract

EXPECTED = {
    "clear": (True, True),
    "partial": (True, False),
    "clipped": (False, False),
}
GREEN = (0, 128, 0)
WHITE = (255, 255, 255)


def observe(observed, image):
    if observed["dpr"] != 1 or len(observed["cases"]) != 3:
        raise ValueError("unexpected fixture or coordinate scale")
    if image.getpixel((4, 4)) != (255, 0, 255) or image.getpixel((699, 119)) != (0, 255, 255):
        raise ValueError("screenshot coordinate calibration failed")
    cases = observed["cases"]
    if {case["id"] for case in cases} != EXPECTED.keys():
        raise ValueError("unexpected case identity")
    result = []
    for case in cases:
        key = case["id"]
        if case["active"] != key:
            raise ValueError("programmatic focus did not reach target")
        rect = case["rect"]
        if rect[2]-rect[0] != 120 or rect[3]-rect[1] != 80:
            raise ValueError("unexpected layout dimensions")
        if len(case["samples"]) != 2:
            raise ValueError("unexpected sample count")
        reported = audit({"viewport": [0, 0, *observed["viewport"]], "target": rect})
        if Fraction(reported["uncovered_area"]) != 9600:
            raise ValueError("unexpected unqualified rectangle area")
        samples = []
        for sample, expected in zip(case["samples"], EXPECTED[key]):
            x, y = sample["x"], sample["y"]
            if type(x) is not int or type(y) is not int or not (
                    0 <= x < min(observed["viewport"][0], image.width)
                    and 0 <= y < min(observed["viewport"][1], image.height)):
                raise ValueError("sample outside measured viewport")
            pixel = image.getpixel((x, y))
            if (sample["hit"] == key) != expected or pixel != (GREEN if expected else WHITE):
                raise ValueError("unexpected hit or paint sample")
            samples.append({**sample, "pixel": list(pixel)})
        result.append({**case, "samples": samples, "box_only_uncovered_area": 9600})
    return result


def main():
    from PIL import Image
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser", default="google-chrome")
    a = p.parse_args()
    fixture = Path(__file__).resolve().with_name("clip-path-fixture.html")
    with TemporaryDirectory() as td:
        root = Path(td)
        common = [a.browser, "--headless", "--no-first-run", "--disable-background-networking",
                  "--force-device-scale-factor=1", "--window-size=900,700"]
        dom = subprocess.run(common+["--user-data-dir="+str(root/"dom"), "--dump-dom", fixture.as_uri()],
                             check=True, capture_output=True, text=True, timeout=60)
        screen = root / "scene.png"
        subprocess.run(common+["--user-data-dir="+str(root/"paint"), "--screenshot="+str(screen), fixture.as_uri()],
                       check=True, capture_output=True, timeout=60)
        extractor = Extract()
        extractor.feed(dom.stdout)
        with Image.open(screen) as image:
            result = observe(json.loads("".join(extractor.parts)), image.convert("RGB"))
        print(json.dumps({"observed": result}, indent=2))


if __name__ == "__main__":
    main()
