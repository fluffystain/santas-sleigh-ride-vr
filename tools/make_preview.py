"""Builds a copy with the many small assets packed in one file, for hosts that limit file counts. usage: make_preview.py <out dir>"""
import os,sys,json,base64,shutil
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../site'); O=sys.argv[1]; shutil.rmtree(O,ignore_errors=True); pack={}
for d,_,f in os.walk(S):
    for x in f:
        p=os.path.join(d,x); r=os.path.relpath(p,S).replace(os.sep,'/')
        if x=='.nojekyll' or 'LICENSE' in x: continue
        if r.startswith(('assets/audio/voice','assets/audio/sfx','assets/mesh','assets/fonts')) or r.endswith('.bin'): pack[r]=base64.b64encode(open(p,'rb').read()).decode()
        else: os.makedirs(os.path.dirname(os.path.join(O,r)),exist_ok=True); shutil.copy(p,os.path.join(O,r))
json.dump(pack,open(O+'/assets/pack.json','w'),separators=(',',':'))
shim='''<script>{const f0=window.fetch.bind(window),blobs=new Map(),mk=URL.createObjectURL.bind(URL);URL.createObjectURL=b=>{const u=mk(b);if(b instanceof Blob&&b.size<4e6)blobs.set(u,b);return u};
const bytes=s=>{const b=atob(s),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return a};const pack=f0('assets/pack.json').then(r=>r.json());
window.fetch=async(q,o)=>{const u=String(q&&q.url||q);if(blobs.has(u))return new Response(blobs.get(u));const i=u.indexOf('assets/');if(i>=0){const p=await pack,k=u.slice(i).split('?')[0];if(p[k])return new Response(bytes(p[k]),{status:200})}return f0(q,o)};
window.fontsReady=pack.then(p=>Promise.all([['Mountains of Christmas','mountains',{weight:'700'}],['Grandstander','grandstander',{weight:'100 900'}]].map(([n,k,o])=>new FontFace(n,bytes(p['assets/fonts/'+k+'.ttf']).buffer,o).load().then(f=>document.fonts.add(f))))).catch(()=>{});}</script>
'''
i=O+'/index.html'; h=open(i).read().replace('<script type="importmap">',shim+'<script type="importmap">'); open(i,'w').write(h)
c=O+'/css/style.css'; s='\n'.join(l for l in open(c).read().split('\n') if not l.startswith('@font-face')); open(c,'w').write(s)
m=O+'/src/main.js'; t=open(m).read(); a='const fonts = Promise.all(['; assert a in t; open(m,'w').write(t.replace(a,'await window.fontsReady; '+a))
