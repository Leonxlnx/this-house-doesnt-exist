// Prints and tape go with a broken pane, pencil marks with the piece of wall. node app/test/stuck_marks.test.mjs
import * as THREE from 'three';
import def from '../src/behaviors/stuck_marks.js';
import { fling, ground, kit, mat, ok, quads, run, sash, say, test, thing } from './panes.lib.mjs';

const inst = (k) => { const b = Object.create(def); b.setup(new THREE.Object3D(), {}, k.sys); return b; };
const small = (at, s = 0.03) => { const g = quads(s, s, [[0, 1]]); g.translate(...at); return g; };
async function room(k, spots) { const { mergeGeometries } = await import('three/examples/jsm/utils/BufferGeometryUtils.js'); const m = new THREE.Mesh(mergeGeometries(spots.map((p) => small(p))), mat('dtr_marks')); m.name = 'traces'; k.scene.add(m); m.updateMatrixWorld(true); return m; }
const tris = (m) => { const g = m.geometry, n = (g.index?.count ?? g.attributes.position.count) / 3, A = g.attributes.position; let s = 0; const t = new THREE.Triangle(); for (let i = 0; i < n; i++) { [t.a, t.b, t.c].forEach((v, k) => v.fromBufferAttribute(A, g.index ? g.index.getX(i * 3 + k) : i * 3 + k)); if (t.getArea() > 1e-9) s++; } return s; };

test('prints on a pane go when it breaks and come back with it', async () => {
  const k = await kit(); ground(k); sash(k, { name: 'win_x', at: [0, 1.5, 0], w: 1.2, h: 0.9 }); const n = thing(k, 'mug', { mat: 'ceramic', mass: 0.35, hs: { breakable: true } }), far = thing(k, 'ball', { mat: 'rubber', r: 0.033, mass: 0.058, at: [3, 1, 1] });
  const m = await room(k, [[0.2, 1.4, 0.0115], [-0.4, 1.7, 0.0115], [0, 0.9, 0.0205], [2.2, 1.5, 0.0115]]), g = m.geometry; k.build(); const b = inst(k); ok(tris(m) === 8, 'four prints'); void far;
  fling(k, n, [0, 1, -9]); k.run(1.5); const u = [...k.panes.units][0]; ok(u.sheets.some((s) => s.state === 2), 'pane did not break'); say(`left ${tris(m)} triangles`); ok(tris(m) === 4, `the two on the glass go, the one on the frame and the one on the wall stay: ${tris(m)}`);
  k.panes.repairAll(); k.run(0.5); ok(tris(m) === 8 && m.geometry === g, 'back'); b.dispose(); ok(!k.problems.length, k.problems[0]);
});
test('only one sheet of a double pane breaks: the prints on the other side stay until that one goes too', async () => {
  const k = await kit(); ground(k); const s = sash(k, { name: 'win_y', at: [0, 1.5, 0], w: 1.2, h: 0.9 }), m = await room(k, [[0.2, 1.4, 0.0115], [-0.4, 1.7, 0.0115], [0.1, 1.6, -0.0115]]), g = m.geometry; k.build(); const b = inst(k), u = [...k.panes.units][0], down = () => u.sheets.filter((x) => x.state === 2).length, dir = new THREE.Vector3(0, 0, -1), at = new THREE.Vector3(0, 1.5, 0);
  ok(k.panes.strike(s, { at, dir, severity: 1.1 }), 'struck'); k.run(1.5); ok(down() === 1, `one sheet: ${down()}`); ok(tris(m) === 2, `the print outside stays: ${tris(m)}`); ok(k.panes.strike(s, { at, dir, severity: 2 }), 'again'); k.run(1.5); ok(down() === 2, `both: ${down()}`); ok(tris(m) === 0, `all gone: ${tris(m)}`);
  k.panes.repairAll(); k.run(0.5); ok(m.geometry === g, 'back'); b.dispose(); ok(!k.problems.length, k.problems[0]);
});
test('a hole takes the mark over it; nothing left is still a mesh; a room that goes leaves nothing', async () => {
  const k = await kit(); ground(k); const log = []; k.sys.damage = { undo: (f) => log.push(f) }; const grp = new THREE.Group(); k.scene.add(grp); const m = await room(k, [[0, 1.2, 0], [0.5, 1.2, 0]]), g = m.geometry; grp.add(m); k.build(); const b = inst(k), hit = (x, what = 'wall hole') => k.sys.events.emit('damage', { what, point: new THREE.Vector3(x, 1.2, -0.001) });
  hit(1.5); ok(m.geometry === g && !log.length, 'a hole elsewhere'); hit(0.02); ok(tris(m) === 2 && log.length === 1, `one goes ${tris(m)}`); hit(0.5); ok(tris(m) === 0 && m.geometry.attributes.position.count === 3, 'all gone'); log[0](); ok(tris(m) === 2, 'first is repaired'); log[1](); ok(m.geometry === g && b.worn.size === 0, 'all as it was');
  hit(0); k.sys.events.emit('room:unload', { group: grp }); ok(m.geometry === g && b.worn.size === 0, 'forgotten'); b.dispose();
});
run();
