// Proves the ride is fair: a sensible driver can clear every obstacle on every difficulty, and the rules behave as described in the README.
import test from 'node:test'; import assert from 'node:assert/strict';
import { Sim } from '../site/src/sim.js'; import { buildLevel } from '../site/src/level.js'; import { DIFF, LANE, FINISH, SECTIONS } from '../site/src/config.js'; import { ground, roadY, curve, slope, inR, BRIDGES, LAKES } from '../site/src/route.js';
// driver that only knows what the signs tell it, after a human reaction delay
function drive(diff, { react = .75, ignore = () => false, opt = {}, noDuck = false, noFive = false, dt = 1 / 72, stop = 900 } = {}) {
  const log = {}, todo = []; let steerTo = 0, duckAt = null; const sim = new Sim(diff, { ...opt, on: (n, d, s) => { log[n] = (log[n] || 0) + 1; if (n === 'warn' && !ignore(d)) todo.push([s.t + react, d]); if (n === 'elfOpen' && !noFive) todo.push([s.t + react, d]); } });
  while (sim.state === 'ride' && sim.t < stop) {
    for (const x of todo) if (x[0] <= sim.t && !x[2]) { x[2] = 1; const e = x[1]; if (e.t === 'turn') steerTo = e; if (e.t === 'duck') duckAt = e; if (e.t === 'elf' && e.st === 2) sim.highFive(e, 0); }
    if (steerTo && steerTo.s < sim.s - 1) steerTo = 0; const goal = steerTo ? steerTo.dir * LANE : 0, duck = !noDuck && duckAt && Math.abs(duckAt.s - sim.s) < sim.v * .8 ? 1 : 0; sim.step(dt, { steer: Math.max(-1, Math.min(1, (goal - sim.u) * .9)), duck });
  }
  return { sim, log };
}
for (const d of ['easy', 'medium', 'hard', 'scenic']) test(`${d}: a careful driver finishes without a crash`, () => { const { sim, log } = drive(d); console.log(d, 'time', (sim.t / 60).toFixed(1) + 'min', 'score', sim.score, 'max', sim.max, 'events', sim.ev.length, JSON.stringify(sim.ev.reduce((a, e) => (a[e.t] = (a[e.t] || 0) + 1, a), {}))); assert.equal(sim.state, 'done'); assert.equal(sim.crashes, 0); assert.ok(sim.score / sim.max > .72, 'good run earns gold'); assert.ok(log.section === 5); });
test('hard is still beatable with slow 1.1s reactions', () => assert.equal(drive('hard', { react: 1.1 }).sim.state, 'done'));
test('low frame rates do not change the outcome', () => { for (const dt of [1 / 30, 1 / 120]) assert.equal(drive('hard', { dt }).sim.crashes, 0); });
test('speed setting 60%..130% stays fair', () => { for (const speed of [.6, .8, 1.3]) for (const d of ['easy', 'medium', 'hard']) assert.equal(drive(d, { opt: { speed } }).sim.crashes, 0, d + speed); });
test('hands off: easy never ends the game, hard does, medium uses three lives', () => {
  const none = { ignore: () => true, noFive: true }; const e = drive('easy', none).sim; assert.equal(e.state, 'done'); const h = drive('hard', none).sim; assert.equal(h.state, 'dead'); assert.equal(h.crashes, 1); const m = drive('medium', none).sim; assert.equal(m.state, 'over'); assert.equal(m.crashes, 3);
});
test('auto-steer clears every turn hands-free', () => { for (const d of ['easy', 'medium', 'hard']) { const { sim } = drive(d, { ignore: e => e.t === 'turn', opt: { autoSteer: true } }); assert.equal(sim.crashes, 0, d); } });
test('scenic mode cannot be failed', () => { const { sim, log } = drive('scenic', { ignore: () => true, noFive: true }); assert.equal(sim.state, 'done'); assert.ok(!log.crash && !log.over && !log.dead); });
test('checkpoint resume and restart reset state', () => { const { sim } = drive('medium', { ignore: e => e.s > 1700, noDuck: false }); assert.equal(sim.state, 'over'); const cp = sim.cp.s; sim.resume(); assert.equal(sim.state, 'ride'); assert.equal(sim.s, cp); assert.equal(sim.lives, 3); assert.ok(cp > SECTIONS[1].from); sim.restart(); assert.equal(sim.s, 0); assert.equal(sim.score, 0); assert.ok(sim.ev.every(e => e.st === 0)); });
test('scoring: points and streak bonus', () => { const s = new Sim('easy'); const el = s.ev.filter(e => e.t === 'elf').slice(0, 5); el.forEach(e => s.highFive(e, 0)); assert.equal(s.score, 100 + 110 + 120 + 130 + 140 + 500); assert.ok(s.ach.has('hero')); assert.equal(s.highFive(el[0], 0), false); });
test('levels: sign spacing, no challenges on bridges, both directions and sides used', () => {
  for (const d of ['easy', 'medium', 'hard']) { const D = DIFF[d], ev = buildLevel(D), must = ev.filter(e => e.t === 'turn' || e.t === 'duck'); for (let i = 1; i < must.length; i++) assert.ok((must[i].s - must[i - 1].s) / D.speed > 2.3, `${d} gap ${i}`); for (const e of must) { assert.ok(!inR(BRIDGES, e.s, 10)); assert.ok(e.s < FINISH - 50); if (e.kind === 'ditch') assert.ok(!inR(LAKES, e.s)); }
    for (const x of [-1, 1]) { assert.ok(ev.some(e => e.t === 'turn' && e.dir === x)); assert.ok(ev.some(e => e.t === 'elf' && e.side === x)); } } });
test('comfort: bends and slopes stay gentle, terrain is finite', () => { let mc = 0, ms = 0; for (let s = 0; s < 5200; s += 2) { mc = Math.max(mc, Math.abs(curve(s))); ms = Math.max(ms, Math.abs(slope(s))); for (const u of [-150, -20, -3, 0, 3, 20, 150]) assert.ok(Number.isFinite(ground(s, u))); assert.ok(Math.abs(ground(s, 0) - roadY(s)) < .4 || inR(BRIDGES, s, 4)); } console.log('min bend radius', (1 / mc).toFixed(0), 'm, max slope', ms.toFixed(2)); assert.ok(mc * 17.5 * 1.13 * 57.3 < 11, 'yaw under 11 deg/s'); assert.ok(ms < .3); });
