"""Textures. Photographic: Poly Haven 'Immenstaedter Horn' clouds (CC0), ambientCG Ice002 (CC0). Everything else is generated here.
usage: make_textures.py <three.js checkout> <pmndrs/market-assets checkout>"""
import numpy as np,cv2,os,sys,subprocess
H=os.path.dirname(os.path.abspath(__file__)); O=H+'/../site/assets/tex/'; THREE,MARKET=sys.argv[1:3]; rng=np.random.default_rng(5)
jpg=lambda n,a,q=86: cv2.imwrite(O+n,np.clip(a,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,q]); webp=lambda n,a,q=88: cv2.imwrite(O+n,np.clip(a,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,q])
def fft(n,beta,lo=0,hi=1e9,ax=(1,1),seed=0):   # tileable 1/f noise
    r=np.random.default_rng(seed); fx=np.fft.fftfreq(n)[None]*n*ax[0]; fy=np.fft.fftfreq(n)[:,None]*n*ax[1]; f=np.hypot(fx,fy); f[0,0]=1
    a=np.where((f>=lo)&(f<=hi),f**-beta,0); a[0,0]=0; x=np.fft.ifft2(np.fft.fft2(r.normal(0,1,(n,n)))*a).real; return x/x.std()
def normal(h,s): gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; n=np.stack([np.ones_like(h),gy,-gx],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return n*127.5+127.5   # BGR = z,y,x
# snow: soft wind ripples + fine grain
h=fft(512,1.7,2,40,seed=1)*.55+fft(512,1.4,3,60,(1,3.2),seed=2)*.45+fft(512,.6,40,256,seed=3)*.10; jpg('snow_n.jpg',normal(h,1.9),90)
g=fft(512,1.0,2,200,seed=4); jpg('snow_c.jpg',232+g*7+h*4,88)
# packed trail with runner grooves and hoof scuffs (u across)
t=fft(512,1.5,3,90,seed=6)*.55+fft(512,1.3,3,60,(.5,1.6),seed=7)*.3; x=np.linspace(0,1,512,endpoint=False)[None]; gr=np.zeros((512,512))
for c in(.31,.69): gr-=2.6*np.exp(-((x-c)/.012)**2); gr+=1.1*np.exp(-((np.abs(x-c)-.024)/.010)**2)
jpg('trail_n.jpg',normal(t*.8+gr*1.5,1.5),90)
# fur: directional strands
f=fft(256,.55,6,128,(.12*8,1.0*8/8),seed=8); f=fft(256,.35,5,128,(1,9),seed=8)*.7+fft(256,.35,5,128,(1,4),seed=9)*.3; jpg('fur.jpg',128+f*38,90)
a=fft(256,2.4,1,9,seed=31); a=(a-a.min())/(a.max()-a.min()); a2=fft(256,.9,2,60,(1,1),seed=32); jpg('soft.jpg',np.dstack([np.clip(128+a2*40,0,255),a*255,np.roll(a,97,1)*255]),92)
# bark
b=fft(512,1.0,3,160,(1,.28*3),seed=10); b=np.abs(fft(512,1.1,3,90,(1,3.6),seed=11)); b=np.clip(b*.7,0,1.6)+.12*fft(512,.7,20,200,seed=12); jpg('bark_n.jpg',normal(b,3.2),86); c=np.clip(.35+.45*b,0,1.4)[...,None]*np.array([52,74,98]); jpg('bark.jpg',c+rng.normal(0,3,c.shape),84)
# polished wood
yy,xx=np.mgrid[0:512,0:512]/512.; w=fft(512,1.8,1,8,(.5,6),seed=13)*.022+fft(512,1.0,2,60,(.5,14),seed=14)*.008; ring=np.sin((yy*3+w*5)*2*np.pi)*.5+.5; ring=ring*.75+.25*(np.sin((yy*11+w*9)*2*np.pi)*.5+.5); fine=fft(512,.3,10,256,(1,26),seed=15)
c=(np.array([30,50,104])*(1-ring[...,None])+np.array([44,76,146])*ring[...,None])*(1+.035*fine[...,None]); jpg('wood.jpg',c,88)
# fir bough card with snow: 1024x512, stem runs left -> right
S=2; W,Hh=1024*S,512*S; A=np.zeros((Hh,W),np.uint8); C=np.zeros((Hh,W,3),np.float32); cy=Hh//2
def stroke(p,q,col,t,layer=C,al=A):
    p=tuple(int(v*8) for v in p); q=tuple(int(v*8) for v in q); cv2.line(layer,p,q,col,t,cv2.LINE_AA,3); cv2.line(al,p,q,255,t,cv2.LINE_AA,3)
twigs=[]
def twig(x,y,a,L,lvl):
    n=max(4,int(L/16)); bend=rng.uniform(-.25,.25); px,py=x,y; pts=[(x,y,a)]
    for i in range(n): a2=a+bend*i/n; px+=np.cos(a2)*L/n; py+=np.sin(a2)*L/n; pts.append((px,py,a2))
    twigs.append((pts,lvl)); return pts
main=twig(0,cy,0,W*.93,0)
for i,(x,y,a) in enumerate(main[2:-1]):
    f=(i+2)/len(main)
    if i%5<4:
        for s in(-1,1):
            if rng.random()<.55:
                L=(1-f)**.72*Hh*.62*rng.uniform(.75,1.08)+26; p=twig(x,y,a+s*rng.uniform(.62,.86),L,1)
                for j,(x2,y2,a3) in enumerate(p[2:-1]):
                    if L>150 and rng.random()<.34: twig(x2,y2,a3+rng.choice([-1,1])*rng.uniform(.5,.8),L*.3*rng.uniform(.6,1.1),2)
for pts,l in twigs:
    for (x,y,a),(x2,y2,_) in zip(pts,pts[1:]): stroke((x,y),(x2,y2),(38,56,74),max(2,(7-3*l)*S//2))
for pts,l in twigs:
    for (x,y,a),(x2,y2,_) in zip(pts,pts[1:]):
        for k in range(9):
            t=rng.random(); X=x+(x2-x)*t; Y=y+(y2-y)*t; s=rng.choice([-1,1]); an=a+s*rng.uniform(.45,1.05); L=rng.uniform(20,38)*S*.62; g=rng.uniform(.65,1.25)
            stroke((X,Y),(X+np.cos(an)*L,Y+np.sin(an)*L),(40*g,66*g,44*g),max(1,int(1.25*S)))
SN=np.zeros((Hh,W),np.uint8)
for pts,l in twigs:
    for (x,y,a),(x2,y2,_) in zip(pts,pts[1:]):
        if rng.random()<.50: r=rng.uniform(3.2,8.2)*S*(1.2-.16*l); cv2.ellipse(SN,(int((x+x2)/2+rng.normal(0,3)),int((y+y2)/2+rng.normal(0,3))),(int(r*1.7),int(r)),np.degrees(a),0,360,255,-1,cv2.LINE_AA)
sn=cv2.GaussianBlur(SN,(0,0),1.5*S).astype(np.float32)/255; nz=cv2.resize(fft(512,.9,6,200,seed=16).astype(np.float32),(W,Hh)); m=np.clip((sn+nz*.09-.42)/.2,0,1)
hgt=cv2.GaussianBlur(SN,(0,0),6*S).astype(np.float32)/255; sh=np.clip(1+(np.roll(hgt,-5,0)-np.roll(hgt,5,0))*-1.4,.72,1.08)
C=C*(1-m[...,None])+m[...,None]*np.stack([246*sh,238*sh,232*sh],-1); al=np.maximum(A.astype(np.float32),m*255)
a3=al/255; blur=cv2.GaussianBlur(C*a3[...,None],(0,0),9*S)/(cv2.GaussianBlur(a3,(0,0),9*S)[...,None]+1e-3); C=np.where(a3[...,None]>.02,C,blur)
webp('fir.webp',cv2.resize(np.dstack([C,al]),(1024,512),interpolation=cv2.INTER_AREA),90)
# photographic clouds (R = coverage, G = brightness)
im=cv2.imread(MARKET+'/files/hdris/immenstadter/immenstadter_horn_1k.hdr',cv2.IMREAD_UNCHANGED)[:250]; b,gc,r=[im[...,i] for i in range(3)]; lum=im.mean(-1)
cov=np.clip(1.32-1.05*(b-r)/(b+1e-4)*1.9,0,1); L=np.clip((lum/(lum+.75))*1.25,0,1); land=(lum<.16)|((gc>b*1.02)&(np.arange(250)[:,None]>150)); land=cv2.dilate(land.astype(np.uint8),np.ones((7,7)))
lay=cv2.inpaint((np.dstack([L*0,L,cov])*255).astype(np.uint8),land,5,cv2.INPAINT_TELEA); lay=cv2.resize(lay,(2048,512),interpolation=cv2.INTER_CUBIC).astype(np.float32); gn=cv2.resize(np.tile(fft(512,1.1,8,200,seed=17),(1,4)).astype(np.float32),(2048,512)); lay[...,2]+=gn*7*(lay[...,2]/255); lay[...,1]+=gn*4; jpg('clouds.jpg',lay,88)
# ice (ambientCG photo)
i=cv2.imread(THREE+'/examples/textures/ambientcg/Ice002_1K-JPG_Color.jpg'); i=i.astype(np.float32); g=i.mean(-1,keepdims=True); jpg('ice.jpg',g*np.array([1.22,1.08,.90])*.85+i*.15,84); jpg('ice_n.jpg',cv2.resize(cv2.imread(THREE+'/examples/textures/ambientcg/Ice002_1K-JPG_NormalGL.jpg'),(512,512)),86)
# mountains: polar unwrap of an eroded height field
n=1400; subprocess.run(['gcc','-O3','-march=native','-ffast-math',H+'/erode.c','-o','/tmp/erode','-lm'],check=True); subprocess.run(['/tmp/erode','/tmp/h.f32',str(n),'1100000'],check=True)
h=np.fromfile('/tmp/h.f32',np.float32).reshape(n,n); h=np.maximum(cv2.GaussianBlur(h,(0,0),.7),0); h=h/np.percentile(h,99.9); world=5600; px=world/n; hm=h*820
gy,gx=np.gradient(hm,px); ao=np.clip(1-(cv2.GaussianBlur(hm,(0,0),7)-hm)/60,.45,1.1)
TW,TH=4096,768; th=(np.arange(TW)+.5)/TW*2*np.pi; rad=760+(np.arange(TH)/(TH-1))**1.15*1960; X=(n/2+np.outer(rad,np.sin(th))/px).astype(np.float32); Y=(n/2-np.outer(rad,np.cos(th))/px).astype(np.float32); sm=lambda a: cv2.remap(a.astype(np.float32),X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
GX,GY,AO=sm(gx),sm(gy),sm(ao); N=np.stack([-GX,np.ones_like(GX),-GY],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
jpg('mtn.jpg',cv2.resize(np.dstack([AO*200,N[...,2]*127.5+127.5,N[...,0]*127.5+127.5]),(4096,768)),88)   # R=nx G=nz B=ao
GW,GH=720,56; th=np.arange(GW)/GW*2*np.pi; rad=760+(np.arange(GH)/(GH-1))**1.15*1960; X=(n/2+np.outer(rad,np.sin(th))/px).astype(np.float32); Y=(n/2-np.outer(rad,np.cos(th))/px).astype(np.float32); G=cv2.remap(hm.astype(np.float32),X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); np.clip(G*50,0,65535).astype(np.uint16).tofile(O+'mtn.bin')
print('peak elevation deg',np.degrees(np.arctan((G/rad[:,None]).max(0)))[::60].round(1))
