// For the tests of what is not nailed down: the headless physics of physics.lib.mjs plus sys.tumble, and things from the built rooms.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { PER, kit as physicsKit } from './physics.lib.mjs';
import { Tumble } from '../src/behaviors/tumble.js';
export * from './physics.lib.mjs';
export { THREE };

/** The headless physics with sys.tumble. */
export async function kit() {
  const k = await physicsKit(); k.T = k.sys.tumble = new Tumble(k.sys); let n = 0; k.sys.camera.position.set(0, 1.65, 3);
  k.hooks.push((h) => { k.T.fixed(h); if (n++ % PER === 0) k.T.update(PER * h); }); k.rec = (node) => k.phys.byNode.get(node);
  k.pos = (node) => k.rec(node).p1.clone(); k.up = (node) => new THREE.Vector3(0, 1, 0).applyQuaternion(k.rec(node).q1).y; k.lean = (node) => (Math.acos(Math.max(-1, Math.min(1, k.up(node)))) * 180) / Math.PI;
  /** Pushes a thing with a speed change at its middle, or higher. */
  k.push = (node, dv, at = null) => { const r = k.rec(node), m = r.mass; k.phys.impulse(node, new THREE.Vector3(...dv).multiplyScalar(m), at ? new THREE.Vector3(...at) : undefined); };
  /** Like k.build of a room behind the loading screen, then meets the new things. */
  k.go = () => { k.build(); k.run(0.3); return k; }; return k;
}

const rooms = new Map(), BUILD = fileURLToPath(new URL('../../build/rooms/', import.meta.url));
export const ROOMS = fs.existsSync(BUILD) ? fs.readdirSync(BUILD).filter((x) => x.endsWith('.glb')).map((x) => x.slice(0, -4)) : [];
export async function room(id) {
  if (rooms.has(id)) return rooms.get(id); await MeshoptDecoder.ready; const b = fs.readFileSync(BUILD + id + '.glb'), ab = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), w = console.warn, e = console.error; console.warn = console.error = () => {};
  try { const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(ab, '')).scene; g.updateMatrixWorld(true); rooms.set(id, g); return g; } finally { console.warn = w; console.error = e; }
}
/** Things that a test names and that stand in another room by now. */
const ELSEWHERE = { 'f1_living/floor_lamp': ['f2_primary', 'floor_lamp_bed'] };
/** A real thing out of a built room, standing upright at `at`. */
export async function real(k, roomId, id, at, { turn = 0 } = {}) {
  const g = await room(roomId); let hit = null; g.traverse((n) => { if (!hit && (n.userData?.id ?? n.name) === id) hit = n; }); if (!hit && ELSEWHERE[`${roomId}/${id}`]) return real(k, ...ELSEWHERE[`${roomId}/${id}`], at, { turn }); if (!hit) throw new Error(`${id} is not in ${roomId}`);
  const c = hit.clone(true); c.traverse((n) => { if (n.isMesh) n.geometry = n.geometry.clone(); }); const s = hit.getWorldScale(new THREE.Vector3()); c.position.set(...at); c.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), turn); c.scale.copy(s); k.scene.add(c); return c;
}
