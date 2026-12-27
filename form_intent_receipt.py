"""Compare approved native submitter intent and observed ordered text entries."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from form_payload_receipt import compare as compare_fields,pairs

LIMIT=2*1024*1024


def unique(rows):
    out={}
    for k,v in rows:
        if k in out:raise ValueError("duplicate JSON member")
        out[k]=v
    return out


def ident(value,nullable=False):
    if nullable and value is None:return None
    if not isinstance(value,str) or not 1<=len(value.encode("utf-8"))<=256:
        raise ValueError("invalid local observation identifier")
    return value


def submission(value):
    if not isinstance(value,dict) or set(value)!={"submitter","entries"}:
        raise ValueError("submission must bind identity and ordered entries")
    ident(value["submitter"],True)
    pairs(value["entries"])
    return value


def review(approved,observed):
    # An absent case is NOT evidence of no submit event.
    if not isinstance(approved,list) or not 1<=len(approved)<=256 or not isinstance(observed,list) or len(observed)>256:
        raise ValueError("invalid bounded case inventory")
    expected={};received={}
    for row in approved:
        if not isinstance(row,dict) or set(row)!={"case","submit"}:
            raise ValueError("invalid approved observation")
        case=ident(row["case"])
        if case in expected:raise ValueError("duplicate approved case")
        expected[case]=None if row["submit"] is None else submission(row["submit"])
    for row in observed:
        if not isinstance(row,dict) or set(row)!={"case","events"} or not isinstance(row["events"],list) or len(row["events"])>16:
            raise ValueError("invalid observed event list")
        case=ident(row["case"])
        if case in received:raise ValueError("duplicate observed case")
        received[case]=[submission(e) for e in row["events"]]
    rows=[]
    for ordinal,(case,want) in enumerate(expected.items(),1):
        if case not in received:
            rows.append({"case_ordinal":ordinal,"status":"missing_observation"})
            continue
        events=received[case]
        if len(events)!=(0 if want is None else 1):
            rows.append({"case_ordinal":ordinal,"status":"event_count_mismatch",
                         "observed_events":len(events)})
            continue
        if want is None:
            rows.append({"case_ordinal":ordinal,"status":"matched","observed_events":0})
            continue
        got=events[0]
        payload=compare_fields(want["entries"],got["entries"])
        identity=want["submitter"]==got["submitter"]
        rows.append({"case_ordinal":ordinal,"status":"matched" if identity and payload["matches"] else "intent_mismatch",
                     "observed_events":1,"submitter_matches":identity,"ordered_entries_matches":payload["matches"],
                     "missing_pair_instances":payload["missing_pair_instances"],
                     "unexpected_pair_instances":payload["unexpected_pair_instances"]})
    extra=len(received.keys()-expected.keys())
    return {"scope":"native_submitter_and_ordered_text_entries","matched":not extra and all(r["status"]=="matched" for r in rows),
            "expected_cases":len(expected),"unexpected_cases":extra,"cases":rows}


def reject_constant(_):
    raise ValueError("nonfinite")


def read(path):
    with path.open("rb") as stream:data=stream.read(LIMIT+1)
    if len(data)>LIMIT:raise ValueError("byte budget")
    return data,json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject_constant)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256")
    a=p.parse_args()
    try:
        raw,approved=read(a.approved)
        digest=hashlib.sha256(raw).hexdigest()
        pin=a.require_approved_sha256
        if pin is not None and not re.fullmatch("[0-9a-f]{64}",pin):raise ValueError("invalid SHA256")
        if pin is not None and pin!=digest:
            result={"matched":False,"approved_sha256":digest,"approved_pin_matches":False}
        else:
            _,observed=read(a.observed)
            result=review(approved,observed)
            result.update(approved_sha256=digest,approved_pin_matches=None if pin is None else True)
    except (OSError,ValueError,TypeError,RecursionError,UnicodeError):
        p.exit(2,"form intent review unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
