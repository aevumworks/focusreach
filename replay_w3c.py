"""Apply the exact geometry audit to the stored real W3C keyboard trace."""
import json
from pathlib import Path

from reach import audit

if __name__=="__main__":
    raw=json.loads(Path(__file__).with_name("measured-w3c.json").read_text())
    results=[]
    for row in raw["observations"]:
        interpretation=audit(dict(target=row["target"],viewport=raw["viewport_css_px"],
                                  occluders=[raw["header"]]))
        results.append(dict(state=row["state"],center_hit=row["center_hit"],**interpretation))
    assert [e["classification"] for e in results]==["fully_covered","geometrically_clear"]
    assert results[0]["viewport_overlap_area"]==results[1]["viewport_overlap_area"]
    print(json.dumps(results,default=str,sort_keys=True,indent=2))
