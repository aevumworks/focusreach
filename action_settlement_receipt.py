"""Compose the offline action-chain gate with independently settled receiver evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from action_chain_receipt import (compare as action_compare,load_guards,read,
                                  unique,reject_constant)

ROOT=Path(__file__).resolve().parent
VENDOR=ROOT/"vendor/action-settlement/handoffcut"
PINNED={
    "delivery-gate.mjs":"181c4bdde71f197d53185ad45f5917b5ee63afd1bb5c132326af0c2b25e64345",
    "study/receipt-summary/export.mjs":"0cad68ca42bd54746de64700f97ff7ae69852adbdb2bf405a9d8e80bbf3fc42a",
    "study/receipt-summary/summary.mjs":"79b7b7af615469a61d1dfc91d600799bdfd722362f51a6a379dbb6e1cf197c07",
}
BRIDGE="""import {deliveryGate} from './delivery-gate.mjs';
import {readFileSync} from 'node:fs';
const pair=JSON.parse(readFileSync(0,'utf8'));
try { console.log(JSON.stringify(deliveryGate(pair.approved,pair.received))); }
catch { process.exitCode=2; }
"""


def guard_receiver(approved,received):
    # Execute a fresh copy of exactly the approved dependency bytes, not
    # a later reopened candidate path or a live SDK/API call.
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for rel,expected in PINNED.items():
            raw=read(VENDOR/rel,128*1024)
            if hashlib.sha256(raw).hexdigest()!=expected:
                raise ValueError("pinned receiver implementation differs")
            target=root/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        proc=subprocess.run(["node","--input-type=module","-e",BRIDGE],
                            input=json.dumps({"approved":approved,"received":received}).encode("utf8"),
                            cwd=root,capture_output=True,timeout=15)
        if proc.returncode:raise ValueError("receiver evidence unavailable")
        return json.loads(proc.stdout,object_pairs_hook=unique,parse_constant=reject_constant)


def review(approved,observed,schema_raw,receiver):
    if not isinstance(approved,dict) or set(approved)!={"action","receiver"}:
        raise ValueError("independent combined approval required")
    action,delivery=approved["action"],approved["receiver"]
    if not isinstance(action,dict) or not isinstance(delivery,dict):
        raise ValueError("invalid combined approval")
    owner,arg=load_guards()
    # Validate and compare actual observed action first. This still never
   # calls any action; it only reviews a completed observation bundle.
    preflight=action_compare(action,observed,schema_raw,owner,arg)
    slot=action["selected"]
    selected=[c for c in action["tool_plan"]["calls"] if (c["choice"],c["tool"])==(slot["choice"],slot["tool"])]
    if len(selected)!=1 or delivery.get("operation")!=action["request_key"] or delivery.get("payloadSha256")!=selected[0]["arguments_sha256"]:
        raise ValueError("receiver contract must bind the same approved request and exact argument payload")
    settlement=guard_receiver(delivery,receiver)
    return {"scope":"offline_action_and_settled_receiver","matched":preflight["matched"] and settlement["exactlyOnce"]=="yes",
            "action_checks":preflight["checks"],"action_matched":preflight["matched"],
            "receiver":settlement,"tool_invocations":0}


def parse(raw):
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=reject_constant)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("schema",type=Path);p.add_argument("receiver",type=Path)
    p.add_argument("--require-approved-sha256")
    a=p.parse_args()
    try:
        raw=read(a.approved);pin=hashlib.sha256(raw).hexdigest()
        if a.require_approved_sha256 is not None and a.require_approved_sha256!=pin:
            raise ValueError("approved bytes mismatch")
        r=review(parse(raw),parse(read(a.observed)),read(a.schema,64*1024),parse(read(a.receiver)))
        r["approved_sha256"]=pin
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,subprocess.SubprocessError,RecursionError,ImportError):
        p.exit(2,"Action settlement evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
