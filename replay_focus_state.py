"""Compare layout, center hit, center paint and requested programmatic focus."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from reach import audit
from replay_browser_fragments import Extract

GREEN=(0,128,0);WHITE=(255,255,255)
# Independent expected focus/hit/paint observations for this authored fixture.
EXPECTED={'clear':(True,True,GREEN),'disabled':(False,True,GREEN),
          'inert-target':(False,False,GREEN),'negative':(True,True,GREEN),
          'transparent':(True,True,WHITE)}


def observe(observed,image):
    if observed['dpr']!=1 or len(observed['cases'])!=len(EXPECTED):
        raise ValueError('unexpected fixture/coordinate scale')
    if image.getpixel((4,4))!=(255,0,255) or image.getpixel((799,119))!=(0,255,255):
        raise ValueError('screenshot coordinate calibration failed')
    if {c['id'] for c in observed['cases']}!=EXPECTED.keys():
        raise ValueError('unexpected case identity')
    result=[]
    for c in observed['cases']:
        key=c['id']; x,y=c['x'],c['y'];rect=c['rect']
        if (rect[2]-rect[0],rect[3]-rect[1])!=(120,80):
            raise ValueError('unexpected bounding rectangle')
        if type(x) is not int or type(y) is not int or not (
                0<=x<min(observed['viewport'][0],image.width) and 0<=y<min(observed['viewport'][1],image.height)):
            raise ValueError('sample outside measured viewport')
        if (x,y)!=((rect[0]+rect[2])/2,(rect[1]+rect[3])/2):
            raise ValueError('sample is not center')
        area=audit({'viewport':[0,0,*observed['viewport']],'target':rect})['uncovered_area']
        if Fraction(area)!=9600:raise ValueError('unexpected unqualified box area')
        focused=c['active']==key;hit=c['hit']==key;pixel=image.getpixel((x,y))
        if (focused,hit,pixel)!=EXPECTED[key]:
            raise ValueError(f'unexpected focus/hit/paint sample: {key}')
        if key=='negative' and c['tabIndex']!=-1:
            raise ValueError('negative tabindex control differs')
        result.append({**c,'programmatic_focus_reached':focused,'center_hit':hit,
                       'center_rgb':list(pixel),'box_only_uncovered_area':9600})
    return result


def main():
    from PIL import Image
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--browser',default='google-chrome');args=p.parse_args()
    fixture=Path(__file__).resolve().with_name('focus-state-fixture.html')
    with TemporaryDirectory() as td:
        root=Path(td)
        common=[args.browser,'--headless','--no-first-run','--disable-background-networking',
                '--force-device-scale-factor=1','--window-size=900,700']
        dom=subprocess.run(common+['--user-data-dir='+str(root/'dom'),'--dump-dom',fixture.as_uri()],
                           check=True,capture_output=True,text=True,timeout=60)
        screen=root/'scene.png'
        subprocess.run(common+['--user-data-dir='+str(root/'paint'),'--screenshot='+str(screen),fixture.as_uri()],
                       check=True,capture_output=True,timeout=60)
        extractor=Extract();extractor.feed(dom.stdout)
        with Image.open(screen) as image:
            result=observe(json.loads(''.join(extractor.parts)),image.convert('RGB'))
        print(json.dumps({'observed':result},indent=2))


if __name__=='__main__':main()
