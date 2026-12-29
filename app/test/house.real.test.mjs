// The bath, laundry and key behaviours on the rooms as they were built (build/rooms/*.glb). A room that is not built yet, or has none of the things in
// it, only says so: run it again after a build. node app/test/house.real.test.mjs [part of a name]
import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { THREE, kitchen, suite } from './kitchen.kit.mjs';
import { partsOf } from '../src/behaviors/kitchen_util.js';

const { test, ok, say, run } = suite(), NAMES = ['toilet', 'shower', 'exhaust_fan', 'washer', 'dryer', 'faucet', 'sink_basin', 'tub_filler', 'tub_water', 'tubs', 'key_racks', 'key_rack', 'use_keys', 'door_lock'], DEFS = {};
for (const n of NAMES) DEFS[n] = (await import(`../src/behaviors/${n}.js`)).default;
/** The parts a behaviour looks for, by kind. */
const PANEL = 'btn_power btn_start display door drum knob_cycle', WANT = {
  toilet: () => 'lever lid seat bowl_water tank_water tank_float tank_flapper', washer: () => PANEL, dryer: () => `${PANEL} lint`,
  shower: (hs) => (hs.kind === 'thermostat' ? 'handle_flow handle_temp shower_outlet slider hand_shower hand_outlet hose' : 'lever diverter outlet shower_outlet'), tub_filler: () => 'diverter hand_shower hand_outlet hose',
};
async function room(name) {
  const file = new URL(`../../build/rooms/${name}.glb`, import.meta.url); if (!fs.existsSync(file)) return null; await MeshoptDecoder.ready;
  const b = fs.readFileSync(file), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), ''), k = await kitchen(DEFS, { fx: false });
  k.sys.hs ??= (n) => { const h = n?.userData?.hs; return !h ? {} : typeof h === 'string' ? JSON.parse(h) : h; }; k.sys.byBehavior ??= (n) => k.hands.byBehavior(n); k.scene.add(g.scene); k.root = g.scene; return k;
}
const find = (k, id) => { let f = null; k.root.traverse((n) => { if (n.name === id) f ??= n; }); return f; };

for (const name of ['f1_powder', 'f1_laundry', 'f2_hallbath', 'f2_primary_bath', 'f1_mudhall']) test(`${name}: every part is there, everything runs`, async () => {
  const k = await room(name); if (!k) return say('not built yet'); k.build(); k.seconds(1); const line = [], gone = [];
  for (const n of NAMES) { if (n === 'door_lock' || n === 'tubs' || n === 'key_racks') continue; const all = [...k.hands.byBehavior(n)]; if (all.length) line.push(`${n} ${all.length}`); for (const b of all) { const P = partsOf(k.sys, b.node ?? b.root), want = WANT[n]?.(k.sys.hs(b.node ?? b.root)) ?? ''; for (const p of want.split(' ')) if (p && !P.has(p)) gone.push(`${n}: ${p}`); } }
  say(line.join(', ') || 'none of them in this build yet'); ok(!gone.length, `missing ${gone.join(', ')}`);
  for (const b of k.hands.byBehavior('washer')) { ok(b.start() !== false, 'washer starts'); } for (const b of k.hands.byBehavior('dryer')) b.start(); k.seconds(2); k.clean();
});
test('the front door of the house: locked, the key opens it, the key locks it again', async () => {
  const k = await room('f1_foyer'), L = k && find(k, 'door_front_leaf'); if (!L) return say('not built yet'); const cyl = find(k, 'door_front_cylinder'); k.sys.state.set('lock.door_front', true);
  k.solid('porch', [3, 0.2, 3], [5.8, -0.1, 1.7]); k.solid('table', [0.3, 0.6, 0.3], [7.0, 0.3, 1.0]); const n = k.node('house_keys', [7.0, 0.601, 1.0], k.scene, { prop: true, mass: 0.058, mat: 'metal', behavior: 'use_keys', name: 'house keys', key: 'front_door', id: 'house_keys' }); k.box('keys_mesh', [0.09, 0.004, 0.03], [0, 0.002, 0], n); k.box('col_keys', [0.09, 0.005, 0.08], [0, 0.0025, 0], n);
  k.build(); k.seconds(0.5); const at = new THREE.Box3().setFromObject(cyl).getCenter(new THREE.Vector3()), j = k.joint(L), d = k.hands.byBehavior('door_lock').find((i) => i.role === 'leaf' && i.node === L).door; k.stand(at.x - 0.1, at.z + 0.75, [at.x, at.y, at.z]); ok(k.hands.prompt === 'Locked', k.hands.prompt); k.click(); k.seconds(1); ok(j.open01 < 0.002, 'stays shut');
  k.sys.grab.take(n); k.seconds(0.6); k.look([at.x, at.y, at.z]); k.frames(3); ok(k.hands.prompt === 'Unlock with the key', k.hands.prompt); k.click(); k.seconds(2.2); ok(!d.locked, 'unlocked'); k.frames(3); const second = k.hands.prompt; k.look([at.x, at.y + 0.02, at.z]); k.frames(3); say(`at the plug: ${second}, 20 mm beside it: ${k.hands.prompt}`); k.look([at.x, at.y, at.z]); k.frames(3); ok(second === 'Lock with the key', second); k.click(); k.seconds(2.2); ok(d.locked, 'locked again');
  k.click(); k.seconds(2.2); ok(!d.locked, 'open again'); k.sys.grab.drop(); k.seconds(0.4); k.look([at.x - 0.5, 1.2, at.z]); k.frames(3); say(k.hands.prompt); k.click(); k.seconds(3); ok(j.open01 > 0.5, `opens ${j.open01.toFixed(2)}`); k.clean();
});
run();
