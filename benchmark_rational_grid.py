"""Exact rectangle audit: bounded integer grids versus Fraction sweep."""
from fractions import Fraction as F
from random import Random
from time import perf_counter
from unittest.mock import patch
import hashlib,json
import reach

def replay():
    rng=Random(1640)
    scenes=[]
    def box():
        a,b=sorted(rng.sample(range(200),2));c,d=sorted(rng.sample(range(200),2))
        return [F(a-20,3),F(c-10,5),F(b-20,3),F(d-10,5)]
    for _ in range(24):
        scenes.append({'viewport':[F(-20,3),F(-10,5),F(180,3),F(190,5)],
            'fragments':[box() for _ in range(256)],'occluders':[box() for _ in range(256)]})
    times={};reports=[]
    original=reach._grid_scale
    for label,scale in [('fraction',lambda *_:None),('bounded_grid',original)]:
        with patch.object(reach,'_grid_scale',scale):
            start=perf_counter();data=[reach.audit(scene) for scene in scenes];times[label]=perf_counter()-start
        reports.append(data)
    assert reports[0]==reports[1]
    return {'scene_count':len(scenes),'fragments_per_scene':256,'covers_per_scene':256,
            'identical':True,'report_sha256':hashlib.sha256(json.dumps(reports[0],sort_keys=True,default=str).encode()).hexdigest(),
            'seconds':times}
if __name__=='__main__':print(json.dumps(replay(),indent=2))
