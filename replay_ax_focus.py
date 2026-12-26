"""Measure actual Tab navigation and Chrome's accessibility tree on local controls."""
import argparse
import json
from pathlib import Path
import shutil

IDS = ("start", "hidden", "inert", "end")


def verify(observed):
    if set(observed["boxes"]) != set(IDS):
        raise ValueError("unexpected controls")
    if any(x != [120, 80] for x in observed["boxes"].values()):
        raise ValueError("unexpected authored control geometry")
    if observed["forward"] != ["start", "hidden", "end"]:
        raise ValueError("unexpected actual keyboard traversal")
    before = observed["ax_before"]
    if before != {"start": True, "hidden": False, "inert": False, "end": True}:
        raise ValueError("unexpected initial AX exposure")
    if observed["aria_hidden_after_focus"] != "true":
        raise ValueError("aria-hidden attribute was changed")
    after = observed["ax_hidden_while_focused"]
    if type(after) is not bool:
        raise ValueError("missing focused accessibility observation")
    return {"equal_box_area": 9600, "forward": observed["forward"],
            "initial_exposure": before, "hidden_while_focused_exposed": after}


def main():
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.common.keys import Keys
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser", default="google-chrome")
    p.add_argument("--driver", default="chromedriver")
    opts = p.parse_args()
    browser = shutil.which(opts.browser)
    driver = shutil.which(opts.driver)
    if not browser or not driver:
        p.exit(2, "local Chrome and matching ChromeDriver required\n")
    options = webdriver.ChromeOptions()
    options.binary_location = browser
    for arg in ("--headless", "--disable-background-networking", "--no-first-run",
                "--window-size=1000,500"):
        options.add_argument(arg)
    with webdriver.Chrome(service=Service(driver), options=options) as session:
        session.set_page_load_timeout(20)
        session.get(Path(__file__).with_name("ax-focus-fixture.html").resolve().as_uri())
        cdp = session.execute_cdp_cmd
        cdp("Accessibility.enable", {})
        root = cdp("DOM.getDocument", {})["root"]["nodeId"]
        backend = {}
        for ident in IDS:
            node = cdp("DOM.querySelector", {"nodeId": root, "selector": "#" + ident})["nodeId"]
            backend[ident] = cdp("DOM.describeNode", {"nodeId": node})["node"]["backendNodeId"]

        def exposed(ident):
            key = backend[ident]
            nodes = cdp("Accessibility.getPartialAXTree",
                        {"backendNodeId": key, "fetchRelatives": False})["nodes"]
            matches = [n for n in nodes if n.get("backendDOMNodeId") == key]
            if len(matches) != 1:
                raise ValueError("no unique AX node for " + ident)
            return not matches[0]["ignored"]

        boxes = session.execute_script(
            "return Object.fromEntries([...document.querySelectorAll('button')].map(e=>"
            "{const r=e.getBoundingClientRect();return [e.id,[r.width,r.height]]}))")
        session.execute_script("document.getElementById('start').focus()")
        active = lambda: session.switch_to.active_element.get_attribute("id")
        before = {ident: exposed(ident) for ident in IDS}
        forward = [active()]
        ActionChains(session).send_keys(Keys.TAB).perform()
        forward.append(active())
        hidden_exposed = exposed("hidden")
        attr = session.execute_script(
            "return document.getElementById('hidden').parentElement.getAttribute('aria-hidden')")
        ActionChains(session).send_keys(Keys.TAB).perform()
        forward.append(active())
        observed = {"boxes": boxes, "forward": forward, "ax_before": before,
                    "ax_hidden_while_focused": hidden_exposed, "aria_hidden_after_focus": attr}
        print(json.dumps({"chrome": session.capabilities.get("browserVersion"),
                          "observed": observed, "verified": verify(observed)}, indent=2))


if __name__ == "__main__":
    main()
