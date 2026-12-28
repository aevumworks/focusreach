"""Independent reader anchor and bounded page membership receipt."""
import math

def review(observed,approved_page,pages=100,overscan=1,tolerance=2):
    if type(pages) is not int or not 1<=pages<=10000 or type(approved_page) is not int or not 0<=approved_page<pages or type(overscan) is not int or not 0<=overscan<=10:
        raise ValueError("invalid page policy")
    if type(tolerance) not in (int,float) or not math.isfinite(tolerance) or tolerance<0:
        raise ValueError("invalid pixel tolerance")
    def roster(key):
        vals=observed.get(key)
        if not isinstance(vals,list) or any(type(v) is not int or not 0<=v<pages for v in vals) or len(vals)!=len(set(vals)):
            raise ValueError("invalid page roster")
        return set(vals)
    visible=roster("visible_pages");active=roster("active_pages")
    required={i for v in visible for i in range(max(0,v-overscan),min(pages,v+overscan+1))}
    hit=observed.get("page_at_line");error=observed.get("marker_error_px");clamped=observed.get("clamped")
    if (hit is not None and (type(hit) is not int or not 0<=hit<pages)) or type(error) not in (int,float) or not math.isfinite(error) or error<0 or type(clamped) is not bool:
        raise ValueError("invalid observed anchor")
    exact=(required==active and bool(visible) and observed.get("canvas_count")==len(active) and observed.get("visible_count")==len(visible))
    return {"same_page":hit==approved_page,"marker_within_2px":error<=tolerance,
            "clamped":clamped,"all_visible_mounted":visible<=active,"bounded":len(active)<=len(visible)+2*overscan,
            "exact_window":exact,"matched":hit==approved_page and error<=tolerance and not clamped and exact}
