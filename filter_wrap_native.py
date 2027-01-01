"""Source-pinned CSS component experiment in Chromium, no Calibre login/server."""
import argparse,hashlib,html,json
from pathlib import Path

PINS={
 "cps/static/css/libs/bootstrap5.min.css":"c0bcf7898fdc3b87babca678cd19a8e3ef570e931c80a3afbffcc453738c951a",
 "cps/static/css/style.css":"9ff10d6558033ed9640becb6e8f6581d664e297e898536afe1c59060848f4082",
 "cps/static/css/standard.css":"3f45f29d8157f7e0c99aba8a05000da70fba32a4b61b49832580b03697c52bed",
 "cps/themes/standard/templates/list.html":"18fa6c127d4e09af70f78187e275f9ff123b1286e1b171f585821e3a5c8fdef0"}
def capture(root,chrome,naive=False):
    from playwright.sync_api import sync_playwright
    contents={}
    for p,pin in PINS.items():
        b=(root/p).read_bytes()
        if hashlib.sha256(b).hexdigest()!=pin:raise ValueError("source pin")
        contents[p]=b.decode()
    assert 'btn-group character d-none d-md-inline-flex' in contents["cps/themes/standard/templates/list.html"]
    css="".join("<style>"+s+"</style>" for p,s in contents.items() if p.endswith(".css"))
    groups=[("short","ABCDEFGH"),("latin","ABCDEFGHIJKLMNOPQRSTUVWXYZ"),("mixed","ABCDEFGHIJKLMNOPQRSTUVWXYZ天地玄黄宇宙洪荒日月盈昃辰宿列张寒来暑往秋收冬藏闰余成岁律吕调阳")]
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chrome,headless=True)
        context=browser.new_context()
        blocked=[]
        def deny(route):
            blocked.append(route.request.url)
            route.abort()
        context.route("**/*",deny)
        page=context.new_page()
        for width in (360,800,1000,1200,1440):
            page.set_viewport_size({"width":width,"height":900})
            for kind,labels in groups:
                for control in (False,True):
                    fix="<style>@media(min-width:768px){.list-filterheader .btn-group.character{flex-wrap:wrap;max-width:100%;overflow:visible}.list-filterheader .btn-group.character .btn{flex:0 0 auto;margin-left:0}}</style>" if control else ""
                    if naive:fix=fix.replace(";margin-left:0","")
                    buttons="".join('<div class="btn btn-primary btn-sm char" data-id="'+str(i)+'">'+html.escape(ch)+'</div>' for i,ch in enumerate(labels))
                    markup='<main style="width:calc(100% - 80px);margin:auto"><div class="filterheader list-filterheader d-block mb-3"><div class="btn btn-primary btn-sm">Asc</div><div class="btn btn-primary btn-sm">Desc</div><div class="active btn btn-primary btn-sm d-none d-md-inline-block">All</div><div class="btn-group character d-none d-md-inline-flex" role="group">'+buttons+'</div></div></main>'
                    page.set_content("<!doctype html><meta charset=utf-8>"+css+fix+"<style>body{margin:0}</style>"+markup)
                    metrics=page.locator(".character").evaluate("""g=>{const c=g.parentElement.getBoundingClientRect(),b=g.getBoundingClientRect(),items=Array.from(g.children).map(x=>{const r=x.getBoundingClientRect();return {id:x.dataset.id,left:r.left,right:r.right,top:r.top,width:r.width,height:r.height}});return {display:getComputedStyle(g).display,wrap:getComputedStyle(g).flexWrap,containerLeft:c.left,containerRight:c.right,groupLeft:b.left,groupRight:b.right,client:g.clientWidth,scroll:g.scrollWidth,items}}""")
                    results.append({"width":width,"roster":kind,"control":control,"expected":[str(i) for i in range(len(labels))],"geometry":metrics})
        assert not any(url.startswith(("http://","https://")) for url in blocked), "unexpected HTTP request"
        browser.close()
    return results
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("--chrome",required=True);p.add_argument("--naive-control",action="store_true");a=p.parse_args()
    print(json.dumps(capture(a.source,a.chrome,a.naive_control),sort_keys=True,indent=2))
