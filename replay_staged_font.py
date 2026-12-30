"""Synthetic DOM font identity, request stage and first click acceptance replay."""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse
import json
import tempfile

def build(path, family, chars):
    fb=FontBuilder(1000,isTTF=True); names=['.notdef']+[f'u{ord(c):04X}' for c in chars];fb.setupGlyphOrder(names);fb.setupCharacterMap({ord(c):n for c,n in zip(chars,names[1:])}); glyphs={}
    for i,n in enumerate(names):
        p=TTGlyphPen(None); p.moveTo((100,100));p.lineTo((100,650));p.lineTo((200+i*50,650));p.lineTo((200+i*50,100));p.closePath();glyphs[n]=p.glyph()
    fb.setupGlyf(glyphs);fb.setupHorizontalMetrics({n:(600,0) for n in names});fb.setupHorizontalHeader(ascent=800,descent=-200);fb.setupNameTable({'familyName':family,'styleName':'Regular','uniqueFontIdentifier':family+' Regular','fullName':family+' Regular','psName':family+'-Regular'});fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200);fb.setupPost();fb.save(path)

def test(browser,mode,root):
    shards={'early':'A','harbor':'B','story':'C'}
    if mode=='late_character':shards={'early':'D','harbor':'AB','story':'C'}
    if mode=='wrong_shard':shards={'early':'A','harbor':'D','story':'BC'}
    if mode=='fallback_only':shards={'early':'D','harbor':'B','story':'C'}
    names={k:'Receipt'+k.capitalize() for k in shards}
    for k,v in shards.items():build(root/(k+'.ttf'),names[k],v)
    context=browser.new_context();page=context.new_page();requests=[];stage='cover'
    def route(r):
        n=r.request.url.rsplit('/',1)[-1]
        if n=='index.html':r.fulfill(content_type='text/html',body='<!doctype html><style>'+''.join(f'@font-face{{font-family:F;src:url({k}.ttf);unicode-range:{",".join("U+%04X"%ord(c) for c in v)}}}' for k,v in shards.items())+'</style><main><span id="probe" style="font:48px F, sans-serif"></span><button id="go">Go</button><output id="result"></output></main>');return
        if n not in [k+'.ttf' for k in shards]:r.abort();return
        data=(root/n).read_bytes();requests.append({'stage':stage,'font':n,'bytes':len(data)});r.fulfill(content_type='font/ttf',body=data)
    page.route('**/*',route);page.goto('http://127.0.0.1:1/index.html');cdp=context.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable')
    font_results=[]
    for stage,char,expected in [('cover','A','early'),('harbor','B','harbor'),('story','C','story')]:
        page.locator('#probe').evaluate('(e,c)=>{e.textContent=c}',char)
        if stage=='cover' and mode=='eager':page.evaluate('async()=>{await Promise.all([document.fonts.load("48px F", "B"),document.fonts.load("48px F", "C")])}')
        page.evaluate('async()=>{await document.fonts.ready; await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame)}')
        doc=cdp.send('DOM.getDocument');node=cdp.send('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#probe'})['nodeId'];f=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'];check=page.evaluate('(c)=>document.fonts.check("48px F", c)',char)
        match=sum(x['glyphCount'] for x in f if x['isCustomFont'] and x['familyName']==names[expected])==1 and sum(x['glyphCount'] for x in f)==1;font_results.append({'stage':stage,'expected_custom':match,'check':check,'faces':[{k:x[k] for k in ('familyName','isCustomFont','glyphCount')} for x in f]})
        if stage=='harbor':
            if mode!='inert':page.locator('#go').evaluate("e=>e.onclick=()=>document.querySelector('#result').textContent='done'")
            page.locator('#go').click();interactive=page.locator('#result').text_content()=='done'
    context.close();early=[x['font'] for x in requests if x['stage']=='cover'];pass_contract=all(x['expected_custom'] for x in font_results) and early==['early.ttf'] and interactive
    return {'mode':mode,'fonts':font_results,'requests':requests,'harbor_action':interactive,'passed':pass_contract}

MODES=('good','late_character','eager','inert','wrong_shard','fallback_only')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--chrome',required=True);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='staged-font-') as td, sync_playwright() as p:
        b=p.chromium.launch(executable_path=args.chrome,headless=True)
        try:
            rows=[test(b,m,Path(td)) for m in MODES]
            report={'browser':b.version,'cases':rows}
        finally:b.close()
    print(json.dumps(report,indent=2,sort_keys=True))
    if [x['passed'] for x in rows]!=[True,False,False,False,False,False]:raise RuntimeError('staged acceptance control mismatch')
    if not all(y['check'] for x in rows for y in x['fonts']):raise RuntimeError('font check observations differ')

if __name__=='__main__':main()
