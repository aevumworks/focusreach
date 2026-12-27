import copy
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

from render_action_chain_evidence import LABELS,render,TARGET,ROOT

class EvidenceFigureTest(unittest.TestCase):
    def setUp(self):
        self.matrix=json.loads((ROOT/"observed-agent-intent-chain.json").read_text())
        self.cli=json.loads((ROOT/"observed-action-chain-cli.json").read_text())
    def test_committed_figure_is_exact_and_has_text_alternative(self):
        data=render(self.matrix,self.cli)
        self.assertEqual(TARGET.read_bytes(),data.encode())
        svg=ElementTree.fromstring(data)
        ns={"s":"http://www.w3.org/2000/svg"}
        self.assertEqual(svg.get("role"),"img")
        self.assertIn("No tool invocation",svg.find("s:desc",ns).text)
        labels=[x.text for x in svg.findall("s:text",ns)]
        self.assertEqual(labels.count("PASS"),17)
        self.assertEqual(labels.count("FAIL"),7)
        for name in LABELS.values():self.assertIn(name,labels)
    def test_inconsistent_data_is_not_drawn(self):
        bad=copy.deepcopy(self.matrix);bad["cases"][0]["all_evidence_matches"]=False
        with self.assertRaises(ValueError):render(bad,self.cli)
        bad=copy.deepcopy(self.matrix);bad["cases"][0]["tool_invocations"]=1
        with self.assertRaises(ValueError):render(bad,self.cli)
