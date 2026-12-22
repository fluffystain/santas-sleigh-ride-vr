import * as T from 'three';
import { U, tex } from './materials.js';
import { clamp } from './route.js';
const C = h => new T.Color(h);
// Time of day follows the journey: golden morning -> bright alpine noon -> sunset village -> moonlit lake -> aurora night
const K = [ // s, zenith, horizon, sun colour, sun strength, sky fill, ground fill, fog density, azimuth, elevation, cloud, stars, aurora, night
  [0,    '#24508f','#ffbf8f','#ffc68a',2.7,'#a9c4ee','#8f8494',.0030, -.75,.24,.55,0,0,.55],
  [560,  '#2f64aa','#ffd3a4','#ffd09a',2.9,'#aac8f2','#8c8894',.0042, -.70,.30,.50,0,0,.25],
  [1500, '#2f6fbd','#e6e2dc','#fff0d8',3.2,'#a9ccf6','#9aa0ae',.0034, -.55,.48,.42,0,0,0],
  [1750, '#2468bd','#cfe2f4','#fff6e6',3.5,'#a5cbfa','#a3adbd',.0019, -.45,.62,.45,0,0,0],
  [2400, '#2c62ae','#f0dcc6','#ffe7c0',3.1,'#a6c4f0','#a09cab',.0021, -.62,.40,.55,0,0,.05],
  [2700, '#2b4488','#f7a878','#ffa468',2.2,'#8f9bd6','#83708c',.0034, -.80,.14,.75,.10,0,.65],
  [3250, '#1b2c64','#c47898','#ff9a80',1.1,'#7484c8','#5c5478',.0036, -.95,.06,.80,.45,0,.9],
  [3600, '#0f1f4c','#4f6ba6','#b8ccff',.85,'#5f7cc4','#3f4b74',.0028,  .60,.62,.45,.85,.0,1],
  [4300, '#0a1740','#38588f','#b8ccff',.80,'#5672ba','#38446c',.0026,  .55,.62,.35,1,.28,1],
  [4650, '#071434','#27597c','#a9c8ff',.72,'#4d74b4','#34466c',.0026,  .50,.60,.18,1,1,1],
  [6000, '#071434','#27597c','#a9c8ff',.72,'#4d74b4','#34466c',.0026,  .50,.60,.12,1,1,1]].map(r => r.map(v => typeof v === 'string' ? C(v) : v));
export class Sky {
  constructor(scene) {
    this.g = new T.Group(); scene.add(this.g); this.hemi = new T.HemisphereLight(0xffffff, 0xffffff, 2.2); this.sun = new T.DirectionalLight(0xffffff, 3); this.scene = scene; scene.add(this.hemi, this.sun, this.sun.target); scene.fog = new T.FogExp2(0xffffff, .003);
    const s = this.sun.shadow; s.mapSize.set(1024, 1024); s.camera.near = 1; s.camera.far = 130; Object.assign(s.camera, { left:-19, right:19, top:19, bottom:-19 }); s.bias = -.0012; s.normalBias = .05; this.sun.castShadow = true;
    this.u = { ...U, clouds:{ value:tex.clouds }, noiseT:{ value:tex.snowC }, soft:{ value:tex.soft }, cloud:{ value:0 }, stars:{ value:0 }, aurora:{ value:0 }, zen:{ value:new T.Color() }, hor:{ value:new T.Color() }, sCol:{ value:new T.Color() }, sAmt:{ value:1 } };
    const dome = new T.Mesh(new T.SphereGeometry(3000, 48, 32), new T.ShaderMaterial({ side:T.BackSide, depthWrite:false, fog:false, uniforms:this.u, vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`varying vec3 d;uniform float time,cloud,stars,aurora,sAmt,night;uniform vec3 zen,hor,sunDir,sCol;uniform sampler2D clouds,noiseT,soft;
      float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
      void main(){vec3 v=normalize(d);float y=max(v.y,0.);float sd=max(dot(v,sunDir),0.);
        vec3 c=mix(hor,zen,pow(smoothstep(-.02,.62,y),.62));float side=.5+.5*dot(normalize(v.xz+1e-4),normalize(sunDir.xz+1e-4));c=mix(c,hor*vec3(1.02,.95,.92),(1.-smoothstep(0.,.32,y))*side*.45*(1.-stars*.6));
        if(stars>0.){vec2 p=v.xz/(v.y+.35)*62.;vec2 id=floor(p);float h=h2(id);vec2 o=vec2(h2(id+7.),h2(id+13.))*.6-.3;float r=length(fract(p)-.5-o);float st=step(.86,h)*smoothstep(.13*(.45+h2(id+3.)),0.,r)*(.35+1.3*pow(h2(id+5.),4.));c+=st*stars*smoothstep(.03,.3,v.y)*vec3(.85,.92,1.);}
        vec2 uv=vec2(atan(v.x,-v.z)/6.28318+.5+time*.00035,1.-asin(clamp(v.y,0.,1.))/1.5708*1.02);
        vec3 t=textureLod(clouds,vec2(fract(uv.x),1.-clamp(uv.y,.0,.985)),0.).rgb;float cv=smoothstep(.18,.95,t.r)*cloud*smoothstep(.015,.16,v.y);
        vec3 lit=mix(hor*.55+zen*.35,vec3(1.)*sCol*(.42+.75*t.g)*mix(.35,1.,sAmt)+hor*.22,.35+.65*t.g)*(1.-.55*night*stars);lit+=sCol*pow(sd,6.)*.35*sAmt;c=mix(c,lit,cv*.82);
        if(aurora>0.&&v.y>.015){vec3 ac=vec3(0.);float avg=0.;for(int i=0;i<10;i++){float fi=float(i);float ht=.8+pow(fi,1.35)*.022;vec2 q=v.xz*ht/(v.y*1.7+.24);vec2 w=(textureLod(soft,q*.09+vec2(time*.0016,-time*.0009),0.).gb-.5);
          float n=textureLod(soft,q*vec2(.30,.80)+w*.15+vec2(time*.0011,.2),1.).g;float cur=pow(1.-abs(n*2.-1.),4.);float ray=.55+.9*(textureLod(soft,vec2(q.x*.55+w.x*1.2+time*.003,.37),0.).r-.35);float a=max(0.,cur*ray);avg=mix(avg,a,.55);
          ac+=avg*mix(vec3(.07,.95,.42),vec3(.45,.20,.95),smoothstep(2.,9.,fi))*exp(-fi*.16);}c+=ac*aurora*.60*smoothstep(.015,.16,v.y);}
        c+=sCol*sAmt*(pow(sd,700.)*(night>.95?.0:2.6)+pow(sd,42.)*.26+pow(sd,7.)*.13);
        if(night>.95){float m=smoothstep(.9991,.99935,sd);vec2 mp=(v.xy-sunDir.xy)*42.;c=mix(c,vec3(.96,.95,.88)*(.80+.25*texture2D(noiseT,mp*.22).g),m);}
        c=mix(hor,c,smoothstep(-.06,.03,v.y));gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` })); dome.renderOrder = -10; dome.frustumCulled = false; this.g.add(dome);
    // mountains
    this.mu = { ...U, map:{ value:tex.mtn }, haze:{ value:.4 }, zen:this.u.zen, hor:this.u.hor, sCol:this.u.sCol, sAmt:this.u.sAmt, hemiS:{ value:new T.Color() }, hemiG:{ value:new T.Color() } };
  }
  async load() {
    const h = new Uint16Array(await (await fetch('assets/tex/mtn.bin')).arrayBuffer()), W = 720, HH = 56, WS = 2, pos = [], uv = [], ix = [], st = 1;
    for (let j = -1; j < HH; j++) for (let i = 0; i <= W; i += WS) { const a = i / W * 2 * Math.PI, f = Math.max(j, 0) / (HH - 1), r = j < 0 ? 150 : 760 + f ** 1.15 * 1960, y = j < 0 ? -30 : h[j * W + i % W] / 50; pos.push(Math.sin(a) * r, y, -Math.cos(a) * r); uv.push(i / W, 1 - f); }
    for (let j = 0; j < HH; j++) for (let i = 0, w = W / WS; i < w; i++) { const a = j * (w + 1) + i, b = a + 1, c = a + w + 1, d = c + 1; ix.push(a, b, c, b, d, c); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
    this.mtn = new T.Mesh(g, new T.ShaderMaterial({ side:T.DoubleSide, fog:false, uniforms:this.mu, vertexShader:'varying vec2 u;varying vec3 p;void main(){u=uv;p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`varying vec2 u;varying vec3 p;uniform sampler2D map;uniform vec3 zen,hor,sunDir,sCol,hemiS,hemiG;uniform float haze,sAmt;
      void main(){vec3 t=texture2D(map,u).rgb;vec3 n=vec3(t.r*2.-1.,0.,t.g*2.-1.);n.y=sqrt(max(.02,1.-dot(n.xz,n.xz)));n=normalize(n);float ao=t.b*1.27;float r=length(p);
        float rock=smoothstep(.80,.60,n.y+.05*sin(p.y*.11+p.x*.02))*smoothstep(20.,120.,p.y);float forest=(1.-smoothstep(70.,130.,p.y+40.*n.x))*smoothstep(8.,26.,p.y)*.8*smoothstep(.55,.8,n.y);
        vec3 a=mix(vec3(.86,.89,.95),vec3(.27,.26,.29),rock);a=mix(a,vec3(.13,.19,.21),forest);float l=max(dot(n,sunDir),0.);
        vec3 c=a*(sCol*sAmt*3.3*l*mix(.6,1.,ao)+mix(hemiG,hemiS,n.y*.5+.5)*2.2*ao)/3.14159;float d=clamp(haze*(r/2100.)*(1.18-smoothstep(0.,520.,p.y)*.55)+(1.-smoothstep(0.,60.,p.y))*.55,0.,1.);
        c=mix(c,mix(hor,zen,.18+.3*smoothstep(0.,500.,p.y)),d);gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` })); this.mtn.frustumCulled = false; this.mtn.renderOrder = -9; this.g.add(this.mtn);
  }
  update(s, pos, ty, moon) {
    let i = 0; while (i < K.length - 2 && K[i + 1][0] < s) i++; const a = K[i], b = K[i + 1]; let t = clamp((s - a[0]) / (b[0] - a[0])); t = t * t * (3 - 2 * t); const n = k => a[k] + (b[k] - a[k]) * t, c = (k, o) => o.copy(a[k]).lerp(b[k], t);
    c(1, this.u.zen.value); c(2, this.u.hor.value); c(3, this.u.sCol.value); const str = n(4); this.u.sAmt.value = clamp(str / 3);
    let az = n(8), el = n(9); if (a[8] < 0 && b[8] > 0) { if (t < .5) { az = a[8]; el = a[9] - t * .4; this.u.sAmt.value *= 1 - t * 2; } else { az = b[8]; el = b[9] * (.35 + .65 * (t * 2 - 1)); this.u.sAmt.value *= t * 2 - 1; } }
    const dim = a[8] < 0 && b[8] > 0 ? Math.max(.02, Math.abs(t * 2 - 1)) : 1; U.sunDir.value.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();
    this.sun.color.copy(this.u.sCol.value); this.sun.intensity = str * dim; c(5, this.hemi.color); c(6, this.hemi.groundColor); this.hemi.intensity = 1.9 + .7 * n(13); U.sunCol.value.copy(this.u.sCol.value).multiplyScalar(str * dim / 3); U.skyCol.value.copy(this.u.zen.value); U.horCol.value.copy(this.u.hor.value);
    this.scene.fog.density = n(7); this.scene.fog.color.copy(this.u.hor.value).lerp(this.u.zen.value, .20); this.u.cloud.value = n(10); this.u.stars.value = n(11); this.u.aurora.value = n(12); U.night.value = n(13); U.sparkle.value = .55 + .45 * clamp(str / 2);
    this.mu.hemiS.value.copy(this.hemi.color); this.mu.hemiG.value.copy(this.hemi.groundColor); this.mu.haze.value = .20 + n(7) * 46;
    this.g.position.copy(pos); if (this.mtn) { this.mtn.position.set(-pos.x * .10, ty - pos.y - 34, 260 - (-pos.z) * .055); }
  }
  shadowAt(x, y, z) { this.sun.target.position.set(x, y, z); this.sun.position.copy(U.sunDir.value).multiplyScalar(62).add(this.sun.target.position); this.sun.target.updateMatrixWorld(); }
}
