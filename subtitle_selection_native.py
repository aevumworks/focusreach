"""Replay exact reviewed Jellyfin custom subtitle methods in a local synthetic DOM."""
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SOURCE='36fbd4cb2b99e4519541545002b2d3f098b069e0'
def replay(source,chrome):
    b=Path(source).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==SOURCE
    s=b.decode()
    def method(name,next_marker):
        begin=s.index('    '+name+'(')
        end=s.index(next_marker,begin)
        return s[begin:end]
    select=method('setTrackForDisplay','    /**\n     * @private\n     */\n    renderSsaAss')
    render=method('renderSubtitlesWithCustomElement','    /**\n     * @private\n     */\n    setSubtitleAppearance')
    assert 'this.fetchSubtitles(track, item).then((subtitleData) => {' in render
    guarded=render.replace('        this.fetchSubtitles','        const ownedGeneration = this.generation;\n        this.fetchSubtitles',1).replace(
        'then((subtitleData) => {','then((subtitleData) => {\n            if (ownedGeneration !== this.generation) return;',1)
    body=Path(__file__).with_name('subtitle-selection-template.html').read_text()
    body=body.replace('/*SELECT_METHOD*/',select).replace('/*NATIVE_METHOD*/',render).replace('/*GUARDED_METHOD*/',guarded)
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'fixture.html';f.write_text(body)
        raw=subprocess.check_output([chrome,'--headless','--no-sandbox','--disable-gpu','--disable-background-networking',f'--user-data-dir={d}/profile','--virtual-time-budget=3000','--dump-dom',f.as_uri()],stderr=subprocess.DEVNULL,timeout=30).decode()
    m=re.search(r'<pre id="result">(.*?)</pre>',raw,re.S)
    data=json.loads(html.unescape(m.group(1)))
    assert len(data)==20 and all(r['matches'] for r in data if r['mode']=='guarded')
    return data
if __name__=='__main__':print(json.dumps(replay(sys.argv[1],sys.argv[2]),indent=2))
