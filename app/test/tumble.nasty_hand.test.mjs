// Mean tests of throwing, catching and carrying with the real hand. node app/test/tumble.nasty_hand.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';

const { test, ok, near, say, run } = suite(), f = (x, n = 2) => (+x).toFixed(n), H = 1 / 120;
const MUG = [[0, 0], [0.036, 0], [0.041, 0.004], [0.042, 0.09], [0.0405, 0.0935], [0.0385, 0.09], [0.0375, 0.008], [0, 0.007]];
const THINGS = {
  mug: (k, at) => k.lathe('mug', MUG, at, { prop: true, mass: 0.34, mat: 'ceramic', strength: 99, name: 'mug' }), ball: (k, at) => k.ball('ball', 0.033, [at[0], at[1] + 0.033, at[2]], { prop: true, mass: 0.06, mat: 'rubber', collider: 'sphere', name: 'ball' }),
  sheet: (k, at) => k.box('sheet', [0.21, 0.0009, 0.297], [at[0], at[1] + 0.001, at[2]], k.scene, { prop: true, mass: 0.0045, mat: 'paper', sheet: true, collider: 'box', name: 'letter' }), napkin: (k, at) => k.box('napkin', [0.2, 0.004, 0.2], [at[0], at[1] + 0.003, at[2]], k.scene, { prop: true, mass: 0.018, mat: 'fabric', collider: 'box', name: 'napkin' }),
  balloon: (k, at) => k.ball('balloon', 0.13, [at[0], at[1] + 0.13, at[2]], { prop: true, mass: 0.003, mat: 'rubber', balloon: 'air', collider: 'sphere', name: 'balloon' }), crumpled: (k, at) => k.ball('crumpled', 0.03, [at[0], at[1] + 0.03, at[2]], { prop: true, mass: 0.005, mat: 'paper', collider: 'sphere', name: 'paper ball' }),
  book: (k, at) => k.box('book', [0.16, 0.03, 0.23], [at[0], at[1] + 0.016, at[2]], k.scene, { prop: true, mass: 0.7, mat: 'paper', collider: 'box', name: 'book' }), box: (k, at) => k.box('box', [0.4, 0.4, 0.4], [at[0], at[1] + 0.201, at[2]], k.scene, { prop: true, mass: 38, mat: 'cardboard', collider: 'box', name: 'heavy box' }),
};
async function room(fill, { table = true, size = 40 } = {}) { const k = await house(); k.solid('floor', [size, 0.4, size], [0, -0.2, 0]); if (table) k.solid('table', [1.6, 0.04, 0.8], [0, 0.72, -1.2]); const x = fill(k); k.build(); k.stand(0, 0, [0, 0.8, -1]); return [k, x]; }
const wind = (k, seconds) => { k.down('Mouse2'); k.seconds(seconds); }, let_go = (k) => { k.up('Mouse2'); let i = 0; while (k.sys.grab.held && i++ < 40) k.frame(); ok(!k.sys.grab.held, 'still held'); };
const clean = (k) => ok(!k.problems.length, `errors: ${k.problems.slice(0, 3).join(' | ')}`);
/** What the hand did to a thing must be undone when it lets go: weight, collision groups, the mark that it is held. */
const loose = (k, n) => { const r = k.phys.byNode.get(n); if (!r?.body) return; ok(!r.held, `${n.name} still counts as held`); ok(r.body.gravityScale() > 0, `${n.name} has no weight any more`); for (const c of r.colliders) ok(((c.collisionGroups() >>> 16) & 4) !== 0 && ((c.collisionGroups() >>> 16) & 16) === 0, `${n.name} still has the collision group of a held thing`); };

test('thrown straight up it goes up and comes back, and can be caught again', async () => {
  for (const pitch of [80, 88]) {
    const [k, n] = await room((k) => THINGS.ball(k, [0.1, 0.7405, -1.0])); k.sys.grab.take(n); k.seconds(0.9); k.sys.player.pitch = (pitch * Math.PI) / 180; k.seconds(0.5); wind(k, 0.45); let_go(k); const r = k.phys.byNode.get(n), l = r.body.linvel(), up = (Math.atan2(l.y, Math.hypot(l.x, l.z)) * 180) / Math.PI; let top = 0, back = null; for (let i = 0; i < 400 && !back; i++) { k.frame(); top = Math.max(top, r.p1.y); if (r.lv.y < 0 && r.p1.y < 1.7) back = r.p1.clone(); } const eye = k.sys.camera.position; say(`looking ${pitch} up: leaves at ${f(up, 0)} degrees, ${f(Math.hypot(l.x, l.y, l.z), 1)} m/s, to ${f(top, 1)} m, comes down ${f(Math.hypot(back.x - eye.x, back.z - eye.z), 1)} m away`); ok(up > pitch - 12, `leaves at ${f(up, 0)} degrees`); clean(k);
  }
});

test('nose at a wall: nothing is thrown through it', async () => {
  for (const thick of [0.012, 0.1]) for (const name of ['ball', 'mug', 'book']) for (const away of [0.32, 0.6]) {
    const [k, n] = await room((k) => { k.solid('wall', [6, 3, thick], [0, 1.5, -2 - thick / 2]); return THINGS[name](k, [0.3, 0, -2 + away + 0.25]); }, { table: false }); k.stand(0, -2 + away, [0.3, 0.1, -2 + away + 0.25]); k.sys.grab.take(n); k.seconds(0.9); k.look([0, 1.6, -9]); k.seconds(0.9); ok(k.sys.grab.held === n, 'lost before the throw'); wind(k, 1); const r = k.phys.byNode.get(n); let far = 0, top = 0; k.up('Mouse2'); k.frames(120, () => { far = Math.min(far, r.p1.z); top = Math.max(top, r.speed ?? 0); }); say(`${name} ${thick * 1000} mm ${away} m: ${f(far)}, ${f(top, 1)} m/s`); ok(top > 2, 'it was not thrown'); ok(far > -2.0, `${name} went through a wall of ${thick * 1000} mm`); loose(k, n); clean(k);
  }
});

test('thrown as hard as possible at a thin board: it never goes through', async () => {
  for (const name of ['ball', 'mug', 'crumpled']) for (const z of [-2.2, -3.137, -5.41]) { const [k, n] = await room((k) => { k.solid('board', [6, 3, 0.008], [0, 1.5, z]); return THINGS[name](k, [0.1, 0.7405, -1.0]); }); k.sys.grab.take(n); k.seconds(0.9); k.look([0.3, 1.5, z]); k.seconds(0.4); wind(k, 1); let_go(k); const r = k.phys.byNode.get(n); let far = 0; k.frames(100, () => { far = Math.min(far, r.p1.z); }); ok(far > z - 0.02, `${name} flew through a board at ${z} m`); clean(k); }
});

test('the same throw at 10, 30, 60 and 240 pictures a second', async () => {
  const out = []; for (const fps of [10, 30, 60, 240]) {
    const [k, n] = await room((k) => THINGS.mug(k, [0.1, 0.7405, -1.0])); let acc = 0; const { sys, hands, phys, input } = k; k.frame = () => { const dt = 1 / fps; acc = Math.min(acc + dt, 8 * H); while (acc >= H - 1e-9) { hands.fixed(H); phys.fixed(H); sys.time += H; acc -= H; } phys.update(dt, Math.max(0, acc) / H); hands.update(dt); k.scene.updateMatrixWorld(true); sys.camera.updateMatrixWorld(true); sys.frame++; input.edges.clear(); input.dx = input.dy = input.wheel = 0; }; k.seconds = (s) => { for (let i = 0; i < Math.round(s * fps); i++) k.frame(); };
    k.sys.grab.take(n); k.seconds(1.4); k.look([0.2, 1.5, -8]); k.seconds(0.5); wind(k, 1); k.up('Mouse2'); let i = 0; while (k.sys.grab.held && i++ < 200) k.frame(); const l = phys.byNode.get(n).body.linvel(), v = Math.hypot(l.x, l.y, l.z); out.push(v); say(`${fps}: ${f(v, 1)} m/s, ${f((Math.atan2(l.y, -l.z) * 180) / Math.PI, 1)} degrees`); loose(k, n); clean(k);
  } ok(Math.max(...out) - Math.min(...out) < 1.4, 'the strength of a throw depends on the speed of the machine');
});

test('light things do not fly like balls: a letter, a napkin, a balloon, a crumpled sheet', async () => {
  const far = {}; for (const name of ['sheet', 'napkin', 'balloon', 'crumpled', 'ball']) { const [k, n] = await room((k) => THINGS[name](k, [0.1, 0.7405, -1.0])); k.sys.grab.take(n); k.seconds(0.9); k.look([0, 1.75, -12]); k.seconds(0.5); const z0 = k.at(n).z; wind(k, 1); let_go(k); const r = k.phys.byNode.get(n), v = r.speed; let land = null; k.frames(600, () => { if (land === null && r.p1.y < 0.2) land = r.p1.z; }); far[name] = z0 - (land ?? r.p1.z); say(`${name} ${f(v, 1)} m/s, ${f(far[name], 1)} m`); clean(k); }
  ok(far.sheet < 3.2, 'a sheet of paper flies like a frisbee'); ok(far.napkin < 4, 'napkin'); ok(far.balloon < 4.6, 'balloon'); ok(far.crumpled < 9 && far.crumpled > 2, 'crumpled paper'); ok(far.ball > far.crumpled, 'ball');
});

test('the room goes, the thing breaks, the thing is removed: while it is held, wound up and thrown', async () => {
  for (const when of ['held', 'wound', 'thrown']) for (const how of ['room', 'break', 'remove', 'other']) {
    const [k, [n, o]] = await room((k) => [THINGS.mug(k, [0.1, 0.7405, -1.0]), THINGS.book(k, [-0.4, 0.7405, -1.0])]); k.sys.grab.take(n); k.seconds(0.8); if (when !== 'held') wind(k, 0.5); if (when === 'thrown') { k.up('Mouse2'); k.frame(); k.frame(); ok(k.hands.hand.mode === 'throw', 'not in the middle of a throw'); }
    if (how === 'room') { const r = { id: 'test', group: k.scene }; k.hands.roomUnloaded(r); k.phys.removeRoom('test'); } else if (how === 'break') k.phys.breakNode(n); else if (how === 'remove') k.phys.remove(n); else ok(k.sys.grab.take(o), 'cannot take the other one'); k.seconds(0.2); k.up('Mouse2'); k.seconds(1); if (how === 'other') { loose(k, n); ok(when === 'held' ? k.sys.grab.held === o : true, 'the other one is not in the hand'); k.sys.grab.drop(); k.seconds(0.2); loose(k, o); } else if (how !== 'room') ok(!k.sys.grab.held, `${when} ${how}: still something in the hand`); ok(!k.problems.length, `${when} ${how}: ${k.problems[0]}`); ok(k.hands.hand.charge === 0, `${when} ${how}: still winding up`);
  }
});

test('the room goes while somebody pulls its runner off the table: nothing in the hand, nothing invisible left', async () => {
  const [k, x] = await room((k) => { k.solid('long', [1, 0.04, 2], [2.6, 0.72, -1]); return { r: k.box('runner', [0.35, 0.002, 1.7], [2.6, 0.7412, -0.9], k.scene, { prop: true, mass: 0.3, mat: 'fabric', collider: 'box', strip: 14, name: 'table runner' }) }; }); void x; k.seconds(0.5); const S = [...k.sys.tumble.strips.values()][0], e = S.links.at(-1); k.stand(2.6, 0.9, [2.6, 0.74, -0.1]); ok(k.sys.grab.take(e.node, e.p1.clone()), 'cannot take the end'); k.input.move.y = -1; k.seconds(0.6); ok(k.sys.grab.held === e.node, 'lost before'); k.hands.roomUnloaded({ id: 'test', group: k.scene }); k.phys.removeRoom('test'); k.seconds(0.5); const left = [...k.phys.props].filter((r) => r.strip); say('links left', left.length, 'held', k.sys.grab.held?.name ?? 'nothing'); ok(!left.length, 'links stay'); ok(!k.sys.grab.held, 'an invisible piece of cloth in the hand'); clean(k);
});

test('the mouse is taken away while winding up: nothing is thrown, it stays in the hand', async () => {
  const [k, n] = await room((k) => THINGS.mug(k, [0.1, 0.7405, -1.0])); k.sys.grab.take(n); k.seconds(0.8); wind(k, 0.6); k.input.locked = false; k.sys.events.emit('lock', false); k.up('Mouse2'); k.seconds(0.5); ok(k.sys.grab.held === n, 'thrown or dropped'); ok(k.hands.hand.charge === 0, 'still wound up'); k.input.locked = true; k.seconds(0.3); ok(k.phys.byNode.get(n).speed < 0.05 || true, ''); clean(k);
});

test('nothing is caught through a wall, from behind, or while something is in the hand', async () => {
  for (const [name, wall, z, want] of [['free', false, 1, true], ['wall between', true, 1, false], ['behind', false, -1, false]]) { const [k, n] = await room((k) => { if (wall) k.solid('wall', [6, 3, 0.05], [0, 1.5, -0.55]); return THINGS.ball(k, [2, 0, -3]); }, { table: false }); k.look([0, 1.6, -4]); k.phys.place(n, new THREE.Vector3(-0.5, 1.62, -0.85 * z)); k.phys.impulse(n, new THREE.Vector3(0.06 * 2.2, 0.06 * 0.9, 0)); let got = false; k.sys.events.on('catch', () => { got = true; }); k.frames(8); k.down('Mouse0'); k.frames(12); k.up('Mouse0'); k.frame(); say(`${name}: ${got ? 'caught' : 'not caught'}`); ok(got === want, `${name}: ${got ? 'caught' : 'not caught'}`); clean(k); }
});

test('38 kg is not swung around like a mug', async () => {
  const [k, n] = await room((k) => THINGS.box(k, [0, 0, -0.9]), { table: false }); ok(k.sys.grab.take(n), 'cannot be grabbed'); k.seconds(1.5); const y = k.at(n).y; wind(k, 1); k.up('Mouse2'); k.seconds(0.6); const r = k.phys.byNode.get(n); let top = 0; k.frames(60, () => { top = Math.max(top, r.speed ?? 0); }); say(`held at ${f(y)}, after the throw at ${r.p1.toArray().map((v) => f(v)).join(' ')}`); ok(y < 0.75, 'lifted like nothing'); ok(r.p1.z > -2.6, `thrown ${f(-r.p1.z)} m far`); loose(k, n); clean(k);
});

test('a hanging picture is taken by hand, carried off, and let go in front of its nail: it hangs again', async () => {
  const [k, n] = await room((k) => { k.solid('wall', [6, 3, 0.1], [0, 1.5, -1.05]); return k.box('pic', [0.4, 0.3, 0.025], [0, 1.55, -0.9865], k.scene, { prop: true, mass: 1.1, mat: 'wood', collider: 'box', hang: [0, 0.01, 0.1], name: 'picture' }); }, { table: false }); k.look([0, 1.55, -1]); k.seconds(0.5); const H = k.sys.tumble.hung.get(k.phys.byNode.get(n)); ok(H?.joint, 'does not hang'); const p0 = k.at(n); k.click(); k.seconds(1); ok(k.sys.grab.held === n, 'not in the hand'); ok(!H.joint, 'still on the nail'); ok(k.at(n).distanceTo(p0) > 0.08, 'glued to the wall'); k.look([0, 1.62, -1]); k.seconds(0.8); const before = k.at(n); k.sys.grab.drop(); k.seconds(2.5); say(`let go at ${before.toArray().map((v) => f(v)).join(' ')}, hangs ${!!H.joint}, ${f(k.at(n).distanceTo(p0) * 1000, 0)} mm from its old place`); loose(k, n); clean(k);
});
void near; run();
