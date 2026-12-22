// Builds the challenge list for a difficulty. Deterministic, so high scores are comparable.
import { DIFF, SECTIONS, LANE, FINISH, sectionAt } from './config.js';
import { rng, BRIDGES, inR, LAKES } from './route.js';
const KINDS = { depart:['snowbank','boulder'], forest:['tree','log','boulder','tree','snowman'], alpine:['boulder','snowbank','tree','ditch','snowman'], village:['snowman','snowbank'], frozen:['ditch','boulder','snowbank','log','snowman'], finale:['tree','snowbank','boulder','snowman'] };
const RELAX = [[1470, 1590], [1600, 1650], [3480, 3560], [4425, 4520], [4990, 5300]];      // scenic breathers with no challenges
export function buildLevel(diff, speedMul = 1) {
  const D = typeof diff === 'string' ? DIFF[diff] : diff, R = rng({ scenic: 5, easy: 11, medium: 23, hard: 37 }[D.id]), V = D.speed * speedMul, ev = [];
  const free = s => !inR(RELAX.map(([a, b]) => ({ a, b })), s, 0) && !inR(BRIDGES, s, 14);
  const add = e => (e.id = ev.length, ev.push(e), e);
  // tutorial, spaced by time so it works at every speed
  const T0 = 96; let s = T0;
  if (D.density) { add({ t:'turn', s: s = T0 + V * 13, dir: -1, kind:'snowbank', tut:1 }); add({ t:'turn', s: s += V * 7.5, dir: 1, kind:'snowbank', tut:1 }); add({ t:'duck', s: s += V * 10, fall:0, tut:1 }); add({ t:'elf', s: s += V * 8.5, side: -1, tut:1 }); }
  else add({ t:'elf', s: s = 330, side: -1, tut:1 });
  s = Math.max(s + V * 4, 480);
  let last = 0, run = 0, sinceElf = 0, sincePres = 0, side = 1, duckDebt = 0;
  while (s < FINISH - 90) {
    const sec = SECTIONS[sectionAt(s)].id;
    if (!free(s)) { s += 6; continue; }
    const vil = sec === 'village', gap = D.gap * (vil ? .82 : 1) * (.88 + R() * .34);
    let kind;
    if (!D.density) kind = R() < .62 ? 'elf' : 'present';
    else {
      const wE = (vil ? 1.5 : .34) + sinceElf * .13, wP = (vil ? .55 : .12) + sincePres * .05, noDuck = vil || inR(LAKES, s, 10), wD = noDuck ? 0 : D.duckShare * 1.7 + duckDebt * .12, wT = vil ? .5 : .9 + (D.id === 'hard' ? .3 : 0); let r = R() * (wE + wP + wD + wT);
      kind = (r -= wE) < 0 ? 'elf' : (r -= wP) < 0 ? 'present' : (r -= wD) < 0 ? 'duck' : 'turn';
    }
    if (kind === 'elf') { side = R() < .72 ? -side : side; add({ t:'elf', s, side }); sinceElf = 0; sincePres++; if (vil && R() < .35 && free(s + V * D.elfTime * 1.5)) { s += V * D.elfTime * 1.5; side = -side; add({ t:'elf', s, side }); } }
    else if (kind === 'present') { const d = [-1, 0, 1][Math.floor(R() * 3)]; add({ t:'present', s, u: d * LANE * .8 }); sincePres = 0; sinceElf++; if (R() < .4) add({ t:'present', s: s + 14, u: d * LANE * .8 }); }
    else if (kind === 'duck') { add({ t:'duck', s, fall: +(R() < (D.id === 'hard' ? .6 : D.id === 'medium' ? .42 : .25)) }); sinceElf++; sincePres++; duckDebt = 0; }
    else {
      let dir = R() < .5 ? -1 : 1; if (dir === last && ++run >= 2) { dir = -dir; run = 0; } last = dir; const ks = KINDS[sec].filter(k => k !== 'ditch' || !inR(LAKES, s, 30)); const k = ks[Math.floor(R() * ks.length)];
      add({ t:'turn', s, dir, kind: k }); sinceElf++; sincePres++; duckDebt++;
      if (R() < .34) add({ t:'present', s: s + 1, u: dir * LANE, bonus:1 });
      if (R() < D.combo) { const s2 = s + V * (D.id === 'hard' ? 2.5 : 3.4); if (free(s2) && s2 < FINISH - 90) { s = s2; if (R() < .5 && !inR(LAKES, s, 10) && !vil) add({ t:'duck', s, fall: 0, combo:1 }); else { dir = -dir; last = dir; add({ t:'turn', s, dir, kind: ks[Math.floor(R() * ks.length)], combo:1 }); } } }
    }
    s += V * gap + (kind === 'elf' ? V * D.elfTime * .5 : 0);
  }
  if (D.density) add({ t:'elf', s: FINISH - 60, side: 1 });
  ev.sort((a, b) => a.s - b.s); ev.forEach((e, i) => e.id = i);
  return ev;
}
// the best score a perfect run could get: used to grade trophies
export function maxScore(ev, D) { let n = 0, el = 0; for (const e of ev) n += e.t === 'elf' ? (el++, 100) : e.t === 'duck' ? 50 : e.t === 'turn' ? 75 : 150; return (n + Math.floor(el / 5) * 500) * D.mult + (D.density ? SECTIONS.length * 500 : 0) + 1000; }
