"""Fictional browser form -> loopback HTTP -> closed SQLite -> offline receipt.

The stream is a fixed synthetic archived observation, not a live SDK call.
"""
from contextlib import closing, contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "action-chain-demo"
CASES = ("exact", "rollback", "rounded", "wrong_target", "duplicate", "preview")
PAGE = """<!doctype html><meta charset=utf-8><title>Fictional form</title>
<form id="f"><label>Title <input id="title" name="title" value="Demo"></label>
<button id="draft" name="intent" value="draft">Draft</button>
<button id="preview" name="intent" value="preview">Preview</button></form>
<script>
let events=[], receipts=[];
const f=document.getElementById("f");
f.addEventListener("submit",async e=>{
 e.preventDefault();
 const data=new FormData(f,e.submitter);
 const entries=Array.from(data.entries());
 events.push({submitter:e.submitter.id,entries});
 const id=ROUND ? String(Number("9007199254740993")) : "9007199254740993";
 const body='{"action_id":'+id+',"intent":'+JSON.stringify(data.get("intent"))+
 ',"title":'+JSON.stringify(data.get("title"))+'}';
 const res=await fetch("effect",{method:"POST",body:body,headers:{"Content-Type":"application/json"}});
 receipts.push(res.status);
});
</script>"""


@contextmanager
def receiver(root, case):
    dbpath = root / (case + ".sqlite")
    with closing(sqlite3.connect(dbpath)) as db:
        db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY,target TEXT,payload BLOB)")
        db.commit()
    prefix = "/" + secrets.token_urlsafe(12) + "/"
    page = PAGE.replace("ROUND", "true" if case == "rounded" else "false").encode()
    calls = []
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(5)
        def log_message(self, *args): pass
        def reply(self, code, data, media):
            self.send_response(code)
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.path == prefix: self.reply(200, page, "text/html; charset=utf-8")
            else: self.reply(404, b"", "text/plain")
        def do_POST(self):
            if self.path != prefix + "effect":
                return self.reply(404, b"", "text/plain")
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 256:
                return self.reply(400, b"", "text/plain")
            data = self.rfile.read(n)
            calls.append(data)
            expected_target = "preview-inbox" if case in ("wrong_target", "preview") else "draft-inbox"
            with closing(sqlite3.connect(dbpath)) as db:
                for _ in range(2 if case == "duplicate" else 1):
                    db.execute("INSERT INTO effects(target,payload) VALUES(?,?)",(expected_target,data))
                if case == "rollback": db.rollback()
                else: db.commit()
            self.reply(200, b"{}", "application/json")
    with HTTPServer(("127.0.0.1",0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try: yield "http://127.0.0.1:%s%s" % (server.server_port,prefix),dbpath,calls
        finally:
            server.shutdown()
            thread.join(10)
            if thread.is_alive(): raise RuntimeError("receiver not closed")


def classify(root, case, operate):
    approved=json.loads((DEMO/"settlement-approved.json").read_bytes())
    observed=json.loads((DEMO/"observed.json").read_bytes())
    with receiver(root,case) as (url,dbpath,calls):
        browser=operate(url,case)
    with closing(sqlite3.connect(dbpath)) as db:
        rows=db.execute("SELECT id,target,payload FROM effects ORDER BY id").fetchall()
    # Browser form evidence replaces the archival form observation; stream
    # stays an independent fixed fixture throughout.
    observed["form"]=[{"case":"enter","events":browser["events"]}]
    receiver_plan=approved["receiver"]
    export={"complete":True,"operation":receiver_plan["operation"],"effects":[
        {"effectId":str(i),"authority":receiver_plan["authority"],"operation":receiver_plan["operation"],
         "target":target,"payloadSha256":hashlib.sha256(data).hexdigest()} for i,target,data in rows]}
    b=root/(case+"-observed.json");r=root/(case+"-receiver.json")
    b.write_text(json.dumps(observed),encoding="utf8");r.write_text(json.dumps(export),encoding="utf8")
    a=DEMO/"settlement-approved.json"
    p=subprocess.run([sys.executable,str(ROOT/"action_settlement_receipt.py"),str(a),str(b),
        str(DEMO/"schema.json"),str(r),"--require-approved-sha256",hashlib.sha256(a.read_bytes()).hexdigest()],
        capture_output=True,timeout=30)
    if p.returncode not in (0,1): raise RuntimeError(p.stderr.decode())
    result=json.loads(p.stdout)
    return {"requests":len(calls),"committed":len(rows),"http":browser["receipts"],
        "action_matched":result["action_matched"],"exactlyOnce":result["receiver"]["exactlyOnce"],
        "matched":result["matched"]}


def verify(results):
    expected={
       case:{"requests":1,"committed":0 if case=="rollback" else 2 if case=="duplicate" else 1,
             "http":[200],"action_matched":case!="preview","exactlyOnce":"yes" if case=="exact" else "no",
             "matched":case=="exact"} for case in CASES}
    if results != expected: raise ValueError("unexpected receipt: "+json.dumps(results))
    return results


def main():
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.chrome.service import Service
    import shutil
    options=webdriver.ChromeOptions()
    options.binary_location=shutil.which("google-chrome")
    for arg in ("--headless","--disable-background-networking","--no-first-run"):
        options.add_argument(arg)
    with tempfile.TemporaryDirectory() as tmp, webdriver.Chrome(service=Service(shutil.which("chromedriver")),options=options) as driver:
        def operate(url,case):
            driver.get(url)
            if case=="preview": driver.find_element(By.ID,"preview").click()
            else: driver.find_element(By.ID,"title").send_keys(Keys.ENTER)
            WebDriverWait(driver,10).until(lambda d:d.execute_script("return receipts.length") == 1)
            return driver.execute_script("return {events,receipts}")
        results=verify({case:classify(Path(tmp),case,operate) for case in CASES})
        print(json.dumps({"chrome":driver.capabilities["browserVersion"],"verified":results},indent=2))

if __name__=="__main__": main()
