// Books, dominoes, plates, tipping, bouncing, rolling: numbers one can check at a table. node app/test/tumble.stack.test.mjs [part of a name]
import { H, BOWL, PLATE, THREE, floor, fmt as f, kit, near, ok, real, run, say, test } from './tumble.lib.mjs';

const book = (k, name, size, at, m = null, hs = {}) => k.box(name, size, at, k.scene, { prop: true, mass: m ?? size[0] * size[1] * size[2] * 700, mat: 'paper', collider: 'box', name: 'book', ...hs });

test('six books, the top one is pushed: it slides off, the others stay', async () => {
  const k = await kit(); floor(k); const b = []; let y = 0; for (let i = 0; i < 6; i++) { const h = 0.022 + 0.004 * (i % 3); b.push(book(k, 'b' + i, [0.16 - 0.004 * i, h, 0.23 - 0.006 * i], [0.002 * (i % 2), y + h / 2 + 0.0002, 0])); y += h + 0.0002; } k.go(); const p0 = b.map((x) => k.pos(x)), top = k.rec(b[5]);
  // a steady push with one finger at its spine for a third of a second
  k.run(0.35, () => { top.body.applyImpulse({ x: top.mass * 9.81 * 0.75 * H, y: 0, z: 0 }, true); }); k.run(3); const d = b.map((x, i) => k.pos(x).distanceTo(p0[i])); say('moved mm', d.map((x) => f(x * 1000, 1)).join(' '), 'top book lies at height', f(k.pos(b[5]).y)); ok(d[5] > 0.05, 'the top book did not move'); for (let i = 0; i < 4; i++) ok(d[i] < 0.01, `book ${i} moved ${f(d[i] * 1000, 1)} mm`); ok(d[4] < 0.03, 'the fifth is dragged along too far'); ok(b.every((x) => k.rec(x).body.isSleeping()), 'not at rest');
});

test('six books, a hard knock against the second one from the top topples the stack', async () => {
  const k = await kit(); floor(k); const b = []; for (let i = 0; i < 6; i++) b.push(book(k, 'b' + i, [0.16, 0.028, 0.23], [0, 0.0142 + i * 0.0283, 0])); k.go(); k.push(b[4], [2.2, 0, 0]); let fast = 0; k.run(4, () => { for (const x of b) fast = Math.max(fast, k.rec(x).speed ?? 0); });
  say('fastest', f(fast, 2), 'end', b.map((x) => f(k.pos(x).x, 2) + '/' + f(k.pos(x).y, 2)).join(' ')); ok(fast < 2.9, 'something flew off faster than the knock'); ok(k.pos(b[4]).x > 0.08, 'the knocked one stayed'); ok(k.pos(b[0]).x < 0.02, 'the lowest moved'); ok(b.every((x) => k.rec(x).body.isSleeping()), 'not at rest');
});

test('a row of books: one is taken out, the leaning ones slump', async () => {
  const k = await kit(); k.box('col_shelf', [1.2, 0.02, 0.3], [0, 0.79, 0], k.node('shelf', [0, 0, 0], k.scene, { mat: 'wood' })); k.box('col_side', [0.02, 0.4, 0.3], [-0.31, 1.0, 0], k.node('side', [0, 0, 0], k.scene, { mat: 'wood' })); const b = [], w = [0.03, 0.026, 0.035, 0.028, 0.04, 0.024, 0.03]; let x = -0.3;
  // upright between the side and one book that lies flat; the last three lean a little
  for (let i = 0; i < 4; i++) { b.push(book(k, 'b' + i, [w[i], 0.23, 0.16], [x + w[i] / 2 + 0.0004, 0.9152, 0])); x += w[i] + 0.0006; }
  const lean = 0.16; x += 0.004; for (let i = 4; i < 7; i++) { const n = book(k, 'b' + i, [w[i], 0.22, 0.155], [0, 0, 0]); n.position.set(x + 0.11 * Math.sin(lean) + (w[i] / 2) * Math.cos(lean) + 0.0004, 0.8 + 0.11 * Math.cos(lean) + (w[i] / 2) * Math.sin(lean) + 0.0004, 0); n.rotation.z = lean; b.push(n); x += w[i] / Math.cos(lean) + 0.0008; }
  k.go(); const before = b.map((n) => k.lean(n)); k.phys.remove(b[3]); k.phys.wakeAround?.(k.rec(b[2]).body, 0.05); k.run(4); const after = b.map((n) => (k.rec(n) ? k.lean(n) : -1)); say('lean before', before.map((v) => f(v, 0)).join(' '), 'after', after.map((v) => f(v, 0)).join(' '));
  ok(after[4] > before[4] + 4, 'the next one did not slump into the gap'); ok(Math.abs(after[0] - before[0]) < 2, 'the first one fell'); ok(b.every((n) => !k.rec(n) || k.rec(n).body.isSleeping()), 'not at rest');
});

test('dominoes: twelve in a row fall one after the other', async () => {
  const k = await kit(); floor(k); const d = []; for (let i = 0; i < 12; i++) d.push(k.box('d' + i, [0.0095, 0.048, 0.024], [i * 0.024, 0.0242, 0], k.scene, { prop: true, mass: 0.013, mat: 'plastic', collider: 'box', name: 'domino' })); k.go(); ok(d.every((n) => k.lean(n) < 0.5), 'they do not stand'); const at = []; k.push(d[0], [0.35, 0, 0], [0, 0.046, 0]);
  k.run(3, (t) => { d.forEach((n, i) => { if (at[i] === undefined && k.lean(n) > 25) at[i] = t; }); }); const v = (11 * 0.024) / (at[11] - at[0]); say('all down after', f(at[11], 2), 's, wave', f(v, 2), 'm/s'); ok(at.length === 12 && at.every((t, i) => !i || t > at[i - 1]), 'not in order'); ok(v > 0.4 && v < 1.6, 'speed of the wave');
});

/** Points of the collision shape in the frame of the thing. */
function hullPoints(n) { const inv = n.matrixWorld.clone().invert(), out = [], cols = []; n.updateMatrixWorld(true); inv.copy(new THREE.Matrix4().compose(n.position, n.quaternion, new THREE.Vector3(1, 1, 1))).invert(); n.traverse((m) => { if (m.isMesh && /^col_/.test(m.userData.name ?? m.name)) cols.push(m); }); if (!cols.length) n.traverse((m) => { if (m.isMesh) cols.push(m); }); for (const m of cols) { const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) out.push(new THREE.Vector3().fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld).applyMatrix4(inv)); } return out; }

/** Leans a thing over on its edge and lets it go: the angle from which it does not come back. */
async function tips(name, roomId, id, lo, hi, turn = 0) {
  test(`${name} tips over between ${lo} and ${hi} degrees`, async () => {
    const k = await kit(), n = await real(k, roomId, id, [0, 0.001, 0], { turn }); floor(k); k.go(); const r = k.rec(n), pts = hullPoints(n); ok(k.lean(n) < 2, `leans ${f(k.lean(n), 1)} at rest`); const stood = async (deg) => {
      // set down leaning on its edge, then let go: back up or over?
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), (-deg * Math.PI) / 180), p = new THREE.Vector3(); let low = Infinity; for (const x of pts) low = Math.min(low, p.copy(x).applyQuaternion(q).y);
      k.phys.place(n, new THREE.Vector3(0, 0.0005 - low, 0), q); r.before = undefined; let l = 0; for (let i = 0; i < 40; i++) { k.run(0.1); l = k.lean(n); if (l > deg + 12 || (l < 1 && i > 3)) break; } return l < deg + 8; };
    let a = 2, b = 60; for (let i = 0; i < 6; i++) { const m = (a + b) / 2; if (await stood(m)) a = m; else b = m; } const deg = (a + b) / 2; say(`${f(deg, 1)} degrees; mass ${f(r.mass, 2)} kg, middle at ${f(r.body.localCom().y * 100, 0)} cm of ${f(r.bh.y * 200, 0)}`); ok(deg > lo && deg < hi, `tips at ${f(deg, 1)}`);
  });
}
await tips('dining chair (sideways)', 'f1_dining', 'dining_chair_1', 20, 34); await tips('floor lamp', 'f1_living', 'floor_lamp', 11, 26); await tips('table lamp', 'f1_living', 'lamp_side', 12, 28); await tips('vase', 'f1_living', 'vase_table', 14, 50); await tips('tall bottle vase', 'f1_living', 'shelf_bottle', 10, 30);

test('a wine bottle and a potted plant', async () => {
  for (const [name, hs, prof, lo, hi] of [['bottle', { mass: 1.25, mat: 'glass' }, [[0, 0], [0.036, 0], [0.0375, 0.003], [0.0375, 0.19], [0.015, 0.235], [0.0145, 0.30], [0, 0.30]], 14, 24], ['plant', { mass: 3.2, mat: 'ceramic' }, [[0, 0], [0.09, 0], [0.095, 0.004], [0.12, 0.2], [0.115, 0.2], [0.02, 0.19], [0.018, 0.45], [0, 0.45]], 24, 48]]) {
    const over = async (deg) => { const k = await kit(); floor(k); const n = k.lathe('x', prof, [0, 0, 0], { prop: true, collider: 'compound', name, ...hs }); const R = prof[1][0], a = (deg * Math.PI) / 180; n.rotation.z = -a; n.position.set(-R * Math.cos(a), R * Math.sin(a) + 0.0006, 0); k.start(); let l = 0; for (let i = 0; i < 30; i++) { k.run(0.1); l = k.lean(n); if (l > deg + 12 || l < 1) break; } return l > deg + 8; };
    let a = 3, b = 60; for (let i = 0; i < 5; i++) { const m = (a + b) / 2; if (await over(m)) b = m; else a = m; } say(name, f((a + b) / 2, 1), 'degrees'); ok((a + b) / 2 > lo && (a + b) / 2 < hi, `${name} tips at ${f((a + b) / 2, 1)}`);
  }
});

test('a rubber ball dropped from 1 m: oak, tile, rug, sofa; an apple; a tennis ball sized felt ball', async () => {
  const out = {}; for (const [name, mat, thing] of [['oak', 'wood', 'ball'], ['tile', 'stone', 'ball'], ['rug', 'fabric', 'ball'], ['sofa', 'foam', 'ball'], ['oak apple', 'wood', 'apple'], ['rug apple', 'fabric', 'apple']]) {
    const k = await kit(); floor(k, mat); const R = thing === 'ball' ? 0.033 : 0.038, n = k.ball('b', R, [0, 1 + R, 0], thing === 'ball' ? { prop: true, mass: 0.06, mat: 'rubber', collider: 'sphere', name: 'ball' } : { prop: true, mass: 0.18, mat: 'food_hard', collider: 'sphere', name: 'apple' }); k.start(); let hit = false, top = 0, done = false; k.run(1.4, () => { const r = k.rec(n), y = r?.p1.y ?? 1; if (done) return; if (!hit) hit = y < R + 0.03 && r.lv.y > 0; else { top = Math.max(top, y - R); if (r.lv.y < -0.3) done = true; } }); out[name] = top;
  }
  say(Object.entries(out).map(([a, b]) => `${a} ${f(b, 2)} m`).join(', ')); near(out.oak, 0.62, 0.12, 'oak'); near(out.tile, 0.64, 0.12, 'tile'); near(out.rug, 0.38, 0.12, 'rug'); near(out.sofa, 0.12, 0.09, 'sofa'); ok(out['oak apple'] < 0.16 && out['oak apple'] > 0.005, 'apple on oak'); ok(out['rug apple'] < out['oak apple'], 'apple on a rug');
});

test('rolling: a ball goes far on oak, short on a rug, an apple stops soon, a can rolls away', async () => {
  const out = {}; for (const [name, mat, hs, R] of [['ball oak', 'wood', { mass: 0.06, mat: 'rubber' }, 0.033], ['ball rug', 'fabric', { mass: 0.06, mat: 'rubber' }, 0.033], ['apple oak', 'wood', { mass: 0.18, mat: 'food_hard' }, 0.038], ['apple rug', 'fabric', { mass: 0.18, mat: 'food_hard' }, 0.038]]) {
    const k = await kit(); k.box('col_floor', [30, 0.4, 8], [12, -0.2, 0], k.node('fl', [0, 0, 0], k.scene, { mat })); const n = k.ball('b', R, [0, R + 0.0002, 0], { prop: true, collider: 'sphere', name: 'x', ...hs }); k.go(); const r = k.rec(n); r.body.setLinvel({ x: 1.2, y: 0, z: 0 }, true); r.body.setAngvel({ x: 0, y: 0, z: -1.2 / R }, true); r.free = true; k.run(25); out[name] = r.p1.x; ok(r.body.isSleeping(), `${name} still rolls after 25 s`);
  }
  say(Object.entries(out).map(([a, b]) => `${a} ${f(b, 2)} m`).join(', '), '(pushed with 1.2 m/s)'); ok(out['ball oak'] > 3.5 && out['ball oak'] < 14, 'ball on oak'); ok(out['ball rug'] > 0.8 && out['ball rug'] < 3, 'ball on a rug'); ok(out['apple oak'] > 0.6 && out['apple oak'] < 3, 'apple on oak'); ok(out['apple rug'] < out['apple oak'], 'apple on a rug');
});

test('a plate pushed over quartz stops after v2 / (2 mu g)', async () => {
  for (const v of [0.6, 1.2]) { const k = await kit(); k.box('col_top', [3, 0.03, 0.9], [0.8, 0.9, 0], k.node('island_top', [0, 0, 0], k.scene, { mat: 'stone' })); const n = k.lathe('p', PLATE, [0, 0.9152, 0], { prop: true, mass: 0.55, mat: 'ceramic', collider: 'compound', name: 'plate' }); k.go(); const r = k.rec(n), x0 = r.p1.x; k.push(n, [v, 0, 0]); k.run(2.5); const d = r.p1.x - x0, mu = (v * v) / (2 * 9.81 * d); say(`${v} m/s: ${f(d * 100, 1)} cm, friction ${f(mu, 2)}`); ok(mu > 0.18 && mu < 0.5, 'friction'); near(r.p1.y, 0.915, 0.003, 'height'); ok(r.body.isSleeping(), 'not at rest'); }
});

test('nothing leaves a hit faster than what hit it: a stack of thin plates that is shot at', async () => {
  let worst = 0; for (const [i, v] of [[0, 2], [1, 3], [2, 4], [3, 2.5]].values()) { const k = await kit(); floor(k, 'stone'); const p = []; for (let j = 0; j < 6; j++) p.push(k.lathe('p' + j, PLATE, [0, 0.0002 + j * 0.0072, 0], { prop: true, mass: 0.55, mat: 'metal', collider: 'compound', name: 'plate' })); const b = k.box('b', [0.1, 0.06, 0.1], [-0.4 - 0.01 * i, 0.034 + 0.004 * i, 0.01 * i], k.scene, { prop: true, mass: 0.6, mat: 'wood', collider: 'box', name: 'block' }); k.go(); k.push(b, [v, 0, 0]); let top = 0; k.run(3, () => { for (const x of p) { const s = k.rec(x).body.linvel(); top = Math.max(top, Math.hypot(s.x, s.y, s.z) / v); } }); worst = Math.max(worst, top); ok(p.every((x) => k.pos(x).y > -0.01 && k.pos(x).y < 0.3), 'one is away'); k.kicks = k.T.kicks; }
  say('fastest plate / speed of the block', f(worst, 2)); ok(worst < 1.45, 'a plate was thrown faster than the block came');
});

test('six thin plates pressed into each other: no more energy comes out than went in', async () => {
  const run1 = async (guard) => { const k = await kit(); floor(k); if (!guard) k.T.guard = () => {}; const p = []; for (let i = 0; i < 6; i++) p.push(k.lathe('p' + i, PLATE, [0.001 * i, 0.0005 + i * 0.0097, 0], { prop: true, mass: 0.45, mat: 'ceramic', collider: 'hull', friction: 0.45, name: 'plate' })); k.build(); let E = 0; k.phys.impulse(p[4], { x: 0.9, y: 0, z: 0 }, new THREE.Vector3(0, 0.055, 0)); k.run(1.2, () => { let e = 0; for (const n of p) { const v = k.phys.body(n).linvel(); e += 0.225 * (v.x * v.x + v.y * v.y + v.z * v.z); } E = Math.max(E, e); }); return E; };
  const without = await run1(false), with1 = await run1(true); say('0.90 J in; most energy with the guard', f(with1, 2), 'J, without', f(without, 2), 'J'); ok(with1 < 1.02, 'energy out of nothing');
});

test('a bowl with three apples is pushed and keeps them', async () => {
  const k = await kit(); floor(k); const b = k.lathe('bowl', BOWL, [0, 0.0002, 0], { prop: true, mass: 0.7, mat: 'ceramic', collider: 'compound', name: 'bowl' }), a = []; for (let i = 0; i < 3; i++) { const t = i * 2.1; a.push(k.ball('a' + i, 0.034, [Math.cos(t) * 0.042, 0.06 + i * 0.004, Math.sin(t) * 0.042], { prop: true, mass: 0.17, mat: 'food_hard', collider: 'sphere', name: 'apple' })); } k.go(); k.push(b, [0.8, 0, 0]); k.run(3); const c = k.pos(b), out = a.filter((x) => Math.hypot(k.pos(x).x - c.x, k.pos(x).z - c.z) > 0.12).length; say('bowl went', f(c.x * 100, 1), 'cm'); ok(out === 0, `${out} apples fell out`); ok(c.x > 0.02, 'the bowl did not move');
});
run();
