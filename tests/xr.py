"""Runs the game in immersive VR using Meta's Immersive Web Emulation Runtime (virtual Quest 3). usage: xr.py <iwer bundle>"""
import sys,json,time,cv2,numpy as np; from lib import *
shots=[]; bad=[]
def ok(c,m): print(('PASS ' if c else 'FAIL ')+m,flush=True); (None if c else bad.append(m))
with sync_playwright() as p:
    b=browser(p); cx=b.new_context(viewport={'width':1000,'height':500}); pg=cx.new_page(); E=[]; watch(pg,E)
    pg.add_init_script(open(sys.argv[1]).read()+'''
;window.dev=new IWER.XRDevice(IWER.metaQuest3,{stereoEnabled:true});dev.installRuntime({forceInstall:true});dev.position.set(.3,1.18,.2);dev.quaternion.set(0,0.2588,0,0.9659);window.haptic=0;''')
    pg.goto(f'http://127.0.0.1:{serve(ROOT+"/site")}/index.html?test'); pg.wait_for_function('window.app&&app.mode==="menu"',timeout=180000); pg.wait_for_timeout(1500)
    def shot():
        n=ev('drawn'); ev('window.DRAW=2'); pg.wait_for_function(f'drawn>={n}+2',timeout=120000); shots.append(cv2.imdecode(np.frombuffer(__import__('base64').b64decode(ev('png').split(',')[1]),np.uint8),1))
    ev=pg.evaluate; ev('()=>{window.drawn=0;window.DRAW=0;const r0=app.renderer.render.bind(app.renderer);app.renderer.render=(s,c)=>{if(s!==app.scene||DRAW>0){r0(s,c);if(s===app.scene){DRAW--;drawn++;if(DRAW===0)window.png=app.renderer.domElement.toDataURL("image/jpeg",.88)}}}}'); ok(ev('app.vrOK===true'),'immersive-vr is offered'); ok(pg.get_by_role('button',name='Enter VR').count()==1,'Enter VR button is on the menu')
    # render on demand so a software GPU does not decide the timing
    ev('''()=>{const f0=app.frame.bind(app);window.fr=0;app.frame=(t,f)=>{fr++;const now=performance.now();app.pt=t/1000-(window.STEP||.033);f0(t,f)};app.renderer.setAnimationLoop((t,f)=>app.frame(t,f));
      window.V=(x,y,z)=>new app.rig.position.constructor(x,y,z);window.seatToRoom=v=>v.applyMatrix4(app.cal.matrix.clone().invert());
      window.hand=(k,x,y,z)=>{const v=seatToRoom(V(x,y,z)),c=dev.controllers[k];c.position.set(v.x,v.y,v.z);c.quaternion.set(0,0.2588,0,0.9659)};
      window.point=(k,tx,ty)=>{const p=app.panel.m;p.updateWorldMatrix(true,false);const w=V((tx/1280-.5)*1.75,(.5-ty/1024)*1.4,0).applyMatrix4(p.matrixWorld);const c=dev.controllers[k];const o=V(0,0,0).setFromMatrixPosition(app.input.ctl.find(q=>q.src&&q.src.handedness===k).r.matrixWorld);const a=app.cal.worldToLocal(w.clone()),b0=app.cal.worldToLocal(o.clone());const d=a.sub(b0).normalize();const q=new app.rig.quaternion.constructor().setFromUnitVectors(V(0,0,-1),d);window.__q=q;return [q.x,q.y,q.z,q.w]}}''')
    pg.get_by_role('button',name='Enter VR').click(); pg.wait_for_function('app.xr&&app.calibrated',timeout=60000); f=lambda n: pg.wait_for_function(f'fr>={ev("fr")+n}',timeout=120000)
    f(3); h=ev('(()=>{const v=app.toSeat(V(app.pose.position.x,app.pose.position.y,app.pose.position.z));return [v.x,v.y,v.z]})()'); ok(abs(h[0]+.4)<.02 and abs(h[1]-1.74)<.02 and abs(h[2]-.02)<.02,f'seated calibration puts the eyes at the seat position {np.round(h,2)}')
    ok(ev('app.input.ctl.filter(c=>c.src).length')==2,'both Touch Plus controllers recognised'); ok(ev('app.panel.m.visible')and ev('document.getElementById("menu").hidden'),'VR menu panel replaces the page menu'); a=ev('''(()=>{app.panel.m.updateWorldMatrix(true,false);const e=app.rig.localToWorld(V(-.4,1.74,.02)),p=V(0,0,0).setFromMatrixPosition(app.panel.m.matrixWorld).sub(e),f=V(0,0,-1).transformDirection(app.rig.matrixWorld);return [p.length(),p.normalize().angleTo(f)*57.3]})()'''); ok(1.2<a[0]<3 and a[1]<12,f'the panel floats straight ahead ({a[0]:.1f} m, {a[1]:.0f} degrees off centre)'); shot()
    # point at Play and pull the trigger
    ev('hand("right",-.2,1.35,-.35)');f(2)
    def press(label):
        r=ev('l=>{const h=app.panel.hits.find(h=>(h[4].label||"").startsWith(l));return h&&[h[0]+h[2]/2,h[1]+h[3]/2]}',label); 
        for _ in range(4):
            q=ev('a=>point("right",a[0],a[1])',r); ev('q=>dev.controllers.right.quaternion.set(...q)',q); f(1)
        # grip -> aim pose offset: iterate on the measured ray
        k=ev('app.input.aim(app.input.ctl.find(q=>q.src.handedness==="right"))'); 
        for _ in range(6):
            if k and ev('k=>k.k>=0&&(app.panel.hits[k.k][4].label||"")',k).startswith(label): break
            ev('''a=>{const c=app.input.ctl.find(q=>q.src.handedness==="right"),p=app.panel.m,w=V((a[0]/1280-.5)*1.75,(.5-a[1]/1024)*1.4,0).applyMatrix4(p.matrixWorld),o=V(0,0,0).setFromMatrixPosition(c.r.matrixWorld),want=w.sub(o).normalize(),have=V(0,0,-1).transformDirection(c.r.matrixWorld);const inv=app.cal.matrixWorld.clone().invert();want.transformDirection(inv);have.transformDirection(inv);const dq=new app.rig.quaternion.constructor().setFromUnitVectors(have,want),q=dev.controllers.right.quaternion,cur=new app.rig.quaternion.constructor(q.x,q.y,q.z,q.w);dq.multiply(cur);q.set(dq.x,dq.y,dq.z,dq.w)}''',r); f(2); k=ev('app.input.aim(app.input.ctl.find(q=>q.src.handedness==="right"))')
        shot() if label=='Play' else None
        ev('dev.controllers.right.updateButtonValue("trigger",1)');f(2);ev('dev.controllers.right.updateButtonValue("trigger",0)');f(2)
    press('Difficulty'); ok(ev('app.cur')=='diff','trigger opens the difficulty screen'); press('Sleigh What'); ok(ev('app.set.difficulty')=='hard','Hard mode chosen with the controller'); press('Difficulty'); press('Elf & Safety'); press('Play'); ok(ev('app.mode')=='ride','Play starts the ride in VR')
    ev('hand("left",-.57,1.30,-.58);hand("right",-.23,1.30,-.58)');f(25); ok(ev('app.input.hands.every(h=>h.held)'),'reins held at rest'); ok(ev('app.sim.v')>3,'sleigh sets off')
    ev('app.sim.s=560;app.sim.ev.forEach(e=>{if(e.s<700){e.st=3;e.endT=-9}});app.sim.u=0;app.input.hands.forEach(h=>h.settle=0)');f(3)
    ev('hand("left",-.57,1.30,-.40)');f(12); ok(ev('app.input.steer')<-.6 and ev('app.sim.vu')<-.8,f'pulling the left rein steers left (steer {ev("app.input.steer"):.2f})'); shot()
    ev('hand("left",-.57,1.30,-.58);hand("right",-.23,1.30,-.40)');f(16); ok(ev('app.input.steer')>.6 and ev('app.sim.vu')>.5,'pulling the right rein steers right')
    v0=ev('app.sim.v'); ev('hand("left",-.57,1.30,-.40)');f(30); ok(ev('app.input.brake')>.6 and ev('app.sim.v')<v0*.8,f'pulling both reins slows down ({v0:.1f} to {ev("app.sim.v"):.1f} m/s)')
    ev('hand("left",-.57,1.30,-.58);hand("right",-.23,1.30,-.58)');f(20); ok(abs(ev('app.input.steer'))<.15 and ev('app.input.brake')<.1,'relaxing the reins returns to neutral')
    ev('dev.controllers.right.updateAxes("thumbstick",-1,0)');f(4); ok(ev('app.input.steer')<-.8,'thumbstick steering'); ev('dev.controllers.right.updateAxes("thumbstick",0,0)');f(4)
    # high five with the tracked hand on both sides
    for side,k in((-1,'left'),(1,'right')):
        ev('''sd=>{app.sim.u=0;app.sim.vu=0;const e=app.sim.ev.find(e=>e.t==="elf"&&e.side===sd&&e.s>app.sim.s+30&&!e.done);window.E=e;for(const o of app.sim.ev)if(o!==e&&o.s<e.s+60){o.st=3;o.endT=-9}app.terrainAll=true;app.sim.s=e.s-8}''',side); pg.wait_for_function('E.st===2',timeout=120000); f(4); n=ev('app.sim.fives'); 
        q=ev('(()=>{const a=app.elves.near()[0];return a?app.rig.worldToLocal(a.palm.clone()).toArray():null})()'); d=np.linalg.norm(np.array(q)-np.array([-.4+.18*side,1.46,.02])); shot(); ev('a=>hand(a[0],a[1],a[2],a[3])',[k,*q]); f(4)
        ok(ev('app.sim.fives')==n+1,f'touching the {k} elf\'s mitten scores a high-five ({d:.2f} m from the shoulder)'); ev('hand("left",-.57,1.30,-.58);hand("right",-.23,1.30,-.58)'); f(2); ok(not ev(f'app.input.hands[{0 if side<0 else 1}].held') ,'that rein was let go'); f(36); ok(ev('app.input.hands.every(h=>h.held)'),'and re-grabbed automatically')
    # ducking
    def duck(drop,btn=0):
        ev('''()=>{const e=app.sim.ev.find(e=>e.t==="duck"&&e.s>600);Object.assign(e,{st:0,ok:0,bonk:0,lift:0});window.E=e;app.sim.invuln=0;for(const o of app.sim.ev)if(o!==e&&o.s<e.s+40){o.st=3;o.endT=-9}app.terrainAll=true;app.sim.s=e.s-14;app.sim.v=11}'''); f(3); y=ev('dev.position.y'); ev('d=>{dev.position.y-=d}',drop); 
        if btn: ev('dev.controllers.right.updateButtonValue("a-button",1)')
        if drop: f(8); shot()
        pg.wait_for_function('E.st>=2',timeout=120000); r=ev('!E.bonk'); ev('y=>{dev.position.y=y}',y); ev('dev.controllers.right.updateButtonValue("a-button",0)'); f(5); return r
    ok(duck(.16),'dipping the head 16 cm ducks under the branch'); ok(not duck(0),'staying upright gets a (harmless) bonk on Easy'); ok(duck(0,1),'A button ducks without moving'); 
    r=ev('[app.rig.rotation.x,app.rig.rotation.z,app.cal.rotation.x,app.cal.rotation.z]'); ok(max(map(abs,r))<1e-6,'the game never pitches or rolls the player: only the headset does')
    ev('dev.controllers.right.updateButtonValue("b-button",1)');f(3);ev('dev.controllers.right.updateButtonValue("b-button",0)');f(2); ok(ev('app.mode')=='pause' and ev('app.panel.m.visible'),'B pauses and shows the pause panel'); shot(); press('Carry On'); ok(ev('app.mode')=='ride','Carry On resumes'); 
    ev('app.sim.s=5105;app.sim.v=8;app.sim.ev.forEach(e=>{e.st=3;e.endT=-9});app.terrainAll=true'); pg.wait_for_function('app.mode==="done"',timeout=180000); f(3); ok(ev('app.result.t') in('gold','silver','bronze'),'finish awards a trophy'); shot(); press('Ride Again'); ok(ev('app.mode')=='ride' and ev('app.sim.s')<20 and ev('app.sim.score')==0,'restart without reloading')
    ev('app.togglePause()'); f(2); press('Exit VR'); pg.wait_for_function('!app.xr',timeout=30000); ok(ev('!document.getElementById("menu").hidden'),'Exit VR returns to the page menu')
    E=[e for e in E if 'IWER' not in e and 'Immersive' not in e]; ok(not E,'no console errors '+str(sorted(set(E))[:4])); print(len(bad),'failures',bad)
    I=[cv2.resize(s,(960,480),interpolation=cv2.INTER_AREA) for s in shots]; I+= [I[0]*0]*(len(I)%2); cv2.imwrite('/tmp/xr.jpg',np.vstack([np.hstack(I[i:i+2]) for i in range(0,len(I),2)]),[cv2.IMWRITE_JPEG_QUALITY,85])
sys.exit(bool(bad))
