"""Arranges and renders the soundtrack.
Melodies: public-domain carols (plus one original waltz). Arrangements: original to this project.
Instruments: FluidR3_GM samples (see ATTRIBUTION.md). Usage: make_music.py <soundfont_dir> <out_dir>"""
import sys,re,base64,subprocess,os,io
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
SR=44100; SF,OUT=sys.argv[1],sys.argv[2]; only=sys.argv[3:]
rng=np.random.default_rng(7)
N={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}; FL=['C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B']
def m(n):
    p=N[n[0]]; i=1
    while n[i] in '#b': p+=1 if n[i]=='#' else -1; i+=1
    return p+12*(int(n[i:])+1)
_c={}; _raw={}
def sample(inst,midi):
    midi=int(np.clip(midi,24,103)); k=(inst,midi)
    if k in _c: return _c[k]
    if inst not in _raw: _raw[inst]=open(f'{SF}/{inst}-mp3.js').read()
    nm=f'{FL[midi%12]}{midi//12-1}'
    b=re.search(r'"%s": "data:audio/mp3;base64,([^"]+)"'%nm,_raw[inst])
    d=subprocess.run(['ffmpeg','-loglevel','error','-i','-','-f','f32le','-ac','1','-ar',str(SR),'-'],input=base64.b64decode(b[1]),capture_output=True).stdout
    a=np.frombuffer(d,np.float32).copy()
    on=np.argmax(np.abs(a)>0.02*np.abs(a).max()); a=a[max(0,on-60):]
    _c[k]=a/ (np.abs(a).max()+1e-6); return _c[k]
class Song:
    def __init__(s,bpm,beats,tail=0):
        s.spb=60/bpm; s.n=int(beats*s.spb*SR); s.dry=np.zeros((s.n+SR*8,2),np.float32); s.wet=np.zeros_like(s.dry); s.beats=beats
    def note(s,inst,midi,beat,dur,vel=.5,pan=0.,wet=.35,rel=.18,hum=.006):
        a=sample(inst,midi); L=min(len(a),int((dur*s.spb+rel)*SR)); x=a[:L].copy()
        r=min(L,int(rel*SR)); x[-r:]*=np.linspace(1,0,r)**1.5
        t=max(0,int((beat*s.spb+rng.normal(0,hum))*SR)); vel*=rng.uniform(.93,1.05)
        l,rr=np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)
        st=np.stack([x*l,x*rr],1)*vel; e=min(len(s.dry),t+L); s.dry[t:e]+=st[:e-t]; s.wet[t:e]+=st[:e-t]*wet
    def line(s,inst,mel,start,vel=.5,oct=0,pan=0.,wet=.35,leg=.97,rel=.18):
        b=start
        for n,d in mel:
            if n: s.note(inst,m(n)+12*oct,b,d*leg,vel*(1.1 if (b-start)%4<.01 else 1),pan,wet,rel)
            b+=d
        return b
    def perc(s,kind,beat,vel=.3,pan=0.):
        t0=int(beat*s.spb*SR); P={'bell':.35,'snare':.16,'cym':2.6,'hat':.05}[kind]; L=int(P*SR); t=np.arange(L)/SR; w=rng.normal(0,1,L)
        if kind=='bell':
            x=sum(np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t*rng.uniform(14,26)) for f in rng.uniform(5200,9800,14))*.12+w*np.exp(-t*60)*.1
        elif kind=='snare': x=w*np.exp(-t*28)*.6+np.sin(2*np.pi*190*t)*np.exp(-t*35)*.5
        elif kind=='hat': x=np.diff(w,prepend=0)*np.exp(-t*90)*.3
        else:
            x=sosfilt(butter(2,4000,'hp',fs=SR,output='sos'),w)*np.exp(-t*1.7)*np.minimum(1,t*400)*.35
        st=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*vel; e=min(len(s.dry),t0+L)
        s.dry[t0:e]+=st[:e-t0]; s.wet[t0:e]+=st[:e-t0]*.3
    def finish(s,name,gain=.86,rt=2.2):
        L=int(rt*1.3*SR); t=np.arange(L)/SR
        ir=rng.normal(0,1,(L,2))*np.exp(-t*6.9/rt)[:,None]; sos=butter(1,[180,5200],'bp',fs=SR,output='sos'); ir=sosfilt(sos,ir,axis=0); ir[:int(.018*SR)]=0; ir/=np.sqrt((ir**2).sum(0))
        y=s.dry+np.stack([fftconvolve(s.wet[:,c],ir[:,c])[:len(s.dry)] for c in (0,1)],1)*.9
        body=y[:s.n].copy(); tail=y[s.n:]; k=min(len(tail),s.n); body[:k]+=tail[:k]     # wrap the tail so the loop is seamless
        body/=np.sqrt((body**2).mean())*1.0/0.13; body=np.tanh(body*1.15)*gain
        p=f'{OUT}/{name}.mp3'
        subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a','112k',p],input=body.astype(np.float32).tobytes(),check=True)
        print(name,round(s.n/SR,1),'s',os.path.getsize(p)//1024,'KB',flush=True)
CH={'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10)}
def ch(c):
    r=c[0]+(c[1] if len(c)>1 and c[1] in '#b' else ''); q=c[len(r):]; return m(r+'2'),CH[q]
def voic(c,lo=55):
    r,q=ch(c); o=[]
    for i in q:
        p=r+i
        while p<lo: p+=12
        o.append(p)
    return sorted(o)
def P(t):
    o=[]
    for tok in t.replace('|',' ').split():
        n,d=tok.split(':') if ':' in tok else (tok,'1'); o.append((None if n=='r' else n,float(d)))
    return o
def want(n): return not only or n in only
def oompah(s,ch_,st,bpb,v=.3,bass='contrabass',up='pizzicato_strings',tuba=False):
    b=st
    for c in ch_:
        cs=c.split('/'); d=bpb/len(cs)
        for c1 in cs:
            r,_=ch(c1); vv=voic(c1,57)
            for k in range(int(d)):
                if k%2==0 and bpb==4 or bpb==3 and k==0:
                    s.note(bass,r if k%4==0 else r-5 if r>45 else r+7,b+k,.8,v*1.5,-.1,.25)
                    if tuba: s.note('tuba',r-12 if r>48 else r,b+k,.6,v,.1,.2)
                else:
                    for p in vv: s.note(up,p,b+k,.5,v*.75,-.35,.3)
            b+=d
def pads(s,ch_,st,bpb,inst='string_ensemble_1',v=.16,lo=55,wet=.5):
    b=st
    for c in ch_:
        cs=c.split('/'); d=bpb/len(cs)
        for c1 in cs:
            for i,p in enumerate(voic(c1,lo)): s.note(inst,p,b,d,v,-.4+.4*i,wet,.35)
            b+=d
def arps(s,ch_,st,bpb,inst='orchestral_harp',v=.25,lo=60,step=.5,pan=.4):
    b=st
    for c in ch_:
        cs=c.split('/'); d=bpb/len(cs)
        for c1 in cs:
            vv=voic(c1,lo); vv=vv+[p+12 for p in vv]; vv=vv+vv[-2:0:-1]
            for k in range(int(d/step)): s.note(inst,vv[k%len(vv)],b+k*step,step*2,v,pan,.5)
            b+=d
def bells(s,beats,st=0,div=2,v=.16):
    for k in range(int(beats*div)): s.perc('bell',st+k/div,v*(1 if k%div==0 else .55),.25)

if want('menu'):   # Original waltz: "Sugar Snow"
    ml=P('E5 G5 B5|A5:2 G5|F#5 A5 D6|B5:3|C6 B5 A5|G5:2 E5|F#5 G5 A5|D5:3|E5 G5 B5|A5:2 C6|B5 D6 F#6|G6:3|E6 D6 C6|B5:2 G5|A5 F#5 D5|G5:3')
    b2=P('C6:2 B5|A5:2 E5|A5:2 G5|F#5:3|B5:2 A5|G5:2 D5|E5 G5 F#5|D5:3|C6:2 D6|E6:2 C6|D6 B5 G5|B5:3|A5 B5 C6|B5:2 E5|A5:2 F#5|G5:3')
    c1='Em C D G Am Em D7 G C Am G Em C G D7 G'.split(); c2='C Am D D G Em Am D C C G Em Am Em D7 G'.split()
    s=Song(104,96)
    s.line('celesta',ml,0,.5,0,.15,.6); s.line('string_ensemble_1',b2,48,.28,-1,-.2,.5); s.line('flute',b2,48,.34,0,.2,.5)
    s.line('glockenspiel',[(n,d) for n,d in ml],0,.1,0,.4,.6)
    oompah(s,c1,0,3,.2); oompah(s,c2,48,3,.24); arps(s,c1,0,3,v=.2); arps(s,c2,48,3,v=.24); pads(s,c2,48,3,'choir_aahs',.1); pads(s,c1,0,3,v=.08)
    bells(s,96,0,1,.07); s.finish('menu')
if want('departure'):  # We Wish You a Merry Christmas
    a=P('G4 G4:.5 A4:.5 G4:.5 F#4:.5|E4 E4 E4|A4 A4:.5 B4:.5 A4:.5 G4:.5|F#4 D4 D4|B4 B4:.5 C5:.5 B4:.5 A4:.5|G4 E4 D4:.5 D4:.5|E4 A4 F#4|G4:2 D4')
    b=P('G4 G4 G4|F#4:2 F#4|G4 F#4 E4|D4:2 A4|B4 A4 G4|D5 D4 D4:.5 D4:.5|E4 A4 F#4|G4:2 D4')
    ca='G C A D B7 Em C/C/D G'.split(); cb='G D A D G D C/C/D G'.split()
    s=Song(150,144)
    for k,(st,i1,i2) in enumerate([(0,'clarinet','flute'),(48,'oboe','piccolo'),(96,'french_horn','violin')]):
        s.line(i1,a,st,.42,0,-.2); s.line(i2,a,st,.4,1,.2,leg=.8); s.line(i2,b,st+24,.42,1,.2,leg=.85); s.line('glockenspiel',a,st,.12*(k>0),1,.4,.6)
        oompah(s,ca+cb,st,3,.28+.04*k,'contrabass' if k<2 else 'cello')
        if k: s.line('bassoon',b,st+24,.3,-1,-.3); pads(s,ca+cb,st,3,v=.1*k)
        if k==2: s.line('trumpet',b,st+24,.26,0,.1); s.line('xylophone',a,st,.2,1,.5)
    bells(s,144,0,2,.13); s.finish('departure')
if want('forest'):  # Shchedryk / Carol of the Bells (Leontovych, 1916) - free arrangement
    s=Song(168,240); os1=P('Bb4 A4:.5 Bb4:.5 G4'); hi=P('D5 C5:.5 D5:.5 Bb4')
    bass=['G3','F3','Eb3','D3']
    cb=P('G5 G5:.5 F5:.5 Eb5|D5 D5:.5 C5:.5 Bb4|C5 C5:.5 D5:.5 C5|G4 G4:.5 A4:.5 Bb4|G5 G5:.5 F5:.5 Eb5|D5 D5:.5 C5:.5 Bb4|C5 D5:.5 C5:.5 Bb4|G4:3')
    for bar in range(80):
        t=bar*3; seg=bar//8; f=[.5,.6,.75,.9,1,.65,.75,.9,1.05,.7][seg]
        s.line('celesta' if seg in(0,5) else 'pizzicato_strings',os1,t,.42*f,0,.2)
        if seg not in(0,): s.line('violin' if seg%2 else 'string_ensemble_1',os1,t,.26*f,0,-.25,leg=.75)
        if seg in(2,3,4,7,8): s.line('string_ensemble_1',hi,t,.2*f,0,.3,leg=.8); s.line('glockenspiel',os1,t,.13,1,.4)
        if seg>0: s.note('cello',m(bass[bar%4]),t,2.9,.42*f,-.3,.4); s.note('contrabass',m(bass[bar%4])-12,t,2.7,.42*f,-.1,.3)
        if seg in(3,4,7,8): s.note('french_horn',m(bass[bar%4])+12,t,2.8,.26*f,.3,.5); s.note('choir_aahs',m(['D5','D5','C5','D5'][bar%4]),t,3,.16*f,0,.6)
        if seg in(4,8): s.note('timpani',m(['G2','F2','Eb2','D2'][bar%4]),t,1.5,.5,0,.4); s.note('tubular_bells',m(['G4','F4','Eb4','D4'][bar%4]),t,3,.24,.2,.6)
        if bar%8==0 and seg in(3,4,7,8): s.perc('cym',t,.3)
    for st in (12*3*2+0,): pass
    for seg in(4,8): s.line('trumpet',cb,seg*24,.3,0,.15); s.line('french_horn',cb,seg*24,.3,-1,-.2)
    s.line('flute',cb,6*24,.34,0,.2); s.line('choir_aahs',cb,6*24,.22,0,0,.6)
    bells(s,192,48,1,.1); s.finish('forest')
if want('alpine'):  # Jingle Bells (Pierpont, 1857)
    cho=P('B4 B4 B4:2|B4 B4 B4:2|B4 D5 G4:1.5 A4:.5|B4:4|C5 C5 C5:1.5 C5:.5|C5 B4 B4 B4:.5 B4:.5|B4 A4 A4 B4|A4:2 D5:2|B4 B4 B4:2|B4 B4 B4:2|B4 D5 G4:1.5 A4:.5|B4:4|C5 C5 C5:1.5 C5:.5|C5 B4 B4 B4:.5 B4:.5|D5 D5 C5 A4|G4:4')
    ver=P('D4 B4 A4 G4|D4:3 D4:.5 D4:.5|D4 B4 A4 G4|E4:4|E4 C5 B4 A4|F#4:4|D5 D5 C5 A4|B4:4|D4 B4 A4 G4|D4:4|D4 B4 A4 G4|E4:3 E4|E4 C5 B4 A4|D5 D5 D5 D5|E5 D5 C5 A4|G4:2 D5:2')
    cc='G G G G C G A D G G G G C G D7 G'.split(); cv='G G G C Am D D7 G G G G C Am D D7 G'.split()
    s=Song(208,256)
    run=[]
    for c in cc:
        v=voic(c,67); run+= [(p,.5) for p in (v+[v[0]+12]+v[::-1]+[v[0]+12])[:8]]
    for st,part,c,lead,lo in[(0,cho,cc,['trumpet','string_ensemble_1'],1),(64,ver,cv,['clarinet','violin'],0),(128,cho,cc,['trumpet','french_horn','violin'],2),(192,ver,cv,['trombone','trumpet','flute'],1)]:
        for i,l in enumerate(lead): s.line(l,part,st,.4,(-1 if l in('trombone','french_horn') else 0)+(1 if l in('flute','violin') else 0),[-.2,.25,.4][i],leg=.82)
        s.line('glockenspiel',part,st,.12,1,.4,.5); oompah(s,c,st,4,.32,tuba=lo>0); pads(s,c,st,4,'tremolo_strings',.13)
        if lo:
            b=st
            for p,d in run: s.note('string_ensemble_1' if lo==1 else 'piccolo',p+(12 if lo==2 else 0),b,d,.15 if lo==1 else .2,.35,.35); b+=d
            for k in range(16): s.note('timpani',ch(c[k])[0],st+k*4,1,.42,0,.3); s.note('timpani',ch(c[k])[0],st+k*4+2,1,.25,0,.3)
            s.perc('cym',st,.35); s.perc('cym',st+32,.28)
        for k in range(32): s.perc('snare',st+k*2+1,.16+.06*lo)
    bells(s,256,0,2,.2); s.finish('alpine')
if want('village'):  # Deck the Halls (trad.)
    a=P('C5:1.5 Bb4:.5 A4 G4|F4 G4 A4 F4|G4:.5 A4:.5 Bb4:.5 G4:.5 A4:1.5 G4:.5|F4 E4 F4:2'); b=P('G4:1.5 A4:.5 Bb4 G4|A4:1.5 Bb4:.5 C5 G4|A4:.5 B4:.5 C5 D5:.5 E5:.5 F5|E5 D5 C5:2'); c=P('C5:1.5 Bb4:.5 A4 G4|F4 G4 A4 F4|D5:.5 D5:.5 D5:.5 D5:.5 C5:1.5 Bb4:.5|A4 G4 F4:2')
    v=a+a+b+c; cv=('F F C/F C/F '*2+'C F F/C G/C F F Bb/F C/F').split()
    s=Song(168,192)
    for k,(l,o,l2,o2) in enumerate([('flute',1,'clarinet',0),('violin',1,'oboe',0),('trumpet',0,'string_ensemble_1',1)]):
        st=k*64; s.line(l,v,st,.42,o,.15,leg=.85); s.line(l2,v,st,.3,o2,-.25,leg=.9); s.line('glockenspiel',v,st,.13,1,.4,.6)
        oompah(s,cv,st,4,.3,tuba=k==2); pads(s,cv,st,4,'choir_aahs' if k==1 else 'string_ensemble_1',.12)
        if k: arps(s,cv,st,4,v=.2); 
        for q in range(16):
            s.note('tubular_bells',m('F4') if q%2==0 else m('C4'),st+q*4,3,.14+.05*k,.3,.6)
            if k==2: s.note('timpani',ch(cv[q].split('/')[0])[0],st+q*4,1,.4)
    bells(s,192,0,2,.17); s.finish('village')
if want('frozen'):  # Silent Night (Gruber, 1818)
    v=P('F4:1.5 G4:.5 F4|D4:3|F4:1.5 G4:.5 F4|D4:3|C5:2 C5|A4:3|Bb4:2 Bb4|F4:3|G4:2 G4|Bb4:1.5 A4:.5 G4|F4:1.5 G4:.5 F4|D4:3|G4:2 G4|Bb4:1.5 A4:.5 G4|F4:1.5 G4:.5 F4|D4:3|C5:2 C5|Eb5:1.5 C5:.5 A4|Bb4:3|D5:3|Bb4:1.5 F4:.5 D4|F4:1.5 Eb4:.5 C4|Bb3:3|Bb3:3')
    c='Bb Bb Bb Bb F F Bb Bb Eb Eb Bb Bb Eb Eb Bb Bb F F Bb Bb Bb F Bb Bb'.split()
    s=Song(84,144)
    s.line('celesta',v,0,.5,1,.1,.8); arps(s,c,0,3,v=.24); pads(s,c,0,3,'choir_aahs',.12,53,.8); s.line('glockenspiel',v,0,.08,1,.4,.8)
    s.line('violin',v,72,.3,1,.2,.7); s.line('french_horn',v,72,.3,0,-.25,.7); arps(s,c,72,3,v=.22); pads(s,c,72,3,'string_ensemble_1',.16,50,.7); pads(s,c,72,3,'choir_aahs',.12,58,.8)
    for k,x in enumerate(c+c): s.note('contrabass',ch(x)[0],k*3,2.9,.34,0,.4)
    s.finish('frozen',.8,3.4)
if want('finale'):  # Joy to the World (Handel/Mason, 1839)
    v=P('D5 C#5:.75 B4:.25|A4:1.5 G4:.5|F#4 E4|D4:1.5 A4:.5|B4:1.5 B4:.5|C#5:1.5 C#5:.5|D5:1.5 D5:.5|D5:.5 C#5:.5 B4:.5 A4:.5|A4:.75 G4:.25 F#4:.5 D5:.5|D5:.5 C#5:.5 B4:.5 A4:.5|A4:.75 G4:.25 F#4:.5 F#4:.5|F#4:.5 F#4:.5 F#4:.5 F#4:.25 G4:.25|A4:1.5 G4:.25 F#4:.25|E4:.5 E4:.5 E4:.5 E4:.25 F#4:.25|G4:1.5 F#4:.25 E4:.25|D4:.5 D5 B4:.5|A4:.75 G4:.25 F#4:.5 G4:.5|F#4 E4|D4:2|r:2')
    c='D D D/A D G A D D D D D D D A A D D D/A D D'.split()
    s=Song(92,120)
    for k,(ls) in enumerate([[('trumpet',0),('string_ensemble_1',1)],[('choir_aahs',0),('flute',1),('violin',1)],[('trumpet',0),('french_horn',-1),('string_ensemble_1',1),('choir_aahs',0),('piccolo',1)]]):
        st=k*40
        for i,(l,o) in enumerate(ls): s.line(l,v,st,.36,o,[-.15,.2,.35,0,.4][i],.5,.92)
        pads(s,c,st,2,'string_ensemble_1' if k!=1 else 'tremolo_strings',.16); pads(s,c,st,2,'french_horn',.1+.04*k,50)
        arps(s,c,st,2,v=.26,step=.25); s.line('glockenspiel',v,st,.14,1,.4,.6)
        for q,x in enumerate(c):
            r=ch(x.split('/')[0])[0]; s.note('contrabass',r,st+q*2,1.8,.42); s.note('timpani',r,st+q*2,1,.42 if k!=1 else .2)
            if q%4==0: s.note('tubular_bells',m('D4'),st+q*2,3,.3,.3,.7); s.perc('cym',st+q*2,.26 if k!=1 else .1)
    bells(s,120,0,4,.15); s.finish('finale',.88,2.8)
