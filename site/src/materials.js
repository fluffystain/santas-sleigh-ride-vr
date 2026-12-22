import * as T from 'three';
import { ROAD } from './config.js';
export const U = { time:{ value:0 }, sunDir:{ value:new T.Vector3(0, 1, 0) }, sunCol:{ value:new T.Color(1, 1, 1) }, skyCol:{ value:new T.Color() }, horCol:{ value:new T.Color() }, night:{ value:0 }, twinkle:{ value:1 }, sparkle:{ value:1 } };
export const tex = {}; const loader = new T.TextureLoader();
export async function loadTextures(tick) {
  const L = { snowN:'snow_n.jpg', snowC:'snow_c.jpg', trailN:'trail_n.jpg', fur:'fur.jpg', bark:'bark.jpg', barkN:'bark_n.jpg', wood:'wood.jpg', fir:'fir.webp', clouds:'clouds.jpg', ice:'ice.jpg', iceN:'ice_n.jpg', mtn:'mtn.jpg', soft:'soft.jpg' };
  const srgb = new Set(['snowC', 'bark', 'wood', 'fir', 'ice']);
  await Promise.all(Object.entries(L).map(async ([k, f]) => { const t = tex[k] = await loader.loadAsync('assets/tex/' + f); t.wrapS = T.RepeatWrapping; t.wrapT = k === 'clouds' || k === 'mtn' || k === 'fir' ? T.ClampToEdgeWrapping : T.RepeatWrapping; if (k === 'fir') t.wrapS = T.ClampToEdgeWrapping; t.anisotropy = k === 'trailN' || k === 'snowN' || k === 'ice' ? 8 : 2; if (srgb.has(k)) t.colorSpace = T.SRGBColorSpace; tick?.(); }));
}
export function patch(mat, key, { vHead = '', vMain = '', fHead = '', fColor = '', fNormal = '', fEnd = '', uniforms = {} }) {
  mat.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, uniforms); const uDecl = 'uniform float time,night,twinkle,sparkle;uniform vec3 sunDir,sunCol,skyCol,horCol;\n';
    sh.vertexShader = uDecl + vHead + sh.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n' + vMain);
    sh.fragmentShader = uDecl + fHead + sh.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + fColor).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + fNormal).replace('#include <opaque_fragment>', fEnd + '\n#include <opaque_fragment>'); };
  mat.customProgramCacheKey = () => key; return mat;
}
const HASH = 'float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}\n';
export const M = {};
export function makeMaterials() {
  // ------------------------------------------------ snow terrain (trail, powder and ice in one shader)
  M.snow = patch(new T.MeshLambertMaterial({ color:0xffffff }), 'snow', { uniforms:{ snowN:{ value:tex.snowN }, snowC:{ value:tex.snowC }, trailN:{ value:tex.trailN }, iceT:{ value:tex.ice }, iceN:{ value:tex.iceN }, fur:{ value:tex.fur } },
    vHead:'attribute vec3 aR;varying vec3 vR;varying vec3 vW;varying float vD;\n', vMain:'vR=aR;vec4 wq=modelMatrix*vec4(transformed,1.);vW=vec3(mod(wq.x,1024.),wq.y,mod(wq.z,1024.));vD=-mvPosition.z;',
    fHead:HASH + 'varying vec3 vR;varying vec3 vW;varying float vD;uniform sampler2D snowN,snowC,trailN,iceT,iceN,fur;float iceM,trailM;\n',
    fColor:`iceM=smoothstep(.35,.75,vR.z);trailM=smoothstep(${(ROAD + .5).toFixed(2)},${(ROAD - .6).toFixed(2)},abs(vR.x))*(1.-iceM);
      vec3 sc=texture2D(snowC,vW.xz*.041).rgb;sc*=.86+.16*texture2D(snowC,vW.xz*.0057).g;vec3 col=sc*vec3(.90,.925,.96);
      col=mix(col,col*vec3(.92,.945,.985),trailM);
      vec3 ic=texture2D(iceT,vW.xz*.085).rgb;ic=mix(ic,texture2D(iceT,vW.zx*.023+.3).rgb,.45)*vec3(.62,.80,.98);float dust=smoothstep(.42,.68,texture2D(snowC,vW.xz*.013).g*.55+texture2D(fur,vW.xz*.021).g*.55);
      ic=mix(ic,vec3(.80,.85,.92),dust*.55);diffuseColor.rgb=mix(col,ic,iceM);`,
    fNormal:`{float nf=1./(1.+vD*.035);vec3 a=texture2D(snowN,vW.xz*.19).xyz*2.-1.,b=texture2D(snowN,vW.zx*.027).xyz*2.-1.;vec2 d=a.xy*.55*nf+b.xy*.42;
      vec3 t=texture2D(trailN,vec2(vR.x/3.3+.5,vR.y/3.3)).xyz*2.-1.;d=mix(d,t.xy*.75*nf+b.xy*.15,trailM);vec3 i=texture2D(iceN,vW.xz*.085).xyz*2.-1.;d=mix(d,i.xy*.18*nf,iceM);
      normal=normalize(normal+(viewMatrix*vec4(d.x,0.,-d.y,0.)).xyz);}`,
    fEnd:`{vec3 V=normalize(vViewPosition);float fr=pow(1.-max(dot(V,normal),0.),4.);vec3 S=normalize((viewMatrix*vec4(sunDir,0.)).xyz);vec3 H=normalize(S+V);
      outgoingLight+=iceM*(mix(skyCol,horCol,.5)*(.10+.75*fr)+sunCol*pow(max(dot(normal,H),0.),90.)*1.4);
      outgoingLight+=(1.-iceM)*sunCol*.045*pow(max(dot(normal,H),0.),18.);
      if(vD<16.&&sparkle>0.){vec2 g=vW.xz*46.;vec2 id=floor(g);float h=h21(id);vec2 c=fract(g)-.5;float gl=step(.988,h)*smoothstep(.34,.0,length(c))*pow(.5+.5*sin(h*900.+dot(V,vec3(31.,17.,23.))*9.),7.);outgoingLight+=gl*sparkle*(1.-iceM)*smoothstep(16.,3.,vD)*(sunCol*1.6+.12);}}` });
  // ------------------------------------------------ props: vertex colour + glow attribute (lights, windows)
  const glow = { vHead:'attribute float glow;varying float vG;varying vec3 vP;varying vec3 vWN;varying vec3 vWp;\n', vMain:`vG=glow;vP=position;
      #ifdef USE_INSTANCING
      mat4 wm=modelMatrix*instanceMatrix;
      #else
      mat4 wm=modelMatrix;
      #endif
      vWN=normalize(mat3(wm)*normal);vWp=(wm*vec4(position,1.)).xyz;`, fHead:'varying float vG;varying vec3 vP;varying vec3 vWN;varying vec3 vWp;uniform sampler2D fur,snowN;\n',
    fColor:`{vec3 aw=abs(vWN);vec2 q=aw.y>.6?vP.xz:(aw.x>aw.z?vP.zy:vP.xy);float g=texture2D(fur,q*vec2(.7,.33)).g;diffuseColor.rgb*=mix(1.,.72+.56*g,(1.-step(.01,vG))*step(diffuseColor.b,.55));}`,
    fNormal:`{vec3 n=texture2D(snowN,vWp.xz*.31+vWp.y*.17).xyz*2.-1.;normal=normalize(normal+(viewMatrix*vec4(n.x,0.,n.y,0.)).xyz*.22*step(vG,.01));}`,
    fEnd:`if(vG>0.){float k=vG>1.5?.62+.38*sin(time*1.7+floor(vP.x*5.3+vP.y*3.1+vP.z*7.7)*2.4)*twinkle:1.;outgoingLight=diffuseColor.rgb*(vG>1.5?2.6*k:1.25*vG)*(.62+.55*night)+outgoingLight*.12;}else outgoingLight+=diffuseColor.rgb*vec3(1.,.60,.32)*night*.20;`, uniforms:{ fur:{ value:tex.fur }, snowN:{ value:tex.snowN } } };
  M.prop = patch(new T.MeshLambertMaterial({ vertexColors:true }), 'prop', glow);
  // ------------------------------------------------ fir boughs
  const firF = `diffuseColor.rgb*=.90;if(!gl_FrontFacing)diffuseColor.rgb*=vec3(.40,.47,.50);`;
  const bough = { fColor:firF, vHead:'', vMain:'', fNormal:'normal=normalize(vNormal);', fEnd:'{float b=pow(max(dot(normalize(vViewPosition),-normalize((viewMatrix*vec4(sunDir,0.)).xyz)),0.),3.);outgoingLight+=diffuseColor.rgb*sunCol*b*.22;}' };
  M.fir = patch(new T.MeshLambertMaterial({ map:tex.fir, alphaTest:.42, side:T.DoubleSide, vertexColors:true, alphaToCoverage:true }), 'fir', bough);
  M.bark = new T.MeshLambertMaterial({ map:tex.bark, normalMap:tex.barkN, vertexColors:true });
  // ------------------------------------------------ characters
  const rim = (k, fur) => ({ uniforms:{ uTint:{ value:new T.Color(1, 1, 1) }, fur:{ value:tex.fur } }, vHead:'varying vec3 vP;varying vec3 vN0;\n', vMain:'vP=position;vN0=normal;', fHead:'varying vec3 vP;varying vec3 vN0;uniform vec3 uTint;uniform sampler2D fur;float furG;\n',
    fColor:fur ? `{vec3 a=pow(abs(vN0),vec3(3.));a/=a.x+a.y+a.z;float f=texture2D(fur,vec2(vP.y*1.2+vP.z*.5,vP.z*1.9-vP.y*.9)*1.35).g*a.x+texture2D(fur,vec2(vP.x*2.4,vP.z*1.4)).g*a.y+texture2D(fur,vec2(vP.x*2.4,vP.y*1.7)).g*a.z;furG=f;diffuseColor.rgb*=.46+1.08*f;}`
      : `diffuseColor.rgb*=mix(vec3(1.),uTint,vColor.a);{float f=texture2D(fur,vP.xy*vec2(9.,7.)+vP.z*6.).g;diffuseColor.rgb*=.86+.28*f;}`,
    fNormal:fur ? 'normal=normalize(normal+vec3(dFdx(furG),dFdy(furG),0.)*-.9);' : '', fEnd:`{float r=pow(1.-max(dot(normalize(vViewPosition),normal),0.),${fur ? '2.6' : '3.2'});outgoingLight+=r*${k}*(diffuseColor.rgb+.10)*(horCol*.55+skyCol*.45+sunCol*.22);}` });
  const mk = (key, k, fur) => { const r = rim(k, fur), m = patch(new T.MeshLambertMaterial({ vertexColors:true }), key, r); m.userData.tint = r.uniforms.uTint.value; return m; };
  M.cloth = () => mk('cloth', '.55', false); M.deer = mk('deer', '.8', true); M.hareM = mk('cloth', '.3', false);
  // sleigh finishes
  M.wood = new T.MeshPhongMaterial({ map:tex.wood, color:0xffd9c0, shininess:70, specular:0x7a5a48 });
  M.velvet = patch(new T.MeshLambertMaterial({ color:0x9c1018, vertexColors:true }), 'velvet', { fEnd:'{float r=pow(1.-max(dot(normalize(vViewPosition),normal),0.),2.2);outgoingLight+=r*vec3(.55,.09,.10)*(horCol*.5+skyCol*.4+.12);}' });
  M.gold = patch(new T.MeshPhongMaterial({ color:0xb87a1e, shininess:110, specular:0xffd88a }), 'gold', { fEnd:'{vec3 R=reflect(-normalize(vViewPosition),normal);R=(vec4(R,0.)*viewMatrix).xyz;float h=smoothstep(-.25,.65,R.y);outgoingLight+=vec3(1.,.72,.30)*mix(horCol*.55+.05,skyCol*.75+.03,h)*.75;}' });
  M.leather = new T.MeshLambertMaterial({ color:0x5a2413 });
}
