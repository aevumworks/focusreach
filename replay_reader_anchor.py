"""Native browser page-slot control; not PDF.js rendering or a production viewer."""
import argparse
import json
from pathlib import Path
import shutil
from reader_anchor_receipt import review

ROOT=Path(__file__).resolve().parent
CASES={"zoom_in":[20,1,500,1.5,500],"zoom_out":[20,1.5,500,0.75,500],
       "resize":[20,1,500,1,850],"bottom":[99,1,400,0.2,900],
       "top":[0,1,200,0.25,600]}

def summarize(raw):
    result={}
    for name,methods in raw.items():
        row={}
        for mode,r in methods.items():
            row[mode]=review(r,CASES[name][0])
        result[name]=row
    for name in ("zoom_in","zoom_out","resize"):
        assert result[name]["anchor"]=={"clamped":False,"same_page":True,"marker_within_2px":True,"all_visible_mounted":True,"bounded":True,"exact_window":True,"matched":True}
        assert not result[name]["pixel"]["marker_within_2px"]
    for name in ("top","bottom"):
        assert result[name]["anchor"]["clamped"] and not result[name]["anchor"]["marker_within_2px"]
    assert all(r["all_visible_mounted"] and r["bounded"] and r["exact_window"] for methods in result.values() for r in methods.values())
    return result

def replay(operate):
    raw={name:{mode:operate(*args,mode) for mode in ("pixel","anchor")} for name,args in CASES.items()}
    return {"observed":raw,"verified":summarize(raw)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--playwright-chromium");a=p.parse_args()
    url=(ROOT/"reader-anchor-fixture.html").as_uri()
    if a.playwright_chromium:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=a.playwright_chromium,headless=True,args=["--disable-background-networking"])
            page=browser.new_page(viewport={"width":1000,"height":1000})
            def operate(*args):
                page.goto(url)
                return page.evaluate("args=>trial(...args)",list(args))
            try: report={"chrome":browser.version,**replay(operate)}
            finally:browser.close()
    else:
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        options=webdriver.ChromeOptions();options.binary_location=shutil.which("google-chrome")
        for arg in ("--headless","--window-size=1000,1000","--disable-background-networking"):options.add_argument(arg)
        with webdriver.Chrome(service=Service(shutil.which("chromedriver")),options=options) as driver:
            def operate(*args):
                driver.get(url)
                return driver.execute_script("return trial(...arguments)",*args)
            report={"chrome":driver.capabilities["browserVersion"],**replay(operate)}
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":main()
