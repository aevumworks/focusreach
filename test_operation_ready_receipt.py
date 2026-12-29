import unittest
from operation_ready_receipt import review

class ReadyTests(unittest.TestCase):
    def test_generation_record_and_trusted_click_independent(self):
        plan=[{"case":"good","generation":"g1","record":"r1","action":True},
              {"case":"blocked","generation":"g1","record":"r1","action":False}]
        ready={"case":"good","decision":"ready","events":[{"seq":1,"generation":"g1","record":"r1"}],
               "clicks":[{"seq":2,"record":"r1","trusted":True}]}
        blocked={"case":"blocked","decision":"deadline","events":[],"clicks":[]}
        self.assertTrue(review(plan,[ready,blocked])["matched"])
        for bad in [dict(ready,events=[{"seq":1,"generation":"old","record":"r1"}]),
                    dict(ready,events=[{"seq":1,"generation":"g1","record":"r2"}]),
                    dict(ready,clicks=[{"seq":2,"record":"r2","trusted":True}]),
                    dict(ready,clicks=[{"seq":2,"record":"r1","trusted":False}]),
                    dict(ready,decision="fixed_wait"),
                    dict(ready,events=[{"seq":3,"generation":"g1","record":"r1"}])]:
            self.assertFalse(review(plan,[bad,blocked])["matched"])
        self.assertFalse(review(plan,[ready])["matched"])
        self.assertFalse(review(plan,[ready,dict(blocked,clicks=ready["clicks"])])["matched"])

if __name__=="__main__":unittest.main()
