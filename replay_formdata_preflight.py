"""Measure whether a FormData observation changes a later native submission."""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import secrets
from urllib.parse import parse_qsl

CASES = ("native", "passive", "preflight", "submit_listener", "constructor_only", "cancel")
PAGE = """<!doctype html><meta charset=utf-8><title>Fictional draft</title>
<iframe name="sink" id="sink"></iframe>
<form id="f" method="post" action="echo" target="sink">
<label>Title <input name="title" id="title" value="Demo"></label>
<button id="draft" name="intent" value="draft">Draft</button>
</form>
<script>
const f=document.getElementById('f'), draft=document.getElementById('draft');
let counter=0, submissions=0, observed=null;
f.addEventListener('formdata',e=>{e.formData.append('sample',String(++counter));});
f.addEventListener('submit',e=>{
 submissions++;
 if (CASE==='cancel') e.preventDefault();
 if (CASE==='submit_listener') observed=Array.from(new FormData(f,e.submitter).entries());
});
function prepare(){
 if(CASE==='passive') observed=[['title',f.elements.title.value],['intent',draft.value]];
 if(CASE==='preflight'||CASE==='constructor_only')
   observed=Array.from(new FormData(f,draft).entries());
}
function state(){return {counter,submissions,observed,controls:[f.elements.title.value,draft.value]};}
</script>"""

@contextmanager
def receiver(case):
    prefix="/"+secrets.token_urlsafe(12)+"/"
    requests=[]
    page=PAGE.replace("CASE",json.dumps(case)).encode("utf-8")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def setup(self):
            super().setup()
            self.connection.settimeout(5)
        def reply(self,status,data=b"",media="text/plain"):
            self.send_response(status)
            self.send_header("Content-Type",media)
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.path==prefix: self.reply(200,page,"text/html; charset=utf-8")
            else: self.reply(404)
        def do_POST(self):
            if self.path!=prefix+"echo": return self.reply(404)
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=1024: return self.reply(400)
            requests.append(self.rfile.read(size))
            self.reply(200,b'<!doctype html><p id="ack">received</p>',"text/html")
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try: yield f"http://127.0.0.1:{server.server_port}{prefix}",requests
        finally:
            server.shutdown()
            thread.join(10)
            if thread.is_alive(): raise RuntimeError("server still running")

def verify(results):
    native=[["title","Demo"],["intent","draft"],["sample","1"]]
    changed=[["title","Demo"],["intent","draft"],["sample","2"]]
    expected_counts={"native":1,"passive":1,"preflight":2,"submit_listener":2,"constructor_only":1,"cancel":0}
    expected_submissions={case: int(case!="constructor_only") for case in CASES}
    for case in CASES:
        r=results[case]
        assert r["counter"]==expected_counts[case] and r["submissions"]==expected_submissions[case]
        assert r["controls"]==["Demo","draft"]
        target=([native] if case in ("native","passive") else
                [changed] if case in ("preflight","submit_listener") else [])
        assert r["requests"]==target, (case,r)
        expected=([["title","Demo"],["intent","draft"]] if case=="passive" else
                  native if case in ("preflight","submit_listener","constructor_only") else None)
        assert r["observed"]==expected,(case,r)
    return results

def replay(operate):
    results={}
    for case in CASES:
        with receiver(case) as (url,requests):
            state=operate(url,case)
        state["requests"]=[[[k,v] for k,v in parse_qsl(body.decode("ascii"),keep_blank_values=True)]
                           for body in requests]
        results[case]=state
    return verify(results)

def playwright_main(binary):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=binary,args=["--disable-background-networking","--no-first-run"])
        def operate(url,case):
            page=browser.new_page()
            try:
                page.goto(url)
                page.evaluate("prepare()")
                if case!="constructor_only": page.locator("#draft").click()
                if case not in ("constructor_only","cancel"):
                    page.frame_locator("#sink").locator("#ack").wait_for(timeout=5000)
                return page.evaluate("state()")
            finally: page.close()
        try: return {"chrome":browser.version,"verified":replay(operate)}
        finally: browser.close()

def selenium_main():
    import shutil
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.chrome.service import Service
    options=webdriver.ChromeOptions()
    options.binary_location=shutil.which("google-chrome")
    for flag in ("--headless","--disable-background-networking","--no-first-run"): options.add_argument(flag)
    with webdriver.Chrome(service=Service(shutil.which("chromedriver")),options=options) as driver:
        def operate(url,case):
            driver.get(url)
            driver.execute_script("prepare()")
            if case!="constructor_only": driver.find_element(By.ID,"draft").click()
            if case not in ("constructor_only","cancel"):
                driver.switch_to.frame("sink")
                WebDriverWait(driver,5).until(lambda d:d.find_element(By.ID,"ack"))
                driver.switch_to.default_content()
            result=driver.execute_script("return state()")
            driver.get("about:blank")
            return result
        return {"chrome":driver.capabilities["browserVersion"],"verified":replay(operate)}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--playwright-chromium")
    args=parser.parse_args()
    print(json.dumps(playwright_main(args.playwright_chromium) if args.playwright_chromium else selenium_main(),indent=2))
