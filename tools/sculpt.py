"""Original characters sculpted as signed-distance fields, meshed with marching cubes and exported as rigged GLB.
Run: python3 tools/sculpt.py [name ...]   Output: site/assets/mesh/*.glb"""
import numpy as np,json,struct,os,sys
from skimage.measure import marching_cubes
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../site/assets/mesh')
V=lambda *a: np.array(a,float)
def lin(c): c=np.array(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
class Prim:
    def __init__(s,f,col,bone,k=.03,ck=.01,disp=None,sub=False,mask=0): s.f,s.col,s.bone,s.k,s.ck,s.disp,s.sub,s.mask=f,lin(col),bone,k,ck,disp,sub,mask
    def d(s,P): return s.f(P)+(s.disp(P) if s.disp else 0)
def ell(c,r):
    c,r=V(*c),V(*r)
    def f(P): q=(P-c)/r; k0=np.sqrt((q*q).sum(-1))+1e-9; k1=np.sqrt(((q/r)**2).sum(-1))+1e-9; return k0*(k0-1)/k1
    return f
def cone(a,b,ra,rb):
    a,b=V(*a),V(*b); ab=b-a; L=ab@ab
    def f(P): h=np.clip(((P-a)@ab)/L,0,1); return np.linalg.norm(P-a-h[...,None]*ab,axis=-1)-(ra+(rb-ra)*h)
    return f
def torus(c,ax,R,r,sq=(1,1,1)):
    c,ax,sq=V(*c),V(*ax)/np.linalg.norm(ax),V(*sq)
    def f(P): q=(P-c)/sq; h=q@ax; rad=np.linalg.norm(q-h[...,None]*ax,axis=-1); return (np.sqrt((rad-R)**2+h**2)-r)*min(sq)
    return f
def box(c,b,r):
    c,b=V(*c),V(*b)-r
    def f(P): q=np.abs(P-c)-b; return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
    return f
def smin(a,b,k):
    if k<=0: return np.minimum(a,b)
    h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def sdf(pr,P):
    d=np.full(P.shape[:-1],9.)
    for p in pr:
        e=p.d(P)
        d=-smin(-d,e,p.k) if p.sub else smin(d,e,p.k)
    return d
def fuzz(a,f):   # fluffy fur-trim bumps
    return lambda P: a*(np.sin(P[...,0]*f+3*np.sin(P[...,1]*f*.31))*np.sin(P[...,1]*f*1.1+2*np.sin(P[...,2]*f*.37))*np.sin(P[...,2]*f*.9+1))
def strands(a,f,cx=0,cz=0):  # combed-hair grooves running downwards
    return lambda P: a*np.sin(np.arctan2(P[...,0]-cx,-(P[...,2]-cz))*f+2.2*np.sin(P[...,1]*23)+P[...,1]*9)+a*.5*np.sin(np.arctan2(P[...,0]-cx,-(P[...,2]-cz))*f*2.3+P[...,1]*31)
def folds(a,f): return lambda P: a*np.sin((P[...,1]*1.+P[...,0]*.35+.5*np.sin(P[...,2]*7))*f)
def mesh(pr,lo,hi,vox,bones,ks=.05,ao=1.):
    lo,hi=V(*lo),V(*hi); n=np.ceil((hi-lo)/vox).astype(int)+1
    ax=[lo[i]+np.arange(n[i])*vox for i in range(3)]; D=np.empty(n,np.float32)
    for i in range(0,n[0],24): D[i:i+24]=sdf(pr,np.stack(np.meshgrid(ax[0][i:i+24],ax[1],ax[2],indexing='ij'),-1))
    v,f,_,_=marching_cubes(D,0); v=lo+v*vox; f=f[:,::-1]
    # drop slivers produced by marching cubes
    g=lambda P: np.stack([sdf(pr,P+e)-sdf(pr,P-e) for e in np.eye(3)*vox*.35],-1)
    for _ in range(2):   # project on to the true surface
        N=g(v); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9; v=v-N*np.clip(sdf(pr,v),-vox,vox)[:,None]*.9
    N=g(v); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    key=np.round(v/(vox*.28)).astype(int); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel()
    v,N=v[ix],N[ix]; f=inv[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); s=(fn*N[f[:,0]]).sum(1)
    if np.median(s)<0: f=f[:,::-1]
    vis=[p for p in pr if not p.sub]; dd=np.stack([p.d(v) for p in vis],1); m=dd.min(1,keepdims=True)
    cw=np.exp(-(dd-m)/np.array([p.ck for p in vis])); cw/=cw.sum(1,keepdims=True); C=cw@np.stack([p.col for p in vis]); M=cw@np.array([p.mask for p in vis],float)
    A=np.ones(len(v))
    for h,w in((.02,.25),(.06,.35),(.14,.35)): A-=ao*w*np.clip((h-sdf(pr,v+N*h))/h,0,1)
    C=C*np.clip(A,.18,1)[:,None]
    names=[b[0] for b in bones]; W=np.zeros((len(v),len(bones))); sw=np.exp(-(dd-m)/ks)
    for i,p in enumerate(vis): W[:,names.index(p.bone)]+=sw[:,i]
    return dict(v=v,n=N,c=C,m=M,w=W,f=f)
def tube(pts,rad,col,bone,bones,seg=6):
    pts=np.array(pts,float); T=np.gradient(pts,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); v=[];n=[]
    for p,t,r in zip(pts,T,rad):
        a=np.cross(t,[.3,.2,1.]); a/=np.linalg.norm(a); b=np.cross(t,a)
        for k in range(seg): q=np.cos(k*2*np.pi/seg)*a+np.sin(k*2*np.pi/seg)*b; v.append(p+q*r); n.append(q)
    f=[]
    for i in range(len(pts)-1):
        for k in range(seg): a,b=i*seg+k,i*seg+(k+1)%seg; f+=[[a,a+seg,b],[b,a+seg,b+seg]]
    v,n,f=np.array(v),np.array(n),np.array(f); s=(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])*n[f[:,0]]).sum(1)
    if np.median(s)<0: f=f[:,::-1]
    W=np.zeros((len(v),len(bones))); W[:,[b[0] for b in bones].index(bone)]=1; c=np.tile(lin(col),(len(v),1))*(.75+.25*np.repeat(np.linspace(0,1,len(pts)),seg))[:,None]
    return dict(v=v,n=n,c=c,m=np.zeros(len(v)),w=W,f=f)
def join(ms):
    o={k:np.concatenate([m[k] for m in ms]) for k in 'vncmw'}; off=0; F=[]
    for m in ms: F.append(m['f']+off); off+=len(m['v'])
    o['f']=np.concatenate(F); return o
def save(name,M,bones):
    v=M['v'].astype(np.float32); n=np.c_[np.round(M['n']*127),np.zeros(len(v))].astype(np.int8); c=np.c_[np.clip(M['c'],0,1)**1*255,M['m']*255].round().astype(np.uint8)
    W=M['w'].copy(); J=np.argsort(-W,1)[:,:4] if W.shape[1]>=4 else np.tile(np.arange(4)%W.shape[1],(len(v),1)); w=np.take_along_axis(W,J,1)
    if W.shape[1]<4: w[:,W.shape[1]:]=0
    w/=w.sum(1,keepdims=True); w=np.floor(w*255); w[:,0]+=255-w.sum(1); names=[b[0] for b in bones]; H=[V(*b[2]) for b in bones]
    ibm=np.stack([np.array([[1,0,0,0],[0,1,0,0],[0,0,1,0],[*-h,1]],np.float32) for h in H])
    idx=M['f'].astype(np.uint16 if len(v)<65535 else np.uint32); buf=b''; bv=[]; ac=[]
    def put(a,ct,ty,norm=False,tgt=34962,mm=False):
        nonlocal buf
        buf+=b'\0'*(-len(buf)%4); st=a.itemsize*(a.shape[1] if a.ndim>1 else 1); bv.append({'buffer':0,'byteOffset':len(buf),'byteLength':a.nbytes,**({'target':tgt} if tgt else {}),**({'byteStride':st} if tgt==34962 else {})}); buf+=a.tobytes()
        x={'bufferView':len(bv)-1,'componentType':ct,'count':len(a),'type':ty}; 
        if norm: x['normalized']=True
        if mm: x['min'],x['max']=a.min(0).tolist(),a.max(0).tolist()
        ac.append(x); return len(ac)-1
    A={'POSITION':put(v,5126,'VEC3',mm=True)}
    A['NORMAL']=put(n[:,:4].copy(),5120,'VEC3',True); A['COLOR_0']=put(c,5121,'VEC4',True); A['JOINTS_0']=put(J.astype(np.uint8),5121,'VEC4'); A['WEIGHTS_0']=put(w.astype(np.uint8),5121,'VEC4',True)
    ii=put(idx.ravel(),5123 if idx.dtype==np.uint16 else 5125,'SCALAR',tgt=34963); ib=put(ibm.reshape(-1,16),5126,'MAT4',tgt=None)
    nodes=[]
    for i,(nm,par,h) in enumerate(bones): p=H[names.index(par)] if par else V(0,0,0); nodes.append({'name':nm,'translation':(H[i]-p).tolist(),**({'children':[j for j,b in enumerate(bones) if b[1]==nm]} if any(b[1]==nm for b in bones) else {})})
    nodes.append({'name':name,'mesh':0,'skin':0})
    J_={'asset':{'version':'2.0','generator':'santas-sleigh-ride sculpt.py'},'extensionsUsed':['KHR_mesh_quantization'],'extensionsRequired':['KHR_mesh_quantization'],'scene':0,'scenes':[{'nodes':[0,len(bones)]}],'nodes':nodes,
        'meshes':[{'primitives':[{'attributes':A,'indices':ii,'material':0}]}],'materials':[{'name':name,'pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.85}}],
        'skins':[{'joints':list(range(len(bones))),'inverseBindMatrices':ib,'skeleton':0}],'bufferViews':bv,'accessors':ac,'buffers':[{'byteLength':len(buf)+(-len(buf)%4)}]}
    buf+=b'\0'*(-len(buf)%4); js=json.dumps(J_,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
    open(f'{OUT}/{name}.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(buf),0x004E4942)+buf)
    print(name,len(v),'verts',len(M['f']),'tris',(28+len(js)+len(buf))//1024,'KB',flush=True)
def sides(fn): return fn(1,'R')+fn(-1,'L')
# ---------------------------------------------------------------- reindeer
def reindeer():
    BR=(.40,.27,.18); DK=(.24,.16,.11); CR=(.86,.80,.70); WH=(.93,.90,.85); HF=(.09,.07,.06)
    B=[('body',None,(0,.95,0)),('neck','body',(0,1.02,-.55)),('head','neck',(0,1.40,-.90)),('jaw','head',(0,1.38,-1.0)),('tail','body',(0,1.05,.72))]
    for s,x in(('L',-1),('R',1)):
        B+=[('F1'+s,'body',(.15*x,.90,-.44)),('F2'+s,'F1'+s,(.145*x,.50,-.46)),('F3'+s,'F2'+s,(.145*x,.15,-.45)),('H1'+s,'body',(.15*x,.92,.46)),('H2'+s,'H1'+s,(.16*x,.60,.36)),('H3'+s,'H2'+s,(.15*x,.46,.60)),('ear'+s,'head',(.085*x,1.53,-.95))]
    P=Prim; p=[P(ell((0,.93,-.34),(.225,.285,.34)),BR,'body',0,.04),P(ell((0,.91,.06),(.235,.25,.48)),BR,'body',.12,.04),P(ell((0,.98,.44),(.205,.235,.29)),BR,'body',.12,.04),P(ell((0,1.10,-.40),(.12,.13,.24)),BR,'body',.12,.04),
       P(ell((0,.75,.02),(.17,.10,.42)),CR,'body',.06,.05),P(ell((0,.98,.68),(.10,.15,.07)),WH,'body',.06,.03),
       P(cone((0,1.02,-.52),(0,1.22,-.76),.185,.135),BR,'neck',.12,.05),P(cone((0,1.22,-.76),(0,1.43,-.92),.125,.095),CR,'neck',.08,.05),
       P(cone((0,.90,-.66),(0,1.18,-.86),.115,.075),WH,'neck',.10,.05,strands(.007,26,0,-.6)),
       P(ell((0,1.465,-.985),(.088,.092,.115)),BR,'head',.05,.03),P(cone((0,1.44,-1.03),(0,1.345,-1.27),.074,.052),BR,'head',.05,.03),P(ell((0,1.335,-1.295),(.054,.047,.045)),(.62,.52,.44),'head',.03,.015),
       P(ell((0,1.352,-1.325),(.036,.026,.022)),(.10,.07,.07),'head',.012,.006),P(cone((0,1.36,-1.06),(0,1.295,-1.25),.040,.030),CR,'jaw',.02,.02),
       P(cone((0,1.05,.70),(0,.93,.80),.05,.022),WH,'tail',.05,.03)]
    p+=sides(lambda x,s:[P(cone((.10*x,.98,-.42),(.145*x,.72,-.42),.125,.085),BR,'F1'+s,.09,.04),P(cone((.145*x,.72,-.42),(.145*x,.50,-.46),.075,.048),BR,'F1'+s,.05,.04),P(cone((.145*x,.50,-.465),(.145*x,.16,-.45),.045,.031),DK,'F2'+s,.03,.03),P(ell((.145*x,.50,-.47),(.047,.052,.048)),DK,'F2'+s,.02,.03),P(cone((.145*x,.15,-.45),(.145*x,.07,-.485),.040,.046),CR,'F3'+s,.03,.012),P(cone((.145*x,.045,-.49),(.145*x,.03,-.53),.050,.036),HF,'F3'+s,.01,.005),
        P(cone((.10*x,.98,.42),(.155*x,.64,.36),.165,.095),BR,'H1'+s,.10,.04),P(cone((.155*x,.64,.36),(.15*x,.46,.60),.088,.046),BR,'H2'+s,.06,.04),P(cone((.15*x,.46,.605),(.15*x,.16,.54),.044,.032),DK,'H3'+s,.03,.03),P(cone((.15*x,.15,.54),(.15*x,.07,.505),.040,.046),CR,'H3'+s,.03,.012),P(cone((.15*x,.045,.50),(.15*x,.03,.46),.050,.036),HF,'H3'+s,.01,.005),
        P(cone((.075*x,1.52,-.95),(.185*x,1.575,-.93),.030,.012),BR,'ear'+s,.02,.02),P(ell((.066*x,1.482,-1.062),(.017,.019,.019)),(.02,.015,.012),'head',.004,.003),P(ell((.070*x,1.503,-1.055),(.016,.007,.026)),DK,'head',.008,.006),P(ell((.026*x,1.352,-1.328),(.009,.008,.012)),(.02,.01,.01),'head',.003,.003)])
    # antlers
    rng=np.random.default_rng(4); AN=[]
    def sm(pts,n):
        pts=np.array(pts,float); t=np.linspace(0,len(pts)-1,n); from scipy.interpolate import CubicSpline; return CubicSpline(np.arange(len(pts)),pts)(t)
    for x in(-1,1):
        main=sm([(.045*x,1.545,-.965),(.13*x,1.68,-.86),(.28*x,1.90,-.76),(.33*x,2.12,-.84),(.27*x,2.30,-1.00)],12); AN.append((main,np.linspace(.023,.007,12)))
        for i,dv,L in((1,(.02*x,.05,-.26),1),(2,(.05*x,.12,-.19),.9),(6,(.10*x,.10,.13),1),(8,(.13*x,.13,-.02),1),(9,(-.05*x,.15,-.06),.9),(10,(.09*x,.10,-.04),.8)):
            a=main[i]; d=V(*dv)*L; AN.append((sm([a,a+d*.5+V(0,.015,0),a+d+V(0,.05,0)],6),np.linspace(.016,.005,6)))
    lo,hi=(-.30,-.01,-1.37),(.30,1.63,.86)
    for nm,vx,sg in(('reindeer',.026,5),('reindeer_lod',.041,4)):
        ms=[mesh(p,lo,hi,vx,B,.035)]+[tube(a,r,(.50,.38,.26),'head',B,sg) for a,r in AN]
        save(nm,join(ms),B)
# ---------------------------------------------------------------- Santa (seated, origin on the seat)
def santa():
    RED=(.70,.045,.05); WH=(.96,.95,.93); SK=(.93,.70,.58); RO=(.90,.46,.40); BK=(.055,.05,.05); GO=(.95,.70,.22); GR=(.20,.33,.16); HA=(.95,.94,.92)
    B=[('hips',None,(0,.1,0)),('spine','hips',(0,.22,0)),('chest','spine',(0,.50,0)),('head','chest',(0,.80,-.02)),('jaw','head',(0,.94,-.05)),('brow','head',(0,1.04,-.14)),('hat','head',(.04,1.20,.02)),('hat2','hat',(.12,1.24,.07))]
    for s,x in(('L',-1),('R',1)): B+=[('arm'+s,'chest',(.25*x,.68,0)),('fore'+s,'arm'+s,(.355*x,.43,-.08)),('hand'+s,'fore'+s,(.27*x,.36,-.33))]
    P=Prim; F=fuzz(.0065,150)
    body=[P(ell((0,.18,-.01),(.26,.19,.23)),RED,'hips',0),P(ell((0,.36,-.085),(.300,.265,.275)),RED,'spine',.1,disp=folds(.0018,40)),P(ell((0,.58,-.015),(.245,.20,.18)),RED,'chest',.1),P(cone((-.19,.67,0),(.19,.67,0),.10,.10),RED,'chest',.06),P(cone((0,.70,-.01),(0,.84,-.03),.085,.075),SK,'chest',.03),
      P(torus((0,.745,-.02),(0,1,.18),.105,.040,(1.15,1,1)),WH,'chest',.01,.004,F),P(torus((0,.315,-.08),(0,1,.10),.286,.030,(1.02,1.1,.94)),BK,'spine',.004,.003),P(box((0,.325,-.362),(.052,.043,.016),.008),GO,'spine',0,.002),P(box((0,.325,-.379),(.030,.022,.010),.004),BK,'spine',0,.002),
      P(cone((0,.40,-.352),(0,.70,-.175),.030,.026),WH,'spine',.008,.004,F)]
    body+=sides(lambda x,s:[P(cone((.13*x,.13,-.04),(.165*x,.135,-.47),.135,.105),RED,'hips',.06,disp=folds(.002,60)),P(cone((.165*x,.12,-.48),(.165*x,-.14,-.50),.092,.075),RED,'hips',.04),P(torus((.165*x,-.14,-.50),(0,1,0),.074,.028),WH,'hips',.006,.004,F),P(cone((.165*x,-.15,-.50),(.165*x,-.33,-.50),.072,.066),BK,'hips',.01,.004),P(cone((.165*x,-.36,-.49),(.17*x,-.365,-.63),.066,.062),BK,'hips',.03,.004),
      P(cone((.12*x,.17,-.12),(.17*x,.175,-.30),.145,.125),RED,'hips',.05),P(torus((.165*x,.15,-.33),(-.1*x,0,1),.122,.030),WH,'hips',.008,.004,F),
      P(cone((.25*x,.68,0),(.355*x,.43,-.08),.095,.078),RED,'arm'+s,.05,disp=folds(.0025,70)),P(cone((.355*x,.43,-.08),(.285*x,.37,-.27),.076,.064),RED,'fore'+s,.03,disp=folds(.0025,80)),P(torus((.285*x,.37,-.275),(-.35*x,-.3,-.95),.055,.027),WH,'fore'+s,.005,.004,F),
      P(cone((.275*x,.362,-.31),(.258*x,.345,-.385),.050,.046),GR,'hand'+s,.012,.005),P(cone((.25*x,.35,-.33),(.215*x,.36,-.375),.024,.020),GR,'hand'+s,.02,.005)])
    ST=strands(.0042,30,0,-.03)
    hd=[P(ell((0,.985,-.045),(.103,.13,.115)),SK,'head',0,.02),P(ell((0,.945,-.10),(.075,.075,.07)),SK,'head',.03,.02),P(ell((0,1.012,-.128),(.075,.02,.035)),SK,'head',.02,.02),
      P(cone((0,1.005,-.152),(0,.975,-.172),.012,.019),SK,'head',.018,.012),P(ell((0,.968,-.180),(.024,.021,.022)),RO,'head',.012,.014),
      P(ell((0,.905,-.158),(.034,.021,.022)),(.28,.03,.04),'head',.004,.003),
      P(ell((0,.845,-.115),(.112,.105,.078)),HA,'jaw',.02,.005,ST),P(cone((0,.80,-.14),(.0,.655,-.175),.085,.024),HA,'jaw',.05,.005,ST),P(cone((-.05,.80,-.13),(-.045,.70,-.16),.05,.02),HA,'jaw',.03,.005,ST),P(cone((.05,.80,-.13),(.05,.695,-.16),.05,.02),HA,'jaw',.03,.005,ST),
      P(ell((0,.882,-.170),(.032,.010,.014)),(.72,.30,.28),'jaw',.004,.004)]
    hd+=sides(lambda x,s:[P(ell((.054*x,.958,-.128),(.036,.032,.030)),RO,'head',.022,.018),P(ell((.041*x,1.004,-.160),(.019,.016,.017)),SK,'head',.004,sub=True),
      P(cone((.012*x,.928,-.186),(.060*x,.912,-.166),.019,.017),HA,'head',.012,.004,strands(.0022,40,.03*x,-.10)),P(cone((.060*x,.912,-.166),(.104*x,.932,-.125),.016,.006),HA,'head',.012,.004),
      P(cone((.100*x,1.03,-.055),(.093*x,.90,-.085),.026,.045),HA,'head',.02,.005,ST),P(ell((.107*x,.985,-.035),(.016,.03,.02)),SK,'head',.006,.006),
      P(cone((.020*x,1.034,-.160),(.066*x,1.038,-.136),.0105,.008),HA,'brow',.004,.003,fuzz(.0016,300))])
    hd+=[P(torus((0,1.072,-.045),(0,1,.20),.100,.030,(1.03,1,1.12)),WH,'head',.004,.003,fuzz(.005,170)),P(ell((0,1.10,-.03),(.098,.09,.105)),RED,'head',.01,.004),P(cone((.01,1.13,-.02),(.06,1.225,.03),.085,.055),RED,'hat',.05,.004,folds(.0016,60)),P(cone((.06,1.225,.03),(.15,1.19,.09),.052,.028),RED,'hat2',.03,.004),P(ell((.170,1.150,.10),(.036,.036,.036)),WH,'hat2',.004,.003,fuzz(.005,190)),
      P(ell((0,.895,.030),(.108,.135,.080)),HA,'head',.03,.006,strands(.003,34))]
    save('santa',join([mesh(body,(-.47,-.46,-.74),(.47,.83,.30),.0190,B,.03),mesh(hd,(-.24,.60,-.26),(.24,1.33,.19),.0085,B,.012)]),B)
# ---------------------------------------------------------------- elf (standing, ~1.1 m)
def elf():
    TU=(.80,.80,.80); WH=(.95,.94,.92); SK=(.95,.73,.61); RO=(.95,.50,.44); RD=(.78,.06,.07); BK=(.06,.05,.05); GO=(.96,.72,.22); BR=(.40,.22,.10); HR=(.62,.30,.10)
    B=[('hips',None,(0,.42,0)),('chest','hips',(0,.52,0)),('head','chest',(0,.72,0)),('hat','head',(0,1.03,.02)),('hat2','hat',(.03,1.17,.09)),('jaw','head',(0,.80,-.08)),('legL','hips',(-.065,.38,0)),('legR','hips',(.065,.38,0))]
    for s,x in(('L',-1),('R',1)): B+=[('arm'+s,'chest',(.125*x,.655,0)),('fore'+s,'arm'+s,(.205*x,.52,-.01)),('hand'+s,'fore'+s,(.225*x,.40,-.06))]
    P=Prim; F=fuzz(.005,170); T=dict(mask=1)
    bd=[P(ell((0,.46,0),(.115,.10,.095)),TU,'hips',0,**T),P(ell((0,.585,0),(.108,.11,.088)),TU,'chest',.06,**T),P(cone((0,.44,0),(0,.35,0),.11,.135),TU,'hips',.03,**T),P(torus((0,.345,0),(0,1,0),.125,.024),WH,'hips',.004,.003,F),P(torus((0,.485,0),(0,1,0),.105,.018,(1.05,1.2,.92)),BK,'hips',.003,.002),P(box((0,.487,-.108),(.026,.023,.010),.005),GO,'hips',0,.002),
      P(torus((0,.685,-.002),(0,1,.1),.075,.030),RD,'chest',.004,.003,fuzz(.003,110)),P(cone((.03,.675,-.075),(.05,.56,-.105),.024,.020),RD,'chest',.01,.003)]
    stripe=lambda x:[P(cone((.065*x,.36-.036*i,0),(.066*x,.345-.036*i,0),.041,.041),RD if i%2 else WH,'leg'+('R' if x>0 else 'L'),.004,.003) for i in range(7)]
    bd+=sides(lambda x,s:stripe(x)+[P(torus((.066*x,.115,0),(0,1,0),.040,.017),GO,'leg'+s,.004,.003),P(cone((.066*x,.055,.02),(.068*x,.045,-.10),.048,.038),BR,'leg'+s,.02,.003),P(cone((.068*x,.045,-.10),(.068*x,.095,-.155),.030,.012),BR,'leg'+s,.02,.003),P(ell((.068*x,.112,-.155),(.017,.017,.017)),GO,'leg'+s,.002,.002),
      P(cone((.115*x,.65,0),(.205*x,.52,-.01),.048,.041),TU,'arm'+s,.03,**T),P(cone((.205*x,.52,-.01),(.222*x,.425,-.05),.041,.038),TU,'fore'+s,.02,**T),P(torus((.223*x,.42,-.052),(.1*x,-.9,-.35),.034,.018),WH,'fore'+s,.004,.003,F),
      P(ell((.228*x,.365,-.072),(.036,.044,.024)),RD,'hand'+s,.008,.003),P(cone((.235*x,.345,-.078),(.238*x,.300,-.09),.028,.022),RD,'hand'+s,.012,.003),P(cone((.205*x,.375,-.08),(.182*x,.350,-.10),.016,.013),RD,'hand'+s,.012,.003)])
    hd=[P(ell((0,.865,-.01),(.128,.125,.118)),SK,'head',0,.02),P(ell((0,.80,-.045),(.090,.066,.078)),SK,'jaw',.04,.02),P(ell((0,.850,-.140),(.020,.018,.022)),RO,'head',.012,.012),P(ell((0,.803,-.118),(.042,.020,.018)),(.42,.05,.06),'head',.004,.003),P(ell((0,.813,-.122),(.034,.007,.016)),WH,'head',.002,.002),
      P(ell((0,.895,.03),(.130,.115,.112)),HR,'head',.01,.004,strands(.004,28)),P(torus((0,.955,-.005),(0,1,.16),.112,.026,(1.02,1,1.02)),WH,'head',.004,.003,F),P(ell((0,.98,.005),(.112,.09,.108)),TU,'head',.01,.004,**T),P(cone((0,1.02,.01),(.02,1.17,.07),.092,.052),TU,'hat',.04,.004,folds(.0012,60),**T),P(cone((.02,1.17,.07),(.06,1.21,.18),.050,.022),TU,'hat2',.03,.004,**T),P(ell((.072,1.195,.215),(.027,.027,.027)),GO,'hat2',.003,.002)]
    hd+=sides(lambda x,s:[P(ell((.068*x,.832,-.095),(.032,.028,.026)),RO,'head',.02,.018),P(ell((.047*x,.882,-.118),(.024,.027,.018)),SK,'head',.004,sub=True),P(cone((.118*x,.865,-.005),(.225*x,.925,.025),.034,.007),SK,'head',.02,.02),P(cone((.028*x,.922,-.112),(.070*x,.926,-.092),.007,.005),HR,'head',.003,.003),P(cone((.10*x,.90,-.06),(.118*x,.82,-.03),.028,.012),HR,'head',.01,.004)])
    save('elf',join([mesh(bd,(-.29,-.01,-.20),(.29,.74,.16),.0142,B,.018),mesh(hd,(-.25,.70,-.18),(.25,1.26,.27),.0118,B,.014)]),B)
    save('elf_lod',join([mesh(bd,(-.29,-.01,-.20),(.29,.74,.16),.030,B,.018),mesh(hd,(-.25,.70,-.18),(.25,1.26,.27),.026,B,.014)]),B)
def snowman():
    WH=(.93,.95,.98); CO=(.07,.07,.08); OR=(.95,.42,.08); RD=(.75,.06,.08); BR=(.28,.18,.11); HAT=(.10,.10,.12); P=Prim
    B=[('root',None,(0,0,0)),('mid','root',(0,.95,0)),('head','mid',(0,1.55,0)),('armL','mid',(-.36,1.25,0)),('armR','mid',(.36,1.25,0))]; lum=lambda P: .012*np.sin(P[...,0]*13+2*np.sin(P[...,1]*7))*np.sin(P[...,1]*11)*np.sin(P[...,2]*12)
    p=[P(ell((0,.50,0),(.62,.56,.60)),WH,'root',0,disp=lum),P(ell((0,1.20,0),(.45,.42,.43)),WH,'mid',.05,disp=lum),P(ell((0,1.75,0),(.32,.31,.31)),WH,'head',.04,disp=lum),P(torus((0,1.50,0),(0,1,.06),.27,.065),RD,'mid',.01,.004,fuzz(.006,60)),P(cone((.12,1.48,-.27),(.19,1.12,-.42),.06,.055),RD,'mid',.02,.004),
       P(cone((0,1.74,-.28),(.02,1.70,-.62),.05,.010),OR,'head',.006,.004),P(cone((0,2.02,.0),(0,2.05,.0),.36,.36),HAT,'head',.004,.003)][:-1]
    p+=[P(torus((0,2.00,.02),(0.05,1,0),.25,.05,(1,1,1)),HAT,'head',.01,.004),P(cone((0,2.02,.02),(.02,2.32,.03),.21,.20),HAT,'head',.02,.004),P(torus((0,2.06,.02),(.05,1,0),.205,.03),RD,'head',.004,.003)]
    for x in(-1,1): p+=[P(ell((.11*x,1.83,-.275),(.044,.05,.036)),CO,'head',.004,.003),P(cone((.36*x,1.25,0),(.85*x,1.62,-.10),.042,.034),BR,'arm'+('R' if x>0 else 'L'),.01,.005),P(cone((.76*x,1.56,-.08),(.80*x,1.75,-.12),.032,.028),BR,'arm'+('R' if x>0 else 'L'),.01,.005),P(cone((.78*x,1.57,-.09),(.95*x,1.59,-.16),.032,.028),BR,'arm'+('R' if x>0 else 'L'),.01,.005)]
    for i in range(5): a=(i-2)*.24; p.append(P(ell((np.sin(a)*.30,1.61+.03*(i-2)**2*.6,-.05-np.cos(a)*.235),(.020,.020,.02)),CO,'head',.003,.003))
    for i,y in enumerate((1.36,1.20,1.04)): p.append(P(ell((0,y,-.40-.02*(i==1)),(.032,.032,.03)),CO,'mid',.003,.003))
    save('snowman',mesh(p,(-1.02,-.02,-.72),(1.02,2.58,.66),.036,B,.03),B)
def skier():
    P=Prim; SK=(.93,.72,.60); J=(.80,.80,.80); D=(.10,.12,.17); B=[('root',None,(0,0,0)),('hips','root',(0,.78,.1)),('head','hips',(0,1.42,-.18)),('armL','hips',(-.2,1.28,-.08)),('armR','hips',(.2,1.28,-.08))]
    p=[P(cone((0,.80,.12),(0,1.28,-.10),.155,.17),J,'hips',0,mask=1),P(ell((0,1.55,-.18),(.105,.13,.12)),SK,'head',.02),P(ell((0,1.60,-.165),(.125,.115,.135)),J,'head',.005,mask=1),P(ell((0,1.56,-.275),(.09,.04,.04)),D,'head',.004)]
    p+=sides(lambda x,s:[P(cone((.10*x,.80,.10),(.13*x,.47,-.16),.095,.075),D,'root',.03),P(cone((.13*x,.47,-.16),(.13*x,.12,.0),.072,.06),D,'root',.02),P(cone((.13*x,.10,.02),(.13*x,.07,-.12),.065,.055),(.75,.1,.1),'root',.01),P(cone((.20*x,1.28,-.09),(.33*x,1.05,-.16),.065,.055),J,'arm'+s,.03,mask=1),P(cone((.33*x,1.05,-.16),(.30*x,.98,-.42),.052,.045),J,'arm'+s,.02,mask=1),P(ell((.30*x,.98,-.46),(.05,.05,.055)),D,'arm'+s,.01),P(box((.13*x,.015,-.08),(.045,.014,.85),.01),(.85,.65,.15),'root',0)])
    save('skier',join([mesh(p,(-.5,-.02,-1.0),(.5,1.78,.85),.028,B,.03)]+[tube([(.31*x,1.02,-.49),(.36*x,.66,-.02),(.42*x,.25,.5)],[.012]*3,(.15,.15,.18),'arm'+('R' if x>0 else 'L'),B,4) for x in(-1,1)]),B)
def hare():
    P=Prim; W=(.92,.92,.93); B=[('root',None,(0,0,0)),('head','root',(0,.24,-.13))]
    p=[P(ell((0,.13,.06),(.095,.115,.15)),W,'root',0),P(ell((0,.17,-.07),(.07,.09,.08)),W,'root',.05),P(ell((0,.27,-.15),(.055,.055,.075)),W,'head',.03),P(ell((0,.262,-.222),(.010,.008,.008)),(.8,.45,.45),'head',.003),P(ell((0,.10,.215),(.04,.04,.035)),(1,1,1),'root',.02)]
    p+=sides(lambda x,s:[P(cone((.022*x,.31,-.12),(.036*x,.46,-.085),.017,.012),W,'head',.01),P(ell((.036*x,.46,-.085),(.012,.018,.010)),(.12,.10,.10),'head',.004),P(ell((.047*x,.285,-.175),(.010,.012,.012)),(.03,.02,.02),'head',.002),P(ell((.07*x,.07,.09),(.045,.07,.085)),W,'root',.03),P(cone((.05*x,.02,.10),(.05*x,.02,-.02),.025,.02),W,'root',.02),P(cone((.035*x,.12,-.10),(.035*x,.02,-.13),.025,.02),W,'root',.02)])
    save('hare',mesh(p,(-.15,-.02,-.26),(.15,.50,.27),.022,B,.02),B)
def mitten():
    # the player's own mittens, right hand, palm facing -X; fist grips along Z
    RD=(.72,.06,.07); WH=(.95,.94,.92); P=Prim; B=[('root',None,(0,0,0)),('b1','root',(0,0,0)),('b2','root',(0,0,0)),('b3','root',(0,0,0))]; F=fuzz(.004,190); knit=lambda P:.0009*np.sin(P[...,2]*520)*np.sin(P[...,0]*420+P[...,1]*420)
    cuff=[P(cone((0,-.01,.055),(0,-.015,.115),.040,.046),RD,'root',.01,.002),P(torus((0,-.013,.085),(0,.05,1),.040,.019),WH,'root',.002,.002,F)]
    save('mitten_fist',mesh([P(ell((.004,.0,.0),(.036,.047,.052)),RD,'root',0,disp=knit),P(cone((-.012,.030,-.030),(-.018,-.028,-.034),.024,.022),RD,'root',.012),P(cone((-.022,.032,.010),(-.034,.012,-.034),.017,.014),RD,'root',.010)]+cuff,(-.08,-.08,-.10),(.08,.08,.18),.0062,B,.01,.6),B)
    save('mitten_open',mesh([P(ell((.0,.0,-.005),(.022,.046,.055)),RD,'root',0,disp=knit),P(ell((.0,.0,-.075),(.019,.041,.062)),RD,'root',.02,disp=knit),P(cone((-.004,.036,.012),(-.010,.078,-.040),.019,.015),RD,'root',.015)]+cuff,(-.08,-.08,-.16),(.08,.11,.18),.0062,B,.01,.6),B)
if __name__=='__main__':
    for n in sys.argv[1:] or ['reindeer','santa','elf','snowman','skier','hare','mitten']: globals()[n]()
