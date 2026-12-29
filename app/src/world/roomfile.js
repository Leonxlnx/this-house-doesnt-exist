// The second half of reading a room file (first half: packed.js): makes the objects, in portions. Everything comes out as GLTFLoader makes it (names, user
// data, shared geometries, interleaved normals, bounds, copies of a mesh that several nodes use): app/test/fast.files.test.mjs compares the two.
import * as THREE from 'three';
import { ACC, NAMES } from './packed.js';

const TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const PORTION = 80;              // work between two yields: an object counts 1, a geometry 4 and 1 more for every 16 kB. About 0.5 ms

/** Generator: the group of the room. */
export function* buildRoom(p) {
  let work = 0; const heavy = (n) => (work += n) >= PORTION && !(work = 0);
  const used = new Map(), unique = (n) => { const s = THREE.PropertyBinding.sanitizeNodeName(n || ''), k = used.get(s); if (k === undefined) { used.set(s, 0); return s; } used.set(s, k + 1); return `${s}_${k + 1}`; };
  const scene = JSON.parse(p.scene), defs = [], meshes = []; for (const t of p.nodes) { for (const d of JSON.parse(t)) defs.push(d); yield; } for (const t of p.meshes) { for (const d of JSON.parse(t)) meshes.push(d); yield; }

  // the names of the nodes come first, from the top down: they are what the behaviours look for
  const refs = new Array(meshes.length).fill(0), copies = new Array(meshes.length).fill(0), names = [], order = []; { const stack = [...scene.nodes].reverse(); while (stack.length) { const i = stack.pop(), d = defs[i]; order.push(i); names[i] = d.name ? unique(d.name) : ''; if (d.mesh !== undefined) refs[d.mesh]++; if (order.length % 1000 === 0) yield; for (let k = (d.children?.length ?? 0) - 1; k >= 0; k--) stack.push(d.children[k]); } } yield;
  const mats = JSON.parse(p.materials).map((d) => material(d.name ?? '', d.extras)), plain = material('', null), flat = material('', null); flat.flatShading = true;      // stand-ins until the world gives every mesh its real material
  const attrs = new Map(), geos = new Map(), { blocks, starts } = p;
  /** The buffer a place lies in (packed.js has cut them): its number. */
  function block(at) { let lo = 0, hi = starts.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (starts[m] <= at) lo = m; else hi = m - 1; } return lo; }
  function attribute(i) {
    let a = attrs.get(i); if (a) return a; const o = i * ACC, [from, n, items, type, norm, step] = p.acc.subarray(o, o + ACC), T = TYPES[type], b = T.BYTES_PER_ELEMENT, k = block(from), own = blocks[k], zero = starts[k], data = new T(own, from - zero, Math.floor(Math.min(n * step, own.byteLength - from + zero) / b));
    a = step === items * b ? new THREE.BufferAttribute(data, items, !!norm) : new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(data, step / b), items, 0, !!norm); attrs.set(i, a); work += data.byteLength / 16384; return a;
  }
  function geometry([list, index]) {
    const key = `${index}|${list.map((e) => e.join(':')).sort().join()}`; let g = geos.get(key); if (g) return g; g = new THREE.BufferGeometry(); geos.set(key, g);
    for (const [n, i] of list) { g.setAttribute(NAMES[n], attribute(i)); if (n === 'POSITION' && p.box[i * 6] === p.box[i * 6]) { const m = p.box.subarray(i * 6, i * 6 + 6); g.boundingBox = new THREE.Box3(new THREE.Vector3(m[0], m[1], m[2]), new THREE.Vector3(m[3], m[4], m[5])); g.boundingSphere = new THREE.Sphere(g.boundingBox.getCenter(new THREE.Vector3()), g.boundingBox.min.distanceTo(g.boundingBox.max) / 2); } }
    if (index >= 0) g.setIndex(attribute(index)); work += 4; return g;
  }
  const made = [];
  for (const i of order) {
    const k = defs[i].mesh; if (k === undefined || made[k]) continue; const d = meshes[k], parts = [];
    for (const q of d.p) { const g = geometry(q), m = new THREE.Mesh(g, mats[q[2]] ?? (g.attributes.normal ? plain : flat)); m.name = unique(d.n || `mesh_${k}`); if (d.x) Object.assign(m.userData, d.x); parts.push(m); if (heavy(1)) yield; }
    if (parts.length === 1) made[k] = parts[0]; else { made[k] = new THREE.Group(); for (const m of parts) made[k].add(m); }
  }
  const nodes = [];
  for (const i of order) {
    const d = defs[i]; let o; if (d.mesh === undefined) o = new THREE.Object3D(); else if (refs[d.mesh] <= 1) o = made[d.mesh]; else { o = made[d.mesh].clone(); o.name += `_instance_${copies[d.mesh]++}`; }
    if (d.name) { o.userData.name = d.name; o.name = names[i]; } if (d.extras) Object.assign(o.userData, d.extras);
    if (d.translation) o.position.fromArray(d.translation); if (d.rotation) o.quaternion.fromArray(d.rotation); if (d.scale) o.scale.fromArray(d.scale); nodes[i] = o; if (heavy(2)) yield;
  }
  for (const i of order) { for (const c of defs[i].children ?? []) nodes[i].add(nodes[c]); if (heavy(0.3)) yield; }
  const group = new THREE.Group(); if (scene.name) group.name = unique(scene.name); if (scene.extras) Object.assign(group.userData, scene.extras);
  if (p.stored.length) { const to = group.userData.shapes.shapes; for (const t of p.stored) { for (const [k, v] of JSON.parse(t)) to[k] = v; yield; } }
  for (const i of scene.nodes) { group.add(nodes[i]); nodes[i].updateMatrixWorld(); if (heavy(1 + (defs[i].children?.length ?? 0))) yield; }
  return group;
}
/** As GLTFLoader makes them from a name alone. */
function material(name, extras) { const m = new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: 1 }); m.name = name; if (extras) Object.assign(m.userData, extras); m.normalScale.y = -1; return m; }
