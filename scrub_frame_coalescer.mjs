// Coalesce only intermediate drag moves; down/up remain synchronous.
export function createScrubCoalescer({requestFrame,cancelFrame,handle,cancel=()=>{}}){
  let epoch=0, active=false, ticket=null, latest=null;
  function invalidate(){
    epoch++;latest=null;
    if(ticket!==null){cancelFrame(ticket.id);ticket=null;}
  }
  return {
    down(y){
      if(active)throw new Error("gesture already active");
      invalidate();active=true;handle({clientY:y,isDragging:true});
    },
    move(y){
      if(!active)return;
      latest=y;
      if(ticket!==null)return;
      const token={epoch,id:null};ticket=token;
      token.id=requestFrame(()=>{
        if(!active||ticket!==token||token.epoch!==epoch)return;
        ticket=null;
        const next=latest;latest=null;
        handle({clientY:next});
      });
    },
    up(y){
      if(!active)return;
      invalidate();active=false;handle({clientY:y,isDragging:false});
    },
    cancel(){
      if(!active)return;
      invalidate();active=false;cancel();
    }
  };
}
