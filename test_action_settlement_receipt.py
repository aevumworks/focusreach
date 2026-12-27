"""Actual closed SQLite settlement paired with independently approved action evidence."""
import copy
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
DEMO=ROOT/"action-chain-demo"


@unittest.skipUnless(shutil.which("node"),"Node is required for pinned receiver gate")
class ActionSettlementTests(unittest.TestCase):
    def test_combined_cli_distinguishes_verified_intent_from_effect(self):
        action=json.loads((DEMO/"approved.json").read_bytes())
        observed=json.loads((DEMO/"observed.json").read_bytes())
        selected=action["tool_plan"]["calls"][0]
        payload=observed["stream"][0]["fragment"].encode("utf8")
        self.assertEqual(hashlib.sha256(payload).hexdigest(),selected["arguments_sha256"])
        contract={"action":action,"receiver":{"authority":"receiver-fixture","operation":action["request_key"],
                  "target":"draft-inbox","payloadSha256":selected["arguments_sha256"]}}
        wrong_observation=copy.deepcopy(observed)
        wrong_observation["request_key"]="wrong-request"
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/"approved.json";b=root/"observed.json";r=root/"receiver.json"
            a.write_text(json.dumps(contract),encoding="utf8")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cli=str(ROOT/"action_settlement_receipt.py")
            cases=[
                ("exact",[("draft-inbox",payload)],True,observed,0,"yes"),
                ("missing",[],True,observed,1,"no"),
                ("wrong_target",[("preview-inbox",payload)],True,observed,1,"no"),
                ("wrong_payload",[("draft-inbox",b"{}")],True,observed,1,"no"),
                ("duplicate",[("draft-inbox",payload),("draft-inbox",payload)],True,observed,1,"no"),
                ("incomplete",[("draft-inbox",payload)],False,observed,1,"unknown"),
                ("wrong_action",[("draft-inbox",payload)],True,wrong_observation,1,"yes"),
            ]
            for name,rows,complete,bundle,code,exact in cases:
                db_path=root/(name+".sqlite")
                with closing(sqlite3.connect(db_path)) as db:
                    db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY,authority TEXT,operation TEXT,target TEXT,payload BLOB)")
                    for target,data in rows:
                        db.execute("INSERT INTO effects(authority,operation,target,payload) VALUES(?,?,?,?)",
                                   (contract["receiver"]["authority"],action["request_key"],target,data))
                    db.commit()
                # Separate settled reader obtains actual rows. It does not
                # use the client's preflight success as settlement evidence.
                with closing(sqlite3.connect(db_path)) as db:
                    got=db.execute("SELECT id,authority,operation,target,payload FROM effects ORDER BY id").fetchall()
                export={"complete":complete,"operation":action["request_key"],"effects":[
                    {"effectId":str(i),"authority":auth,"operation":op,"target":target,"payloadSha256":hashlib.sha256(data).hexdigest()}
                    for i,auth,op,target,data in got]}
                b.write_text(json.dumps(bundle),encoding="utf8");r.write_text(json.dumps(export),encoding="utf8")
                before=(a.read_bytes(),b.read_bytes(),r.read_bytes(),db_path.read_bytes())
                cmd=[sys.executable,cli,str(a),str(b),str(DEMO/"schema.json"),str(r),"--require-approved-sha256",pin]
                result=subprocess.run(cmd,capture_output=True,timeout=30)
                self.assertEqual(result.returncode,code,(name,result.stderr))
                q=json.loads(result.stdout)
                self.assertEqual(q["matched"],code==0)
                self.assertEqual(q["receiver"]["exactlyOnce"],exact)
                self.assertEqual(q["action_matched"],name!="wrong_action")
                self.assertEqual(q["tool_invocations"],0)
                self.assertNotIn(b"9007199254740993",result.stdout)
                self.assertEqual(before,(a.read_bytes(),b.read_bytes(),r.read_bytes(),db_path.read_bytes()))
            # Two mismatched independent plans cannot be combined.
            for field,value in [("payloadSha256","a"*64),("operation","another-request")]:
                changed=copy.deepcopy(contract);changed["receiver"][field]=value
                a.write_text(json.dumps(changed),encoding="utf8")
                new_pin=hashlib.sha256(a.read_bytes()).hexdigest()
                proc=subprocess.run(cmd[:-1]+[new_pin],capture_output=True,timeout=30)
                self.assertEqual(proc.returncode,2);self.assertEqual(proc.stdout,b"")
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True,timeout=30).returncode,2)
            print("Native SQLite receiver + actual pinned action/settlement CLI: seven outcomes; three unavailable controls")
