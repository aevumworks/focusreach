"""Native Chrome actual pointer delivery vs associated checkbox activation."""
import argparse
import json
from pathlib import Path
import shutil

EXPECTED = {
    "ordinary": ("ordinary-label", False, True, 0),
    "disabled": ("disabled-label", True, False, 0),
    "nested": ("child", False, False, 1),
    "cancelled": ("cancelled-label", False, False, 1),
}


def verify(rows):
    if not isinstance(rows, list) or len(rows) != len(EXPECTED):
        raise ValueError("expected four fixture controls")
    result = []
    for (name, (hit, disabled, activates, children)), row in zip(EXPECTED.items(), rows):
        before, after = row["before"], row["after"]
        for state in (before, after):
            if (state["name"] != name or state["control"] != name or
                state["hit"] != hit or state["size"] != [160,48] or
                state["disabled"] is not disabled):
                raise ValueError("unexpected native label observation")
        if (before["checked"] is not False or before["click"] != 0 or
            before["change"] != 0 or before["childClicks"] != children-(name=="nested")):
            raise ValueError("unexpected initial activation state")
        if (after["checked"] is not activates or after["click"] != int(activates) or
            after["change"] != int(activates) or after["childClicks"] != children):
            raise ValueError("unexpected actual activation")
        result.append({"name":name,"direct_hit_on_control":hit==name,
                       "associated_control":name,"control_activated":activates,
                       "other_link_clicked":name=="nested"})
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
    from selenium.webdriver.common.actions.action_builder import ActionBuilder
    options=webdriver.ChromeOptions()
    options.binary_location=browser
    for arg in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(20)
        session.get(Path(__file__).with_name("label-activation-fixture.html").resolve().as_uri())
        rows=[]
        for name in EXPECTED:
            before=session.execute_script("return observeLabel(arguments[0])",name)
            actions=ActionBuilder(session)
            actions.pointer_action.move_to_location(*before["center"])
            actions.pointer_action.click()
            actions.perform()
            after=session.execute_script("return observeLabel(arguments[0])",name)
            rows.append({"before":before,"after":after})
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),
                          "observed":rows,"verified":verify(rows)},indent=2))


if __name__=="__main__":
    main()
