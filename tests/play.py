"""Drive the real page. usage: play.py '<json list of [label, js, frames]>' [width height]"""
import sys,json,cv2,numpy as np; from lib import *
steps=json.loads(sys.argv[1]); W,H=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (1280,720)
with sync_playwright() as p:
    b=browser(p); pg=b.new_page(viewport={'width':W,'height':H}); E=[]; watch(pg,E); pg.goto(f'http://127.0.0.1:{serve(ROOT+"/site")}/index.html?manual&test'); I=[]
    try: pg.wait_for_function('window.app&&app.mode==="menu"',timeout=120000)
    except Exception as e: print(str(e)[:80],*E[:8],sep='\n'); sys.exit(1)
    pg.wait_for_timeout(1000)
    pg.evaluate('''()=>{window.run=(n,dt=1/30)=>{for(let i=0;i<n;i++)app.tick(dt)};window.draw=()=>{app.renderer.render(app.scene,app.camera);const r=app.renderer.info.render;return r.triangles+' tris '+r.calls+' calls'};
      window.at=(s,t=20)=>{app.set.subtitles=true;if(app.mode!=='ride')app.play();app.fade=0;app.sim.s=s;app.sim.v=app.sim.speed;app.sim.u=0;for(const e of app.sim.ev)if(e.s<s){e.st=3;e.endT=-9}app.sim.sec=0;while(app.sim.sec<5&&[0,520,1560,2560,3380,4420][app.sim.sec+1]<=s)app.sim.sec++;app.terrainAll=true;app.forest.last=-99;app.village.lastS=-99;app.sim.invuln=1e9;run(t);app.fade=0;app.banner.life=.01;run(1,.001)}}''')
    for lab,js in steps:
        r=pg.evaluate(js); d=pg.evaluate('draw()'); I.append(cv2.imdecode(np.frombuffer(pg.screenshot(type='jpeg',quality=88),np.uint8),1)); print(lab,r,d)
    cols=1 if len(I)==1 else 2; s=1 if len(I)==1 else .75; I=[cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) for i in I]
    while len(I)%cols: I.append(I[0]*0)
    cv2.imwrite('/tmp/p.jpg',np.vstack([np.hstack(I[i:i+cols]) for i in range(0,len(I),cols)]),[cv2.IMWRITE_JPEG_QUALITY,88]); print('ERRORS',*sorted(set(E))[:12],sep='\n')
