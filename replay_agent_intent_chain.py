"""Independent UI, parser and stream-ownership receipts for one fictional workflow."""
import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

from form_intent_receipt import review as form_review
from action_chain_receipt import compare as chain_compare
from replay_implicit_submit import verify,qualify_ordered_entries

ROOT=Path(__file__).resolve().parent
PINS={
    "browser_archive":"ea4cb6edf565e3c2c2f18b6514272eb03d7b8f0f1254b7b814ce4c22fbec6eeb",
    "owner":"149ee2fccccf82361e43060b726508f639818da3bcd24a31103107cf4bc91712",
    "sdk_replay":"ff698e78f76e81f13c202aae00586523bc00168c10498764fab89b2cb07200ed",
    "argument_gate":"b7ccd809d7e862176e98b93212df9dbcb3603d710a8c38312916b6227368b1a5",
}
SCHEMA={"type":"object","properties":{"action_id":{"type":"integer"},"title":{"type":"string"},
         "intent":{"type":"string","enum":["draft","preview"]}},
        "required":["action_id","title","intent"],"additionalProperties":False}
FORM_PLAN=[{"case":"enter","submit":{"submitter":"draft","entries":[["title","Demo"],["intent","draft"]]}}]
EXPECT={
    "approved":(True,True,True),
    "visual_order_wrong_intent":(False,True,True),
    "schema_valid_wrong_tool_intent":(True,True,False),
    "parser_rounding":(True,False,True),
    "swapped_choice_owners":(True,True,False),
    "missing_choice_finish":(True,True,False),
    "missing_browser_observation":(False,True,True),
    "duplicate_submit_observation":(False,True,True),
}


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)


def check_file(path,key):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PINS[key]:
        raise ValueError("pinned fixture or source mismatch: "+key)


def import_pinned(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replay(handoffcut,cuetax):
    archive=ROOT/"observed-implicit-submit-intent.json"
    owner=handoffcut/"tool_owner_receipt.py"
    sdk=handoffcut/"examples/openai-tool-owner-replay.py"
    argument=cuetax/"pilots/schema-format/tool_argument_gate.py"
    for path,key in ((archive,"browser_archive"),(owner,"owner"),(sdk,"sdk_replay"),(argument,"argument_gate")):
        check_file(path,key)
    # Only previously pinned local public source is executed.
    stream=import_pinned(sdk,"pinned_owner_stream_fixture")
    if Path(sys.modules["tool_owner_receipt"].__file__).resolve()!=owner.resolve():
        raise ValueError("unexpected owner receipt import")
    arg_gate=import_pinned(argument,"pinned_argument_gate")
    data=json.loads(archive.read_text(encoding="utf-8"))
    assert verify(data["observed"])==data["verified"]
    assert qualify_ordered_entries(data["observed"])==data["intent_receipt"]
    observed={}
    for row in data["observed"]:
        if row["gesture"]=="enter":
            observed[row["before"]["variant"]]=[{"submitter":e["submitter"],"entries":e["entries"]}
                                                for e in row["after"]["events"]]
    approved=canonical({"action_id":9007199254740993,"title":"Demo","intent":"draft"})
    alternate=canonical({"action_id":9007199254740993,"title":"Demo","intent":"preview"})
    tool_plan={"choices":[0,1],"calls":[
        {"choice":0,"tool":0,"id":"call_draft","name":"draft_or_preview","arguments_sha256":stream.digest(approved)},
        {"choice":1,"tool":0,"id":"call_preview","name":"draft_or_preview","arguments_sha256":stream.digest(alternate)}]}
    rows=[]
    for case,want in EXPECT.items():
        ui=[{"case":"enter","events":copy.deepcopy(observed["swapped" if case=="visual_order_wrong_intent" else "approved"])}]
        if case=="missing_browser_observation":ui=[]
        if case=="duplicate_submit_observation":ui[0]["events"]*=2
        first=alternate if case=="schema_valid_wrong_tool_intent" else approved
        events=[stream.delta(0,0,"call_draft","draft_or_preview",first[:20]),
                stream.delta(1,0,"call_preview","draft_or_preview",alternate[:20]),
                stream.delta(0,0,None,None,first[20:]),stream.delta(1,0,None,None,alternate[20:]),
                stream.end(0),stream.end(1)]
        if case=="swapped_choice_owners":
            for e in events:e["index"]=1-e["index"]
        if case=="missing_choice_finish":events.pop()
        # Actual SDK, exclusively intercepted in-memory. No model or tool invocation.
        projected=stream.observe([stream.body(events)])
        raw="".join(e["fragment"] for e in projected if e["kind"]=="delta" and e["choice"]==0 and e["tool"]==0)
        parsed=json.loads(raw)
        if case=="parser_rounding":parsed["action_id"]=int(float(parsed["action_id"]))
        stage=(form_review(FORM_PLAN,ui)["matched"],
               arg_gate.review(canonical(SCHEMA).encode(),raw.encode(),canonical(parsed).encode())["matched"],
               stream.review(tool_plan,projected)["matched"])
        assert stage==want,(case,stage,want)
        # Run the reusable composition on the exact same observed evidence.
        # The raw value is assembled internally from the approved selected slot.
        raw_schema=canonical(SCHEMA).encode()
        manifest={"request_key":"fixture-request","form":FORM_PLAN,"tool_plan":tool_plan,
                  "selected":{"choice":0,"tool":0},"schema_sha256":hashlib.sha256(raw_schema).hexdigest()}
        observed_bundle={"request_key":"fixture-request","form":ui,"stream":projected,"parsed":canonical(parsed)}
        chain=chain_compare(manifest,observed_bundle,raw_schema,stream.review,arg_gate.review)
        assert tuple(chain["checks"][k] for k in ("form_intent","argument_preservation","stream_ownership"))==stage
        assert chain["matched"]==all(stage) and chain["checks"]["request_binding"]

        rows.append({"case":case,"browser_intent":stage[0],"raw_parsed_argument":stage[1],
                     "stream_ownership":stage[2],"all_evidence_matches":all(stage),
                     "tool_invocations":0})
    return {"native_browser_archive":data["chrome"],"sdk":stream.openai.__version__,
            "mock_streams":len(rows),"cases":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--handoffcut-root",type=Path,required=True)
    p.add_argument("--cuetax-root",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(replay(a.handoffcut_root.resolve(),a.cuetax_root.resolve()),sort_keys=True,indent=2))

if __name__=="__main__":main()
