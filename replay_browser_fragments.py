"""Run the authored fixture in an installed Chromium-based browser."""
import argparse
import json
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import tempfile

from reach import audit


class Extract(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre" and ("id", "result") in attrs:
            self.active = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="google-chrome")
    args = parser.parse_args()
    fixture = Path(__file__).resolve().with_name("fragment-browser-fixture.html")
    with tempfile.TemporaryDirectory() as profile:
        run = subprocess.run(
            [args.browser, "--headless", "--dump-dom", "--no-first-run",
             "--disable-background-networking", "--window-size=900,700",
             "--user-data-dir=" + profile, fixture.as_uri()],
            check=True, text=True, capture_output=True, timeout=60,
        )
    extractor = Extract()
    extractor.feed(run.stdout)
    observed = json.loads("".join(extractor.parts), parse_float=Fraction)
    if "error" in observed:
        raise ValueError(observed["error"])
    assert observed["active"] == "link"
    assert observed["hitsFull"] == [False, False]
    assert observed["hitsPartial"] == [False, True]
    assert observed["hitsClear"] == [True, True]
    expected_ids = ["bounding-both-covered", "fragments-both-covered",
                    "fragments-one-covered", "fragments-none-covered"]
    assert [s["id"] for s in observed["scenes"]] == expected_ids
    result = [audit(scene) for scene in observed["scenes"]]
    # New optional diagnostic is independently corroborated by the actual
    # fixture fragment centers in these all-opaque, aligned-cover controls.
    for index,hits in ((1,observed["hitsFull"]),(2,observed["hitsPartial"]),(3,observed["hitsClear"])):
        detail=audit(observed["scenes"][index],with_fragments=True)
        rows=detail.pop("fragment_diagnostics")
        assert detail==result[index]
        assert [row["fragment_index"] for row in rows]==list(range(len(hits)))
        assert [row["classification"] for row in rows]==[
            "geometrically_clear" if hit else "fully_covered" for hit in hits]

    areas = [Fraction(r["uncovered_area"]) for r in result]
    assert areas[0] > 0 and areas[1] == 0
    assert 0 < areas[2] < areas[3]
    print(json.dumps({"observed": observed, "results": result}, default=str, indent=2))


if __name__ == "__main__":
    main()
