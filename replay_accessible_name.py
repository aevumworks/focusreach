"""Native Chrome local fixture: stable geometry and pixels, changed accessible names."""
import argparse
import hashlib
import io
import json
import re
from pathlib import Path
import shutil

EXPECTED={"correct":"Export report","wrong_target":"Preview report",
          "hidden_reference":"Archive report","missing_reference":"Export report",
          "duplicate_first":"Archive report"}

def verify(rows):
    if not isinstance(rows,dict) or set(rows)!=set(EXPECTED):
        raise ValueError("unexpected fixture cases")
    baseline=rows["correct"]
    if not re.fullmatch("[0-9a-f]{64}",baseline.get("pixel_sha256","")):
        raise ValueError("invalid native screenshot digest")
    results={}
    refs={"correct":"label","wrong_target":"decoy","hidden_reference":"alternate","missing_reference":"absent","duplicate_first":"label"}
    for case,wanted in EXPECTED.items():
        row=rows[case]
        if (row["geometry"]!=baseline["geometry"] or row["geometry"][2:]!=[240,56]
                or row["hit"]!="target" or row["text"]!="Export report" or row["focus"]!="target"
                or row["role"]!="button" or row["name"]!=wanted
                or row["pixel_sha256"]!=baseline["pixel_sha256"]):
            raise ValueError("unexpected native name/geometry/pixel observation: "+case)
        if row["duplicateCount"]!=(2 if case=="duplicate_first" else 1) or row["labelRef"]!=refs[case]:
            raise ValueError("unexpected ID count")
        results[case]={"same_pixels":True,"same_geometry":True,"same_hit":True,
                       "same_tab_focus":True,"visible_text":row["text"],"accessible_name":row["name"],
                       "same_accessible_name":row["name"]==baseline["name"]}
    return results


def pixel_digest(png):
    from PIL import Image
    with Image.open(io.BytesIO(png)) as image:
        return hashlib.sha256(image.convert("RGB").tobytes()).hexdigest()


def ax(cdp):
    root=cdp("DOM.getDocument",{})["root"]["nodeId"]
    node=cdp("DOM.querySelector",{"nodeId":root,"selector":"#target"})["nodeId"]
    tree=cdp("Accessibility.getPartialAXTree",{"nodeId":node,"fetchRelatives":False})["nodes"]
    row=tree[0]
    if row.get("ignored") or row.get("role",{}).get("value")!="button":
        raise ValueError("button accessibility node unavailable")
    return {"role":row["role"]["value"],"name":row["name"]["value"]}


def selenium_replay(browser,driver):
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.by import By
    options=webdriver.ChromeOptions()
    options.binary_location=browser
    for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        rows={}
        session.set_page_load_timeout(20)
        for mode in EXPECTED:
            session.get(Path(__file__).with_name("accessible-name-fixture.html").resolve().as_uri())
            session.execute_script("configureName(arguments[0])",mode)
            pixels=pixel_digest(session.get_screenshot_as_png())
            session.find_element(By.TAG_NAME,"body").send_keys(Keys.TAB)
            observation=session.execute_script("return observeName()")
            rows[mode]={**observation,"pixel_sha256":pixels,**ax(session.execute_cdp_cmd)}
        return session.capabilities.get("browserVersion"),rows


def playwright_replay(browser):
    # Local test executable only; retain Chrome sandbox for this native run.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=browser,headless=True,chromium_sandbox=True,
                               args=["--disable-background-networking","--no-first-run"]) as session:
            page=session.new_page(viewport={"width":900,"height":650})
            rows={}
            cdp=page.context.new_cdp_session(page)
            for mode in EXPECTED:
                page.goto(Path(__file__).with_name("accessible-name-fixture.html").resolve().as_uri())
                page.evaluate("configureName",mode)
                pixels=pixel_digest(page.screenshot())
                page.keyboard.press("Tab")
                rows[mode]={**page.evaluate("observeName()"),"pixel_sha256":pixels,**ax(cdp.send)}
            return session.version,rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome")
    p.add_argument("--driver",default="chromedriver")
    p.add_argument("--playwright",action="store_true",help="use an explicitly supplied local Chrome executable")
    a=p.parse_args()
    browser=shutil.which(a.browser)
    driver=shutil.which(a.driver)
    if not browser or (not a.playwright and not driver):
        p.exit(2,"local Chrome executable and selected test driver required\n")
    version,rows=playwright_replay(browser) if a.playwright else selenium_replay(browser,driver)
    print(json.dumps({"chrome":version,"observed":rows,"verified":verify(rows)},indent=2))


if __name__=="__main__":
    main()
