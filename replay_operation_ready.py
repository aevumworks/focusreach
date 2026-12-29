"""Actual local Playwright controls for fixed wait versus scoped readiness."""
import argparse, json, shutil, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from operation_ready_receipt import review

CASES=("fast","slow","silent","stale","wrong","never")
def replay(executable):
    content=Path(__file__).with_name("operation-ready-fixture.html").read_text(encoding="utf-8")
    rows=[];observations=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=executable,headless=True)
        try:
            for strategy in ("fixed","event"):
                for case in CASES:
                    page=browser.new_page()
                    page.route("**/*",lambda route:route.abort())
                    page.set_content(content)
                    start=time.monotonic()
                    if strategy=="event":
                        decision=page.evaluate("which=>window.fixture.waitReady(which)",case)
                        if decision=="ready":
                            page.get_by_role("button",name="Apply").click()
                    else:
                        page.evaluate("which=>window.fixture.start(which)",case)
                        page.wait_for_timeout(500)
                        decision="fixed_wait"
                        page.get_by_role("button",name="Apply").click()
                    state=page.evaluate("window.fixture.read()")
                    elapsed=round((time.monotonic()-start)*1000)
                    page.close()
                    observations.append({"strategy":strategy,"case":case,"decision":decision,
                                         "elapsed_ms":elapsed,**state})
                    if strategy=="event":
                        rows.append({"case":case,"decision":decision,"events":state["events"],"clicks":state["clicks"]})
            approved=[{"case":case,"generation":"current","record":"R17",
                       "action":case in ("fast","slow","stale")} for case in CASES]
            result=review(approved,rows)
            if not result["matched"]:raise RuntimeError(result)
            fixed=[x for x in observations if x["strategy"]=="fixed"]
            if not any(x["case"]=="slow" and len(x["clicks"])==1 and x["clicks"][0]["record"]=="old" and x["clicks"][0]["trusted"] for x in fixed):
                raise RuntimeError("fixed-delay negative control not observed")
            if any(x["mutations"]!=0 or x["attribute"]!="old" for x in observations):
                raise RuntimeError("IDL value control changed attribute")
            return {"browser":browser.version,"observations":observations,"receipt":result}
        finally:
            browser.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--chrome",default=shutil.which("google-chrome") or shutil.which("chromium"));a=p.parse_args()
    if not a.chrome:p.error("Chrome executable required")
    print(json.dumps(replay(a.chrome),indent=2))
if __name__=="__main__":main()
