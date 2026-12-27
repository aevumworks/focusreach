"""Closed native browser + loopback-only fictional SQLite receiver test."""
import argparse
from contextlib import closing, contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import tempfile
import threading

HANDOFFCUT_REVISION="fc7522483f5ab585bd54572269b37c3779fb44fb"
PIN={
 "cli.mjs":"9af0afaa4bed4debf21009768c82c9d24eb882c24fcc125e1fe6ef44af2e1059",
 "core.mjs":"fae03120a8bb0ebd1d6e5288bb51a888aa0548a3488f07fa8772d0ad65339294",
 "study/receipt-summary/export.mjs":"0cad68ca42bd54746de64700f97ff7ae69852adbdb2bf405a9d8e80bbf3fc42a",
 "study/receipt-summary/summary.mjs":"79b7b7af615469a61d1dfc91d600799bdfd722362f51a6a379dbb6e1cf197c07",
}
CASES=("correct","rolled_back_success","wrong_record_success","committed_error","duplicate_success")


def pinned_companion(source,destination):
    for fname,digest in PIN.items():
        path=source/fname
        if not path.is_file() or path.is_symlink() or path.stat().st_size>512*1024:
            raise ValueError("companion file unavailable")
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError("companion digest mismatch")
        out=destination/fname
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(data)


@contextmanager
def receiver(root,case):
    dbpath=root/(case+".sqlite")
    with closing(sqlite3.connect(dbpath)) as db:
        db.execute("CREATE TABLE effects (effect_id INTEGER PRIMARY KEY, record TEXT NOT NULL, version TEXT NOT NULL)")
        db.commit()
    route="/"+secrets.token_urlsafe(16)+"/"
    fixture=Path(__file__).with_name("receiver-commit-fixture.html").read_bytes()
    calls=[]
    expected_payload=json.dumps({"record":"R17","version":"v2"},separators=(",",":")).encode("ascii")
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(5)
        def log_message(self,*args): pass
        def reply(self,status,body,media):
            self.send_response(status)
            self.send_header("Content-Type",media)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if self.path==route:
                self.reply(200,fixture,"text/html; charset=utf-8")
            else:self.reply(404,b"","text/plain")
        def do_POST(self):
            if self.path!=route+"effect" or self.headers.get("Content-Length")!=str(len(expected_payload)):
                self.reply(400,b"","text/plain");return
            # The request length is fixed by the fictional payload; compare parsed bytes too.
            data=self.rfile.read(len(expected_payload))
            if data!=expected_payload:
                self.reply(400,b"","text/plain");return
            calls.append(1)
            with closing(sqlite3.connect(dbpath)) as db:
                db.execute("INSERT INTO effects(record,version) VALUES(?,?)",
                           ("R71" if case=="wrong_record_success" else "R17","v2"))
                if case=="rolled_back_success":
                    db.rollback()
                else:
                    db.commit()
            self.reply(503 if case=="committed_error" else 200,b"{}","application/json")
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}{route}",dbpath,calls
        finally:
            server.shutdown()
            thread.join(timeout=10)
            if thread.is_alive(): raise RuntimeError("receiver did not close")


def export(dbpath,complete=True):
    with closing(sqlite3.connect(dbpath)) as db:
        rows=db.execute("SELECT effect_id,record,version FROM effects ORDER BY effect_id").fetchall()
    return {"complete":complete,"effects":[{"authority":"fictional-local-receiver","effectId":str(id_),"matches":record=="R17" and version=="v2"}
                                          for id_,record,version in rows]}


def verdict(cli,receipt):
    env={k:v for k,v in os.environ.items() if k not in ("NODE_OPTIONS","NODE_PATH")}
    p=subprocess.run(["node",str(cli),"receipt-summary","-"],input=json.dumps(receipt),
                     text=True,capture_output=True,check=True,timeout=20,env=env)
    return json.loads(p.stdout)


def evaluate(root,cli,operate):
    rows={}
    for case in CASES:
        count=2 if case=="duplicate_success" else 1
        with receiver(root,case) as (url,dbpath,calls):
            browser=operate(url,count)
        # Receiver has closed and the independent connection reads all committed rows.
        evidence=export(dbpath)
        rows[case]={"browser":browser,"requests_received":len(calls),
                    "settled_count":len(evidence["effects"]),
                    "matched_count":sum(e["matches"] for e in evidence["effects"]),
                    "complete":verdict(cli,evidence),
                    "incomplete":verdict(cli,{**evidence,"complete":False})}
    return rows


def verify(rows):
    expected={
        "correct":(1,1,200,"yes","yes"),
        "rolled_back_success":(1,0,200,"no","no"),
        "wrong_record_success":(1,1,200,"no","no"),
        "committed_error":(1,1,503,"yes","yes"),
        "duplicate_success":(2,2,200,"no","yes"),
    }
    if set(rows)!=set(expected):raise ValueError("missing case")
    matched_counts={"correct":1,"rolled_back_success":0,"wrong_record_success":0,"committed_error":1,"duplicate_success":2}
    incomplete={"correct":("unknown","yes"),"rolled_back_success":("unknown","unknown"),"wrong_record_success":("no","unknown"),"committed_error":("unknown","yes"),"duplicate_success":("no","yes")}
    for case,(clicks,settled,status,exact,atleast) in expected.items():
        row=rows[case]
        if (row["requests_received"]!=clicks or row["settled_count"]!=settled
            or row["matched_count"]!=matched_counts[case]
            or row["browser"]["clicks"]!=clicks
            or row["browser"]["receipts"]!=[{"httpStatus":status,"clientAccepted":status==200}]*clicks
            or row["complete"]!={"exactlyOnce":exact,"atLeastOnce":atleast}
            or row["incomplete"]!={"exactlyOnce":incomplete[case][0],"atLeastOnce":incomplete[case][1]}):
            raise ValueError("unexpected independent receipt: "+case)
    return rows


def playwright(browser,root,cli):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=browser,headless=True,chromium_sandbox=True,
                               args=["--disable-background-networking","--no-first-run"]) as session:
            page=session.new_page()
            def operate(url,count):
                page.goto(url,timeout=10000)
                for i in range(count):
                    page.get_by_role("button",name="Record review",exact=True).click()
                    page.wait_for_function("(n)=>receipts.length===n",arg=i+1,timeout=10000)
                return page.evaluate("({clicks,receipts})")
            return session.version,evaluate(root,cli,operate)


def selenium(browser,driver,root,cli):
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    options=webdriver.ChromeOptions()
    options.binary_location=browser
    for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(10)
        def operate(url,count):
            session.get(url)
            for i in range(count):
                session.find_element(By.ID,"record").click()
                WebDriverWait(session,10).until(lambda _:session.execute_script("return receipts.length") == i+1)
            return session.execute_script("return {clicks,receipts}")
        return session.capabilities.get("browserVersion"),evaluate(root,cli,operate)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--handoffcut-root",required=True,type=Path)
    p.add_argument("--browser",default="google-chrome")
    p.add_argument("--driver",default="chromedriver")
    p.add_argument("--playwright",action="store_true")
    a=p.parse_args()
    browser,driver=shutil.which(a.browser),shutil.which(a.driver)
    if not browser or (not a.playwright and not driver):p.exit(2,"local Chrome and selected driver required\n")
    with tempfile.TemporaryDirectory(prefix="browser-receipt-") as tmp:
        root=Path(tmp)
        companion=root/"companion"
        pinned_companion(a.handoffcut_root,companion)
        cli=companion/"cli.mjs"
        version,rows=playwright(browser,root,cli) if a.playwright else selenium(browser,driver,root,cli)
        print(json.dumps({"chrome":version,"sqlite":sqlite3.sqlite_version,"handoffcut_revision":HANDOFFCUT_REVISION,"verified":verify(rows)},indent=2))


if __name__=="__main__":main()
