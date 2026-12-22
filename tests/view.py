import sys,json,cv2,numpy as np; from lib import *
page,shots,cols=sys.argv[1],json.loads(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 2
with sync_playwright() as p:
    b=browser(p); pg=b.new_page(viewport={'width':1280,'height':720}); E=[]; watch(pg,E); pg.goto(f'http://127.0.0.1:{serve()}/tests/{page}'); I=[]
    try: pg.wait_for_function('window.ready',timeout=90000)
    except Exception as e: print(str(e)[:100],E[:6]); sys.exit()
    for a in shots: print(a,pg.evaluate('a=>shot(...a)',a)); I.append(cv2.resize(cv2.imdecode(np.frombuffer(pg.screenshot(type='jpeg',quality=90),np.uint8),1),(960,540) if len(shots)>1 else (1280,720)))
    while len(I)%cols: I.append(I[0]*0)
    cv2.imwrite('/tmp/v.jpg',np.vstack([np.hstack(I[i:i+cols]) for i in range(0,len(I),cols)])); print(E[:8])
