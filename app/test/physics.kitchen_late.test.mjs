// The real kitchen (build/rooms/f1_kitchen.glb) arrives while somebody stands in it and pulls things open at once. Run: node app/test/physics.kitchen_late.test.mjs [part of a test name]
// Only the corner with the three full drawers of the coffee nook, about a minute; WHOLE=1 takes the whole kitchen (more than 10 minutes on a full machine).
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { fmt, kit, ok, run, say, test } from './physics.lib.mjs';

const file = new URL('../../build/rooms/f1_kitchen.glb', import.meta.url), at = (n) => n.getWorldPosition(new THREE.Vector3());
/** The room without its pictures, which node cannot read. */
async function kitchen(k) {
  await MeshoptDecoder.ready; const b = fs.readFileSync(file), n = b.readUInt32LE(12), j = JSON.parse(b.toString('utf8', 20, 20 + n)); for (const m of j.materials ?? []) for (const x in m) if (!['name', 'extras'].includes(x)) delete m[x]; delete j.images; delete j.textures; delete j.samplers;
  let t = Buffer.from(JSON.stringify(j)); t = Buffer.concat([t, Buffer.alloc((4 - (t.length % 4)) % 4, 0x20)]); const rest = b.subarray(20 + n), h = Buffer.alloc(20); [0x46546c67, 2, 20 + t.length + rest.length, t.length, 0x4e4f534a].forEach((v, i) => h.writeUInt32LE(v, i * 4)); const all = Buffer.concat([h, t, rest]);
  const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(all.buffer.slice(all.byteOffset, all.byteOffset + all.byteLength), '')).scene;
  if (!process.env.WHOLE) for (const n of [...g.children]) { const b = new THREE.Box3().setFromObject(n); if (b.isEmpty()) b.expandByPoint(at(n)); if (b.max.x < 3.1 || b.min.x > 4.9 || b.max.z < -6 || b.min.z > -4.2) g.remove(n); }
  k.scene.add(g); k.scene.updateMatrixWorld(true); return g;
}
/** Loose things whose middle is in the box of a part. */
const inside = (k, j) => { const box = new THREE.Box3(j.bc.clone().sub(j.bh), j.bc.clone().add(j.bh)).applyMatrix4(new THREE.Matrix4().compose(at(j.node), j.node.getWorldQuaternion(new THREE.Quaternion()), new THREE.Vector3(1, 1, 1))); return [...k.phys.props].filter((p) => box.containsPoint(new THREE.Vector3().copy(p.bc).applyQuaternion(p.q1).add(p.p1))); };

test('drawers and trays pulled out while the kitchen still arrives bring everything along', async () => {
  const k = await kit(); k.phys.playing = true; const g = await kitchen(k); let t = performance.now(); k.phys.addTree(g, 'f1_kitchen'); say(`built in ${fmt(performance.now() - t, 0)} ms, ${k.phys.props.size} things in ${k.phys.arriving.length} groups`); const waiting = k.phys.arriving.length;
  const pulls = k.phys.list.filter((j) => j.mode === 'body' && j.kind === 'slide').map((j) => ({ j, things: inside(k, j) })).filter((x) => x.things.length >= 3).slice(0, 4); ok(pulls.length > 1, 'no full drawers'); for (const x of pulls) x.rel = x.things.map((p) => x.j.node.worldToLocal(p.p1.clone())); k.run(0.1); const still = pulls.map((x) => x.things.filter((p) => !p.body.isEnabled()).length);
  for (const { j } of pulls) j.target(j.max * 0.7, { speed: 0.5 }); k.run(2.5); let left = 0, n = 0;
  pulls.forEach((x, i) => { x.j.node.updateWorldMatrix(true, false); const moved = x.things.map((p, m) => x.j.node.worldToLocal(p.p1.clone()).distanceTo(x.rel[m])), behind = moved.filter((d) => d > x.j.max * 0.5).length; left += behind; n += x.things.length; say(`${x.j.name}: ${x.things.length} things, ${still[i]} still waited, open to ${fmt(x.j.value, 2)}, stayed behind ${behind}, moved in it at most ${fmt(Math.max(...moved) * 1000, 0)} mm`); }); ok(still.some((x) => x > 0), 'nothing waited: the test shows nothing'); ok(left === 0, `${left} of ${n} things stayed behind`);
  t = 0; while (k.phys.arriving.length && t < 30) { k.run(0.25); t += 0.25; } say(`all ${waiting} groups there after ${fmt(t + 2.6, 1)} s`); ok(!k.phys.arriving.length, 'some never came'); ok(!k.problems.length, k.problems[0]);
});

await run();
