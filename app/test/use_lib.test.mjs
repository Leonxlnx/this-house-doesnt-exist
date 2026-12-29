// Things for the use_* tests: a table, paper, tools made of simple shapes with the sizes and origins of the real assets. Run alone it only says so.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { house } from './interact.kit.mjs';
export { THREE };
export const Y = 0.75;
/** A house with floor and table (top at 0.75, 1.6 x 0.8 m, middle at z -0.9), the person at the origin looking at the table. */
export async function make(fill, behaviors) {
  const k = await house(behaviors); k.sys.hs ??= (n) => { const h = n.userData?.hs; return h ? (typeof h === 'string' ? JSON.parse(h) : h) : {}; };
  k.voices = []; k.sys.audio.noise = (o) => { const h = { ...o, stop() { h.over = true; } }; k.voices.push(h); return h; }; k.sys.audio.tone = (o) => { k.sounds.push(['tone', o]); return { stop() {} }; };
  k.fx = []; k.flames = []; const log = (n, r = null) => (...a) => { k.fx.push([n, ...a]); return r; };
  k.sys.fx = { crumbs: log('crumbs'), puff: log('puff'), sparks: log('sparks'), splash: log('splash'), wipe: log('wipe', { bits: 3, litres: 0.01 }), drop: log('drop'), spill: log('spill'), steam: () => ({ rate: 0, dispose() {} }), smoke: () => ({ rate: 0, dispose() {} }), draft: (o) => { const d = { ...o, position: new THREE.Vector3(), dispose() { d.gone = true; } }; k.fx.push(['draft', d]); return d; }, water: (o) => { const w = { ...o, stop() { w.over = true; } }; k.fx.push(['water', w]); return w; }, flame: (o) => { const f = { level: 0, ...o, dispose() { f.gone = true; } }; k.flames.push(f); return f; } };
  k.notes = []; k.sys.ui = { note: (t) => k.notes.push(t) };
  k.solid('floor', [24, 0.4, 24], [0, -0.2, 0]); k.solid('table', [1.6, 0.06, 0.8], [0, Y - 0.03, -0.9]); const x = fill?.(k) ?? {}; k.build(); k.frames(10);
  k.inst = (name, node = null) => { const l = [...k.hands.byBehavior(name)]; const b = node ? l.find((i) => i.node === node) : l[0]; if (!b) throw new Error(`no ${name}: ${k.problems.join(' | ')}`); return b; };
  k.take = (node, s = 0.7) => { if (!k.sys.grab.take(node)) throw new Error('cannot take ' + node.name); k.seconds(s); if (k.sys.grab.held !== node) throw new Error('not in the hand: ' + node.name); };
  k.heard = (n) => k.sounds.filter(([s]) => s === n).length; k.clean = () => { const l = k.problems.filter((p) => !/^player/.test(p)); if (l.length) throw new Error(l[0]); };        // the player is not under test here
  /** Holds a button and moves the mouse: list of [dx, dy, frames], then lets go. */
  k.pull = (list, c = 'Mouse2') => { k.down(c); k.frame(); for (const [dx, dy, n] of list) k.frames(n, () => ({ dx, dy })); k.up(c); k.frame(); };
  return [k, x];
}
/** One mesh from boxes, cylinders or any geometry: [geometry, x, y, z]. Pieces stay loose, as in the real assets. */
export function merged(list) { return mergeGeometries(list.map(([g, x = 0, y = 0, z = 0]) => { const q = (g.index ? g : g).clone(); q.translate(x, y, z); return q; })); }
export const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
/** Cylinder along an axis. */
export const rod = (r, l, axis = 'x', r2 = r) => { const g = new THREE.CylinderGeometry(r2, r, l, 12); if (axis === 'x') g.rotateZ(-Math.PI / 2); if (axis === 'z') g.rotateX(Math.PI / 2); return g; };
export function thing(k, name, at, geometry, hs, col = null, asset = null) {
  const n = k.node(name.replace(/\W+/g, '_'), at, k.scene, { prop: true, mat: 'plastic', collider: 'compound', name, ...hs }); if (asset) n.userData.asset = asset; if (geometry) { const m = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial()); m.name = name + '_mesh'; n.add(m); n.mesh = m; }
  geometry?.computeBoundingBox(); const b = geometry?.boundingBox, s = b?.getSize(new THREE.Vector3()), c = b?.getCenter(new THREE.Vector3()); for (const [i, q] of (col ?? [[[s.x, s.y, s.z], [c.x, c.y, c.z]]]).entries()) k.box('col_' + i, q[0], q[1], n); return n;
}
/** Letter paper as small/sheet makes it: two sides and a rim, a grid of 10 x 16, print up, 0.8 mm above its origin plane. */
export function sheet(k, at, { w = 0.2159, d = 0.2794, nx = 10, nz = 16, name = 'letter', behavior = [], mass = 0.0045, mat = 'paper' } = {}) {
  const top = new THREE.PlaneGeometry(w, d, nx, nz).rotateX(-Math.PI / 2).translate(0, 0.0009, 0), low = new THREE.PlaneGeometry(w, d, nx, nz).rotateX(Math.PI / 2).translate(0, 0.0007, 0); return thing(k, name, at, mergeGeometries([top, low]), { mass, mat, behavior }, [[[w - 0.012, 0.0012, d - 0.012], [0, 0.0008, 0]]]);
}
// ---------------------------------------------------------------- the real things, when their exports lie on this machine
// desk:<file>  build/t/dsk/glb (cook/lanes/D/desk_tools/export.py)     tool:<root name>  build/preview/_st.glb (cook/lanes/D/_st_lineup.py)
// home:<asset:kind>  build/t/use/home.json (python build/t/use/home.py, no Blender needed)     room:<room>/<id>  build/rooms/<room>.glb
// flat:<asset:kind>  build/t/use/desk.json (the same script with OUT=...): envelopes and pens with their picture coordinates, which the desk: files do not have
const BUILD = fileURLToPath(new URL('../../build/', import.meta.url)), files = new Map();
async function glb(path) {
  if (files.has(path)) return files.get(path); if (!fs.existsSync(path)) { files.set(path, null); return null; } await MeshoptDecoder.ready; const b = fs.readFileSync(path), w = console.warn, e = console.error; console.warn = console.error = () => {};
  try { const g = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), '')).scene; g.updateMatrixWorld(true); files.set(path, g); return g; } finally { console.warn = w; console.error = e; }
}
function grow(d) {
  let n; const mats = d.prims ? Object.entries(d.prims) : []; const one = ([name, ix]) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(d.pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(d.uv, 2)); g.setIndex(ix); g.computeVertexNormals(); const m = new THREE.MeshStandardMaterial(); m.name = name; return new THREE.Mesh(g, m); };
  if (mats.length === 1) n = one(mats[0]); else { n = new THREE.Group(); mats.forEach((m, i) => { const q = one(m); q.name = `${d.name}_${i}`; n.add(q); }); }
  n.name = d.name; new THREE.Matrix4().fromArray(d.m).decompose(n.position, n.quaternion, n.scale); if (d.hs) n.userData.hs = JSON.stringify(d.hs); for (const c of d.kids) n.add(grow(c)); return n;
}
/** A copy of a real asset with its feet at `at`, or null when its export is not there. The root (or the first loose thing below it) gets the id. */
export async function real(k, key, at, { turn = 0, hs = null } = {}) {
  const [kind, ...r] = key.split(':'), rest = r.join(':'); let src = null;
  if (kind === 'desk') { const g = await glb(`${BUILD}t/dsk/glb/${rest}.glb`); src = g?.children.find((n) => n.children.length) ?? null; } else if (kind === 'tool') src = (await glb(`${BUILD}preview/_st.glb`))?.children.find((n) => (n.userData?.name ?? n.name) === rest) ?? null;
  else if (kind === 'room') { const [room, id] = rest.split('/'), g = await glb(`${BUILD}rooms/${room}.glb`); g?.traverse((n) => { if (!src && (n.userData?.id ?? n.name) === id) src = n; }); } else { const f = `${BUILD}t/use/${kind === 'flat' ? 'desk' : 'home'}.json`; if (!files.has(f)) files.set(f, fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {}); const d = files.get(f)[rest]; if (d) src = grow(d); }
  if (!src) return null; const o = src.clone(true); o.traverse((n) => { if (n.isMesh) { n.geometry = n.geometry.clone(); if (/^col_/.test(n.name)) n.visible = false; } n.userData = { ...n.userData }; }); o.position.set(...at); o.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), turn); o.userData.id = `${o.name}_${++count}`; if (hs) o.userData.hs = JSON.stringify({ ...JSON.parse(o.userData.hs ?? '{}'), ...hs }); k.scene.add(o); return o;
}
let count = 0;
if (process.argv[1]?.endsWith('use_lib.test.mjs')) console.log('all passed (only helpers in here)');
