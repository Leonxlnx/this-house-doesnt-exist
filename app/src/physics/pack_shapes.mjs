// For the pack step (node, never loaded by the page): works out the collision shapes of a finished room file and puts them into it as plain data,
// so that the browser only has to read them. The room is built with the very code of the page (index.js), nothing is described twice.
//   import { addShapes } from '../../app/src/physics/pack_shapes.mjs';   g = await addShapes(g);        g: Buffer of a .glb, gives back a new one
//   node app/src/physics/pack_shapes.mjs in.glb out.glb                                               by hand
// Without this data, or when it is older than the code (VERSION in store.js), the page makes the shapes itself: nothing breaks, it only costs time.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { VERSION, record } from './store.js';

let engine = null;
/** The physics of the app without a page. One world for all rooms of a run: shapes that two rooms share are only computed once. */
async function physics() {
  if (engine) return engine; const warn = console.warn; console.warn = () => {};
  try {
    const R = await import('@dimforge/rapier3d-compat').then((m) => m.default ?? m); await R.init(); await MeshoptDecoder.ready; const { createPhysics } = await import('./index.js'), scene = new THREE.Scene(), problems = [], none = () => {};
    const sys = { THREE, RAPIER: R, scene, camera: new THREE.PerspectiveCamera(), time: 0, dt: 1 / 60, settings: {}, input: { keys: new Set(), move: { x: 0, y: 0 }, look: { x: 0, y: 0 }, down: () => false, pressed: () => false, released: () => false, button: () => false }, events: { on: () => none, emit: none }, state: { get: (k, d) => d, set: none, has: () => false }, report: (w, e) => problems.push(`${w}: ${e?.message ?? e}`) };
    const phys = (await createPhysics(sys)) ?? sys.physics; return (engine = { R, phys, scene, problems });
  } finally { console.warn = warn; }
}

/** Reads a .glb: {json, rest}, rest = everything after the JSON chunk. */
function open(b) { if (b.readUInt32LE(0) !== 0x46546c67 || b.readUInt32LE(16) !== 0x4e4f534a) throw new Error('not a .glb'); const n = b.readUInt32LE(12); return { json: JSON.parse(b.toString('utf8', 20, 20 + n)), rest: b.subarray(20 + n) }; }
function close(json, rest) { let t = Buffer.from(JSON.stringify(json)); if (t.length % 4) t = Buffer.concat([t, Buffer.alloc(4 - (t.length % 4), 0x20)]); const h = Buffer.alloc(20); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + t.length + rest.length, 8); h.writeUInt32LE(t.length, 12); h.writeUInt32LE(0x4e4f534a, 16); return Buffer.concat([h, t, rest]); }

/** A .glb with its collision shapes in scenes[0].extras.shapes. Throws when the room cannot be built. */
export async function addShapes(glb, info = {}) {
  const { json, rest } = open(glb), scene = json.scenes[json.scene ?? 0]; if (scene.extras) delete scene.extras.shapes;
  const { R, phys, scene: world, problems } = await physics(); problems.length = 0; const bare = close(json, rest);
  // pictures are not needed, and node could not read them
  const { json: j } = open(bare); if (j.images) { for (const m of j.materials ?? []) for (const k in m) if (!['name', 'extras'].includes(k)) delete m[k]; delete j.images; delete j.textures; delete j.samplers; }
  const b = close(j, rest), { scene: root } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), ''); world.add(root); root.updateMatrixWorld(true);
  let data; try { data = record(R, () => phys.addTree(root, 'pack')); } finally { phys.removeRoom('pack'); world.remove(root); }
  if (problems.length) throw new Error(`collision shapes: ${problems.slice(0, 3).join('; ')}`);
  scene.extras = { ...scene.extras, shapes: data }; const out = close(json, rest); info.shapes = Object.keys(data.shapes).length; info.bytes = out.length - bare.length; return out;
}
export { VERSION };

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [, , from, to] = process.argv, t = performance.now(), info = {}, g = await addShapes(fs.readFileSync(from), info); fs.writeFileSync(to, g);
  console.log(`${path.basename(from)}: ${info.shapes} shapes, ${(info.bytes / 1024).toFixed(0)} KB more, ${Math.round(performance.now() - t)} ms`); process.exit(0);
}
