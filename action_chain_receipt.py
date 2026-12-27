"""Offline composition of independently approved form, argument and ownership receipts."""
import argparse
import hashlib
from types import ModuleType
import json
from pathlib import Path
import re

from form_intent_receipt import review as form_review

LIMIT=2*1024*1024
OWNER_SHA="149ee2fccccf82361e43060b726508f639818da3bcd24a31103107cf4bc91712"
ARGUMENT_SHA="b7ccd809d7e862176e98b93212df9dbcb3603d710a8c38312916b6227368b1a5"


def load_pinned(path,name,expected):
    with path.open("rb") as source:raw=source.read(128*1024+1)
    if len(raw)>128*1024 or hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError("pinned local source mismatch")
    # Compile the exact bytes already verified, rather than reopening a path.
    module=ModuleType(name)
    module.__file__=str(path)
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def load_guards(handoffcut=None,cuetax=None):
    if (handoffcut is None)!=(cuetax is None):
        raise ValueError("supply both pinned roots or use both embedded sources")
    if handoffcut is None:
        vendor=Path(__file__).resolve().parent/"vendor/action-chain"
        owner_path=vendor/"handoffcut/tool_owner_receipt.py"
        arg_path=vendor/"cuetax/tool_argument_gate.py"
    else:
        owner_path=Path(handoffcut)/"tool_owner_receipt.py"
        arg_path=Path(cuetax)/"pilots/schema-format/tool_argument_gate.py"
    owner=load_pinned(owner_path,"chain_owner_receipt",OWNER_SHA)
    arg=load_pinned(arg_path,"chain_argument_gate",ARGUMENT_SHA)
    return owner.review,arg.review


def request_key(x):
    if not isinstance(x,str) or not 1<=len(x.encode("utf-8"))<=256:
        raise ValueError("invalid request identification")
    return x


def index(x):
    if type(x) is not int or not 0<=x<=255:raise ValueError("invalid selected slot")
    return x


def compare(approved,observed,schema_raw,owner_review,arg_review):
    if not isinstance(approved,dict) or set(approved)!={"request_key","form","tool_plan","selected","schema_sha256"}:
        raise ValueError("invalid independently approved plan")
    if not isinstance(observed,dict) or set(observed)!={"request_key","form","stream","parsed"}:
        raise ValueError("invalid observation bundle")
    bound=request_key(approved["request_key"])==request_key(observed["request_key"])
    selected=approved["selected"]
    if not isinstance(selected,dict) or set(selected)!={"choice","tool"}:
        raise ValueError("explicit selected stream slot required")
    key=(index(selected["choice"]),index(selected["tool"]))
    pin=approved["schema_sha256"]
    if not isinstance(pin,str) or not re.fullmatch("[0-9a-f]{64}",pin):raise ValueError("invalid approved schema digest")
    if not isinstance(observed["parsed"],str) or len(observed["parsed"].encode("utf-8"))>64*1024:
        raise ValueError("bounded original parsed JSON text required")
    form=form_review(approved["form"],observed["form"])
    owner=owner_review(approved["tool_plan"],observed["stream"])
    # The owner receipt has now checked the shape of all supplied events
    # and slots. Derive raw arguments ONLY from the approved selected slot.
    slots={(r["choice"],r["tool"]) for r in approved["tool_plan"]["calls"]}
    if key not in slots:raise ValueError("selected slot not in approved call inventory")
    fragments=[e["fragment"] for e in observed["stream"]
               if e["kind"]=="delta" and (e["choice"],e["tool"])==key]
    raw="".join(fragments).encode("utf-8")
    arg=arg_review(schema_raw,raw,observed["parsed"].encode("utf-8"),pin)
    checks={"request_binding":bound,"form_intent":form["matched"],
            "stream_ownership":owner["matched"],"argument_preservation":arg["matched"]}
    return {"scope":"independent_action_chain_evidence","matched":all(checks.values()),"checks":checks,
            "form_mismatches":sum(c["status"]!="matched" for c in form["cases"])+form["unexpected_cases"],
            "owner_problems":owner["problems"],"argument_differences":arg["differences"],
            "schema_pin_matches":arg["schema_pin_matches"],"tool_invocations":0}


def unique(rows):
    out={}
    for key,value in rows:
        if key in out:raise ValueError("duplicate JSON member")
        out[key]=value
    return out


def reject_constant(_):
    raise ValueError("nonfinite")


def read(path,limit=LIMIT):
    with path.open("rb") as stream:raw=stream.read(limit+1)
    if len(raw)>limit:raise ValueError("input byte budget")
    return raw


def json_read(path):
    return json.loads(read(path).decode("utf-8"),object_pairs_hook=unique,parse_constant=reject_constant)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("schema",type=Path)
    p.add_argument("--handoffcut-root",type=Path,help="optional exact pinned source root")
    p.add_argument("--cuetax-root",type=Path,help="optional exact pinned source root")
    a=p.parse_args()
    try:
        owner_review,arg_review=load_guards(a.handoffcut_root,a.cuetax_root)
        result=compare(json_read(a.approved),json_read(a.observed),read(a.schema,64*1024),owner_review,arg_review)
    except Exception:
        p.exit(2,"action chain qualification unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
