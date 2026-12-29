// What one holds is in the middle in front of one, and a throw goes where one looks. node app/test/interact.middle.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';

const { test, ok, say, run } = suite(), f = (x, n = 1) => (+x).toFixed(n), DEG = 180 / Math.PI, V = (...a) => new THREE.Vector3(...a);
async function room(fill, more = null) { const k = await house(); k.solid('floor', [30, 0.4, 30], [0, -0.2, 0]); k.solid('table', [1.6, 0.04, 0.8], [0, 0.72, -1.2]); more?.(k); const x = fill(k); k.build(); k.stand(0, 0, [0, 0.8, -1]); return [k, x]; }
const ball = (k, at = [0.25, 0.8005, -1.1]) => k.ball('ball', 0.06, at, { prop: true, mass: 0.12, mat: 'rubber', collider: 'sphere', name: 'ball' });
const thing = (name, size, mass, mat = 'wood', hs = {}) => (k, at = [0.2, 0.7405, -1.1]) => k.box(name, size, [at[0], at[1] + size[1] / 2, at[2]], undefined, { prop: true, mass, mat, collider: 'box', name, ...hs });
const THINGS = {
  mug: thing('mug', [0.117, 0.096, 0.083], 0.34, 'ceramic', { container: { level: 0 } }), book: thing('book', [0.22, 0.026, 0.301], 1.2, 'paper'), tablet: thing('tablet', [0.178, 0.008, 0.249], 0.47, 'glass', { grip: { rot: [62, 0, 0], dist: 0.38, right: 0.03, up: -0.1, upright: true } }),
  phone: thing('phone', [0.076, 0.009, 0.158], 0.19, 'glass', { grip: { rot: [68, 0, 0], dist: 0.34, right: 0.05, up: -0.08, upright: true } }), remote: thing('remote', [0.038, 0.02, 0.152], 0.115, 'plastic', { grip: { rot: [62, 0, 0], dist: 0.42, right: 0.1, up: -0.16, upright: true } }), card: thing('card', [0.089, 0.002, 0.051], 0.005, 'paper', { grip: { rot: [66, 0, 0], dist: 0.28, right: 0.03, up: -0.07, upright: true } }),
  pan: thing('pan', [0.486, 0.087, 0.3], 1.05, 'metal', { container: { level: 0 } }), kettle: thing('kettle', [0.214, 0.192, 0.317], 1.1, 'metal', { grip: { rot: [0, 0, 0], dist: 0.48, right: 0.12, up: -0.16, upright: true } }), can: thing('watering can', [0.422, 0.279, 0.168], 0.72, 'metal', { container: { level: 0 } }), umbrella: thing('umbrella', [0.063, 0.881, 0.062], 0.46, 'fabric'),
  flashlight: thing('flashlight', [0.166, 0.035, 0.035], 0.21, 'metal', { grip: { rot: [0, 0, -90] } }), hammer: thing('hammer', [0.343, 0.032, 0.133], 0.62), spoon: thing('spoon', [0.032, 0.013, 0.158], 0.04, 'metal'), bottle: thing('bottle', [0.075, 0.3, 0.075], 1.2, 'glass', { container: { level: 0 } }), basket: thing('basket', [0.378, 0.315, 0.284], 0.62), chair: thing('chair', [0.488, 0.781, 0.537], 5.2), box: thing('box', [0.4, 0.3, 0.3], 2.6, 'cardboard'),
};
/** Degrees to the right of and above the point one looks at. */
function off(k, dir) { const c = k.sys.camera; c.updateMatrixWorld(); const d = dir.clone().applyQuaternion(c.quaternion.clone().invert()); return [Math.atan2(d.x, -d.z) * DEG, Math.atan2(d.y, Math.hypot(d.x, d.z)) * DEG]; }
/** What the picture shows of a box shaped thing (as it is drawn): share of the height, upper edge above the middle (share of the height), nearest corner to the eye in metres, its middle in degrees. */
function seen(k, n) {
  const c = k.sys.camera, r = k.phys.byNode.get(n), T = Math.tan((c.fov * Math.PI) / 360); n.updateWorldMatrix(true, false); c.updateMatrixWorld(true); const M = c.matrixWorldInverse.copy(c.matrixWorld).invert().multiply(n.matrixWorld); let top = -9, low = 9, near = 9; const g = V(0, 0, 0);
  for (let i = 0; i < 8; i++) { const p = r.bc.clone().add(V(i & 1 ? r.bh.x : -r.bh.x, i & 2 ? r.bh.y : -r.bh.y, i & 4 ? r.bh.z : -r.bh.z)).applyMatrix4(M); near = Math.min(near, p.length()); if (p.z > -0.05) continue; top = Math.max(top, p.y / -p.z / T / 2); low = Math.min(low, p.y / -p.z / T / 2); } g.copy(r.bc).applyMatrix4(M); return { top, height: Math.min(top, 0.5) - Math.max(low, -0.5), low, near, side: Math.atan2(g.x, -g.z) * DEG, up: Math.atan2(g.y, Math.hypot(g.x, g.z)) * DEG };
}
const middle = (k, n) => { const r = k.phys.byNode.get(n), t = r.body.translation(), q = r.body.rotation(); return r.bc.clone().applyQuaternion(new THREE.Quaternion(q.x, q.y, q.z, q.w)).add(V(t.x, t.y, t.z)).sub(k.sys.camera.position); };
const up = (n) => V(0, 1, 0).applyQuaternion(n.getWorldQuaternion(new THREE.Quaternion())).y;

test('a small thing is held in the middle, just below the point one looks at', async () => {
  const [k, b] = await room(ball); k.look([0.25, 0.8, -1.1]); k.frames(2); k.click(); ok(k.sys.grab.held === b, 'not taken');
  for (const at of [[0, 1.5, -5], [5, 1.5, 0.5], [-3, 2.4, -3]]) { k.look(at); k.seconds(0.9); const [x, y] = off(k, middle(k, b)); say(f(x), f(y)); ok(Math.abs(x) < 1.5, `${f(x)} degrees to the side`); ok(y < 0 && y > -16, `${f(y)} degrees up`); }
});

test('a box for both arms is held in the middle, also when it was grabbed at its edge', async () => {
  const [k, b] = await room((k) => THINGS.box(k, [0.3, 0.7405, -1.1])); k.look([0.42, 0.98, -1.0]); k.frames(2); k.click(); ok(k.sys.grab.held === b, 'not taken');
  k.look([0, 1.5, -5]); k.seconds(1.6); const [x, y] = off(k, middle(k, b)); say(f(x), f(y)); ok(Math.abs(x) < 3, `${f(x)} degrees to the side`); ok(y < -5 && y > -38, `${f(y)} degrees up`);
});

test('each kind of thing: in the middle, below the cross, a quarter of the picture, not in the eye', async () => {
  for (const [name, make] of Object.entries(THINGS)) {
    const [k, n] = await room((k) => make(k)); ok(k.sys.grab.take(n), `${name} not taken`); const out = [];
    for (const [i, at] of [[0, 1.6, -5], [2, 0.3, -2], [-3, 3, -3]].entries()) { k.look(at); k.seconds(name === 'chair' ? 1.7 : i ? 0.8 : 1.5); const s = seen(k, n); out.push(`${f(100 * s.height, 0)}%/${f(100 * s.top, 0)}`); ok(k.sys.grab.held === n, `${name} lost`); ok(Math.abs(s.side) < 2, `${name}: ${f(s.side)} degrees to the side`); ok(s.top < 0.005, `${name} covers the cross, upper edge ${f(100 * s.top)} %`); ok(s.top > -0.35, `${name} is out of sight, ${f(100 * s.top)} %`); ok(s.height < (name === 'umbrella' ? 0.5 : name === 'chair' ? 0.35 : 0.335), `${name} fills ${f(100 * s.height)} % of the height`); ok(s.near > 0.1, `${name} is ${f(s.near, 2)} m from the eye`); }
    say(name, out.join(' ')); ok(!k.problems.length, k.problems[0]);
  }
});

test('it does not tremble while one walks and turns', async () => {
  // pictures of uneven length as in the browser: the physics makes whole steps, the rest is drawn in between (loop.alpha)
  for (const name of ['mug', 'book', 'bottle', 'chair']) {
    const [k, n] = await room((k) => THINGS[name](k)), { sys, phys, hands } = k; ok(sys.grab.take(n), 'not taken'); sys.player.teleport(V(4, 0, 8), 0, 0); k.seconds(1.5); sys.loop = { alpha: 0 }; sys.player.handheld = 0; let acc = 0; const H = 1 / 120, DT = [0.017, 0.029, 0.021, 0.034, 0.018, 0.025], raw = [], drawn = []; k.input.move.y = 1; k.input.move.x = 0.4;
    for (let i = 0; i < 150; i++) {
      const dt = DT[i % 6]; acc += dt; while (acc >= H) { hands.fixed(H); phys.fixed(H); sys.time += H; acc -= H; } sys.loop.alpha = acc / H; k.input.dx = k.input.look.x = 600 * dt * Math.sin(i / 25); phys.update(dt, sys.loop.alpha); const r = phys.byNode.get(n), body = r.p0.clone().lerp(r.p1, sys.loop.alpha); hands.update(dt); k.scene.updateMatrixWorld(true); sys.camera.updateMatrixWorld(true); k.input.edges.clear(); k.input.dx = k.input.look.x = 0; if (i < 20) continue;
      const px = (p) => { const c = p.clone().applyMatrix4(sys.camera.matrixWorldInverse.copy(sys.camera.matrixWorld).invert()), T = Math.tan((sys.camera.fov * Math.PI) / 360); return [(c.x / -c.z / T) * 540, (c.y / -c.z / T) * 540]; }; raw.push(px(body)); drawn.push(px(n.getWorldPosition(V())));
    }
    // how much its speed on the screen changes from one picture to the next, in pixels of a 60th of a second (pictures of uneven length are no trembling)
    const shake = (l) => { let s = 0; for (let i = 1; i < l.length - 1; i++) { const a = DT[(i + 20) % 6], b = DT[(i + 21) % 6]; s = Math.max(s, Math.hypot((l[i + 1][0] - l[i][0]) / b - (l[i][0] - l[i - 1][0]) / a, (l[i + 1][1] - l[i][1]) / b - (l[i][1] - l[i - 1][1]) / a) / 60); } return s; }; say(`${name}: body ${f(shake(raw))} px, drawn ${f(shake(drawn))} px`); ok(k.sys.grab.held === n, 'lost'); ok(shake(drawn) < 4, `${name} trembles by ${f(shake(drawn))} px at 1080 lines`);
  }
});

test('walls and tables: it stops in front of them and stays out of the eye', async () => {
  for (const name of ['mug', 'book', 'bottle', 'box', 'chair']) {
    const [k, n] = await room((k) => THINGS[name](k), (k) => k.solid('wall', [8, 3, 0.2], [0, 1.5, 2.1])); ok(k.sys.grab.take(n), 'not taken'); k.look([0, 1.6, -5]); k.seconds(1.2); let deep = 0, near = 9; const r = k.phys.byNode.get(n), corner = V(), look = () => { for (let i = 0; i < 8; i++) { corner.set(i & 1 ? r.bh.x : -r.bh.x, i & 2 ? r.bh.y : -r.bh.y, i & 4 ? r.bh.z : -r.bh.z).add(r.bc).applyMatrix4(n.matrixWorld); deep = Math.max(deep, corner.z - 2.0); near = Math.min(near, corner.distanceTo(k.sys.camera.position)); } };
    k.sys.player.teleport(V(0, 0, 0.6), Math.PI, 0); k.seconds(0.6); k.input.move.y = 1; k.seconds(1.6, () => { look(); }); k.input.move.y = 0; k.seconds(0.6, () => { look(); }); const end = seen(k, n); say(`${name}: ${f(1000 * deep, 0)} mm in the wall, ${f(100 * near, 0)} cm from the eye, z ${f(k.sys.player.position.z, 2)}`); ok(deep < 0.012, `${name} is ${f(1000 * deep, 0)} mm in the wall`); ok(near > 0.07, `${name} is ${f(near, 3)} m from the eye`); void end;
  }
});

for (const [name, wait] of [['a short click', 0.05], ['with all power', 1]]) test(`a throw goes where one looks: ${name}`, async () => {
  for (const at of [[0, 1.6, -6], [6, 1.6, 1], [-4, 3.6, -5], [2, 0.3, -4], [0.5, 1.6, 12]]) {
    const [k, b] = await room(ball); k.look([0.25, 0.8, -1.1]); k.frames(2); k.click(); k.look(at); k.seconds(0.8); k.down('Mouse2'); k.seconds(wait); k.up('Mouse2');
    for (let i = 0; i < 40 && k.sys.grab.held; i++) k.frames(1); const v = k.phys.byNode.get(b).lv.clone(), [x, y] = off(k, v); say(`${f(v.length())} m/s ${f(x)} ${f(y)}`);
    ok(!k.sys.grab.held, 'still held'); ok(Math.abs(x) < 3, `${f(x)} degrees to the side at ${at}`); ok(y > -6 && y < 9, `${f(y)} degrees too high at ${at}`); ok(v.length() > 3, 'too weak');
  }
});

test('a throw leaves the hand without touching the thrower', async () => {
  for (const name of ['mug', 'book', 'box', 'chair']) for (const pitch of name === 'chair' ? [0.9, 0] : name === 'box' ? [0.9, 0, -0.6] : [0.9, 0, -0.6, -1.1]) {          // a chair thrown straight at one's own feet does touch them
    const [k, n] = await room((k) => THINGS[name](k)); ok(k.sys.grab.take(n), 'not taken'); k.sys.player.teleport(V(4, 0, 4), 0, pitch); k.seconds(1.4); let hits = 0, free = 0; const r = k.phys.byNode.get(n), me = k.sys.player.collider; k.down('Mouse2'); k.seconds(0.7); k.up('Mouse2');
    for (let i = 0; i < 60; i++) { k.frame(); if (k.sys.grab.held) continue; if (++free > 14) break; for (const c of r.colliders) if (me && c.isValid() && c.contactCollider?.(me, 0)) hits++; } ok(free, `${name} never left`); const d = r.p1.clone().sub(k.sys.player.position); ok(!hits, `${name} touches the thrower, looking ${f(pitch * DEG, 0)} degrees up`); if (pitch === 0) say(`${name}: ${f(d.length(), 1)} m away after ${free} pictures`);
  }
});

run();
