"""Run the original local browser only against the synthetic layout fixture."""
import html,json,re,subprocess,sys,tempfile
from pathlib import Path
def replay(chrome):
    fixture=Path(__file__).with_name('task-disclosure-fixture.html').resolve()
    with tempfile.TemporaryDirectory() as d:
        raw=subprocess.check_output([chrome,'--headless','--no-sandbox','--disable-gpu','--disable-background-networking',f'--user-data-dir={d}','--dump-dom',fixture.as_uri()],stderr=subprocess.DEVNULL,timeout=30).decode()
    m=re.search(r'<pre id="result">(.*?)</pre>',raw,re.S)
    rows=json.loads(html.unescape(m.group(1)))
    assert len(rows)==24
    return rows
if __name__=='__main__':print(json.dumps(replay(sys.argv[1]),indent=2))
