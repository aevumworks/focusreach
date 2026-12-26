"""Observe real programmatic focus before and after nested scroll container exposure."""
import argparse
import json
from pathlib import Path
import shutil


def intersection_area(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))


def verify(rows):
    expected=("initial","focus_prevent_scroll","explicit_scroll_while_focused","reset","default_focus")
    if not isinstance(rows,list) or tuple(r["name"] for r in rows)!=expected:
        raise ValueError("unexpected replay stages")
    result=[]
    for r in rows:
        target,clip,viewport=r["targetRect"],r["clipRect"],r["viewport"]
        if target[2]-target[0]!=120 or target[3]-target[1]!=60 or r["pageScrollY"]!=0:
            raise ValueError("unexpected target size or page scroll")
        viewport_area=intersection_area(target,viewport)
        if viewport_area!=7200 or intersection_area(clip,viewport)!=(clip[2]-clip[0])*(clip[3]-clip[1]):
            raise ValueError("fixture boxes not entirely within page viewport")
        result.append({"name":r["name"],"active":r["active"],"scrollTop":r["scrollTop"],
                       "viewport_only_area":viewport_area,"scrollport_rect_intersection":intersection_area(target,clip),
                       "centerHit":r["centerHit"]})
    if [r["active"] for r in result]!=[False,True,True,False,True]:
        raise ValueError("unexpected focus transition")
    if [r["centerHit"] for r in result]!=[False,False,True,False,True]:
        raise ValueError("unexpected center hit result")
    if [r["scrollport_rect_intersection"] for r in result]!=[0,0,7200,0,7200]:
        raise ValueError("unexpected target exposure")
    if any(result[i]["scrollTop"]!=0 for i in (0,1,3)) or any(result[i]["scrollTop"]<=0 for i in (2,4)):
        raise ValueError("unexpected scroll movement")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome")
    p.add_argument("--driver",default="chromedriver")
    a=p.parse_args()
    browser,driver=shutil.which(a.browser),shutil.which(a.driver)
    if not browser or not driver:
        p.exit(2,"local Chrome and matching ChromeDriver required\n")
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    options=webdriver.ChromeOptions()
    options.binary_location=browser
    for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(20)
        session.get(Path(__file__).with_name("scroll-focus-fixture.html").resolve().as_uri())
        raw=session.execute_script("return document.getElementById('result').textContent")
        rows=json.loads(raw)
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),
                          "observed":rows,"verified":verify(rows)},indent=2))


if __name__=="__main__":
    main()
