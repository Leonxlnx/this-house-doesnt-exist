// Pens, pencils and erasers. node app/test/use_write.test.mjs [part of a name]
import { suite } from './interact.kit.mjs';
import { THREE, Y, box, make, merged, rod, sheet, thing } from './use_lib.test.mjs';
import write from '../src/behaviors/use_write.js';
import eraser from '../src/behaviors/use_eraser.js';
import target from '../src/behaviors/use_target.js';
import { Ink } from '../src/behaviors/use_ink.js';
const { test, ok, near, say, run } = suite(), B = { use_write: write, use_eraser: eraser, use_target: target };

/** Ball pen with a cap on the tip, 148 mm along x, as small/pen kind stick. */
const pen = (k, at, name = 'pen', cap = true) => thing(k, name, at, merged([[rod(0.0005, 0.010, 'x', 0.002), -0.069], [rod(0.0042, 0.13), 0.001], ...(cap ? [[rod(0.005, 0.0405), -0.0555], [box(0.034, 0.0013, 0.0024), -0.054, 0.0066]] : [])]), { mass: 0.006, behavior: 'use_write', friction: 0.4, dry: 0 }, [[[0.146, 0.009, 0.009], [0, 0, 0]]], 'small/pen');
const scene = (name, cap) => (k) => ({ paper: sheet(k, [0, Y + 0.0005, -0.75], { behavior: 'use_target' }), pen: pen(k, [0.25, Y + 0.006, -0.75], name, cap) });
const lines = (k, x) => { const i = Ink.of(k.sys, x.paper, false); return i ? [...i.faces.values()].filter((f) => f.strokes.length) : []; };

test('a pen writes the path of the hand, the cap comes off first', async () => {
  const [k, x] = await make(scene('pen', true), B); k.stand(0, -0.25, [0, Y, -0.75]); k.take(x.pen); const b = k.inst('use_write'); k.look([-0.03, Y, -0.74]); k.frames(3); ok(k.hands.prompt === 'Write', `prompt ${k.hands.prompt}`);
  k.down('Mouse2'); k.seconds(0.9); ok(b.capGoal === 1, 'cap off'); ok(b.stroke.on, 'no stroke'); say('gap mm', (b.stroke.steer.err * 1000).toFixed(2)); ok(b.stroke.down, 'the tip is not on the paper'); const yaw = k.sys.player.yaw; k.frames(40, () => ({ dx: 3, dy: 0 })); k.frames(20, () => ({ dx: 0, dy: 3 })); k.seconds(0.2); ok(Math.abs(k.sys.player.yaw - yaw) < 1e-6, 'the view must stand still');
  const f = lines(k, x)[0]; ok(f && f.key === '+y', 'wrong face'); const p = f.strokes.at(-1).pts, i = p.length; const w = Math.max(...p.filter((_, q) => q % 2 === 0)) - Math.min(...p.filter((_, q) => q % 2 === 0)), h = Math.max(...p.filter((_, q) => q % 2)) - Math.min(...p.filter((_, q) => q % 2)); say('strokes', f.strokes.length, 'points', i / 2, 'wide mm', (w * 1000).toFixed(0), 'high', (h * 1000).toFixed(0)); ok(f.strokes.length === 1, 'one line'); ok(w > 0.03 && w < 0.2, 'width of the line'); ok(h > 0.012 && h < 0.15, 'height of the line');
  k.up('Mouse2'); k.seconds(0.5); ok(k.sys.grab.held === x.pen, 'still in the hand'); ok(!b.stroke.on, 'over'); ok(k.voices.length > 0, 'sound of the pen'); const y = k.at(x.paper); near(y.x, 0, 0.004, 'paper was pushed'); k.clean();
});
test('left button on the paper writes too, a click makes a dot, letting go in the middle ends it', async () => {
  const [k, x] = await make(scene('felt pen', false), B); k.stand(0, -0.25, [0, Y, -0.75]); k.take(x.pen); k.look([0.02, Y, -0.76]); k.frames(3); k.down('Mouse0'); k.seconds(0.6); k.up('Mouse0'); k.frames(3); const f = lines(k, x)[0]; ok(f?.strokes.length === 1 && Ink.of(k.sys, x.paper).length(f) < 0.0015, `dot: ${f?.strokes.map((s) => s.pts.length)}`);
  k.down('Mouse2'); k.seconds(0.5); k.frames(10, () => ({ dx: 4, dy: 0 })); k.sys.grab.drop(); k.frames(5, () => ({ dx: 4, dy: 0 })); const b = k.inst('use_write'); ok(!b.stroke.on, 'stroke goes on without a hand'); k.up('Mouse2'); k.seconds(1); ok(k.at(x.pen).y > Y - 0.01, 'fell through the table'); k.clean();
});
/** Mouse steps along a list of [dx, dy, frames] for a held button, one after the other with a pause in which the button is up. */
test('nothing is lost: a quick word while the cap still comes off, strokes in a row, sharp corners', async () => {
  const [k, x] = await make(scene('pen', true), B), b = k.inst('use_write'); k.stand(0, -0.25, [0, Y, -0.75]); k.take(x.pen); k.look([-0.05, Y, -0.74]); k.frames(3);
  // a zigzag of four lines in half a second, the button is up again before the cap is on the back end
  k.pull([[2, 3, 6], [2, -3, 6], [2, 3, 6], [2, -3, 6]]); ok(!b.stroke.down, 'the pen cannot be there yet'); k.pull([[0, 0, 3]]); k.look([-0.05 + 0.02, Y, -0.74]); k.pull([[2, 0, 8]]); k.seconds(1.6); const f = lines(k, x)[0], n = f?.strokes.length; ok(n === 3 || n === 2, `strokes ${n}`);
  const p = f.strokes[0].pts, turns = []; let top = p[1], dir = 1; for (let i = 3; i < p.length; i += 2) { if ((p[i] - top) * dir > 0) top = p[i]; else if (Math.abs(p[i] - top) > 0.004) { turns.push(top); top = p[i]; dir = -dir; } } say('strokes', n, 'corners', turns.length, 'heights mm', turns.map((y) => (y * 1000).toFixed(1)).join(' ')); ok(turns.length === 3, `corners ${turns.length}`); const e = Math.abs(turns[0] - turns[2]), high = Math.abs(turns[0] - turns[1]); ok(high > 0.008, `flat zigzag ${high}`); ok(e < high * 0.2, `corners at ${turns}`); ok(!b.stroke.on, 'ends by itself'); ok(k.sys.grab.held === x.pen, 'lost the pen'); k.clean();
});
test('a ball pen that dried out starts in pieces and then writes', async () => {
  const [k, x] = await make((k) => ({ paper: sheet(k, [0, Y + 0.0005, -0.75], { behavior: 'use_target' }), pen: thing(k, 'pen', [0.25, Y + 0.006, -0.75], merged([[rod(0.0005, 0.010, 'x', 0.002), -0.069], [rod(0.0042, 0.13), 0.001]]), { mass: 0.006, behavior: 'use_write', dry: 0.05 }, [[[0.146, 0.009, 0.009], [0, 0, 0]]], 'small/pen') }), B); k.stand(0, -0.25, [0, Y, -0.75]); k.take(x.pen); k.look([-0.06, Y, -0.74]); k.frames(3);
  k.pull([[0, 0, 30], [2, 0, 60]]); k.seconds(0.6); const f = lines(k, x)[0], l = f.strokes.map((s) => { const p = s.pts; return p.length < 4 ? 0 : Math.abs(p.at(-2) - p[0]); }); say('pieces mm', l.map((q) => (q * 1000).toFixed(1)).join(' ')); ok(l.length > 3, 'no gaps'); ok(l.at(-1) > 0.02, 'never writes'); ok(k.inst('use_write').dry <= 0, 'stays dry'); k.clean();
});
test('beyond the edge of the paper the pen lifts', async () => {
  const [k, x] = await make(scene('marker', false), B); k.stand(0, -0.25, [0, Y, -0.75]); k.take(x.pen); k.look([0.08, Y, -0.75]); k.frames(3); k.down('Mouse2'); k.seconds(0.5); k.frames(60, () => ({ dx: 3, dy: 0 })); const b = k.inst('use_write'); ok(!b.stroke.down, 'writes on the table'); const f = lines(k, x)[0]; ok(Math.max(...f.strokes[0].pts.filter((_, i) => i % 2 === 0)) < 0.109, 'ink beside the paper'); k.up('Mouse2'); k.clean();
});
test('a rubber takes pencil away and leaves ink', async () => {
  const [k, x] = await make((k) => ({ ...scene('pencil', false)(k), rubber: thing(k, 'eraser', [-0.3, Y + 0.0005, -0.7], new THREE.BoxGeometry(0.055, 0.0115, 0.0215).translate(0, 0.00575, 0), { mass: 0.018, mat: 'rubber', behavior: 'use_eraser' }) }), B);
  const ink = Ink.of(k.sys, x.paper), f = ink.face(new THREE.Vector3(0, 1, 0)), soft = ink.begin(f, { soft: true }), hard = ink.begin(f, {}); for (let i = 0; i <= 60; i++) { ink.add(f, soft, -0.06 + i * 0.002, 0); ink.add(f, hard, -0.06 + i * 0.002, 0.001); } const before = ink.length(f, true), pen0 = ink.length(f, false);
  k.stand(0, -0.25, [0, Y, -0.75]); k.take(x.rubber); k.look([-0.03, Y, -0.75]); k.frames(3); ok(k.hands.prompt === 'Rub out', k.hands.prompt); k.down('Mouse2'); k.seconds(0.5); k.frames(50, () => ({ dx: 3, dy: 0 })); k.up('Mouse2'); k.seconds(0.3); const after = ink.length(f, true); say('pencil mm', (before * 1000).toFixed(0), '->', (after * 1000).toFixed(0)); ok(after < before * 0.75, 'nothing rubbed out'); ok(ink.length(f, false) >= pen0 - 1e-6, 'ink is gone'); ok(k.fx.some(([n]) => n === 'crumbs'), 'no crumbs'); k.clean();
});
test('E takes the cap off, the right button with nothing in front throws', async () => {
  const [k, x] = await make(scene('pen', true), B), b = k.inst('use_write'); k.stand(0, -0.25, [0, 1.5, 3]); k.take(x.pen); k.click('KeyE'); k.seconds(0.6); ok(b.capGoal === 1 && b.capT === 1, 'cap'); const c = b.parts.cap; ok(c.position.x > 0.05, `cap sits at ${c.position.x.toFixed(3)}`); k.click('KeyE'); k.seconds(0.6); ok(b.capT === 0 && c.position.x < -0.04, 'cap on again'); k.down('Mouse2'); k.seconds(0.4); k.up('Mouse2'); k.seconds(0.2); ok(!k.sys.grab.held, 'not thrown'); k.clean();
});
run();
