"""Local protocol/SQLite controls; actual Chrome separately required by CI."""
from pathlib import Path
import tempfile
import unittest
from urllib.request import Request, urlopen
import replay_native_action_settlement as study


class LoopbackSettlementTests(unittest.TestCase):
    def test_http_controls(self):
        def operate(url, case):
            intent = "preview" if case == "preview" else "draft"
            id_ = 9007199254740992 if case == "rounded" else 9007199254740993
            payload = ('{"action_id":%s,"intent":"%s","title":"Demo"}' % (id_, intent)).encode()
            with urlopen(Request(url+"effect", data=payload,
                                 headers={"Content-Type":"application/json"}), timeout=5) as response:
                return {"events":[{"submitter":intent,"entries":[["title","Demo"],["intent",intent]]}],
                        "receipts":[response.status]}
        with tempfile.TemporaryDirectory() as tmp:
            study.verify({case:study.classify(Path(tmp),case,operate) for case in study.CASES})
