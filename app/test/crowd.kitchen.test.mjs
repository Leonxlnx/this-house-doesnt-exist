// world/crowd.js in a finished room (build/rooms/f1_kitchen.glb, or another one named on the command line), without a card and without its pictures:
// which fronts hide what, the same picture with and without, every front pulled open at once, nothing late, nothing fallen.
// Run: node app/test/crowd.kitchen.test.mjs [room id]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { house } from './crowd.kit.test.mjs';
import { fmt, ok } from './physics.lib.mjs';

const id = process.argv[2] ?? 'f1_kitchen', dir = new URL('../../build/', import.meta.url), file = new URL(`rooms/${id}.glb`, dir); if (!fs.existsSync(file)) { console.log(`${id} is not built`); process.exit(0); }
/** The room as the app loads it, only that node can not read its pictures: they are cut out of the header first. */
async function room() {
  await MeshoptDecoder.ready; const b = fs.readFileSync(file), n = b.readUInt32LE(12), j = JSON.parse(b.toString('utf8', 20, 20 + n)); for (const m of j.materials ?? []) for (const x in m) if (!['name', 'extras'].includes(x)) delete m[x]; delete j.images; delete j.textures; delete j.samplers;
  let t = Buffer.from(JSON.stringify(j)); t = Buffer.concat([t, Buffer.alloc((4 - (t.length % 4)) % 4, 0x20)]); const rest = b.subarray(20 + n), h = Buffer.alloc(20); [0x46546c67, 2, 20 + t.length + rest.length, t.length, 0x4e4f534a].forEach((v, i) => h.writeUInt32LE(v, i * 4)); const all = Buffer.concat([h, t, rest]);
  const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(all.buffer.slice(all.byteOffset, all.byteOffset + all.byteLength), '')).scene; let k = 0; g.name = id; g.userData.room = id; g.updateMatrixWorld(true);
  g.traverse((o) => { if (!o.isMesh) return; o.userData.fromFile = true; o.userData.id = `${o.parent?.name}/${o.name}#${k++}`; if (/^col_/.test(o.userData.name ?? o.name)) o.visible = false; }); return g;
}
const table = JSON.parse(fs.readFileSync(new URL('materials.json', dir), 'utf8')), defs = {}; for (const [n, m] of Object.entries(table.materials ?? table)) if (!n.startsWith('_')) defs[n] = { type: m.type, color: Array.isArray(m.color) ? m.color : [0.7, 0.7, 0.7], rough: 0.5, alphaTest: m.alphaTest, double: m.double };
const g = await room(), names = new Set(); g.traverse((o) => { if (o.isMesh) for (const m of [].concat(o.material)) names.add(m.name.replace(/\.\d{3}$/, '')); }); for (const n of names) defs[n] ??= { color: [0.7, 0.7, 0.7] };
const h = await house({ real: { [id]: g }, defs, playing: false }), { phys, C } = h, t0 = performance.now(); h.load(id); phys.settle(); Object.assign(C.times, { rest: 20, flush: 0, shut: 0, far: 0, look: 0 });
const box = h.W.rooms.get(id).aabb, mid = box.getCenter(new THREE.Vector3()), all = [...phys.props], joints = phys.list.filter((j) => j.closes), seconds = async (s, fn) => { for (let i = 0; i < s * 10 && !(fn?.() ?? false); i++) { h.play(0.1); await h.wait(3); } }; phys.player.position.set(mid.x, box.min.y + 0.05, mid.z);
h.look([mid.x, box.min.y + 1.6, mid.z], [mid.x + 1, box.min.y + 1.2, mid.z]); let before = -1; await seconds(8, () => { const n = C.stats().sealed, same = n === before && n > 0; before = n; return same && !C.stats().work && !phys.active.size; }); await C.drain(); await seconds(1);
console.log(`${id}: ${all.length} things, ${joints.length} parts that open and close, built in ${fmt((performance.now() - t0) / 1000, 1)} s`); console.log(JSON.stringify(C.stats()));
const by = new Map(joints.map((j) => [j, all.filter((p) => p.thing?.lids?.includes(j))])), cost = [], share = (j) => { const t = performance.now(); try { return C.front(j); } catch (e) { return NaN; } finally { cost.push([performance.now() - t, j.name ?? j.node.name]); } };
for (const j of joints) console.log(`  ${(j.name ?? j.node.name).slice(0, 34).padEnd(34)} ${(j.hs.feel ?? '').padEnd(14)} one can look through ${(100 * share(j)).toFixed(0).padStart(3)} %   hides ${by.get(j).length}${j.atClosed ? '' : '   (stands open)'}`);
cost.sort((x, y) => y[0] - x[0]); console.log(`  looking through all fronts once (in pieces while playing): ${fmt(cost.reduce((x, y) => x + y[0], 0), 1)} ms, longest ${cost.slice(0, 3).map(([t, n]) => `${n} ${fmt(t, 1)} ms`).join(', ')}`);
/** Loose things whose middle lies in the box of a closed part (a drawer) and which are drawn all the same. */
const drawnIn = joints.filter((j) => j.atClosed && !j.angular).map((j) => { const b = new THREE.Box3(j.bc.clone().sub(j.bh), j.bc.clone().add(j.bh)), m = new THREE.Matrix4().compose(j.node.getWorldPosition(new THREE.Vector3()), j.node.getWorldQuaternion(new THREE.Quaternion()), new THREE.Vector3(1, 1, 1)).invert(); return [j, all.filter((p) => !p.thing?.shut && b.containsPoint(p.p1.clone().applyMatrix4(m)))]; }).filter(([, l]) => l.length);
for (const [j, l] of drawnIn) console.log(`  in ${j.name ?? j.node.name} but drawn: ${l.map((p) => p.node.name).slice(0, 8).join(' ')}${l.length > 8 ? ` and ${l.length - 8} more` : ''}`);

// the same picture with and without, from the middle of the room to four sides
// what a batch sends although it lies just outside of the picture (visibility.js looks 1 % beyond the edge) is not missing when it draws itself and is left out there: 27 Dec, a bowl, a stool, the scale
const inView = (m) => m.intersectsFrustum(h.W.visibility.mainFrustum); let edge = 0, lost = 0, moved = 0, extra = 0, hidden = 0, calls = [0, 0]; const shot = (a) => { h.look([mid.x, box.min.y + 1.6, mid.z], [mid.x + Math.cos(a), box.min.y + 1.25, mid.z + Math.sin(a)]); h.late(); return h.picture(); }, views = [0.3, 1.9, 3.5, 5.1], on = views.map(shot), shutIds = new Set(); for (const p of all) if (p.thing?.shut) p.node.traverse((o) => { if (o.isMesh) shutIds.add(o.userData.id); });
C.set(false); await C.drain(); views.forEach((a, i) => { const off = shot(a); calls[0] += off.calls; calls[1] += on[i].calls; for (const [n, e] of off) { const o = on[i].get(n); if (!o) { if (shutIds.has(n)) hidden++; else if (!inView(e.mesh)) edge++; else { lost++; if (lost < 6) console.log('  lost', n); } } else if (!o.matrix.elements.every((v, k) => Math.abs(v - e.matrix.elements[k]) < 2e-3)) moved++; } for (const n of on[i].keys()) if (!off.has(n)) extra++; });
console.log(`four views: ${calls[0]} calls without, ${calls[1]} with; ${hidden} meshes behind closed fronts left out, ${edge} just outside of the picture, ${lost} lost, ${extra} too many, ${moved} somewhere else`); ok(!lost && !extra && !moved, 'the pictures differ');

// everything opens at once while somebody plays
C.set(true); await C.drain(); phys.playing = true; await seconds(6, () => C.stats().sealed >= before && C.stats().napping >= before); const s = C.stats(); console.log(`again: ${JSON.stringify(s)}`); const was = new Map(all.map((p) => [p, p.p1.clone()])), covered = all.filter((p) => p.thing.shut);
const lids = joints.filter((j) => by.get(j).length && !j.locked); for (const j of lids) j.target(j.max * 0.8); let late = 0; h.play(0.2, () => { for (const p of covered) if (p.thing.shut && p.thing.lids.some((j) => j.open01 > 0.02)) late++; }); await seconds(2.5);
const low = all.filter((p) => p.p1.y < box.min.y - 0.1), still = covered.filter((p) => p.thing.shut && p.thing.lids.some((j) => !j.atClosed)), solid = all.filter((p) => p.body && p.thing.out && !p.thing.shut && p.p1.distanceTo(phys.player.position) < 1.5), never = lids.filter((j) => j.open01 < 0.05);
console.log(`opened ${lids.length} at once (${never.length} did not move${never.length ? ': ' + never.map((j) => j.name ?? j.node.name).slice(0, 6).join(', ') : ''}): ${late} pictures too late, ${still.length} still hidden, ${low.length} below the floor${low.length ? ': ' + low.map((p) => p.node.name).slice(0, 8).join(' ') : ''}, ${solid.length} in reach but not solid; ${all.filter((p) => p.p1.distanceTo(was.get(p)) > 0.02).length} things moved along`);
ok(!late && !still.length && !solid.length, 'something was late'); console.log(h.problems.length ? `PROBLEMS ${h.problems.slice(0, 5).join(' | ')}` : 'no problems'); console.log('ok'); process.exit(0);
