"""Compare independently approved and receiver-observed ordered text field pairs."""
import argparse
from collections import Counter
import json
from pathlib import Path

def pairs(value):
    if not isinstance(value,list) or len(value)>10000:
        raise ValueError("expected bounded ordered field array")
    for row in value:
        if not isinstance(row,list) or len(row)!=2 or not all(isinstance(v,str) and len(v)<=65536 for v in row):
            raise ValueError("expected [name,value] string pair")
    return [tuple(row) for row in value]

def compare(approved,received):
    a,b=pairs(approved),pairs(received)
    ac,bc=Counter(a),Counter(b)
    def repeated(rows):return sum(n>1 for n in Counter(k for k,_ in rows).values())
    def first(rows):
        d={}
        for k,v in rows:d.setdefault(k,v)
        return d
    return {"scope":"ordered_receiver_observed_text_field_pairs","matches":a==b,
            "same_pair_multiset":ac==bc,"first_value_projection_matches":first(a)==first(b),
            "last_value_projection_matches":dict(a)==dict(b),
            "expected_pairs":len(a),"received_pairs":len(b),
            "missing_pair_instances":sum((ac-bc).values()),"unexpected_pair_instances":sum((bc-ac).values()),
            "expected_repeated_names":repeated(a),"received_repeated_names":repeated(b)}

def read(path):
    with path.open("rb") as f:raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError("byte budget")
    return json.loads(raw.decode("utf-8"))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("received",type=Path);a=p.parse_args()
    try:r=compare(read(a.approved),read(a.received))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"ordered field review unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])

if __name__=="__main__":raise SystemExit(main())
