"""Inspect measured horizontal layout of an explicitly required filter roster."""
import argparse,json,math
from pathlib import Path

def assess(expected,g):
    if not isinstance(expected,list) or not expected or len(expected)>8192 or any(not isinstance(x,str) for x in expected) or len(set(expected))!=len(expected):
        raise ValueError("unique expected roster")
    if not isinstance(g,dict) or not isinstance(g.get("items"),list) or len(g["items"])>8192:
        raise ValueError("geometry roster")
    items=g["items"]
    if any(not isinstance(x,dict) or not isinstance(x.get("id"),str) for x in items):raise ValueError("invalid measured IDs")
    def number(x):
        if type(x) not in (float,int) or not math.isfinite(x):raise ValueError("finite coordinate")
        return x
    actual=[x["id"] for x in items]
    if actual!=expected:return {"status":"review","reason":"identity_or_order"}
    if not isinstance(g.get("display"),str) or not g["display"]:raise ValueError("display observation")
    if g["display"]=="none":return {"status":"unassessed","reason":"hidden_breakpoint"}
    cl,cr,gl,gr=(number(g[k]) for k in ("containerLeft","containerRight","groupLeft","groupRight"))
    if cr<=cl or gr<=gl:raise ValueError("positive visible bounds")
    left=max(cl,gl);right=min(cr,gr)
    outside=[];zero=[]
    for row in items:
        a,b,w,h=(number(row[k]) for k in ("left","right","width","height"))
        if b<a or w<0 or h<0 or abs((b-a)-w)>.5:raise ValueError("inconsistent measured rectangle")
        if w==0 or h==0:zero.append(row["id"])
        if a<left-.5 or b>right+.5:outside.append(row["id"])
    client,scroll_width=(number(g[k]) for k in ("client","scroll"))
    if client<0 or scroll_width<0:raise ValueError("negative width")
    scroll=max(0,scroll_width-client)
    return {"status":"review" if outside or zero or scroll>.5 else "pass",
            "outside":outside,"zero_size":zero,"horizontal_scroll":scroll>0.5}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("evidence",type=Path);a=p.parse_args()
    try:
        with a.evidence.open("rb") as f:b=f.read(8*1024*1024+1)
        if len(b)>8*1024*1024:raise ValueError("budget")
        rows=json.loads(b)
        if not isinstance(rows,list) or not 1<=len(rows)<=256:raise ValueError("scene count")
        result=[dict(width=r["width"],roster=r["roster"],control=r["control"],**assess(r["expected"],r["geometry"])) for r in rows]
    except (ValueError,KeyError,TypeError,OSError,UnicodeError,OverflowError):
        p.exit(2,"Filter geometry unavailable\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    return 1 if any(r["status"]=="review" for r in result) else 2 if any(r["status"]=="unassessed" for r in result) else 0
if __name__=="__main__":raise SystemExit(main())
