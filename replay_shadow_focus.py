"""Native Chrome replay: public shadow traversal vs fixture-local hit and focus."""
import argparse
import json
from pathlib import Path
import shutil


def verify(rows):
    expected = (("plain", ["plain"]), ("open", ["outer", "inner", "open-target"]),
                ("closed", ["closed-host"]))
    if not isinstance(rows, list) or len(rows) != 3:
        raise ValueError("expected three fixture controls")
    result = []
    for i, ((name, chain), row) in enumerate(zip(expected, rows)):
        before, after = row["before"], row["after"]
        for state in (before, after):
            if (state["name"] != name or state["size"] != [120, 60]
                    or state["center"] != [90+170*i,70]
                    or state["documentHit"] != chain[0]
                    or state["publicHitChain"] != chain
                    or state["publicFocusChain"] != chain
                    or state["fixtureLocalHit"] is not True
                    or state["fixtureLocalFocus"] is not True):
                raise ValueError("unexpected scope, hit or focus observation")
        expected_before = {label: int(j < i) for j, (label, _) in enumerate(expected)}
        expected_after = {label: int(j <= i) for j, (label, _) in enumerate(expected)}
        if before["clicks"] != expected_before or after["clicks"] != expected_after:
            raise ValueError("physical pointer click did not reach the declared fixture control")
        result.append({"name":name,"document_hit":before["documentHit"],
                       "public_hit_chain":before["publicHitChain"],
                       "public_focus_chain":before["publicFocusChain"],
                       "fixture_local_hit":before["fixtureLocalHit"],
                       "fixture_local_focus":before["fixtureLocalFocus"],
                       "native_pointer_click":True})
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
        session.get(Path(__file__).with_name("shadow-focus-fixture.html").resolve().as_uri())
        rows=[]
        for name in ("plain","open","closed"):
            before=session.execute_script("return shadowFixture.focus(arguments[0])",name)
            actions=ActionBuilder(session)
            actions.pointer_action.move_to_location(*before["center"])
            actions.pointer_action.click()
            actions.perform()
            after=session.execute_script("return shadowFixture.observe(arguments[0])",name)
            rows.append({"before":before,"after":after})
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),
                          "observed":rows,"verified":verify(rows)},indent=2))


if __name__=="__main__":
    main()
