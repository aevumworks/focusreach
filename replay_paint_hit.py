"""Independently observe pointer hit and screenshot pixel on a local authored fixture."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from replay_browser_fragments import Extract

GREEN = (0, 128, 0)
BLACK = (0, 0, 0)
EXPECTED = {
    "clear": ("clear", GREEN),
    "opaque-through": ("opaque-through", BLACK),
    "transparent-block": ("transparent-auto", GREEN),
    "opaque-block": ("opaque-auto", BLACK),
}


def compare(observed, image):
    if observed["dpr"] != 1:
        raise ValueError("screenshot and DOM coordinates do not align")
    if {case["id"] for case in observed["cases"]} != set(EXPECTED) or len(observed["cases"]) != 4:
        raise ValueError("unexpected fixture")
    results = []
    for case in observed["cases"]:
        x, y = case["x"], case["y"]
        if type(x) is not int or type(y) is not int:
            raise ValueError("expected integral center")
        if not (0 <= x < min(image.width, observed["viewport"][0]) and
                0 <= y < min(image.height, observed["viewport"][1])):
            raise ValueError("center outside measured viewport")
        pixel = image.getpixel((x, y))
        hit, expected_pixel = EXPECTED[case["id"]]
        if (case["hit"], pixel) != (hit, expected_pixel):
            raise ValueError("unexpected hit or pixel for " + case["id"])
        results.append({**case, "pixel": list(pixel), "target_hit": case["hit"] == case["id"],
                        "center_green": pixel == GREEN})
    return results


def main():
    from PIL import Image
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="google-chrome")
    args = parser.parse_args()
    fixture = Path(__file__).resolve().with_name("paint-hit-fixture.html")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        common = [args.browser, "--headless", "--no-first-run", "--disable-background-networking",
                  "--force-device-scale-factor=1", "--window-size=900,700"]
        # Independent launches on the same static fixture.
        dom = subprocess.run(common + ["--user-data-dir="+str(root/"dom"),
            "--dump-dom", fixture.as_uri()], check=True, capture_output=True, text=True, timeout=60)
        screen = root/"scene.png"
        subprocess.run(common + ["--user-data-dir="+str(root/"paint"),
            "--screenshot="+str(screen), fixture.as_uri()], check=True, capture_output=True, timeout=60)
        extractor = Extract()
        extractor.feed(dom.stdout)
        observed = json.loads("".join(extractor.parts))
        with Image.open(screen) as image:
            rgb = image.convert("RGB")
            if rgb.getpixel((4,4)) != (255,0,255) or rgb.getpixel((699,119)) != (0,255,255):
                raise ValueError("screenshot coordinate calibration failed")
            results = compare(observed, rgb)
        print(json.dumps({"observed": results}, indent=2))


if __name__ == "__main__":
    main()
