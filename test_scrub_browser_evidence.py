import hashlib,json,unittest
from pathlib import Path

class TestScrubBrowserEvidence(unittest.TestCase):
    def test_actual_capture(self):
        raw=Path(__file__).with_name("observed-scrub-browser.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"1c5b156f71674ef8d33074b429855d16923762a34cecc1cb36610842eec347a3")
        rows=json.loads(raw);self.assertEqual(len(rows),6)
        self.assertEqual({(r["rate"],r["repeat"]) for r in rows},{(rate,rep) for rate in (16,64) for rep in range(3)})
        for r in rows:
            before,after=r["original"],r["coalesced"]
            self.assertEqual(before["terminal"],["stop","132",530/816,.5])
            self.assertEqual(after["terminal"],before["terminal"])
            self.assertEqual(before["postReleaseEvents"]+after["postReleaseEvents"],0)
            self.assertEqual((before["reads"],before["hits"],before["scrubs"]),(2052,1026,1026))
            count=1024//r["rate"]+2
            self.assertEqual((after["reads"],after["hits"],after["scrubs"]),(count*2,count,count))
