// Terrain chunks and instanced scattering with level of detail
import * as T from 'three';
import { M, tex, patch, U } from './materials.js';
import { LENGTH, ROAD, SECTIONS, sectionAt } from './config.js';
import { ground, place, rng, noise, LAKES, BRIDGES, inR, roadX, roadY, roadZ, roadH, smooth } from './route.js';
const CH = 48, SEG = 24, US = [0, .8, 1.6, 2.4, 3.3, 4.1, 4.7, 5.2, 5.7, 6.3, 7.1, 8.5, 10.5, 13, 16.5, 21, 27, 35, 46, 60, 80, 108, 145, 190], UU = [...US.slice(1).reverse().map(x => -x), ...US];
export class Terrain {
  constructor(scene) { this.scene = scene; this.pool = []; this.live = new Map(); this.idx = null; this.ahead = 9; }
  build(k, m) {
    const nu = UU.length, nv = SEG + 1, s0 = k * CH, P = m.geometry.attributes.position.array, Nn = m.geometry.attributes.normal.array, R = m.geometry.attributes.aR.array; let q = 0;
    const o = place(s0, 0), ox = o.x, oy = o.y, oz = o.z; m.position.set(ox, oy, oz); const hh = [];
    for (let j = -1; j <= nv; j++) { const s = s0 + j * CH / SEG, h = roadH(s), c = Math.cos(h), sn = Math.sin(h), x = roadX(s), z = roadZ(s), row = []; for (const u of UU) row.push(x + c * u - ox, ground(s, u) - oy, z + sn * u - oz); hh.push(row); }
    const inLake = s => { let l = 0; for (const a of LAKES) l = Math.max(l, smooth(a.a - 6, a.a + 14, s) * (1 - smooth(a.b - 14, a.b + 6, s))); return l; };
    for (let j = 0; j < nv; j++) { const s = s0 + j * CH / SEG, L = inLake(s), a = hh[j + 1], b0 = hh[j], b1 = hh[j + 2]; for (let i = 0; i < nu; i++, q += 3) { const i3 = i * 3, l = Math.max(0, i - 1) * 3, r = Math.min(nu - 1, i + 1) * 3; P[q] = a[i3]; P[q + 1] = a[i3 + 1]; P[q + 2] = a[i3 + 2];
      const ax = a[r] - a[l], ay = a[r + 1] - a[l + 1], az = a[r + 2] - a[l + 2], bx = b1[i3] - b0[i3], by = b1[i3 + 1] - b0[i3 + 1], bz = b1[i3 + 2] - b0[i3 + 2]; let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx; const d = Math.sign(ny) / Math.hypot(nx, ny, nz); Nn[q] = nx * d; Nn[q + 1] = ny * d; Nn[q + 2] = nz * d;
      const shore = 60 + 14 * noise(s / 40, UU[i] > 0 ? 3 : 9); R[q] = UU[i]; R[q + 1] = s % 330; if (j && R[q + 1] < R[q + 1 - nu * 3]) R[q + 1] += 330; R[q + 2] = L * (1 - smooth(shore - 5, shore + 7, Math.abs(UU[i]))); } }
    for (const n of ['position', 'normal', 'aR']) m.geometry.attributes[n].needsUpdate = true; m.geometry.computeBoundingSphere(); m.visible = true; m.userData.k = k;
  }
  mesh() { if (this.pool.length) return this.pool.pop(); const nu = UU.length, nv = SEG + 1, n = nu * nv, g = new T.BufferGeometry(); for (const a of ['position', 'normal', 'aR']) g.setAttribute(a, new T.BufferAttribute(new Float32Array(n * 3), 3)); if (!this.idx) { const ix = []; for (let j = 0; j < SEG; j++) for (let i = 0; i < nu - 1; i++) { const a = j * nu + i, b = a + 1, c = a + nu, d = c + 1; ix.push(a, b, c, b, d, c); } this.idx = new T.BufferAttribute(new Uint16Array(ix), 1); } g.setIndex(this.idx); const m = new T.Mesh(g, M.snow); m.receiveShadow = true; this.scene.add(m); return m; }
  update(s, all) { const k0 = Math.floor(s / CH) - 1, k1 = k0 + this.ahead + 1; for (const [k, m] of this.live) if (k < k0 || k > k1) { this.live.delete(k); m.visible = false; this.pool.push(m); } let n = 0; for (let k = k0; k <= k1; k++) if (!this.live.has(k)) { const m = this.mesh(); this.build(k, m); this.live.set(k, m); if (!all && ++n >= 1) break; } }
}
// ----------------------------------------------------------------------------------------------- trees
function firGeometry({ h, r, whorls, per, segL, seed, droop, base }) {
  const R = rng(seed), P = [], N = [], UV = [], C = [], I = [];
  for (let w = 0; w < whorls; w++) { const f = w / (whorls - 1), y0 = base + (h - base) * Math.pow(f, .92) * .97, len = (r * Math.pow(1 - f, .82) + .30) * (.92 + R() * .16), n = Math.max(4, Math.round(per * (1 - f * .45))), ph = R() * 6.28;
    for (let b = 0; b < n; b++) { const a = ph + b / n * 6.283 + (R() - .5) * .35, L = len * (.80 + R() * .36), ca = Math.cos(a), sa = Math.sin(a), wd = L * (.62 + R() * .12) * .5, tilt = .52 - f * .78 + (R() - .5) * .16, b0 = P.length / 3, roll = (R() - .5) * .5;
      for (let i = 0; i <= segL; i++) for (let j = -1; j <= 1; j++) { const t = i / segL, d = t * L, dy = -Math.tan(tilt) * d - droop * t * t * L * .30 + (t > .8 ? .05 * L : 0) - Math.abs(j) * wd * .62, side = j * wd, x = ca * d - sa * side, z = sa * d + ca * side; P.push(x, y0 + dy + j * roll * wd * .5, z); const nx = ca * (.35 + t * .55) - sa * j * .35, nz = sa * (.35 + t * .55) + ca * j * .35, ny = .85; const l = Math.hypot(nx, ny, nz); N.push(nx / l, ny / l, nz / l); UV.push(t, .5 + j * .5); const o = (.22 + .78 * Math.pow(t, .75)) * (.72 + .28 * f); C.push(o, o, o); }
      for (let i = 0; i < segL; i++) for (let j = 0; j < 2; j++) { const q = b0 + i * 3 + j; I.push(q, q + 1, q + 3, q + 1, q + 4, q + 3); } } }
  for (let k = 0; k < 3; k++) { const a = k * 1.047, b0 = P.length / 3; for (const [x, y, u, v] of [[-.22, h - .7, 0, 0], [.22, h - .7, 0, 1], [-.04, h + .35, 1, .3], [.04, h + .35, 1, .7]]) { P.push(Math.cos(a) * x, y, Math.sin(a) * x); N.push(0, 1, 0); UV.push(u, v); C.push(.95, .95, .95); } I.push(b0, b0 + 1, b0 + 2, b0 + 1, b0 + 3, b0 + 2); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(UV, 2)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); g.setIndex(I); return g;
}
function trunkGeometry(h, r) { const g = new T.CylinderGeometry(r * .10, r, h * .9, 9, 7), p = g.attributes.position, c = []; g.translate(0, h * .47 - .3, 0); for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = y < .5 ? 1 + (.5 - y) * .55 : 1; p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); const s = y < .15 ? 1.5 : y > 3 ? .55 : .85; c.push(s, s, s); } g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 2, uv.getY(i) * h / 2); g.computeVertexNormals(); return g; }
export const SPEC = [{ h:9.5, r:2.55, whorls:21, per:8, segL:3, seed:3, droop:1.15, base:1.0, tr:.20 }, { h:12.5, r:2.25, whorls:26, per:7, segL:3, seed:8, droop:1.5, base:1.5, tr:.23 }];
const dummy = new T.Object3D(), col = new T.Color();
export class Pool { // instanced mesh whose instances are re-chosen from a sorted list as the sleigh moves
  constructor(scene, geo, mat, cap, { cast = false, receive = false } = {}) { this.m = new T.InstancedMesh(geo, mat, cap); this.m.instanceMatrix.setUsage(T.DynamicDrawUsage); this.m.frustumCulled = false; this.m.castShadow = cast; this.m.receiveShadow = receive; this.m.count = 0; this.cap = cap; scene.add(this.m); }
  begin() { this.n = 0; } push(mat, c) { if (this.n < this.cap) { this.m.setMatrixAt(this.n, mat); if (c) this.m.setColorAt(this.n, c); this.n++; } } end() { this.m.count = this.n; this.m.instanceMatrix.needsUpdate = true; if (this.m.instanceColor) this.m.instanceColor.needsUpdate = true; this.m.visible = this.n > 0; }
}
export class Forest {
  constructor(scene, renderer, keep) {
    this.items = []; const R = rng(77), clear = [];
    for (let s = -40; s < LENGTH + 480; s += 2.1) { const k = SECTIONS[sectionAt(s)].id, meadow = noise(s / 70, 4.4);
      const D = { depart:[.30, 13, 75], forest:[1.25, 6.9, 60], alpine:[.30, 10, 95], village:[.30, 40, 90], frozen:[.62, 11, 100], finale:[.95, 8, 85] }[k]; let dens = D[0], near = D[1];
      if (k === 'forest') { if (meadow > .42) { dens = .45; near = 20; } } if (inR(LAKES, s, 10)) near = 80; if (inR(BRIDGES, s, 6)) { near = 22; dens *= .6; } if (k === 'finale' && s > 4840) { near = 46; dens = 1.1; } if (s < 130) { near = 30; dens = .7; } if (k === 'alpine' && meadow > .1) dens *= .35;
      for (const sd of [-1, 1]) for (let q = 0; q < 2; q++) if (R() < dens * .62) { const f = Math.pow(R(), q ? 1.1 : 2.1), u = sd * (near + f * (D[2] - near * .3)) + (R() - .5) * 2, ss = s + R() * 2; if (keep && !keep(ss, u)) continue; const p = place(ss, u), sc = .62 + R() * .72 + (Math.abs(u) > 25 ? .18 : 0); this.items.push({ s:ss, u, x:p.x, y:p.y - .15, z:p.z, sc, sy:sc * (.9 + R() * .25), r:R() * 6.28, v:+(R() < .45), t:.86 + R() * .2 }); } }
    this.items.sort((a, b) => a.s - b.s); this.near = 40; this.mid = 85;
    this.P = SPEC.map((q, i) => { const hi = firGeometry(q), lo = firGeometry({ ...q, whorls:15, per:5, segL:1, seed:q.seed + 1 }), tr = trunkGeometry(q.h, q.tr); return { hi:new Pool(scene, hi, M.fir, 90, { cast:true }), tr:new Pool(scene, tr, M.bark, 90, { cast:true, receive:true }), lo:new Pool(scene, lo, M.fir, 260), imp:new Pool(scene, this.impGeo(q), this.bake(renderer, hi, tr, q), 1100), q }; });
    this.last = -99;
  }
  impGeo(q) { const g = new T.PlaneGeometry(q.r * 2.7, q.h * 1.08); g.translate(0, q.h * .53, 0); return g; }
  bake(renderer, geo, tr, q) { // photograph the detailed tree once for the distant billboards
    const rt = new T.WebGLRenderTarget(256, 512, { type:T.HalfFloatType, generateMipmaps:true, minFilter:T.LinearMipmapLinearFilter, samples:4 }), sc = new T.Scene(), w = q.r * 1.35, c = new T.OrthographicCamera(-w, w, q.h * 1.07, -.01 * q.h, .1, 40); c.position.set(0, 0, 20);
    const a = new T.MeshBasicMaterial({ map:tex.fir, alphaTest:.4, side:T.DoubleSide, vertexColors:true }); sc.add(new T.Mesh(geo, a), new T.Mesh(tr, new T.MeshBasicMaterial({ map:tex.bark, vertexColors:true }))); const tm = renderer.toneMapping, cc = new T.Color(), ca = renderer.getClearAlpha(); renderer.getClearColor(cc); renderer.toneMapping = T.NoToneMapping; renderer.setClearColor(0x8a959c, 0); renderer.setRenderTarget(rt); renderer.clear(); renderer.render(sc, c); renderer.setRenderTarget(null); renderer.toneMapping = tm; renderer.setClearColor(cc, ca);
    return patch(new T.MeshLambertMaterial({ map:rt.texture, alphaTest:.35, alphaToCoverage:true }), 'imp', { fNormal:'normal=normalize(vec3(0.,.55,.75)+(viewMatrix*vec4(0.,.5,0.,0.)).xyz+normalize((viewMatrix*vec4(sunDir,0.)).xyz)*.25);', fColor:'diffuseColor.rgb*=1.12;' });
  }
  update(s, cam, q, force) {
    if (!force && Math.abs(s - this.last) < 3) return; this.last = s; for (const p of this.P) for (const k of ['hi', 'tr', 'lo', 'imp']) p[k].begin(); const N2 = (this.near * q) ** 2, M2 = (this.mid * q) ** 2, F = 430;
    let i = 0, j = this.items.length; while (i < j) { const m = i + j >> 1; if (this.items[m].s < s - 34) i = m + 1; else j = m; }
    for (; i < this.items.length; i++) { const t = this.items[i]; if (t.s > s + F) break; const dx = t.x - cam.x, dz = t.z - cam.z, d2 = dx * dx + dz * dz, p = this.P[t.v]; dummy.position.set(t.x, t.y, t.z); dummy.scale.set(t.sc, t.sy, t.sc); const near = d2 < N2; col.setRGB(t.t, t.t, t.t);
      if (d2 < M2) { dummy.rotation.set(0, t.r, 0); dummy.updateMatrix(); if (near && p.hi.n < p.hi.cap) { p.hi.push(dummy.matrix, col); p.tr.push(dummy.matrix); } else p.lo.push(dummy.matrix, col); } else { dummy.rotation.set(0, Math.atan2(-dx, -dz), 0); dummy.updateMatrix(); p.imp.push(dummy.matrix, col); } }
    for (const p of this.P) for (const k of ['hi', 'tr', 'lo', 'imp']) p[k].end();
  }
}
