"""Native Enter-vs-pointer form intent replay, with all submission prevented."""
import argparse
import json
from pathlib import Path
import shutil

from form_intent_receipt import review as review_intent

# expected DOM order, first button type/disabled, submitter for keyboard/draft/preview
EXPECTED={
    "approved":(["draft","preview"],"submit",False,["draft","draft","preview"]),
    "swapped":(["preview","draft"],"submit",False,["preview","draft","preview"]),
    "disabled":(["draft","preview"],"submit",True,[None,None,"preview"]),
    "non-submit":(["draft","preview"],"button",False,["preview",None,"preview"]),
}
GESTURES=("enter","draft","preview")


def verify(rows):
    if not isinstance(rows,list) or len(rows)!=len(EXPECTED)*len(GESTURES):
        raise ValueError("expected twelve native gesture observations")
    approved_layout=None
    verified=[]
    for i,(variant,(order,kind,disabled,intents)) in enumerate(EXPECTED.items()):
        for j,gesture in enumerate(GESTURES):
            row=rows[i*len(GESTURES)+j]
            if row["gesture"]!=gesture:raise ValueError("unexpected gesture")
            before,after=row["before"],row["after"]
            for state in (before,after):
                if state["variant"]!=variant or state["domOrder"]!=order or len(state["buttons"])!=2:
                    raise ValueError("unexpected native DOM order")
                for k,button in enumerate(state["buttons"]):
                    ident=("draft","preview")[k]
                    if (button["id"]!=ident or button["label"]!=ident.title() or button["hit"]!=ident
                        or button["box"][2:]!=[160,48] or button["type"]!=(kind if k==0 else "submit")
                        or button["disabled"] is not (disabled if k==0 else False)):
                        raise ValueError("unexpected native button")
                layout=tuple((b["id"],b["label"],tuple(b["box"]),b["hit"]) for b in state["buttons"])
                if approved_layout is None:approved_layout=layout
                if layout!=approved_layout:raise ValueError("button layout or hit changed")
                if state["buttons"][0]["box"][0]>=state["buttons"][1]["box"][0]:
                    raise ValueError("unexpected visual order")
            if before["events"]:raise ValueError("preexisting submission")
            expected=intents[j]
            want=[] if expected is None else [{"submitter":expected,"withoutSubmitter":None,
                                               "withSubmitter":expected,"title":"Demo"}]
            selected=[{k:e[k] for k in ("submitter","withoutSubmitter","withSubmitter","title")} for e in after["events"]]
            if selected!=want:raise ValueError("unexpected native submission or form data")
            verified.append({"variant":variant,"gesture":gesture,"submitter":expected,
                             "without_submitter":None,"with_submitter":expected})
    return verified

def qualify_ordered_entries(rows):
    verified=verify(rows)
    approved=[];observed=[]
    for r,v in zip(rows,verified):
        case=v["variant"]+":"+v["gesture"]
        expected=v["submitter"]
        submit=None if expected is None else {"submitter":expected,"entries":[["title","Demo"],["intent",expected]]}
        approved.append({"case":case,"submit":submit})
        events=[]
        for e in r["after"]["events"]:
            if e.get("withoutEntries")!=[["title","Demo"]]:
                raise ValueError("unexpected no-submitter ordered entries")
            events.append({"submitter":e["submitter"],"entries":e["entries"]})
        observed.append({"case":case,"events":events})
    result=review_intent(approved,observed)
    if not result["matched"]:raise ValueError("independent form intent receipt mismatch")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",default="google-chrome");p.add_argument("--driver",default="chromedriver")
    a=p.parse_args()
    browser,driver=shutil.which(a.browser),shutil.which(a.driver)
    if not browser or not driver:p.exit(2,"local Chrome and matching ChromeDriver required\n")
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.actions.action_builder import ActionBuilder
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    options=webdriver.ChromeOptions();options.binary_location=browser
    for flag in ("--headless","--disable-background-networking","--no-first-run","--window-size=900,650"):
        options.add_argument(flag)
    path=Path(__file__).with_name("implicit-submit-fixture.html").resolve().as_uri()
    rows=[]
    with webdriver.Chrome(service=Service(driver),options=options) as session:
        session.set_page_load_timeout(20)
        for variant in EXPECTED:
            for gesture in GESTURES:
                # Fresh document for every keyboard/click observation.
                session.get("about:blank")
                session.get(path+"#"+variant)
                before=session.execute_script("return observeImplicit()")
                if gesture=="enter":
                    session.find_element(By.ID,"title").send_keys(Keys.ENTER)
                else:
                    button=next(b for b in before["buttons"] if b["id"]==gesture)
                    actions=ActionBuilder(session)
                    actions.pointer_action.move_to_location(*button["center"])
                    actions.pointer_action.click();actions.perform()
                after=session.execute_script("return observeImplicit()")
                rows.append({"gesture":gesture,"before":before,"after":after})
        print(json.dumps({"chrome":session.capabilities.get("browserVersion"),
                          "observed":rows,"verified":verify(rows),
                          "intent_receipt":qualify_ordered_entries(rows)},indent=2))

if __name__=="__main__":main()
