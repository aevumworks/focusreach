"""Check selected request ownership separately from displayed track identity."""
import argparse
import json
from pathlib import Path

def review(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:raise ValueError("bounded observations")
    seen=set();counts={"native":0,"guarded":0};failures={"native":0,"guarded":0}
    for row in rows:
        mode=row.get('mode');i=row.get('scenario')
        if mode not in counts or type(i) is not int or (mode,i) in seen:raise ValueError("unique scenario and mode")
        if type(row.get('expectedSelected')) is not int or type(row.get('selected')) is not int or type(row.get('elementCount')) is not int:raise ValueError("explicit identities and element count")
        if any(x is not None and type(x) is not str for x in [row.get('expected'),row.get('visible')]):raise ValueError("explicit request identifiers")
        seen.add((mode,i));counts[mode]+=1
        expected=row['expected']
        good=row['expectedSelected']==row['selected'] and expected==row['visible'] and row['elementCount']==(0 if expected is None else 1)
        failures[mode]+=not good
    if {i for m,i in seen if m=='native'}!={i for m,i in seen if m=='guarded'}:raise ValueError("unpaired scenarios")
    return {"cases":counts,"failures":failures,"guarded_matches":not failures['guarded']}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);a=p.parse_args()
    try:r=review(json.loads(a.capture.read_text(encoding='utf8')))
    except (ValueError,OSError) as e:p.error(str(e))
    print(json.dumps(r));return int(not r['guarded_matches'])
if __name__=='__main__':raise SystemExit(main())
