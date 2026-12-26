"""Measure native modal/ancestor inertness, focus and trusted coordinate clicks."""
import argparse
import json
from pathlib import Path
import shutil

# Standard-derived predeclared controls, not observations until browser run.
# modal, wrapper inert, dialog itself inert, inside reachable, outside reachable
EXPECTED={
    "nonmodal":(False,False,False,True,True),
    "nonmodal-wrapper":(False,True,False,False,True),
    "modal":(True,False,False,True,False),
    "modal-wrapper":(True,True,False,True,False),
    "modal-self":(True,False,True,False,False),
}
TARGETS=("inside","outside")


def verify(rows):
    if not isinstance(rows,list) or len(rows)!=len(EXPECTED):
        raise ValueError("expected five dialog cases")
    rects={}
    result=[]
    for (name,(modal,wrapper,self_inert,inside,outside)), row in zip(EXPECTED.items(),rows):
        if row["name"]!=name or set(row["targets"])!=set(TARGETS):
            raise ValueError("case roster mismatch")
        realized={}
        for target,allowed in zip(TARGETS,(inside,outside)):
            rec=row["targets"][target]
            states=[rec["focus"]["before"],rec["focus"]["after"],rec["click"]["before"],rec["click"]["after"]]
            for s in states:
                if (s["id"]!=target or s["opened"] is not True or s["modal"] is not modal
                        or s["wrapperInert"] is not wrapper or s["dialogInert"] is not self_inert
                        or s["targetOwnInert"] is not False or s["rect"][2:]!=[160,48]):
                    raise ValueError("unexpected dialog or target declaration")
                x,y,w,h=s["rect"]
                if s["center"]!=[round(x+w/2),round(y+h/2)]:
                    raise ValueError("center sampling mismatch")
                if target in rects and rects[target]!=s["rect"]:
                    raise ValueError("target fixed geometry changed")
                rects[target]=s["rect"]
            fb,fa,cb,ca=states
            if fb["active"]==target or (fa["active"]==target)!=allowed:
                raise ValueError("focus attempt mismatch")
            if any(s["clicks"] or s["trusted"] for s in (fb,fa,cb)):
                raise ValueError("unexpected prior click")
            if ca["clicks"]!=int(allowed) or ca["trusted"]!=int(allowed):
                raise ValueError("trusted click delivery mismatch")
            # Hit-test is a separate observation; do not require blocked
            # background to resolve to a specific non-target node.
            if (cb["hit"]==target)!=allowed:
                raise ValueError("direct hit mismatch")
            realized[target]={"focus":fa["active"]==target,"direct_hit":cb["hit"]==target,
                              "trusted_click":ca["trusted"]==1}
        result.append({"name":name,"targets":realized})
    ax,ay,aw,ah=rects["inside"];bx,by,bw,bh=rects["outside"]
    if not(ax+aw<=bx or bx+bw<=ax or ay+ah<=by or by+bh<=ay):
        raise ValueError("target rectangles overlap")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome")
    p.add_argument("--driver",default="chromedriver")
    a=p.parse_args()
    browser,driver=shutil.which(a.browser),shutil.which(a.driver)
    if not browser or not driver:p.exit(2,"local Chrome and matching ChromeDriver required\n")
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.actions.action_builder import ActionBuilder
    options=webdriver.ChromeOptions();options.binary_location=browser
    for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(arg)
    fixture=Path(__file__).with_name("dialog-inert-fixture.html").resolve().as_uri()
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(20)
        rows=[]
        def setup(name):
            session.get(fixture)
            session.execute_script("setupDialog(arguments[0])",name)
        for name in EXPECTED:
            targets={}
            for target in TARGETS:
                setup(name)
                focus=session.execute_script("return tryDialogFocus(arguments[0])",target)
                setup(name)
                before=session.execute_script("return observeDialog(arguments[0])",target)
                actions=ActionBuilder(session)
                actions.pointer_action.move_to_location(*before["center"])
                actions.pointer_action.click();actions.perform()
                after=session.execute_script("return observeDialog(arguments[0])",target)
                targets[target]={"focus":focus,"click":{"before":before,"after":after}}
            rows.append({"name":name,"targets":targets})
        # Always print raw native evidence before failing an oracle.
        try:verified=verify(rows)
        except (ValueError,KeyError,TypeError) as exc:
            print(json.dumps({"chrome":session.capabilities.get("browserVersion"),"observed":rows,
                              "oracle_error":str(exc)},indent=2))
            raise
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),
                          "observed":rows,"verified":verified},indent=2))


if __name__=="__main__":main()
