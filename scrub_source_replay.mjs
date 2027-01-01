import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {stripTypeScriptTypes} from "node:module";
import {createScrubCoalescer} from "./scrub_frame_coalescer.mjs";
import assert from "node:assert/strict";
const raw=readFileSync(process.argv[2]);
assert.equal(createHash("sha1").update(`blob ${raw.length}\0`).update(raw).digest("hex"),"932b01a4a612de142fbba9ea8e72d466d36a6956");
const source=raw.toString();
const start=source.indexOf("  const handleMouseEvent =");
const end=source.indexOf("  const getTouch =",start);
assert(start>=0&&end>start);
const handler=stripTypeScriptTypes(source.slice(start,end),{mode:"strip"});
// The only original code executed is the pinned handler. Geometry, Svelte
// derived values and public callbacks are intentionally controlled mocks.
function build(){
  const events=[];let reads=0;
  const factory=new Function("events","read",`
    let isDragging=false,clientY=0,hoverY=0,activeSegment,isHoverOnPaddingTop,isHoverOnPaddingBottom;
    const PADDING_TOP=25,PADDING_BOTTOM=10,segmentDate="mock";
    const scrollBar={getBoundingClientRect(){read();return {height:1000,top:0,left:0,width:20}}};
    const clamp=(n,l,u)=>Math.max(l,Math.min(u,n));
    const toTimelineY=y=>y/965;
    const getActive=(x,y)=>({segment:"mock",timelineMonthPercentY:0,isOnPaddingTop:false,isOnPaddingBottom:false});
    const startScrub=d=>events.push(["start",d.overallScrollPercent]);
    const onScrub=d=>events.push(["scrub",d.overallScrollPercent]);
    const stopScrub=d=>events.push(["stop",d.overallScrollPercent]);
    ${handler}
    return handleMouseEvent;
  `);
  return {events,handle:factory(events,()=>reads++),reads:()=>reads};
}
function frames(){
  let id=0;const pending=new Map(),canceled=[];
  return {requestFrame:fn=>{pending.set(++id,fn);return id;},cancelFrame:i=>{if(pending.has(i))canceled.push(pending.get(i));pending.delete(i);},
    tick(){const callbacks=[...pending.values()];pending.clear();for(const c of callbacks)c();},
    stale(){const callbacks=canceled.splice(0);for(const c of callbacks)c();}};
}
const rows=[];
for(const moves of [1,17,1000,4096])for(const rate of [1,4,16,64]){
  const old=build(),next=build(),f=frames();
  const wrapper=createScrubCoalescer({...f,handle:next.handle});
  old.handle({clientY:100,isDragging:true});wrapper.down(100);
  for(let i=0;i<moves;i++){
    const y=25+(i*997)%966;
    old.handle({clientY:y});wrapper.move(y);
    if((i+1)%rate===0)f.tick();
  }
  old.handle({clientY:777,isDragging:false});wrapper.up(777);
  const before=next.events.length;f.stale();f.tick();
  assert.equal(next.events.length,before);
  assert.deepEqual(old.events.at(0),next.events.at(0));
  assert.deepEqual(old.events.at(-1),next.events.at(-1));
  assert.equal(next.events.filter(e=>e[0]==="stop").length,1);
  assert.equal(old.events.filter(e=>e[0]==="scrub").length,moves+2);
  assert.equal(next.events.filter(e=>e[0]==="scrub").length,Math.floor(moves/rate)+2);
  rows.push({moves,movesPerFrame:rate,originalGeometryReads:old.reads(),coalescedGeometryReads:next.reads(),originalScrubs:moves+2,coalescedScrubs:Math.floor(moves/rate)+2,finalTarget:next.events.at(-1)[1],postReleaseEvents:0});
}
console.log(JSON.stringify(rows,null,2));
