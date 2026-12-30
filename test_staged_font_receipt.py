from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from staged_font_receipt import evaluate, read
ROOT=Path(__file__).parent

class NativeCapturedReceipt(unittest.TestCase):
    def setUp(self):
        self.plan=read(ROOT/'staged-font-plan.json')
        self.report=read(ROOT/'observed-staged-font.json')
    def test_actual_captured_controls(self):
        rows=self.report['cases'];self.assertEqual(len(rows),6)
        self.assertEqual([evaluate(self.plan,x)['matches'] for x in rows],[True,False,False,False,False,False])
        self.assertTrue(all(y['check'] for x in rows for y in x['fonts']))
        eager=evaluate(self.plan,rows[2]);self.assertFalse(eager['stages'][0]['budget_matches']);self.assertGreater(eager['stages'][0]['font_bytes_observed'],900)
        inert=evaluate(self.plan,rows[3]);self.assertTrue(all(x['face_matches'] for x in inert['stages']));self.assertFalse(inert['action_matches'])
    def test_does_not_trust_report_flags(self):
        o=deepcopy(self.report['cases'][1]);o['passed']=True
        for x in o['fonts']:x['expected_custom']=True;x['check']=True
        self.assertFalse(evaluate(self.plan,o)['matches'])
        o=deepcopy(self.report['cases'][0]);o['requests'][0]['bytes']=901
        self.assertFalse(evaluate(self.plan,o)['matches'])
        for invalid in (True,-1,'100'):
            o=deepcopy(self.report['cases'][0]);o['requests'][0]['bytes']=invalid
            with self.assertRaises(ValueError):evaluate(self.plan,o)
    def test_cli(self):
        args=[sys.executable,'-S','-B',str(ROOT/'staged_font_receipt.py'),str(ROOT/'staged-font-plan.json'),str(ROOT/'observed-staged-font.json'),'--case']
        for x in self.report['cases']:
            p=subprocess.run(args+[x['mode']],capture_output=True)
            self.assertEqual(p.returncode,0 if x['mode']=='good' else 1);self.assertEqual(json.loads(p.stdout),evaluate(self.plan,x))
        self.assertEqual(subprocess.run(args+['missing'],capture_output=True).returncode,2)

if __name__=='__main__':unittest.main()
