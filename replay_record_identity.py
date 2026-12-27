"""Native local browser: identical visual layout, different DOM-first record."""
import argparse
import json
import re
from pathlib import Path
import shutil

from replay_accessible_name import pixel_digest


def configure_cases(observed):
    if set(observed)!={"ordered","reversed"}:
        raise ValueError("missing order control")
    base=observed["ordered"]
    if not re.fullmatch("[0-9a-f]{64}",base.get("pixel_sha256","")):
        raise ValueError("invalid screenshot digest")
    expected={"ordered":(["preview-17","preview-71"],"preview-17","R17"),
              "reversed":(["preview-71","preview-17"],"preview-71","R71")}
    result={}
    for case,(order,focus,first_record) in expected.items():
        r=observed[case]
        if (r["pixel_sha256"]!=base["pixel_sha256"] or r["rects"]!=base["rects"]
                or r["domOrder"]!=order or r["first_tab"]!=focus or r["log"] or r["focus"]!=""
                or r["first_click_record"]!=first_record or r["scoped_click_record"]!="R17"
                or r["names"]!={"R17":{"role":"button","name":"Preview report"},"R71":{"role":"button","name":"Preview report"}}
                or r["rects"]["R17"]["hit"]!="preview-17" or r["rects"]["R71"]["hit"]!="preview-71"
                or r["rects"]["R17"]["rect"][2:]!=[160,44] or r["rects"]["R71"]["rect"][2:]!=[160,44]
                or ("strict_ambiguous_refused" in r and r["strict_ambiguous_refused"] is not True)):
            raise ValueError("unexpected record binding observation: "+case)
        result[case]={"same_pixels":True,"same_geometry_by_record":True,
                      "same_accessible_action_name":True,"first_dom_record":first_record,
                      "first_tab":focus,"context_scoped_record":"R17"}
    return result


def names(cdp):
    root=cdp("DOM.getDocument",{})["root"]["nodeId"]
    rows={}
    for suffix in ("17","71"):
        node=cdp("DOM.querySelector",{"nodeId":root,"selector":"#preview-"+suffix})["nodeId"]
        ax=cdp("Accessibility.getPartialAXTree",{"nodeId":node,"fetchRelatives":False})["nodes"][0]
        if ax.get("ignored"):
            raise ValueError("record button AX node unavailable")
        rows["R"+suffix]={"role":ax["role"]["value"],"name":ax["name"]["value"]}
    return rows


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
        for case in ("ordered","reversed"):
            session.get(Path(__file__).with_name("record-identity-fixture.html").resolve().as_uri())
            session.execute_script("configureOrder(arguments[0])",case=="reversed")
            obs=session.execute_script("return observeRecords()")
            pixels=pixel_digest(session.get_screenshot_as_png())
            ax=names(session.execute_cdp_cmd)
            session.find_element(By.TAG_NAME,"body").send_keys(Keys.TAB)
            focus=session.execute_script("return document.activeElement.id")
            session.find_elements(By.CSS_SELECTOR,"#records button")[0].click()
            session.find_element(By.CSS_SELECTOR,"#record-17 button").click()
            log=session.execute_script("return previewLog")
            if len(log)!=2: raise ValueError("unexpected native click count")
            rows[case]={**obs,"pixel_sha256":pixels,"names":ax,"first_tab":focus,
                        "first_click_record":log[0],"scoped_click_record":log[1]}
        return session.capabilities.get("browserVersion"),rows


def playwright_replay(browser):
    from playwright.sync_api import sync_playwright, Error
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=browser,headless=True,chromium_sandbox=True,
                               args=["--disable-background-networking","--no-first-run"]) as session:
            page=session.new_page(viewport={"width":900,"height":650})
            cdp=page.context.new_cdp_session(page)
            rows={}
            for case in ("ordered","reversed"):
                page.goto(Path(__file__).with_name("record-identity-fixture.html").resolve().as_uri())
                page.evaluate("configureOrder",case=="reversed")
                obs=page.evaluate("observeRecords()")
                pixels=pixel_digest(page.screenshot())
                ax=names(cdp.send)
                page.keyboard.press("Tab")
                focus=page.evaluate("document.activeElement.id")
                buttons=page.get_by_role("button",name="Preview report",exact=True)
                if buttons.count()!=2: raise ValueError("ambiguous role/name fixture changed")
                try:
                    buttons.click(timeout=1000)
                except Error as exc:
                    if "strict mode violation" not in str(exc):
                        raise
                else:
                    raise ValueError("ambiguous unscoped locator did not refuse")
                if page.evaluate("previewLog"):
                    raise ValueError("strict refusal delivered an action")
                buttons.first.click()
                scoped=page.get_by_role("group",name="Record R17",exact=True).get_by_role("button",name="Preview report",exact=True)
                if scoped.count()!=1: raise ValueError("record context ambiguous")
                scoped.click()
                log=page.evaluate("previewLog")
                if len(log)!=2: raise ValueError("unexpected native click count")
                rows[case]={**obs,"pixel_sha256":pixels,"names":ax,"first_tab":focus,
                            "first_click_record":log[0],"scoped_click_record":log[1],"strict_ambiguous_refused":True}
            return session.version,rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome")
    p.add_argument("--driver",default="chromedriver")
    p.add_argument("--playwright",action="store_true")
    a=p.parse_args()
    browser,driver=shutil.which(a.browser),shutil.which(a.driver)
    if not browser or (not a.playwright and not driver):p.exit(2,"local Chrome and selected driver required\n")
    version,rows=playwright_replay(browser) if a.playwright else selenium_replay(browser,driver)
    print(json.dumps({"chrome":version,"observed":rows,"verified":configure_cases(rows)},indent=2))


if __name__=="__main__":
    main()
