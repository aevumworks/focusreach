"""Actual synthetic PDF reader with continuous scroll, anchor and serial publication."""
import argparse
import json
from pathlib import Path
import shutil
from replay_pdfjs_window import server

def verify(raw):
    assert raw["version"]=="5.4.624" and raw["total"]==100
    verified={}
    for stage,page,zoom in (("initial",20,3),("zoomed",20,4),("resized",20,4),("next",21,4),("rapid",80,4)):
        r=raw[stage];want=sorted({n for p in r["visible"] for n in (p-1,p,p+1) if 1<=n<=100})
        assert r["page"]==page and r["hitPage"]==page and r["scale"]==zoom and abs(r["fraction"]-.25)<.005
        assert r["toolbar"]==f"{page} / 100 · {zoom*100}%"
        assert [x["page"] for x in r["pages"]]==want
        for x in r["pages"]:
            n=x["page"];w,h=(120,160) if n%2 else (160,120)
            assert x["width"]==w*zoom and x["height"]==h*zoom and x["rgb"]==([255,0,0] if n%2 else [0,0,255])
        assert r["maxScratch"]==1 and r["peakMounted"]<=6
        verified[stage]={"page":page,"scale":zoom,"anchor_quarter":True,"toolbar_exact":True,"pixels_exact":True,"window_exact":True,"serial_scratch":True}
    assert raw["rapid"]["cancelled"]>=1
    r=raw["wheel"]
    assert r["page"] is not None and r["page"]>80 and r["hitPage"]==r["page"] and r["scale"]==4
    want=sorted({n for v in r["visible"] for n in (v-1,v,v+1) if 1<=n<=100})
    assert [x["page"] for x in r["pages"]]==want and r["maxScratch"]==1
    for x in r["pages"]:
        n=x["page"];w,h=(120,160) if n%2 else (160,120)
        assert x["rgb"]==([255,0,0] if n%2 else [0,0,255]) and x["width"]==w*4 and x["height"]==h*4
    verified["rapid"]["cancelled_render"]=True
    verified["wheel"]={"advanced":True,"scale":4,"window_exact":True,"pixels_exact":True,"serial_scratch":True}
    return verified

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("build",type=Path);p.add_argument("--playwright-chromium");a=p.parse_args()
    with server(a.build,"pdfjs-reader-fixture.html") as url:
        if a.playwright_chromium:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=a.playwright_chromium,headless=True,args=["--disable-background-networking"])
                try:
                    page=browser.new_page(viewport={"width":1000,"height":1000});page.goto(url);page.wait_for_function("typeof window.runReader==='function'")
                    raw=page.evaluate("window.runReader()");version=browser.version
                    before=page.locator("#reader").evaluate("el=>el.scrollTop")
                    page.locator("#reader").hover();page.mouse.wheel(0,700)
                    page.wait_for_function("old=>document.getElementById('reader').scrollTop>=old+500",arg=before)
                    raw["wheel"]=page.evaluate("window.readerSnapshot()")
                finally:browser.close()
        else:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.support.ui import WebDriverWait
            options=webdriver.ChromeOptions();options.binary_location=shutil.which("google-chrome")
            for flag in ("--headless","--window-size=1000,1000","--disable-background-networking"):options.add_argument(flag)
            with webdriver.Chrome(service=Service(shutil.which("chromedriver")),options=options) as driver:
                driver.get(url);WebDriverWait(driver,30).until(lambda d:d.execute_script("return typeof window.runReader==='function'"))
                driver.set_script_timeout(30)
                raw=driver.execute_async_script("const done=arguments[0];window.runReader().then(done,e=>done({error:String(e)}))");version=driver.capabilities["browserVersion"]
                from selenium.webdriver.common.by import By
                from selenium.webdriver.common.action_chains import ActionChains
                from selenium.webdriver.common.actions.wheel_input import ScrollOrigin
                before=driver.execute_script("return document.getElementById('reader').scrollTop")
                ActionChains(driver).scroll_from_origin(ScrollOrigin.from_element(driver.find_element(By.ID,"reader")),0,700).perform()
                WebDriverWait(driver,10).until(lambda d:d.execute_script("return document.getElementById('reader').scrollTop")>=before+500)
                raw["wheel"]=driver.execute_async_script("const done=arguments[0];window.readerSnapshot().then(done,e=>done({error:String(e)}))")
    print(json.dumps({"chrome":version,"observed":raw,"verified":verify(raw)},indent=2,sort_keys=True))
if __name__=="__main__":main()
