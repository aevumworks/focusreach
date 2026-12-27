"""Test the actual reusable CLI against pinned public guard implementations."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
DEMO=ROOT/"action-chain-demo"

def replay(owner=None,cue=None):
    if (owner is None)!=(cue is None):raise ValueError("supply both roots or neither")
    roots=[] if owner is None else ["--handoffcut-root",str(owner),"--cuetax-root",str(cue)]
    approved=json.loads((DEMO/"approved.json").read_text())
    observed=json.loads((DEMO/"observed.json").read_text())
    schema=(DEMO/"schema.json").read_bytes()
    results=[]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);a=root/"approved.json";o=root/"observed.json";s=root/"schema.json"
        s.write_bytes(schema)
        variants=[]
        variants.append(("approved",copy.deepcopy(approved),copy.deepcopy(observed),0))
        wrong=copy.deepcopy(observed);wrong["request_key"]="different-fixture-request"
        variants.append(("wrong_request",copy.deepcopy(approved),wrong,1))
        wrong=copy.deepcopy(observed);wrong["parsed"]=wrong["stream"][1]["fragment"]
        variants.append(("parsed_other_valid_slot",copy.deepcopy(approved),wrong,1))
        wrong_plan=copy.deepcopy(approved);wrong_plan["schema_sha256"]="0"*64
        variants.append(("schema_pin_mismatch",wrong_plan,copy.deepcopy(observed),1))
        wrong_plan=copy.deepcopy(approved);wrong_plan["selected"]["tool"]=2
        variants.append(("unapproved_selected_slot",wrong_plan,copy.deepcopy(observed),2))
        wrong=copy.deepcopy(observed);wrong["raw"]=wrong["parsed"]
        variants.append(("redundant_unbound_raw_override",copy.deepcopy(approved),wrong,2))
        for name,plan,bundle,code in variants:
            a.write_text(json.dumps(plan));o.write_text(json.dumps(bundle))
            before=(a.read_bytes(),o.read_bytes(),s.read_bytes())
            cmd=[sys.executable,"-B",str(ROOT/"action_chain_receipt.py"),str(a),str(o),str(s)]+roots
            r=subprocess.run(cmd,capture_output=True,timeout=30)
            assert r.returncode==code,(name,r.stderr)
            assert (a.read_bytes(),o.read_bytes(),s.read_bytes())==before
            assert all(x not in r.stdout+r.stderr for x in (b"fictional-request",b"9007199254740993",b"call_draft"))
            result=json.loads(r.stdout) if code!=2 else None
            if name=="wrong_request":
                assert result["checks"]=={"request_binding":False,"form_intent":True,
                                           "stream_ownership":True,"argument_preservation":True}
            if name=="parsed_other_valid_slot":
                assert result["checks"]=={"request_binding":True,"form_intent":True,
                                           "stream_ownership":True,"argument_preservation":False}
                assert result["argument_differences"]["changed"]==1
            if name=="schema_pin_mismatch":assert result["schema_pin_matches"] is False
            results.append({"case":name,"exit":code,"receipt":result})
        a.write_text('{"request_key":"first","request_key":"second"}')
        r=subprocess.run(cmd,capture_output=True,timeout=30)
        assert r.returncode==2 and r.stdout==b""
        results.append({"case":"duplicate_plan_member","exit":2,"receipt":None})
    return results


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--handoffcut-root",type=Path);p.add_argument("--cuetax-root",type=Path)
    a=p.parse_args();print(json.dumps(replay(a.handoffcut_root,a.cuetax_root),sort_keys=True,indent=2))
