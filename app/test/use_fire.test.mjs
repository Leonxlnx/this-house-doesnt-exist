// Matches, lighter, candles. node app/test/use_fire.test.mjs [part of a name]
import { suite } from './interact.kit.mjs';
import { THREE, Y, box, make, merged, rod, thing } from './use_lib.test.mjs';
import match from '../src/behaviors/use_match.js';
import matchbox from '../src/behaviors/use_matchbox.js';
import lighter from '../src/behaviors/use_lighter.js';
import blow from '../src/behaviors/use_blow.js';
import target from '../src/behaviors/use_target.js';
import candle from '../src/behaviors/candle.js';
const { test, ok, near, say, run } = suite(), B = { use_match: match, use_matchbox: matchbox, use_lighter: lighter, use_blow: blow, use_target: target, candle };
const light = (k, at) => { const n = thing(k, 'candle', at, new THREE.CylinderGeometry(0.035, 0.035, 0.08, 20).translate(0, 0.04, 0), { mass: 0.4, mat: 'glass', behavior: ['use_target', 'use_blow', 'candle'] }); k.node('wick', [0, 0.085, 0], n, { fx: 'flame' }); return n; };
const matches = (k, at) => thing(k, 'matches', at, merged([[box(0.036, 0.0145, 0.054), 0, 0.00725], [box(0.0338, 0.0113, 0.053), 0, 0.0066, -0.02]]), { mass: 0.011, mat: 'cardboard', behavior: ['use_target', 'use_matchbox'] }, [[[0.036, 0.0145, 0.054], [0, 0.00725, 0]]]);

test('a match is taken, struck, lights a candle and goes out at the fingers', async () => {
  const seed = Math.random; Math.random = () => 0.5; const [k, x] = await make((k) => ({ c: light(k, [-0.15, Y + 0.0005, -0.8]), m: matches(k, [0.12, Y + 0.0005, -0.7]) }), B); k.stand(0, -0.2, [0.12, Y + 0.01, -0.7]); ok(k.hands.prompt === 'Take a match', k.hands.prompt); k.click(); k.seconds(0.7); const n = k.sys.grab.held; ok(n && n !== x.m, 'no match'); const m = k.inst('use_match', n), b = k.inst('use_matchbox'); ok(b.left === 20, 'count'); ok(b.tray && b.out > 0, 'the tray stays shut');
  k.look([0.12, Y + 0.012, -0.7]); k.frames(3); ok(k.hands.prompt === 'Strike match', k.hands.prompt); k.down('Mouse0'); k.seconds(0.9); k.up('Mouse0'); ok(m.lit, 'does not burn'); ok(k.flames[0]?.level === 1, 'no flame'); ok(k.heard('match') === 1, 'sound'); near(k.at(x.m).x, 0.12, 0.004, 'the box moved');
  k.look([-0.15, Y + 0.05, -0.8]); k.frames(20); ok(k.hands.prompt === 'Light candle', k.hands.prompt); const c = k.inst('candle'); k.down('Mouse2'); k.seconds(1.4); k.up('Mouse2'); ok(c.lit, 'candle does not burn'); ok(m.lit, 'match went out while lighting'); const before = m.burnt; k.seconds(3); near(m.burnt - before, 3 / 21, 0.01, 'burns too fast'); k.seconds(12); say('burnt', m.burnt.toFixed(2)); ok(!m.lit, 'burns the fingers'); near(m.burnt, 0.7, 0.03, 'where it went out'); ok(c.lit, 'candle'); Math.random = seed; k.clean();
});
test('waving puts a match out, E too, a burnt one does not light again', async () => {
  const [k, x] = await make((k) => ({ m: thing(k, 'match', [0, Y + 0.002, -0.75], merged([[box(0.0021, 0.0021, 0.04)], [box(0.0034, 0.0034, 0.004), 0, 0, -0.02]]), { mass: 0.0015, mat: 'wood', behavior: 'use_match' }) }), B); const m = k.inst('use_match'); k.stand(0, -0.25, [0, 1.5, -3]); k.take(x.m); ok(m.light(true), 'light'); ok(m.end === -1, 'head at the wrong end'); k.seconds(0.4); k.click('KeyE'); ok(!m.lit, 'E'); m.light(true); k.seconds(0.3); k.frames(10, () => ({ dx: 160, dy: 0 })); ok(!m.lit, 'wave'); m.burnt = 1; ok(!m.light(true), 'burns again'); k.clean();
});
test('lighter: flame while the button is down, lights a candle', async () => {
  const seed = Math.random; Math.random = () => 0.6; const [k, x] = await make((k) => ({ c: light(k, [-0.1, Y + 0.0005, -0.8]), l: thing(k, 'lighter', [0.15, Y + 0.0005, -0.7], merged([[box(0.024, 0.012, 0.06), 0, 0.006, 0.0075], [box(0.013, 0.011, 0.015), 0, 0.006, -0.03], [box(0.005, 0.005, 0.005), 0.007, 0.006, -0.028]]), { mass: 0.019, behavior: 'use_lighter' }) }), B); k.stand(0, -0.25, [0, 1.6, -3]); k.take(x.l); const l = k.inst('use_lighter'), c = k.inst('candle'); k.down('Mouse2'); k.seconds(0.3); ok(l.on && k.flames[0].level === 1, 'no flame'); ok(l.up.z === -1, 'hood at the wrong end'); k.up('Mouse2'); k.frames(3); ok(!l.on && k.flames[0].level === 0, 'burns on'); ok(k.sys.grab.held === x.l, 'thrown');
  k.look([-0.1, Y + 0.05, -0.8]); k.frames(20); k.down('Mouse2'); k.seconds(1.3); ok(c.lit, 'candle'); k.up('Mouse2'); k.frames(3); Math.random = seed; k.clean();
});
test('a breath puts out the candles in its way', async () => {
  const seed = Math.random; Math.random = () => 0.4; const [k, x] = await make((k) => ({ a: light(k, [0, Y + 0.0005, -0.75]), b: light(k, [0.01, Y + 0.0005, -0.9]), c: light(k, [0.5, Y + 0.0005, -0.75]) }), B), [a, b, c] = [x.a, x.b, x.c].map((n) => k.inst('candle', n)); for (const q of [a, b, c]) q.light(true); k.stand(0, -0.25, [0, Y + 0.05, -0.75]); ok(k.hands.prompt === 'Blow out candle', k.hands.prompt); k.click(); k.seconds(0.5); say('out', [a, b, c].map((q) => !q.lit).join()); ok(!a.lit, 'first'); ok(c.lit, 'the far one'); ok(k.fx.some(([n, d]) => n === 'draft' && d.gone), 'draft stays'); Math.random = seed; k.clean();
});
run();
