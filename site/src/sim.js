// The rules of the ride. Knows nothing about graphics, audio or WebXR: it takes an input object, emits events, and can be run headless by the tests.
import { DIFF, PTS, SECTIONS, LANE, ROAD, HALF, FINISH, sectionAt } from './config.js';
import { buildLevel, maxScore } from './level.js';
import { clamp, lerp } from './route.js';
export class Sim {
  constructor(diff, opt = {}) { this.D = DIFF[diff]; this.opt = { speed:1, duckSens:1, autoSteer:false, ...opt }; this.cb = opt.on || (() => {}); this.restart(); }
  restart() {
    Object.assign(this, { s:0, u:0, vu:0, v:0, t:0, score:0, lives:this.D.lives, streak:0, turns:0, ducks:0, fives:0, crashes:0, presents:0, bestStreak:0, turnRun:0, bestTurnRun:0, invuln:0, slow:0, state:'ride', sec:0, secCrash:0, idleT:9, ach:new Set() });
    this.ev = buildLevel(this.D, this.opt.speed).map(e => ({ ...e, st:0 })); this.max = maxScore(this.ev, this.D); this.cp = { s:0, score:0, streak:0 }; this.emit('start');
  }
  emit(n, d) { this.cb(n, d, this); }
  get speed() { return this.D.speed * this.opt.speed; }
  add(p, why, raw) { const n = Math.round(raw ? p : p * this.D.mult); this.score = Math.max(0, this.score + n); this.emit('points', { n, why }); return n; }
  award(k) { if (!this.ach.has(k)) { this.ach.add(k); this.emit('ach', k); } }
  /** inp: { steer:-1..1, brake:0..1, duck:0..1 (1 = head lowered by the required amount), go:bool } */
  step(dt, inp) {
    if (this.state !== 'ride') return; dt = Math.min(dt, .1); this.t += dt; const D = this.D;
    // speed: smooth, never jerky
    const sec = SECTIONS[sectionAt(this.s)].id, zone = sec === 'alpine' ? 1.13 : sec === 'depart' ? .9 : sec === 'village' ? .94 : 1;
    let vt = this.speed * zone * (1 - .55 * clamp(inp.brake || 0)); if (this.slow > 0) { this.slow -= dt; vt *= .5; } if (inp.go === false) vt = 0; if (this.s > FINISH - 42) vt *= clamp((FINISH + 3 - this.s) / 45, .1, 1);
    this.v += (vt - this.v) * (1 - Math.exp(-dt * (vt < this.v ? 1.5 : .8))); this.s += this.v * dt; if (this.invuln > 0) this.invuln -= dt;
    // steering
    const next = this.ev.find(e => e.t === 'turn' && e.st < 2 && e.s > this.s - 1), pres = this.ev.find(e => e.t === 'present' && e.st < 2 && e.s > this.s), auto = this.opt.autoSteer || D.assist >= 1, K = auto ? 1 : D.assist;
    let want = null; if (next && next.s - this.s < this.v * 3.4) want = next.dir * LANE; else if (auto && pres && pres.s - this.s < this.v * 3) want = pres.u; else if (Math.abs(this.u) > .25) want = 0;
    const vmax = 3.3 + this.speed * .13, st = clamp(inp.steer || 0, -1, 1), grip = 1 - Math.exp(-dt * 5); let target = st * vmax * (auto ? .25 : 1);
    if (want !== null && K > 0) { const m = auto ? 4.4 : 2.6, h = clamp((want - this.u) * (auto ? 1.8 : 1.1), -m, m), own = Math.min(1, Math.abs(st) * 1.6), agree = st * h >= 0 || !next || next.s - this.s > this.v * 3; target += h * K * (auto ? 1 : agree ? 1 - own * .4 : next && next.s - this.s < this.v * 1.5 ? 1.1 : .5); }
    this.vu += (target - this.vu) * grip; this.u += this.vu * dt; const edge = ROAD - HALF + .25; if (Math.abs(this.u) > edge) { if (this.invuln <= 0 && Math.abs(this.vu) > 1.2) this.emit('edge'); this.u = clamp(this.u, -edge, edge); this.vu *= .2; }
    // section changes are checkpoints
    const k = sectionAt(this.s); if (k !== this.sec) { this.closeSection(); this.sec = k; this.secCrash = 0; this.cp = { s: SECTIONS[k].from + 1, score:this.score, streak:this.streak }; this.emit('section', k); }
    const warnD = D.warn * this.speed;
    for (const e of this.ev) {
      if (e.st >= 3) continue; const d = e.s - this.s; if (d > Math.max(95, warnD + 40)) break;
      if (e.st === 0 && d < (e.t === 'elf' ? 60 : warnD)) { e.st = 1; this.emit('warn', e); }
      if (e.t === 'turn') { if (d < 1.7 && e.st < 2) { e.st = 2; this.hitTurn(e); } }
      else if (e.t === 'duck') { if (d < Math.max(1.4, this.v * .16)) { if ((inp.duck || 0) >= 1) e.ok = 1; } if (d < -Math.max(.8, this.v * .07) && e.st < 2) { e.st = 2; this.hitDuck(e); } }
      else if (e.t === 'present') { if (d < 1.2 && e.st < 2) { e.st = 2; if (Math.abs(this.u - e.u) < 1.35 || e.touched) this.takePresent(e); } }
      else if (e.t === 'elf') { if (d < .0 && e.st < 2) { e.st = 2; e.win = D.elfTime; e.open = this.t; this.emit('elfOpen', e); } if (e.st === 2 && this.t - e.open > e.win) { e.st = 3; if (!e.done) { this.streak = 0; this.emit('elfMiss', e); } } }
      if (d < -30) e.st = Math.max(e.st, e.t === 'elf' ? e.st : 3);
    }
    if (this.s >= FINISH) this.finish();
  }
  closeSection() { if (this.D.density && !this.secCrash) { this.add(PTS.section, 'section', true); this.emit('cleanSection', this.sec); } }
  blocked(e) { return e.dir < 0 ? this.u + HALF - (-1.05) : 1.05 - (this.u - HALF); }          // overlap in metres; <=0 is clear
  hitTurn(e) {
    const o = this.D.assist >= 1 ? -1 : this.blocked(e);
    if (o <= 0 || this.invuln > 0 && o < 9 && this.invuln > 0) { if (o > 0) return; this.turns++; this.turnRun++; this.bestTurnRun = Math.max(this.bestTurnRun, this.turnRun); if (this.turnRun >= 8) this.award('whisper'); this.add(PTS.turn, 'turn'); this.emit('turnOk', e); }
    else if (o < .5) { this.add(-25, 'brush', true); this.emit('brush', e); this.nudge(e); }
    else this.crash(e);
  }
  nudge(e) { this.vu = e.dir * 3.2; }
  hitDuck(e) {
    if (e.ok || this.opt.autoDuck || this.D.assist >= 1) { this.ducks++; if (this.ducks >= 5) this.award('branch'); this.add(PTS.duck, 'duck'); this.emit('duckOk', e); return; }
    if (this.invuln > 0) return; e.bonk = 1; this.emit('bonk', e); if (this.D.crash === 'bump') { this.streak = 0; return; } this.crash(e, true);
  }
  crash(e, bonk) {
    this.crashes++; this.secCrash++; this.streak = 0; this.turnRun = 0; this.award('aint'); this.slow = this.D.crash === 'bump' ? 1.4 : 2; this.invuln = this.D.crash === 'bump' ? 1.2 : 3; if (!bonk) this.nudge(e);
    const m = this.D.crash; if (m === 'life') { this.add(-100, 'crash', true); this.lives--; }
    this.emit('crash', { e, bonk });
    if (m === 'life') { if (this.lives <= 0) { this.state = 'over'; this.emit('over'); } else if (this.lives === 1) this.emit('lastLife'); } else if (m === 'end') { this.lives = 0; this.state = 'dead'; this.emit('dead'); }
  }
  takePresent(e) { if (e.done) return; e.done = 1; e.st = 3; this.presents++; this.add(PTS.present, 'present'); this.emit('present', e); }
  highFive(e, hand) { if (e.done || e.st > 2) return false; e.done = 1; this.fives++; this.streak++; this.bestStreak = Math.max(this.bestStreak, this.streak); const n = this.add(PTS.elf + Math.min(4, (this.streak - 1) % 5) * 10, 'elf'); this.emit('five', { e, hand, n, streak:this.streak }); if (this.streak % 5 === 0) { this.award('hero'); this.add(PTS.streak, 'streak'); this.emit('streak', this.streak); } return true; }
  resume() { // carry on from the last checkpoint
    this.s = this.cp.s; this.score = this.cp.score; this.streak = 0; this.lives = this.D.lives; this.u = this.vu = this.v = 0; this.secCrash = 1; this.invuln = 3; this.slow = 0; this.state = 'ride';
    for (const e of this.ev) if (e.s > this.s) Object.assign(e, { st:0, ok:0, done:0, bonk:0, touched:0 }); this.emit('resume');
  }
  finish() { this.state = 'done'; this.closeSection(); this.add(PTS.journey, 'journey', true); this.award('driver'); if (this.D.density) { if (!this.crashes) this.award('fav'); if (!this.presents) this.award('cause'); if (this.D.id === 'hard') this.award('fast'); } const f = clamp(this.score / this.max); this.emit('finish', { frac:f }); }
  get progress() { return clamp(this.s / FINISH); }
}
