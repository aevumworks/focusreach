"""Check operation-scoped readiness and actual observed action record."""
import argparse
import hashlib
import json
from pathlib import Path


def unique(pairs):
    values={}
    for k,v in pairs:
        if k in values:raise ValueError("duplicate key")
        values[k]=v
    return values


def review(approved, observed):
    if type(approved) is not list or type(observed) is not list or not 1<=len(approved)<=256 or len(observed)>256:
        raise ValueError("bounded case rosters")
    cases={}
    for row in approved:
        if type(row) is not dict or set(row)!={"case","generation","record","action"}:
            raise ValueError("approved case")
        case=row["case"]
        if type(case) is not str or not case or case in cases or any(type(row[k]) is not str or not row[k] for k in ("generation","record")) or type(row["action"]) is not bool:
            raise ValueError("case identity")
        cases[case]=row
    seen={}
    for row in observed:
        if type(row) is not dict or set(row)!={"case","decision","events","clicks"} or type(row["case"]) is not str or row["case"] in seen:
            raise ValueError("observation identity")
        if row["decision"] not in ("ready","wrong_record","deadline","fixed_wait"):
            raise ValueError("decision")
        sequence=set()
        for name,fields in (("events",{"seq","generation","record"}),("clicks",{"seq","record","trusted"})):
            items=row[name]
            if type(items) is not list or len(items)>256 or any(type(x) is not dict or set(x)!=fields for x in items):
                raise ValueError("event shape")
            previous=0
            for x in items:
                if type(x["seq"]) is not int or x["seq"]<=previous or x["seq"] in sequence:
                    raise ValueError("invalid or repeated observation order")
                previous=x["seq"];sequence.add(previous)
            if any(type(x["record"]) is not str or (name=="events" and type(x["generation"]) is not str) or
                   (name=="clicks" and type(x["trusted"]) is not bool) for x in items):
                raise ValueError("event value")
        seen[row["case"]]=row
    if set(seen)!=set(cases):
        return {"matched":False,"missing_cases":len(set(cases)-set(seen)),
                "unexpected_cases":len(set(seen)-set(cases)),"results":[]}
    results=[]
    for i,(case,plan) in enumerate(cases.items()):
        row=seen[case]
        valid=[ev for ev in row["events"] if ev["generation"]==plan["generation"] and ev["record"]==plan["record"]]
        ready=row["decision"]=="ready" and bool(valid)
        action=(len(row["clicks"])==1 and row["clicks"][0]["record"]==plan["record"]
                and row["clicks"][0]["trusted"] is True) if plan["action"] else not row["clicks"]
        ordered=bool(action and row["clicks"] and any(e["seq"]<row["clicks"][0]["seq"] for e in valid))
        match=action and (ready and ordered if plan["action"] else not ready)

        results.append({"ordinal":i,"ready_evidence":ready,"actual_click_count":len(row["clicks"]),
                        "action_matches":action,"readiness_precedes_action":ordered,"matched":match})
    return {"matched":all(x["matched"] for x in results),"missing_cases":0,"unexpected_cases":0,"results":results}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    def load(path):
        with path.open("rb") as f:raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:raise ValueError("input budget")
        return raw,json.loads(raw,object_pairs_hook=unique)
    try:
        raw,plan=load(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.require_approved_sha256:raise ValueError("approved pin")
        _,observed=load(a.observed);result=review(plan,observed)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"operation readiness evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
