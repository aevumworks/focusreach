"""Real native form POSTs to a closed loopback receiver; compare exact field multiset/order."""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from pathlib import Path
import secrets
import shutil
import threading
import time
from urllib.parse import parse_qsl
from form_payload_receipt import compare

CASES=("normal","readonly","disabled","unnamed","duplicate_before","duplicate_after","unnamed_submitter")
APPROVED=[["record","R17"],["version","v2"],["action","save"]]

def markup(case):
    name="" if case=="unnamed" else 'name="record"'
    state='readonly' if case=="readonly" else 'disabled' if case=="disabled" else ""
    prefix='<input type="hidden" name="record" value="R71">' if case=="duplicate_before" else ""
    suffix='<input type="hidden" name="record" value="R71">' if case=="duplicate_after" else ""
    submit="" if case=="unnamed_submitter" else 'name="action" value="save"'
    return f"""<!doctype html><meta charset="utf-8"><title>Local draft</title>
    <style>body{{margin:32px;font:18px Arial;background:white;color:#111}}label{{display:block}}input:not([type=hidden]){{box-sizing:border-box;width:220px;height:40px;padding:8px;border:1px solid #555;background:#fff;color:#111;font:18px Arial;opacity:1;-webkit-text-fill-color:#111}}button{{display:block;margin-top:15px;width:160px;height:48px;background:#ddd;color:#111;font:18px Arial}}</style>
    <form method="post">{prefix}<label for="record">Record</label><input id="record" {name} {state} value="R17">{suffix}
    <input type="hidden" name="version" value="v2"><button id="submit" type="submit" {submit}>Save draft</button></form>""".encode()

@contextmanager
def receiver():
    token="/"+secrets.token_urlsafe(12)+"/";calls={}
    class Handler(BaseHTTPRequestHandler):
        def setup(self):super().setup();self.connection.settimeout(5)
        def log_message(self,*_):pass
        def reply(self,status,data,media="text/html; charset=utf-8"):
            self.send_response(status);self.send_header("Content-Type",media)
            self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        def case(self):
            if self.path.startswith(token) and self.path[len(token):] in CASES:return self.path[len(token):]
        def do_GET(self):
            case=self.case()
            self.reply(200,markup(case)) if case else self.reply(404,b"")
        def do_POST(self):
            case=self.case();length=self.headers.get("Content-Length","")
            if not case or not length.isdigit() or not 0<int(length)<=1024 or self.headers.get("Content-Type")!="application/x-www-form-urlencoded":
                self.reply(400,b"");return
            raw=self.rfile.read(int(length))
            fields=[list(x) for x in parse_qsl(raw.decode("ascii"),keep_blank_values=True,strict_parsing=True,max_num_fields=16)]
            calls.setdefault(case,[]).append(fields)
            # Deliberately slow the fictional receiver; the client must wait
            # for receipt visibility rather than re-clicking the form.
            time.sleep(.2)
            self.reply(200,b"<!doctype html><p id='received'>Local receiver accepted request</p>")
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:yield f"http://127.0.0.1:{server.server_port}"+token,calls
        finally:server.shutdown();thread.join(timeout=8)

OBSERVE="""() => {
 const input=document.getElementById('record'),button=document.getElementById('submit');
 const rect=e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]};
 const r=button.getBoundingClientRect();
 return {visible_value:input.value,record_rect:rect(input),button_rect:rect(button),
 hit:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.id,button_text:button.innerText};
}"""

def verify(rows):
    if list(rows)!=list(CASES):raise ValueError("missing cases")
    expected={
        "normal":APPROVED,"readonly":APPROVED,
        "disabled":APPROVED[1:],"unnamed":APPROVED[1:],
        "duplicate_before":[["record","R71"],*APPROVED],
        "duplicate_after":[APPROVED[0],["record","R71"],*APPROVED[1:]],
        "unnamed_submitter":APPROVED[:2]}
    result={}
    anchor=rows["normal"]["before"]
    for case,row in rows.items():
        if row["before"]!=anchor or row["before"]["visible_value"]!="R17" or row["before"]["hit"]!="submit":
            raise ValueError("visible control geometry/value differs")
        if row["receiver_calls"]!=1 or not row["receiver_page"] or row["fields"]!=expected[case]:
            raise ValueError("native receiver evidence differs")
        received=row["fields"]
        result[case]={"visible_value":row["before"]["visible_value"],"same_geometry":True,
                      "receiver_calls":row["receiver_calls"],"receiver_page":True,"ordered_fields":received,
                      "matches_approved":compare(APPROVED,received)["matches"],"last_value_record":dict(received).get("record"),
                      "receipt":compare(APPROVED,received)}
    return result

def replay(browser,driver=None,playwright=False):
    rows={}
    with receiver() as (url,calls):
        if playwright:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                with p.chromium.launch(executable_path=browser,headless=True,chromium_sandbox=True,args=["--disable-background-networking","--no-first-run"]) as chrome:
                    page=chrome.new_page(viewport={"width":800,"height":600})
                    version=chrome.version
                    for case in CASES:
                        page.goto(url+case);before=page.evaluate(OBSERVE)
                        with page.expect_navigation(wait_until="load") as nav:page.locator("#submit").click()
                        assert nav.value.status==200
                        rows[case]={"before":before,"receiver_calls":len(calls.get(case,[])),
                                    "receiver_page":page.locator("#received").is_visible(),"fields":calls[case][0]}
        else:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import TimeoutException
            options=webdriver.ChromeOptions();options.binary_location=browser
            for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=800,600"):options.add_argument(arg)
            with webdriver.Chrome(service=Service(driver),options=options) as chrome:
                chrome.set_page_load_timeout(15);version=chrome.capabilities.get("browserVersion")
                for case in CASES:
                    chrome.get(url+case);before=chrome.execute_script("return ("+OBSERVE+")()")
                    chrome.find_element(By.ID,"submit").click()
                    # Native click can return before navigation completes.
                    # This is evidence polling, not another submit.
                    try:
                        received=WebDriverWait(chrome,10).until(EC.visibility_of_element_located((By.ID,"received")))
                    except TimeoutException as exc:
                        raise RuntimeError(f"{case}: receiver page unavailable after one click; {len(calls.get(case,[]))} accepted requests observed; no retry") from exc
                    rows[case]={"before":before,"receiver_calls":len(calls.get(case,[])),
                                "receiver_page":received.is_displayed(),"fields":calls[case][0]}
    return {"chrome":version,"backend":"playwright" if playwright else "selenium","fixture_response_delay_ms":200,"verified":verify(rows),"observed":rows}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome");p.add_argument("--driver",default="chromedriver");p.add_argument("--playwright",action="store_true")
    a=p.parse_args();browser=shutil.which(a.browser);driver=None if a.playwright else shutil.which(a.driver)
    if not browser or (not a.playwright and not driver):p.exit(2,"installed browser and matching backend required\n")
    print(json.dumps(replay(browser,driver,a.playwright),indent=2))
if __name__=="__main__":main()
