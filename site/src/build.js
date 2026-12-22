// Small modelling kit: merge coloured primitives into one geometry (position, normal, color, glow)
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { noise } from './route.js';
const c = new T.Color(), m4 = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), v = new T.Vector3(), one = new T.Vector3(1, 1, 1);
export const C = { log:'#94603a', logD:'#6b4024', snow:'#e6edf7', stone:'#77757a', red:'#b3141c', green:'#1d5a2c', gold:'#ffc04a', warm:'#ffb65a', white:'#f2f0ec', plaster:'#e9dfcf', dark:'#2a1b14', ice:'#b9d9f2', blue:'#5aa8ff', lime:'#6fe07a', pink:'#ff6b6b' };
export const FAIRY = ['#ff4a3a', '#ffc04a', '#57e06a', '#58a6ff', '#ffb65a'];
export class Geo {
  constructor() { this.p = []; }
  add(g, col, pos = [0, 0, 0], rot = [0, 0, 0], scl = 1, glow = 0, shade = null) {
    g = g.index ? g.toNonIndexed() : g.clone(); for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k); g.morphAttributes = {};
    g.applyMatrix4(m4.compose(v.set(...pos), q.setFromEuler(e.set(...rot)), typeof scl === 'number' ? new T.Vector3(scl, scl, scl) : new T.Vector3(...scl)));
    const n = g.attributes.position.count, a = new Float32Array(n * 3), w = new Float32Array(n).fill(glow), P = g.attributes.position, N = g.attributes.normal; c.set(col);
    for (let i = 0; i < n; i++) { const f = shade ? shade(P.getX(i), P.getY(i), P.getZ(i), N.getY(i)) : 1; if (typeof f === 'number') { a[i * 3] = c.r * f; a[i * 3 + 1] = c.g * f; a[i * 3 + 2] = c.b * f; } else { a[i * 3] = f.r; a[i * 3 + 1] = f.g; a[i * 3 + 2] = f.b; } }
    g.setAttribute('color', new T.BufferAttribute(a, 3)); g.setAttribute('glow', new T.BufferAttribute(w, 1)); this.p.push(g); return this;
  }
  box(w, h, d, col, pos, rot, glow, shade) { return this.add(new T.BoxGeometry(w, h, d), col, pos, rot, 1, glow, shade); }
  cyl(r0, r1, h, col, pos, rot, glow, seg = 10, shade) { return this.add(new T.CylinderGeometry(r0, r1, h, seg), col, pos, rot, 1, glow, shade); }
  ball(r, col, pos, glow, scl = 1, seg = 10) { return this.add(new T.SphereGeometry(r, seg, Math.max(5, seg * .7 | 0)), col, pos, [0, 0, 0], scl, glow); }
  light(col, pos, r = .045) { return this.add(new T.OctahedronGeometry(r, 0), col, pos, [0, 0, 0], [1, 1.35, 1], 2); }
  tube(pts, r, col, glow = 0, seg = 24, rad = 7) { return this.add(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p => new T.Vector3(...p))), seg, r, rad), col, undefined, undefined, 1, glow); }
  merge(o, pos, rot, scl = 1) { const g = o.clone(); g.applyMatrix4(m4.compose(v.set(...pos), q.setFromEuler(e.set(...(rot || [0, 0, 0]))), new T.Vector3(scl, scl, scl))); this.p.push(g); return this; }
  done() { const g = mergeGeometries(this.p); this.p = []; g.computeBoundingSphere(); return g; }
}
export function lump(rx, ry, rz, col, { seed = 1, amp = .16, f = 1.1, detail = 3, snow = 1 } = {}) { // boulders, mounds, drifts
  const g = new T.IcosahedronGeometry(1, detail), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), n = 1 + amp * (noise(x * f * 1.7 + seed * 7 + z * 2, y * f * 1.7 + z * f) + .5 * noise(x * f * 4 + z * 3, y * f * 4 + seed * 3 - z * 3)); P.setXYZ(i, x * n * rx, y * n * ry, z * n * rz); } g.computeVertexNormals();
  // smooth normals on the non-indexed icosphere
  const map = new Map(), N = g.attributes.normal, k = i => `${P.getX(i).toFixed(3)},${P.getY(i).toFixed(3)},${P.getZ(i).toFixed(3)}`; for (let i = 0; i < P.count; i++) { const K = k(i), a = map.get(K) || [0, 0, 0]; a[0] += N.getX(i); a[1] += N.getY(i); a[2] += N.getZ(i); map.set(K, a); } for (let i = 0; i < P.count; i++) { const a = map.get(k(i)), l = Math.hypot(...a); N.setXYZ(i, a[0] / l, a[1] / l, a[2] / l); }
  const A = new T.Color(col), S = new T.Color(C.snow), t = new T.Color(); return { g, shade:(x, y, z, ny) => { const s = snow ? Math.max(0, Math.min(1, (ny - .30 + .25 * noise(x * 3, z * 3)) * 4)) : 0; t.copy(A).multiplyScalar(.75 + .35 * noise(x * 2 + y * 3, z * 2) + .15 * ny); return t.lerp(S, s).clone(); } };
}
export function gable(w, h, th, d, bevel = .1) { const s = new T.Shape(); s.moveTo(-w, 0); s.quadraticCurveTo(-w * .5, h * .52, 0, h); s.quadraticCurveTo(w * .5, h * .52, w, 0); s.lineTo(w - .05, -th * .55); s.lineTo(0, h - th); s.lineTo(-w + .05, -th * .55); const g = new T.ExtrudeGeometry(s, { depth:d - bevel * 2, bevelEnabled:true, bevelSize:bevel, bevelThickness:bevel, bevelSegments:2, curveSegments:5 }); g.translate(0, 0, -d / 2 + bevel); return g; }
