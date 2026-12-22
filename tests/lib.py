import http.server,threading,functools,os
from playwright.sync_api import sync_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
    def end_headers(s): s.send_header('Cache-Control','no-store'); super().end_headers()
def serve(root=ROOT,port=0):
    s=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(H,directory=root)); threading.Thread(target=s.serve_forever,daemon=True).start(); return s.server_address[1]
ARGS=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']
def browser(p): return p.chromium.launch(executable_path='/usr/bin/google-chrome',args=ARGS)
def watch(pg,errs):
    pg.on('console',lambda m: errs.append(m.type+': '+m.text) if m.type in('error','warning') and 'GPU stall' not in m.text and 'GL Driver' not in m.text else None); pg.on('pageerror',lambda e: errs.append('PAGEERROR '+str(e)+(e.stack or '')[:400])); pg.on('requestfailed',lambda r: errs.append('REQFAIL '+r.url)); pg.on('response',lambda r: errs.append(f'{r.status} {r.url}') if r.status>=400 and 'favicon' not in r.url else None)
