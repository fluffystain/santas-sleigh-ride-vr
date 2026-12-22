// The route: a smooth winding path plus the terrain cross-section around it. Pure maths, shared by game, scenery and tests.
import { LENGTH, ROAD, sectionAt } from './config.js';
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const rng = seed => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const h2 = (x, y) => { let h = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967295; };
export const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b); return ((h2(i, j) * (1 - u) + h2(i + 1, j) * u) * (1 - v) + (h2(i, j + 1) * (1 - u) + h2(i + 1, j + 1) * u) * v) * 2 - 1; };
export const fbm = (x, y) => noise(x, y) * .58 + noise(x * 2.1 + 7, y * 2.1) * .28 + noise(x * 4.3, y * 4.3 + 3) * .14;

// --- landmarks ------------------------------------------------------------------------------------
export const BRIDGES = [{ a: 1375, b: 1435 }, { a: 3955, b: 4025 }];       // ravine crossings
export const LAKES = [{ a: 3500, b: 3880 }, { a: 4090, b: 4310 }];         // the road runs on the ice
export const inR = (list, s, pad = 0) => list.some(r => s > r.a - pad && s < r.b + pad);

// --- centre line ----------------------------------------------------------------------------------
const STEP = 2, N = Math.ceil((LENGTH + 700) / STEP) + 2, X = new Float64Array(N), Y = new Float64Array(N), Z = new Float64Array(N), H = new Float64Array(N);
// heading: bounded sum of slow waves => always broadly heading "north", never crosses itself
const heading = s => { const w = smooth(40, 200, s) * (1 - smooth(4850, 5050, s)); const bends = Math.sin(s / 118) * .40 + Math.sin(s / 61 + 1.3) * .13 + Math.sin(s / 263 + .6) * .22;
  const alpine = smooth(1560, 1680, s) * (1 - smooth(2460, 2560, s)); return w * bends * (1 - .12 * alpine); };
const KEYS = [[0, 0], [160, 0], [330, 5], [520, 2], [700, 9], [860, 3], [1050, 12], [1220, 5], [1360, 9], [1450, 9], [1560, 20], [1660, 24], [1760, 10], [1880, -8], [1980, -4], [2090, -20], [2210, -38], [2300, -34], [2420, -50], [2560, -56], [2760, -55], [3000, -53], [3200, -56], [3380, -58], [3480, -62], [3900, -62], [3945, -61], [4035, -61], [4080, -63], [4320, -63], [4430, -58], [4560, -50], [4680, -54], [4820, -47], [4960, -46], [5300, -46], [6000, -46]];
const height = s => { let i = 0; while (i < KEYS.length - 2 && KEYS[i + 1][0] < s) i++; const p = k => KEYS[clamp(k, 0, KEYS.length - 1)], [x0, y0] = p(i), [x1, y1] = p(i + 1), t = clamp((s - x0) / (x1 - x0)), d = k => { const a = p(k - 1), b = p(k + 1); return (b[1] - a[1]) / Math.max(1, b[0] - a[0]); };
  const m0 = d(i) * (x1 - x0), m1 = d(i + 1) * (x1 - x0), t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * m1; };
for (let i = 1; i < N; i++) { const h = heading((i - .5) * STEP); X[i] = X[i - 1] + Math.sin(h) * STEP; Z[i] = Z[i - 1] - Math.cos(h) * STEP; }
for (let i = 0; i < N; i++) { Y[i] = height(i * STEP); H[i] = heading(i * STEP); }
const at = (A, s) => { const f = clamp(s / STEP, 0, N - 1.001), i = Math.floor(f); return A[i] + (A[i + 1] - A[i]) * (f - i); };
export const roadX = s => at(X, s) + (s < 0 ? 0 : 0), roadY = s => at(Y, s), roadZ = s => s < 0 ? -s : at(Z, s), roadH = s => s < 0 ? 0 : at(H, s);
export const slope = s => (roadY(s + 3) - roadY(s - 3)) / 6;
export const curve = s => (roadH(s + 4) - roadH(s - 4)) / 8;

// --- terrain --------------------------------------------------------------------------------------
export function ground(s, u) {               // height of the snow at distance s along, u metres right of centre
  const a = Math.abs(u), y = roadY(s), h = roadH(s), wx = roadX(s) + Math.cos(h) * u, wz = roadZ(s) + Math.sin(h) * u, off = Math.max(0, a - ROAD);
  let lake = 0; for (const l of LAKES) lake = Math.max(lake, smooth(l.a - 24, l.a + 14, s) * (1 - smooth(l.b - 14, l.b + 24, s)));
  let rav = 0; for (const b of BRIDGES) rav = Math.max(rav, smooth(b.a - 3, b.a + 8, s) * (1 - smooth(b.b - 8, b.b + 3, s)));
  const k = sectionAt(s), alp = smooth(1560, 1700, s) * (1 - smooth(2400, 2580, s)), vil = smooth(2520, 2620, s) * (1 - smooth(3300, 3420, s)), start = 1 - smooth(120, 260, s), end = smooth(4860, 4960, s);
  const flat = clamp(Math.max(vil * .85, start * .95, end * .95));
  const berm = .42 * Math.exp(-(((a - ROAD - .9) / .75) ** 2)) * (1 - lake) ;
  let hill = (fbm(wx / 62, wz / 62) * 5.2 + 2.1) * smooth(0, 34, off) + smooth(24, 150, off) * (16 + 12 * noise(wx / 150, wz / 150)) + fbm(wx / 9, wz / 9) * .34 * smooth(0, 5, off);
  hill = lerp(hill, hill * .12 + smooth(60, 150, off) * 10, flat);
  const side = Math.sign(u) * alp * .20 * off * (1 - smooth(60, 140, off) * .4);                    // cross-slope on the pistes
  let r = y + berm + hill * (1 - .35 * alp) + side;
  if (lake > 0) { const shore = 60 + 14 * noise(s / 40, u > 0 ? 3 : 9), ice = y - .02, edge = smooth(shore, shore + 34, a); r = lerp(r, lerp(ice, y + 1 + hill, edge), lake); }
  if (rav > 0) r -= rav * (15 + 4 * noise(s / 9, u / 14)) * (1 - smooth(70, 130, a) * .6);
  return r;
}
export function place(s, u, y = null) { const h = roadH(s); return { x: roadX(s) + Math.cos(h) * u, y: y === null ? ground(s, u) : y, z: roadZ(s) + Math.sin(h) * u, h }; }
export const onIce = s => inR(LAKES, s, 4), onBridge = s => inR(BRIDGES, s, 1);
