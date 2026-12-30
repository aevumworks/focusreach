"""Compare captured DOM font probes, stage request budgets and an observed UI effect."""
import argparse
import json
from pathlib import Path
import re


def token(x):
    return isinstance(x, str) and 0 < len(x) <= 128 and re.fullmatch(r"[A-Za-z0-9_. -]+", x) is not None


def integer(x, low, high):
    return type(x) is int and low <= x <= high


def evaluate(plan, observation):
    if not isinstance(plan, dict) or set(plan) != {"stages", "require_action"} or type(plan['require_action']) is not bool:
        raise ValueError("invalid explicit stage plan")
    stages = plan['stages']
    if not isinstance(stages, list) or not 1 <= len(stages) <= 32:
        raise ValueError("invalid stage roster")
    approved = {}
    for item in stages:
        if (not isinstance(item, dict) or set(item) != {"stage", "family", "font", "max_bytes"}
                or not all(token(item[k]) for k in ('stage', 'family', 'font'))
                or not integer(item['max_bytes'], 1, 10**8) or item['stage'] in approved):
            raise ValueError("invalid stage declaration")
        approved[item['stage']] = item
    if not isinstance(observation, dict) or not isinstance(observation.get('fonts'), list) or not isinstance(observation.get('requests'), list) or type(observation.get('harbor_action')) is not bool:
        raise ValueError("invalid captured observation")
    if len(observation['fonts']) != len(approved) or len(observation['requests']) > 256:
        raise ValueError("incomplete stage observations")
    requests = {k: [] for k in approved}
    for request in observation['requests']:
        if (not isinstance(request, dict) or set(request) != {'stage', 'font', 'bytes'}
                or not token(request['stage']) or request['stage'] not in approved or not token(request['font'])
                or not integer(request['bytes'], 1, 10**8)):
            raise ValueError("invalid observed request")
        requests[request['stage']].append(request)
    receipts = []
    for (stage, spec), probe in zip(approved.items(), observation['fonts']):
        if not isinstance(probe, dict) or probe.get('stage') != stage or not isinstance(probe.get('faces'), list) or not 1 <= len(probe['faces']) <= 32:
            raise ValueError("missing ordered face observation")
        faces = probe['faces']
        for face in faces:
            if (not isinstance(face, dict) or set(face) != {'familyName', 'isCustomFont', 'glyphCount'}
                    or not token(face['familyName']) or type(face['isCustomFont']) is not bool
                    or not integer(face['glyphCount'], 1, 10**6)):
                raise ValueError("invalid native face observation")
        # The fixture probes one character at a time. Do not infer actual face from check().
        font_matches = (sum(f['glyphCount'] for f in faces)==1 and sum(f['glyphCount'] for f in faces
                        if f['isCustomFont'] and f['familyName']==spec['family'])==1)
        received = requests[stage]
        total = sum(r['bytes'] for r in received)
        request_matches = [r['font'] for r in received] == [spec['font']]
        budget_matches = total <= spec['max_bytes']
        receipts.append({'stage':stage,'face_matches':font_matches,'request_matches':request_matches,
                         'budget_matches':budget_matches,'font_bytes_observed':total})
    action_matches = not plan['require_action'] or observation['harbor_action']
    return {'matches': action_matches and all(r['face_matches'] and r['request_matches'] and r['budget_matches'] for r in receipts),
            'action_matches':action_matches,'stages':receipts,'scope':'captured_single_character_dom_faces_and_stage_requests_and_action_effect'}


def read(path):
    data = Path(path).read_bytes()
    if len(data) > 1024*1024:
        raise ValueError("review input too large")
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON field")
            out[k]=v
        return out
    return json.loads(data, object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('observation');p.add_argument('--case',required=True);a=p.parse_args()
    try:
        report=read(a.observation);plan=read(a.plan)
        if not isinstance(report,dict) or not isinstance(report.get('cases'),list):raise ValueError('invalid report')
        cases=[x for x in report['cases'] if isinstance(x,dict) and x.get('mode')==a.case]
        if len(cases)!=1:raise ValueError('case unavailable')
        r=evaluate(plan,cases[0])
    except (OSError,ValueError,KeyError,TypeError):p.exit(2,'staged font evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matches'])

if __name__=='__main__':raise SystemExit(main())
