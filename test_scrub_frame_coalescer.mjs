import test from "node:test";
import assert from "node:assert/strict";
import {createScrubCoalescer} from "./scrub_frame_coalescer.mjs";
function harness(){
  const callbacks=[],events=[];
  const g=createScrubCoalescer({requestFrame:f=>{callbacks.push(f);return callbacks.length;},
       cancelFrame:()=>{},handle:e=>events.push(e),cancel:()=>events.push("cancel")});
  return {g,callbacks,events};
}
test("latest move wins and release commits exact point",()=>{
  const {g,callbacks,events}=harness();
  g.down(10);g.move(20);g.move(30);assert.equal(callbacks.length,1);
  callbacks[0]();g.move(40);g.up(50);callbacks[1]();
  assert.deepEqual(events,[{clientY:10,isDragging:true},{clientY:30},{clientY:50,isDragging:false}]);
});
test("stale canceled callback cannot modify a newer gesture",()=>{
  const {g,callbacks,events}=harness();
  g.down(10);g.move(20);g.cancel();g.down(42);g.move(0);
  callbacks[0]();callbacks[1]();g.up(7);
  assert.deepEqual(events,[{clientY:10,isDragging:true},"cancel",{clientY:42,isDragging:true},{clientY:0},{clientY:7,isDragging:false}]);
});
test("invalid double down rejected, inactive moves ignored",()=>{
  const {g,callbacks,events}=harness();
  g.move(1);g.up(2);g.cancel();g.down(4);
  assert.throws(()=>g.down(10));
  g.up(5);g.move(6);assert.equal(callbacks.length,0);
  assert.deepEqual(events,[{clientY:4,isDragging:true},{clientY:5,isDragging:false}]);
});
