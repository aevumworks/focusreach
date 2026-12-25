import unittest
from replay_tab_order import verify,VISUAL,FORWARD,BACKWARD


class TabOrderObservationTests(unittest.TestCase):
    def test_independent_geometry_and_sequence(self):
        d={"boxes":{name:{"left":20+100*i,"width":90,"height":65} for i,name in enumerate(VISUAL)},
           "forward":FORWARD.copy(),"backward":BACKWARD.copy(),"programmatic_negative":"negative"}
        self.assertEqual(verify(d)["all_box_areas"],5850)
        d["forward"][2]="negative"
        with self.assertRaises(ValueError):verify(d)
