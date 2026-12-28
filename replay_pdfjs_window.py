"""Actual PDF.js raster commits, fictional PDF only, isolated loopback."""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib
import json
from pathlib import Path
import shutil
import threading

ROOT=Path(__file__).resolve().parent
PACKAGE_SHA="5c387457cd03cc2e7b9c9b1ed642e8148d1ba44c3b8e5b5b771526feb24b61b9"
BUILD_PINS={"pdf.mjs":"e668546e4f396e7769e141b7b0d09aed91c84e1752c7642a2fe87f335dfab84f","pdf.worker.mjs":"a6a52b63b21b901a70c28d662c72716df14ffbfc4b54436747df333add0649cb"}

def fixture_pdf():
    # Pure authored PDF 100 pages, two solid colors, no fonts/external content.
    objs=[b"<< /Type /Catalog /Pages 2 0 R >>",None]
    kids=[]
    for i in range(1,101):
        page=len(objs)+1;contents=page+1;kids.append(f"{page} 0 R")
        w,h=(120,160) if i%2 else (160,120)
        stream=f"{'1 0 0' if i%2 else '0 0 1'} rg 0 0 {w} {h} re f\n".encode()
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Resources << >> /Contents {contents} 0 R >>".encode())
        objs.append(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"endstream")
    objs[1]=f"<< /Type /Pages /Count 100 /Kids [{' '.join(kids)}] >>".encode()
    out=bytearray(b"%PDF-1.4\n");offsets=[0]
    for i,obj in enumerate(objs,1):
        offsets.append(len(out));out+=f"{i} 0 obj\n".encode()+obj+b"\nendobj\n"
    start=len(out);out+=f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()
    for at in offsets[1:]:out+=f"{at:010} 00000 n \n".encode()
    out+=f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    return bytes(out)

@contextmanager
def server(build,html="pdfjs-window-fixture.html"):
    pdf=fixture_pdf()
    routes={"/":((ROOT/html).read_bytes(),"text/html; charset=utf-8"),
            "/fixture.pdf":(pdf,"application/pdf")}
    for name,digest in BUILD_PINS.items():
        data=(build/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError("PDF.js build pin mismatch")
        routes["/"+name]=(data,"text/javascript")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path not in routes:self.send_error(404);return
            body,kind=routes[self.path];self.send_response(200);self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
    with HTTPServer(("127.0.0.1",0),Handler) as httpd:
        t=threading.Thread(target=httpd.serve_forever,daemon=True);t.start()
        try:yield f"http://127.0.0.1:{httpd.server_port}/"
        finally:httpd.shutdown();t.join(10)

def verify(r):
    assert r["version"]=="5.4.624"
    red=[255,0,0];blue=[0,0,255]
    expected={
        "page_blind":(True,1,120,160,red),"page_guarded":(False,2,160,120,blue),
        "zoom_blind":(True,1,120,160,red),"zoom_guarded":(False,1,240,320,red)}
    for name,(stale,n,w,h,rgb) in expected.items():
        assert r["rows"][name]=={"committed":True,"staleCommitted":stale,"claimedPage":n,"width":w,"height":h,"rgb":rgb}
    win=r["window"];assert win["documentPages"]==100 and win["before"]==win["afterMounted"]==win["peakMounted"]==5
    for name,ids in (("rendered",range(48,53)),("after",range(88,93))):
        assert [x["page"] for x in win[name]]==list(ids)
        for x in win[name]:
            n=x["page"];w,h=(120,160) if n%2 else (160,120)
            assert x=={"page":n,"rgb":red if n%2 else blue,"width":w,"height":h}
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("build",type=Path);p.add_argument("--playwright-chromium");a=p.parse_args()
    with server(a.build) as url:
        if a.playwright_chromium:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=a.playwright_chromium,headless=True,args=["--disable-background-networking"])
                try:
                    page=browser.new_page();page.goto(url);page.wait_for_function("typeof window.runFixture==='function'")
                    observed=page.evaluate("window.runFixture()");version=browser.version
                finally:browser.close()
        else:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.support.ui import WebDriverWait
            options=webdriver.ChromeOptions();options.binary_location=shutil.which("google-chrome")
            for flag in ("--headless","--disable-background-networking","--no-first-run"):options.add_argument(flag)
            with webdriver.Chrome(service=Service(shutil.which("chromedriver")),options=options) as driver:
                driver.get(url);WebDriverWait(driver,20).until(lambda d:d.execute_script("return typeof window.runFixture==='function'"))
                driver.set_script_timeout(30)
                observed=driver.execute_async_script("const done=arguments[0];window.runFixture().then(done,e=>done({error:String(e)}))")
                version=driver.capabilities["browserVersion"]
    print(json.dumps({"chrome":version,"pdf_sha256":hashlib.sha256(fixture_pdf()).hexdigest(),"verified":verify(observed)},sort_keys=True,indent=2))
if __name__=="__main__":main()
