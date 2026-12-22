"""Rides the whole route in the real page on every mode with a bot that uses the same inputs as a player, checking for errors along the way."""
import sys,json,cv2,numpy as np,time; from lib import *
shots=[]; fail=0
with sync_playwright() as p:
    b=browser(p); pg=b.new_page(viewport={'width':1280,'height':720}); E=[]; watch(pg,E); pg.goto(f'http://127.0.0.1:{serve(ROOT+"/site")}/index.html?manual&test'); pg.wait_for_function('window.app&&app.mode==="menu"',timeout=120000)
    pg.evaluate('''()=>{window.bot=(n)=>{const k=app.input.keys;for(let i=0;i<n&&(app.mode==='ride'||app.mode==='end');i++){const s=app.sim,t=s.ev.find(e=>e.t==='turn'&&e.st===1&&e.s>s.s-1),g=t?t.dir*2.75:0,d=g-s.u;k.KeyA=d<-.35?1:0;k.KeyD=d>.35?1:0;const q=s.ev.find(e=>e.t==='duck'&&e.st===1&&e.s-s.s<s.v*.9);k.Space=q?1:0;for(const a of app.elves.near())if(s.t-a.ev.open>.5&&!a.ev.done&&!(app.input.hands[a.ev.side<0?0:1].five>0)){const h=a.ev.side<0?0:1;app.input.hands[h].five=.5;app.input.hands[h].to=app.rig.worldToLocal(a.palm.clone());s.highFive(a.ev,h)}app.tick(1/30)}return app.mode}}''')
    for d in ('easy','medium','hard','scenic'):
        pg.evaluate('d=>{app.menu();app.set.difficulty=d;app.play()}',d); t=time.time(); m='ride'; next_=0
        while m in('ride','end') and time.time()-t<130:
            m=pg.evaluate('bot(150)'); s=pg.evaluate('app.sim.s')
            if d=='hard' and s>next_ : pg.evaluate('app.fade=0;app.veilUpdate(0);app.renderer.render(app.scene,app.camera)'); shots.append(cv2.resize(cv2.imdecode(np.frombuffer(pg.screenshot(type='jpeg',quality=85),np.uint8),1),(960,540),interpolation=cv2.INTER_AREA)); next_=s+640
        r=pg.evaluate('({mode:app.mode,score:app.sim.score,crashes:app.sim.crashes,fives:app.sim.fives,ducks:app.sim.ducks,time:+(app.sim.t/60).toFixed(1),trophy:app.result&&app.result.t,ach:[...app.sim.ach]})'); print(d,json.dumps(r),flush=True); fail|= r['mode']!='done' or r['crashes']>0
    print('geometries',pg.evaluate('app.renderer.info.memory.geometries'),'textures',pg.evaluate('app.renderer.info.memory.textures')); print('ERRORS',sorted(set(E))[:8]); fail|=bool(E)
    while len(shots)%2: shots.append(shots[0]*0)
    cv2.imwrite('/tmp/s.jpg',np.vstack([np.hstack(shots[i:i+2]) for i in range(0,len(shots),2)]),[cv2.IMWRITE_JPEG_QUALITY,85])
sys.exit(int(fail))
