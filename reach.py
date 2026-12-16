"""Exact rectangle-coverage diagnostics, not a general browser paint auditor."""
from fractions import Fraction

EMPTY=(Fraction(0),)*4

def rect(row):
    if not isinstance(row,(tuple,list)) or len(row)!=4:
        raise ValueError("rectangle must contain [left, top, right, bottom]")
    if any(type(x) not in (int,Fraction,str) for x in row):
        raise ValueError("coordinates must be exact integers or rational strings")
    r=tuple(map(Fraction,row))
    if r[0]>r[2] or r[1]>r[3]:
        raise ValueError("inverted rectangle")
    return r

def area(r):
    return (r[2]-r[0])*(r[3]-r[1])

def intersection(a,b):
    l,t,r,bot=max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])
    return (l,t,r,bot) if l<r and t<bot else EMPTY

def union_area(rectangles):
    # Partition on x edges. Within each slab union y spans before multiplying.
    xs=sorted({x for r in rectangles for x in r[::2]})
    total=Fraction(0)
    for x,z in zip(xs,xs[1:]):
        bands=sorted((t,b) for l,t,r,b in rectangles if l<=x<r)
        if not bands:
            continue
        covered=Fraction(0)
        start,end=bands[0]
        for lo,hi in bands[1:]:
            if lo<=end:
                end=max(end,hi)
            else:
                covered+=end-start
                start,end=lo,hi
        total+=(z-x)*(covered+end-start)
    return total

def audit(document):
    if not isinstance(document,dict):
        raise ValueError("expected a JSON object")
    t,v=rect(document["target"]),rect(document["viewport"])
    def read(key):
        rows=document.get(key,[])
        if not isinstance(rows,(list,tuple)) or len(rows)>256:
            raise ValueError(f"{key} must be an array of at most 256 rectangles")
        return tuple(rect(row) for row in rows)
    clips,occluders=read("clips"),read("occluders")
    in_view=intersection(t,v)
    clipped=in_view
    for box in clips:
        clipped=intersection(clipped,box)
    covers=[r for box in occluders if area(r:=intersection(clipped,box))]
    covered=union_area(covers)
    remaining=area(clipped)-covered
    if not area(in_view):
        label="outside_viewport"
    elif not area(clipped):
        label="clipped_out"
    elif not remaining:
        label="fully_covered"
    elif covered:
        label="partially_covered"
    else:
        label="geometrically_clear"
    return dict(classification=label,target_area=area(t),viewport_overlap_area=area(in_view),
                clipped_area=area(clipped),clip_loss_area=area(in_view)-area(clipped),
                occluded_area=covered,uncovered_area=remaining)

def main():
    import argparse,json,sys
    p=argparse.ArgumentParser(description=__doc__)
    p.parse_args()
    try:
        result=audit(json.load(sys.stdin))
    except (ValueError,KeyError,TypeError,ZeroDivisionError) as e:
        p.error(str(e))
    print(json.dumps(result,default=str,sort_keys=True,indent=2))

if __name__=="__main__":
    main()
