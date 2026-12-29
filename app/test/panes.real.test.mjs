// The panes of the real rooms as they were built (build/rooms/*.glb): are all of them found, with the right kind, and nothing else?
// node app/test/panes.real.test.mjs [room,room] [-v]
import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import * as THREE from 'three';
import { fling, ground, kit, sunk, thing } from './panes.lib.mjs';

const args = process.argv.slice(2), verbose = args.includes('-v'), only = args.find((a) => !a.startsWith('-'))?.split(','), dir = new URL('../../build/rooms/', import.meta.url), mats = JSON.parse(fs.readFileSync(new URL('../../build/materials.json', import.meta.url)));
/** Unit kinds each room must have at least once its assets are there: [asset or name on the way up, kind, through]. */
const WANT = [[/^win_/, 'annealed', true], [/patio|slider/, 'tempered', true], [/^door_front/, 'annealed', true], [/shower/, 'tempered', true], [/tv|monitor|laptop|phone|tablet/i, 'screen', false], [/mirror/i, 'mirror', false], [/^(display|screen)/, 'screen', false], [/range|oven|microwave/, 'oven', false]];
await MeshoptDecoder.ready; let bad = 0; const total = {};
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.glb'))) {
  const id = f.slice(0, -4); if (only && !only.includes(id)) continue; const b = fs.readFileSync(new URL(f, dir)), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), '');
  g.scene.traverse((n) => { if (n.isMesh && mats[n.material.name]) n.hsRec = { name: n.material.name, type: mats[n.material.name].type }; });
  const k = await kit(); k.scene.add(g.scene); k.scene.updateMatrixWorld(true); const t0 = performance.now(); k.phys.addTree(g.scene, id); const t1 = performance.now(); let worst = 0, n = 0; while (k.panes.scans.length) { const t = performance.now(), end = t + 1.5; let x; do x = k.panes.scans[0].next(); while (!x.done && performance.now() < end); if (x.done) k.panes.scans.shift(); worst = Math.max(worst, performance.now() - t); n++; }
  const rows = new Map(); for (const u of k.panes.units) {
    const names = []; for (let o = u.mesh; o && !o.isScene; o = o.parent) names.push(o.userData?.id ?? o.userData?.asset ?? o.name); const own = names.reverse().filter((x, i, a) => x && x !== a[i - 1]).slice(-4).join(' < '), key = `${u.kind}|${u.mesh.material.name}|${own}`; let r = rows.get(key); if (!r) rows.set(key, (r = { n: 0, u, own })); r.n++; total[u.kind] = (total[u.kind] ?? 0) + 1;
    for (const [re, kind, through] of WANT) if (names.some((x) => re.test(x)) && !mats[u.mesh.material.name]?.type?.startsWith('em')) { if (kind !== u.kind || (through && !u.through)) { bad++; console.log(`  ?? ${id}: ${own} is ${u.kind}${u.through ? '' : ', nothing flies through'} (${kind} expected)`); } break; }
  }
  console.log(`${id}: ${k.panes.units.size} panes, physics ${Math.round(t1 - t0)} ms, search ${Math.round(performance.now() - t1)} ms in ${n} slices, slowest ${worst.toFixed(1)} ms, reports ${k.sys.reports?.length ?? '-'}`);
  if (verbose) for (const { n, u, own } of rows.values()) console.log(`  ${u.kind.padEnd(8)} ${String(n).padStart(2)}x ${(u.bb.x1 - u.bb.x0).toFixed(2)}x${(u.bb.y1 - u.bb.y0).toFixed(2)} ${u.sheets.length} sheet(s) t ${(u.sheets[0].t * 1000).toFixed(1)} limit ${u.limit.toFixed(1)} ${u.through ? 'through' : '-'} clear ${u.clear.map((x) => x.toFixed(3))} rec ${u.rec?.kind ?? 'none'}${u.rec?.joint ? ':' + u.rec.joint.mode : ''} | ${u.mesh.material.name} | ${own} @ ${k.panes.pose(u).centre.toArray().map((x) => x.toFixed(2))}`);
  if (id === 'f1_living') throwing(k);
}
/** In the real living room: a mug through the lower sash in the middle, another one into the television. */
function throwing(k) {
  const P = k.phys, v = (x, y, z) => new THREE.Vector3(x, z, -y), say = (ok, what) => { if (!ok) bad++; console.log(`  ${ok ? 'ok  ' : '??  '} ${what}`); }, yard = k.node('yard', [13, -0.45, 20], k.scene, { mat: 'soil' }); k.box('col_yard', [60, 0.4, 16.2], [0, 0, 0], yard); yard.position.set(13, -0.45, -20.2); yard.updateMatrixWorld(true);
  const mugs = [0, 1].map((i) => thing(k, `mug ${i}`, { mat: 'ceramic', mass: 0.35, size: [0.085, 0.095, 0.085], at: v(13.2 + i * 0.3, 8.9, 0.1).toArray() })), extra = new THREE.Group(); extra.add(yard, ...mugs); k.scene.add(extra); P.addTree(extra, 'extra'); k.panes.finish(); k.run(1);
  const go = (m, a, b, speed) => { const d = b.clone().sub(a), t = Math.hypot(d.x, d.z) / speed; m.userData.at = a.toArray(); fling(k, m, [d.x / t, d.y / t + 4.905 * t, d.z / t]); }, unit = (re) => [...k.panes.units].find((u) => re.test(u.id));
  const w = unit(/win_living_n_u2_lower/), tv = unit(/tv\//); go(mugs[0], v(13.35, 8.95, 1.45), v(12.78, 11.8, 1.1), 9); k.run(2.5); const p = P.body(mugs[0])?.translation(); say(w.sheets.every((s) => s.state === 2), 'the mug breaks both sheets of the window'); say(p && p.z < -11.9, `and lies in the garden, ${p ? (-p.z - 11.8).toFixed(1) : '-'} m from the house`);
  const out = [...P.shards].filter((r) => r.p1.z < -11.85).length; say(out > 20 && P.shards.size - out > 3, `${out} pieces outside, ${P.shards.size - out} inside`); go(mugs[1], v(13, 7.3, 1.6), v(15.42, 7.5, 1.85), 8); k.run(2.5); say(tv.sheets[0].state === 2, 'the other one breaks the television'); say(unit(/fireplace/).sheets[0].state === 0, 'the fire glass below it is whole'); say(sunk(k, -0.3).n === 0, 'nothing fell through a floor'); say(k.panes.repairAll() === 2, 'two repaired'); say(!k.problems.length, k.problems[0] ?? 'no problems');
}
console.log(total, bad ? `${bad} to look at` : 'all as expected');
