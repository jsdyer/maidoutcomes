"""Exercise a real choice under the project prefix at phone and desktop widths."""
import functools,threading,shutil,os,tempfile,json
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
slug=json.loads((root/'tool.json').read_text())['id']
cfg=json.loads((root/'collection.json').read_text())
out=root/'browser-checks'
out.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
with tempfile.TemporaryDirectory() as t, sync_playwright() as p:
    shutil.copytree(root/'dist',Path(t)/slug)
    http=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=t))
    threading.Thread(target=http.serve_forever,daemon=True).start()
    b=p.chromium.launch(executable_path=os.getenv('CHROME_BIN') or None,args=['--disable-gpu'])
    for w in (320,390,1280):
        errors=[]
        tab=b.new_page(viewport={'width':w,'height':880})
        tab.on('pageerror',lambda e:errors.append(str(e)))
        tab.route('**/assets/tool-metrics.js',lambda route:route.fulfill(content_type='application/javascript',body=''))
        tab.goto(f'http://127.0.0.1:{http.server_port}/{slug}/')
        assert not errors,errors
        assert tab.locator('h1').is_visible()
        control=tab.locator('#'+cfg['selector'])
        result=tab.locator('#result')
        assert control.is_visible() and result.is_visible(),slug
        initial=result.inner_text().strip()
        assert initial and control.locator('option').count()>1,slug
        assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(slug,w,'initial')
        control.focus()
        before=control.evaluate('s=>s.selectedIndex')
        control.select_option(index=1 if before==0 else 0)
        tab.wait_for_function('s=>document.querySelector("#result").innerText.trim()!==s',arg=initial,timeout=3500)
        assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(slug,w,'selection')
        assert not errors,errors
        assert result.inner_text().strip() and 'NaN' not in result.inner_text()
        tab.screenshot(path=out/f'{slug}-{w}.png')
        tab.close()
    b.close()
    http.shutdown()
print(slug,'browser checks passed')
