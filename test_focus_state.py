import importlib.util
import unittest
from replay_focus_state import EXPECTED,observe,WHITE


@unittest.skipUnless(importlib.util.find_spec('PIL'),'optional Pillow')
class FocusStateObservationTests(unittest.TestCase):
    def test_independent_controls(self):
        from PIL import Image
        image=Image.new('RGB',(900,700),WHITE)
        image.putpixel((4,4),(255,0,255));image.putpixel((799,119),(0,255,255))
        cases=[]
        for key,left in zip(EXPECTED,(30,185,340,495,650)):
            focus,hit,pixel=EXPECTED[key];x,y=left+60,80
            image.putpixel((x,y),pixel)
            cases.append({'id':key,'rect':[left,40,left+120,120],'x':x,'y':y,
                          'active':key if focus else '', 'hit':key if hit else '',
                          'tabIndex':-1 if key=='negative' else 0})
        observed={'dpr':1,'viewport':[900,700],'cases':cases}
        self.assertEqual([r['box_only_uncovered_area'] for r in observe(observed,image)],[9600]*5)
        cases[1]['active']='disabled'
        with self.assertRaisesRegex(ValueError,'unexpected focus/hit/paint'):
            observe(observed,image)
