"""Review compact task disclosure geometry without assuming full-app behavior."""
import json
import argparse
from pathlib import Path
def review(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=200:raise ValueError("bounded layout observations required")
    groups={}
    for r in rows:
        if not isinstance(r,dict) or r.get('mode') not in ('baseline','compact'):raise ValueError("paired layout required")
        key=(r.get('width'),r.get('lines'))
        if any(type(x) is not int or x<=0 for x in key):raise ValueError("positive layout dimensions")
        group=groups.setdefault(key,{})
        if r['mode'] in group:raise ValueError("duplicate observation")
        for k in ('initialProgress','expandedHeight','afterCollapseProgress'):
            if r.get(k) is not None and (type(r[k]) is not int or r[k]<0):raise ValueError("explicit nonnegative geometry")
        if type(r.get('initialProgress')) is not int or type(r.get('hasToggle')) is not bool:raise ValueError("required layout evidence")
        group[r['mode']]=r
    verdict=[]
    for (width,lines),g in groups.items():
        if set(g)!= {'baseline','compact'}:raise ValueError("missing counterpart")
        a,b=g['baseline'],g['compact']
        reachable=b['hasToggle'] and b.get('middleToggle') is True
        reset=b.get('afterCollapseProgress')==b['initialProgress'] and b.get('aria')=='false'
        verdict.append({'width':width,'lines':lines,'saved_pixels':a['initialProgress']-b['initialProgress'],
                        'compact_control_reachable':reachable,'collapsed_reset':reset,
                        'baseline_control_reachable':a.get('middleToggle')})
    return {'pairs':len(verdict),'compact_controls_reachable':sum(r['compact_control_reachable'] for r in verdict),
            'reset_count':sum(r['collapsed_reset'] for r in verdict),'rows':verdict}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);a=p.parse_args()
    try:r=review(json.loads(a.capture.read_text(encoding='utf8')))
    except (OSError,ValueError) as e:p.error(str(e))
    print(json.dumps(r));return int(r['compact_controls_reachable']!=r['pairs'] or r['reset_count']!=r['pairs'])
if __name__=='__main__':raise SystemExit(main())
