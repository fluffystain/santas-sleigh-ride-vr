import sys; from lib import *
with sync_playwright() as p:
    b=browser(p); pg=b.new_page(viewport={'width':1280,'height':720}); E=[]; watch(pg,E); pg.goto(f'http://127.0.0.1:{serve(ROOT+"/site")}/index.html?manual&test'); pg.wait_for_function('window.app&&app.mode==="menu"',timeout=120000)
    print(pg.evaluate(sys.argv[1])); print(E[:5])
