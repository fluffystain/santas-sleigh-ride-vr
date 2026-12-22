"""Santa and elf voices: CMU Flite speech synthesis (via ffmpeg) + original processing and a synthesised belly laugh.
To replace a line with a real recording just overwrite site/assets/audio/voice/<id>.mp3 (see README)."""
import json,subprocess,sys,os,numpy as np
from scipy.signal import lfilter,fftconvolve
from concurrent.futures import ThreadPoolExecutor
here=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(here,'../site/assets/audio/voice'); SR=32000; TMP='/tmp/vox'; os.makedirs(TMP,exist_ok=True)
L=json.load(open(here+'/lines.json')); only=sys.argv[1:]
def laugh(n,seed=1):
    rng=np.random.default_rng(seed); out=[np.zeros(int(.03*SR))]
    for i in range(n):
        d=.27 if i<n-1 else .42; N=int(d*SR); t=np.arange(N)/SR
        f0=(128-7*i)*(1.14-.30*t/d)+rng.normal(0,1.2)+2*np.sin(2*np.pi*6*t); ph=np.cumsum(f0/SR)+rng.uniform()
        fr=ph%1; g=np.where(fr<.6,.5*(1-np.cos(np.pi*fr/.6)),np.where(fr<.75,np.cos(np.pi*(fr-.6)/.3),0)); g=np.diff(g,prepend=0)
        g=g/np.abs(g).max(); asp=rng.normal(0,1,N)
        env=np.clip((t-.045)/.05,0,1)*np.clip((d-t)/.13,0,1)**1.3; h=np.exp(-((t-.03)/.03)**2)
        src=g*env+asp*(.10*h+.018*env)
        y=0
        for F,B,A in((470,75,1),(840,95,.75),(2350,150,.16),(3150,190,.10),(3900,260,.05)):
            r=np.exp(-np.pi*B/SR); th=2*np.pi*F/SR; y=y+A*lfilter([1-r],[1,-2*r*np.cos(th),r*r],src)
        out+= [y/np.abs(y).max()*(1-.07*i),np.zeros(int((.045+.01*i)*SR))]
    return np.concatenate(out)
def rd(p): return np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-i',p,'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32)
def trim(a,th=.012):
    i=np.where(np.abs(a)>th*np.abs(a).max())[0]; return a[max(0,i[0]-300):i[-1]+1500]
def one(j):
    who,k,v=j; txt=v[0]; fx=v[1] if len(v)>1 else ''
    if fx.startswith('laughonly'): a=laugh(5 if fx.endswith('2') else 3)
    else:
        say=txt
        if fx=='laugh':
            for h in('Ho ho ho! ',' Ho ho ho!'): say=say.replace(h,' ')
        say=say.replace('Decembrrr','Decemm burr').replace("'","\u2019").replace(':',' ').strip(); say=say.replace('Rudolph','Roodolf').replace('sleighing','slaying').replace('sleigh','slay')
        open(f'{TMP}/{k}.txt','w').write(say.replace('\u2019',"'"))
        vo,flt=('awb','rubberband=pitch=0.84:formant=shifted:tempo=1.04') if who=='santa' else ('slt','rubberband=pitch=1.42:formant=shifted:tempo=1.05')
        subprocess.run(['ffmpeg','-nostdin','-y','-loglevel','error','-f','lavfi','-i',f'flite=textfile={TMP}/{k}.txt:voice={vo}','-af',flt,f'{TMP}/{k}.wav'],check=True)
        a=trim(rd(f'{TMP}/{k}.wav')); a=a/np.abs(a).max()
        if fx=='laugh':
            lg=laugh(3)*.85; gap=np.zeros(int(.12*SR)); at_start=txt.startswith('Ho'); a=np.concatenate([lg,gap,a] if at_start or k in('ok1','t_welcome','fin') else [a,gap,laugh(4)*.85])
    rng=np.random.default_rng(3); n=int(.22*SR); ir=rng.normal(0,1,n)*np.exp(-np.arange(n)/SR*26); ir[:int(.006*SR)]=0; ir/=np.sqrt((ir**2).sum())
    a=np.concatenate([a,np.zeros(int(.12*SR))]); a=a+.10*fftconvolve(a,ir)[:len(a)]
    p=f'{OUT}/{k}.mp3'; eq='bass=g=5:f=170,equalizer=f=2800:t=q:w=1:g=3,treble=g=2:f=6000,' if who=='santa' else 'highpass=f=220,treble=g=3:f=5000,'
    subprocess.run(['ffmpeg','-nostdin','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',eq+'acompressor=threshold=-20dB:ratio=3:makeup=3,loudnorm=I=-16:TP=-1.5,aresample=32000','-c:a','libmp3lame','-b:a','56k',p],input=(a/np.abs(a).max()*.8).astype(np.float32).tobytes(),check=True)
    return k,len(a)/SR
J=[(w,k,v) for w in L for k,v in L[w].items() if not only or k in only]
with ThreadPoolExecutor(3) as ex: R=dict(ex.map(one,J))
if not only:
    json.dump({w:{k:{'t':v[0],'d':round(R[k],2)} for k,v in L[w].items()} for w in L},open(OUT+'/lines.json','w'),ensure_ascii=False,indent=0)
print(len(R),'lines',round(sum(R.values())),'s'); print({k:round(v,1) for k,v in R.items()})
