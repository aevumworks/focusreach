"""Verify native button pointer clicks, constraint validation and submit event dispatch."""
import argparse
import json
from pathlib import Path
import shutil

# input valid, button type, authored no validation, invalid events, submit events
EXPECTED={
    "valid":(True,"submit",False,0,1),
    "invalid":(False,"submit",False,1,0),
    "authored":(False,"submit",True,0,1),
    "non_submit":(True,"button",False,0,0),
    "cancelled":(True,"submit",False,0,0),
}


def verify(rows):
    if not isinstance(rows,list) or len(rows)!=len(EXPECTED):
        raise ValueError("expected five form controls")
    results=[]
    for (name,(valid,kind,no_validate,invalid,submits)),row in zip(EXPECTED.items(),rows):
        before,after=row["before"],row["after"]
        for state in (before,after):
            if (state["name"]!=name or state["hit"]!=name+"-button" or state["size"]!=[160,48]
                or state["inputValid"] is not valid or state["buttonType"]!=kind
                or state["authoredNoValidate"] is not no_validate):
                raise ValueError("unexpected native geometry or form control state")
        if (before["clicks"],before["invalid"],before["submits"],before["submitter"])!=(0,0,0,None):
            raise ValueError("unexpected initial state")
        if (after["clicks"],after["invalid"],after["submits"],after["submitter"])!=(
                1,invalid,submits,name+"-button" if submits else None):
            raise ValueError("unexpected event delivery")
        results.append({"name":name,"direct_button_click":True,
                        "invalid_event":bool(invalid),"submit_event":bool(submits)})
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome");p.add_argument("--driver",default="chromedriver")
    a=p.parse_args()
    browser,driver=shutil.which(a.browser),shutil.which(a.driver)
    if not browser or not driver:p.exit(2,"local Chrome and matching ChromeDriver required\n")
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.actions.action_builder import ActionBuilder
    options=webdriver.ChromeOptions();options.binary_location=browser
    for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(20)
        session.get(Path(__file__).with_name("form-activation-fixture.html").resolve().as_uri())
        rows=[]
        for name in EXPECTED:
            before=session.execute_script("return observeForm(arguments[0])",name)
            actions=ActionBuilder(session)
            actions.pointer_action.move_to_location(*before["center"])
            actions.pointer_action.click();actions.perform()
            after=session.execute_script("return observeForm(arguments[0])",name)
            rows.append({"before":before,"after":after})
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),
                          "observed":rows,"verified":verify(rows)},indent=2))


if __name__=="__main__":main()
