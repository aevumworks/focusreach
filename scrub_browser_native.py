"""Pinned source handlers, real local DOM reads and animation frame scheduling."""
import argparse,json,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent

def capture(source,chrome):
    code=subprocess.check_output(["node",str(ROOT/"scrub_browser_source.mjs"),str(source)],text=True)
    helper=(ROOT/"scrub_frame_coalescer.mjs").read_text().replace("export function ","function ",1)
    init="""
let isDragging=false,clientY=0,hoverY=0,activeSegment,isHoverOnPaddingTop,isHoverOnPaddingBottom;
const PADDING_TOP=25,PADDING_BOTTOM=10;
const scrollBar=document.querySelector("#bar");
const clamp=(n,l,u)=>Math.max(l,Math.min(u,n));
const toTimelineY=y=>y/816;
const events=[];
Object.defineProperty(window,"segmentDate",{get:()=>activeSegment?.dataset.month??null});
const update=d=>{document.querySelector("#indicator").style.top=(25+d.overallScrollPercent*816)+"px"};
const record=(kind,d)=>{events.push([kind,d.scrubberMonth,d.overallScrollPercent,d.scrubberMonthScrollPercent]);update(d)};
const startScrub=d=>record("start",d);
const stopScrub=d=>record("stop",d);
const onScrub=d=>record("scrub",d);
let reads=0,hits=0;
const originalRect=Element.prototype.getBoundingClientRect;
Element.prototype.getBoundingClientRect=function(){reads++;return originalRect.call(this)};
const originalHits=document.elementsFromPoint.bind(document);
document.elementsFromPoint=(...args)=>{hits++;return originalHits(...args)};
"""
    run="""
async ({control,moves,rate})=>{
 let handlerMs=0;
 const measured=e=>{const t=performance.now();handleMouseEvent(e);handlerMs+=performance.now()-t};
 const wrapper=createScrubCoalescer({requestFrame:requestAnimationFrame.bind(window),cancelFrame:cancelAnimationFrame.bind(window),handle:measured});
 const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const initial=performance.now();
 if(control)wrapper.down(100);else measured({clientY:100,isDragging:true});
 for(let i=0;i<moves;i++){
  const y=25+(i*997)%816;
  if(control)wrapper.move(y);else measured({clientY:y});
  if((i+1)%rate===0)await frame();
 }
 if(control)wrapper.up(555);else measured({clientY:555,isDragging:false});
 const terminal=events.at(-1),eventCount=events.length;
 await frame();
 return {reads,hits,handlerMs,scrubs:events.filter(e=>e[0]==="scrub").length,terminal,
         postReleaseEvents:events.length-eventCount,elapsedMs:performance.now()-initial};
}
"""
    html="""<!doctype html><meta charset=utf-8><style>
body{margin:0}#bar{position:absolute;left:100px;top:0;width:36px;padding-top:25px;padding-bottom:10px;background:#eee}
.month{height:4px;background:#a5d8ff}#indicator{position:absolute;left:136px;top:0;width:18px;height:3px;background:red;pointer-events:none}
</style><div id=bar data-id=scrubber>"""+''.join(f'<div class=month data-id=time-segment data-month="{i}"></div>' for i in range(204))+"</div><div id=indicator></div>"
    rows=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=chrome,headless=True)
        ctx=browser.new_context(viewport={"width":800,"height":900})
        blocked=[]
        def deny(route):
            blocked.append(route.request.url);route.abort()
        ctx.route("**/*",deny)
        page=ctx.new_page()
        for rate in (16,64):
            for repeat in range(3):
                pair={}
                for control in (False,True) if repeat%2==0 else (True,False):
                    page.goto("about:blank")
                    page.set_content(html)
                    page.add_script_tag(content=init+code+helper)
                    result=page.evaluate(run,{"control":control,"moves":1024,"rate":rate})
                    pair[control]=result
                a,b=pair[False],pair[True]
                assert a["terminal"]==b["terminal"]==["stop","132",530/816,.5]
                assert a["postReleaseEvents"]==b["postReleaseEvents"]==0
                assert (a["hits"],a["reads"],a["scrubs"])==(1026,2052,1026)
                count=1024//rate+2
                assert (b["hits"],b["reads"],b["scrubs"])==(count,count*2,count)
                rows.append({"rate":rate,"repeat":repeat,"original":a,"coalesced":b})
        assert not any(v.startswith(("https://","http://")) for v in blocked)
        browser.close()
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("--chrome",required=True);a=p.parse_args()
    print(json.dumps(capture(a.source,a.chrome),sort_keys=True,indent=2))
