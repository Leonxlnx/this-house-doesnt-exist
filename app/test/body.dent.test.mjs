// The behaviour that shows the weight on soft things (behaviors/seat.js). Run: node app/test/body.dent.test.mjs [part of a test name]
import seat from '../src/behaviors/seat.js';
import { at, cm, floor, fmt, kit, ok, run, say, test } from './body.kit.mjs';

/** A cover with a vertex every 4 cm, as big as the furniture; scaled and turned like a quantised mesh of a GLB. */
function cover(k, name, size, pos, parent, hs, cell = 0.04) {
  const S = 2.5, m = new k.THREE.Mesh(new k.THREE.BoxGeometry(size[0] / S, size[1] / S, size[2] / S, Math.round(size[0] / cell), 1, Math.round(size[2] / cell))); m.name = name; m.position.set(...pos); m.rotation.y = 0.5; m.scale.setScalar(S); m.userData = { id: name, hs: JSON.stringify(hs) }; parent.add(m); return m;
}
const live = (k, node, hs) => { const b = Object.create(seat); b.node = node; b.behavior = 'seat'; k.sys.hs = (n) => k.phys.constructor.prototype.hs.call({ sys: {} }, n); b.setup(node, hs, k.sys); k.hooks.push(() => {}); return b; };
/** Lowest point of the cover and how far away from a place it is, world. */
function lowest(k, m, base) { const old = (m.first ??= m.geometry).attributes.position, P = m.geometry.attributes.position, v = at(0, 0, 0); let low = 0, x = 0, z = 0; m.updateWorldMatrix(true, false); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); const d = base - v.y; if (v.y > base - 0.6 && d > low && old.getY(i) > 0) { low = d; x = v.x; z = v.z; } } return { low, x, z }; }

test('mattress: a hollow under the feet, a long one under a body, gone afterwards; normals lean into it', async () => {
  const k = await kit(); floor(k, 'wood'); const b = k.node('bed_1', [0, 0, 0], k.scene, { mat: 'fabric', soft: 'bed' }); b.userData.asset = 'bed/bed_king'; k.box('col_m', [2, 0.6, 2], [0, 0.3, 0], b); const hs = { behavior: 'seat', soft: 'bed' }, m = cover(k, 'duvet', [2, 0.08, 2], [0, 0.565, 0], b, hs), i = live(k, m, hs), g0 = m.first = m.geometry; k.build(); const { p } = k; const go = (s) => { for (let t = 0; t < s; t += 1 / 60) { k.run(1 / 60); i.update(1 / 60); } };
  p.teleport(at(0.3, 0.6, -0.2), 0, 0); go(1.5); const a = lowest(k, m, 0.605), mesh = m.geometry; say(`standing: ${cm(a.low)} deep at ${fmt(a.x, 2)} ${fmt(a.z, 2)}, feet ${cm(p.legs.give.x)}`); ok(m.geometry !== g0, 'own copy'); ok(Math.abs(a.low - p.legs.give.x * 0.9) < 0.012, 'as deep as the feet'); ok(Math.hypot(a.x - 0.3, a.z + 0.2) < 0.06, 'under the feet');
  const N = mesh.attributes.normal, P = mesh.attributes.position, v = at(0, 0, 0), n = at(0, 0, 0); let good = 0, all = 0; for (let j = 0; j < P.count; j++) { v.fromBufferAttribute(P, j).applyMatrix4(m.matrixWorld); n.fromBufferAttribute(N, j).transformDirection(m.matrixWorld); const dx = 0.3 - v.x, dz = -0.2 - v.z, d = Math.hypot(dx, dz); if (n.y < 0.5 || d < 0.08 || d > 0.2) continue; all++; if ((n.x * dx + n.z * dz) / d > 0.02) good++; } say(`normals: ${good} of ${all} lean to the middle`); ok(all > 10 && good === all, 'normals');
  for (let j = 0; j < 300; j++) i.draw(); const t = performance.now(); for (let j = 0; j < 300; j++) i.draw(); say(`${i.skins[0].count} of ${P.count} vertices drawn in ${fmt((performance.now() - t) / 300, 3)} ms`);
  p.teleport(at(3, 0, 0), 0, 0); go(3); ok(lowest(k, m, 0.605).low < 0.003, `fills up again (${cm(lowest(k, m, 0.605).low)})`); ok(!i.busy && i.hollows.every((h) => !h.live), 'at rest');
  k.sys.events.emit('dent', { node: b, point: at(0, 0.6, 0), depth: 0.05, shape: 'lie', dir: at(0, 0, 1) }); for (let j = 0; j < 60; j++) i.update(1 / 60); const deep = (x, z) => { let l = 0; for (let j = 0; j < P.count; j++) { v.fromBufferAttribute(P, j).applyMatrix4(m.matrixWorld); if (Math.hypot(v.x - x, v.z - z) < 0.04 && g0.attributes.position.getY(j) > 0) l = Math.max(l, 0.605 - v.y); } return l; }; say(`lying: middle ${cm(deep(0, 0))}, 0.6 m along ${cm(deep(0, 0.6))}, 0.6 m aside ${cm(deep(0.6, 0))}`); ok(deep(0, 0.6) > 0.02 && deep(0.6, 0) < 0.004, 'long and narrow'); i.dispose(); ok(m.geometry === g0, 'gives the mesh back'); ok(!k.problems.length, k.problems[0]);
});

test('trampoline: a cone from the feet to the frame, follows every bounce', async () => {
  const k = await kit(); floor(k, 'wood'); const t = k.node('trampoline_1', [0, 0, 0], k.scene, { mat: 'fabric', soft: 'trampoline' }); t.userData.asset = 'yard/trampoline'; k.box('col_mat', [3, 0.05, 3], [0, 0.875, 0], t); const hs = { behavior: 'seat', soft: 'trampoline' }, m = cover(k, 'mat', [3, 0.01, 3], [0, 0.895, 0], t, hs, 0.1); m.rotation.y = 0; const i = live(k, m, hs); k.build(); const { p } = k; p.teleport(at(0.4, 0.9, 0), 0, 0); let worst = 0, deepest = 0; const go = (s) => { for (let u = 0; u < s; u += 1 / 60) { k.run(1 / 60); i.update(1 / 60); const l = lowest(k, m, 0.9).low; deepest = Math.max(deepest, l); if (p.grounded) worst = Math.max(worst, Math.abs(l - Math.max(0, p.legs.give.x))); } };
  go(1); k.press('Space'); go(3); say(`deepest ${cm(deepest)}, largest gap between feet and mat ${cm(worst)}`); ok(deepest > 0.25, 'gives'); ok(worst < 0.1, 'stays at the feet'); p.teleport(at(3, 0, 0), 0, 0); go(1); ok(lowest(k, m, 0.9).low < 0.01, 'flat again'); ok(!k.problems.length, k.problems[0]);
});

await run();
