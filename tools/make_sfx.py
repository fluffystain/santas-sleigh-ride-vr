"""Original synthesised sound effects."""
import numpy as np,subprocess,os
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../site/assets/audio/sfx'); R=np.random.default_rng(11)
bp=lambda x,a,b,o=2: sosfilt(butter(o,[a,b],'bp',fs=SR,output='sos'),x); lp=lambda x,f,o=2: sosfilt(butter(o,f,'lp',fs=SR,output='sos'),x); hp=lambda x,f,o=2: sosfilt(butter(o,f,'hp',fs=SR,output='sos'),x)
T=lambda d: np.arange(int(d*SR))/SR; W=lambda n: R.normal(0,1,n)
def rev(x,d=.5,a=.25):
    n=int(d*SR); ir=W(n)*np.exp(-np.arange(n)/SR*6/d); ir=bp(ir,250,6000); ir/=np.sqrt((ir**2).sum()); y=np.concatenate([x,np.zeros(n)]); return y+a*fftconvolve(y,ir)[:len(y)]
def loop(x,f=.4):
    n=int(f*SR); k=np.linspace(0,1,n); y=x[:-n].copy(); y[:n]=y[:n]*np.sqrt(k)+x[-n:]*np.sqrt(1-k); return y
def save(name,x,pk=.8,br='72k'):
    x=x/np.abs(x).max()*pk; subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','libmp3lame','-b:a',br,f'{OUT}/{name}.mp3'],input=x.astype(np.float32).tobytes(),check=True)
def tone(f,t,d): return np.sin(2*np.pi*f*t)*np.exp(-t*d)
def add(b,x,at): i=int(at*SR); e=min(len(b),i+len(x)); b[i:e]+=x[:e-i]
def jingle(v=1):
    t=T(.32); return v*(sum(np.sin(2*np.pi*f*t+R.uniform(0,6))*np.exp(-t*R.uniform(13,28)) for f in R.uniform(4300,9800,16))*.1+W(len(t))*np.exp(-t*70)*.12)
# loops
b=np.zeros(int(4.4*SR))
for k in range(16): add(b,jingle(1 if k%2==0 else .6),k*.25+R.uniform(0,.012)); add(b,jingle(.35),k*.25+.09+R.uniform(0,.02))
save('bells_loop',b[:int(4*SR)],.55)
g=np.zeros(int(4.3*SR))
def hoof(v):
    t=T(.14); return v*(np.sin(2*np.pi*(95*t-60*t*t))*np.exp(-t*38)*.9+bp(W(len(t)),500,2600)*np.exp(-t*45)*.9)
for k in range(8):
    for a,v in((0,.9),(.07,.6),(.19,1),(.25,.7),(.33,.45)): add(g,hoof(v*R.uniform(.7,1)),k*.5+a+R.uniform(0,.02))
save('hooves_loop',g[:int(4*SR)],.7)
n=int(6*SR); x=W(n); lfo=.6+.4*np.interp(np.arange(n),np.linspace(0,n,14),R.uniform(0,1,14)); save('wind_loop',loop(bp(x,180,900,1)*lfo+.3*bp(W(n),900,2600,1)*lfo**2,1),.5)
n=int(4*SR); gr=np.zeros(n)
for i in R.integers(0,n-900,2600): m=R.integers(60,500); gr[i:i+m]+=W(m)*np.exp(-np.arange(m)/m*5)*R.uniform(.1,1)**2
save('snow_loop',loop(bp(gr,900,7000,1)+.35*lp(W(n),700),.5),.6)
n=int(4*SR); save('ice_loop',loop(bp(W(n),2200,5200,2)*(.7+.3*np.sin(np.arange(n)/SR*9))+.5*bp(W(n),300,600),.5),.5)
v=np.zeros(int(8*SR))   # village murmur: formant babble + distant chimes
for i in range(46):
    d=R.uniform(.12,.3); t=T(d); f=R.uniform(150,340); s=np.sign(np.sin(2*np.pi*f*t))*np.hanning(len(t)); add(v,bp(s,R.uniform(350,700),R.uniform(900,2100),1)*R.uniform(.1,.4),R.uniform(0,7.6))
for i in range(7): t=T(1.4); add(v,tone(R.choice([1046,1318,1568,2093]),t,3)*.12,R.uniform(0,6.4))
save('village_loop',loop(rev(v,.9,.8)[:int(8*SR)],.8),.5)
# one shots
def clap(v=1):
    x=np.zeros(int(.2*SR))
    for a,q in((0,1),(.006,.7),(.013,.9)): t=T(.11); add(x,bp(W(len(t)),900,4200,1)*np.exp(-t*60)*q+tone(240,t,60)*.5,a)
    return x*v
t=T(1.1); s=np.zeros(len(t)); add(s,clap(1.4),0)
for i,f in enumerate((1568,1976,2349,3136)): add(s,tone(f,T(.7),7)*.22,.05+i*.055)
save('highfive',rev(s,.4,.2))
s=np.zeros(int(1.6*SR))
for i,f in enumerate((1047,1319,1568,2093,2637,3136)): add(s,(tone(f,T(1),4)+.4*tone(f*2.76,T(1),9))*.3,i*.07)
save('present',rev(s,.7,.35),.7)
s=np.zeros(int(2.2*SR))
for i,f in enumerate((784,988,1175,1568,1976,2349,3136)): add(s,(tone(f,T(1.4),3)+.3*tone(f*2,T(1.4),5))*.28,i*.09)
for i in range(26): add(s,tone(R.uniform(2500,6500),T(.4),14)*.08,.3+R.uniform(0,1.4))
save('bonus',rev(s,.9,.4),.75)
s=np.zeros(int(.7*SR))
for i,f in enumerate((880,1319)): add(s,(tone(f,T(.6),7)+.3*tone(f*3,T(.6),16))*.4,i*.09)
save('good',rev(s,.4,.25),.6)
t=T(.7); save('whoosh',bp(W(len(t)),300,2400,1)*np.exp(-((t-.3)/.13)**2),.6)
x=np.zeros(int(1.1*SR))   # comic snowy poof
t=T(.8); add(x,lp(W(len(t)),1400,1)*np.exp(-t*7)*np.minimum(1,t*60),0); t=T(.35); add(x,np.sin(2*np.pi*(150*t-130*t*t))*np.exp(-t*9)*.9,0)
t=T(.55); add(x,np.sin(2*np.pi*(260*t+70*np.sin(2*np.pi*11*t)/11))*np.exp(-t*5)*.35,.16); 
for i in range(5): add(x,jingle(.7),.04+i*.07)
save('poof',rev(x,.4,.2),.7)
x=np.zeros(int(1.2*SR))   # branch crack and rustle
for i in range(9): m=R.uniform(0,.22); t=T(.05); add(x,bp(W(len(t)),700,5000,1)*np.exp(-t*110)*R.uniform(.4,1),m)
t=T(.9); add(x,bp(W(len(t)),1500,7000,1)*np.exp(-((t-.35)/.2)**2)*.35,.1); save('crack',rev(x,.5,.25),.6)
t=T(.25); save('brush',bp(W(len(t)),900,6000,1)*np.hanning(len(t)),.5)
t=T(.12); save('click',tone(1320,t,45)+.5*tone(1980,t,60),.4)
s=np.zeros(int(3.4*SR))
for a,c in((0,(523,659,784)),(.18,(523,659,784)),(.36,(523,659,784)),(.54,(698,880,1047)),(.95,(784,988,1175)),(1.35,(1047,1319,1568))):
    t=T(1.6 if a>1 else .32)
    for f in c: add(s,sum(np.sin(2*np.pi*f*h*t)/h**1.25 for h in range(1,9))*np.minimum(1,t*60)*np.exp(-t*(1.6 if a>1 else 5))*.12,a)
save('fanfare',rev(s,1,.4),.7)
s=np.zeros(int(1.4*SR))
for i,f in enumerate((392,370,349,330)): t=T(.5 if i==3 else .2); add(s,sum(np.sin(2*np.pi*f*h*t+1.5*np.sin(2*np.pi*5.5*t)*(i==3))/h**1.6 for h in range(1,6))*np.hanning(len(t))*.4,i*.21)
save('womp',rev(s,.4,.2),.5)
x=np.zeros(int(1.8*SR))   # elf cheer crowd
for i in range(16):
    d=R.uniform(.5,1.1); t=T(d); f=R.uniform(420,760)*(1+.25*np.sin(np.pi*t/d)); s=sum(np.sin(2*np.pi*np.cumsum(f*h)/SR)/h for h in range(1,7)); add(x,bp(s,700,2600,1)*np.hanning(len(t))*.2,R.uniform(0,.6))
save('cheer',rev(x+.04*bp(W(len(x)),1000,5000)*np.hanning(len(x)),.7,.4),.6)
print(sorted(os.listdir(OUT)))
