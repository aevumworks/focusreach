"""Measure actual sequential focus in an authored local layout, not a focus() simulation."""
import argparse
import json
from pathlib import Path
import shutil

VISUAL=["start","last","negative","transparent","disabled","first","end"]
FORWARD=["start","first","transparent","last","end"]
BACKWARD=["last","transparent","first","start"]


def verify(observed):
    boxes=observed["boxes"]
    if set(boxes)!=set(VISUAL) or not all(
            box["width"]==90 and box["height"]==65 for box in boxes.values()):
        raise ValueError("unexpected fixture geometry")
    visual=sorted(boxes,key=lambda k:boxes[k]["left"])
    if visual!=VISUAL or observed["forward"]!=FORWARD or observed["backward"]!=BACKWARD:
        raise ValueError("unexpected geometry or actual keyboard traversal")
    if observed["programmatic_negative"]!="negative":
        raise ValueError("negative tabindex control did not focus programmatically")
    return {"visual_order":visual,"forward":observed["forward"],"backward":observed["backward"],
            "all_box_areas":5850,"negative_programmatic":True,
            "transparent_reached":True}


def main():
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.common.keys import Keys
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome")
    p.add_argument("--driver",default="chromedriver")
    opts=p.parse_args()
    browser=shutil.which(opts.browser);driver=shutil.which(opts.driver)
    if not browser or not driver:p.exit(2,"local Chrome and matching ChromeDriver required\n")
    options=webdriver.ChromeOptions()
    options.binary_location=browser
    for arg in ["--headless","--disable-background-networking","--no-first-run","--window-size=1000,500"]:
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(20)
        session.get(Path(__file__).with_name("tab-order-fixture.html").resolve().as_uri())
        boxes=session.execute_script("return Object.fromEntries([...document.querySelectorAll('button')].map(e=>{const r=e.getBoundingClientRect();return [e.id,{left:r.left,width:r.width,height:r.height}]}))")
        session.execute_script("document.getElementById('start').focus()")
        active=lambda:session.switch_to.active_element.get_attribute("id")
        forward=[active()]
        for _ in range(4):
            ActionChains(session).send_keys(Keys.TAB).perform()
            forward.append(active())
        backward=[]
        for _ in range(4):
            ActionChains(session).key_down(Keys.SHIFT).send_keys(Keys.TAB).key_up(Keys.SHIFT).perform()
            backward.append(active())
        session.execute_script("document.getElementById('negative').focus()")
        observed={"boxes":boxes,"forward":forward,"backward":backward,"programmatic_negative":active()}
        report=verify(observed)
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),"observed":observed,"verified":report},indent=2))


if __name__=="__main__":main()
