// Finished rooms (app/freeze.mjs, build/frozen), the half on the page. Reading a room file, leaving out what is not there at this untidiness, moving what stood wrong, records, batches, flocks
// and their coarser sizes give the same result at every visit: they are worked out once in node by the very code of this folder, and here they are only taken over.
//   frozen_worker.js  fetches and unpacks beside the page and puts the memory of every batch together
//   this file         objects out of tables, in portions; a shape makes its views when somebody asks for its corners, and most of them (colliders, members of batches) nobody ever asks
//   records.thaw, batches.thaw (batches.js, crowd.js)   records, batches and flocks out of the same tables
// Every object is what it always was (instanceof, clone, traverse, userData), only quicker to make: THREE.Object3D needs 5 to 10 us for one, and a house has 29,000 of them.
// A room whose file, moves or tidiness are others than those it was frozen with is built as before (key). ?no=frozen: always as before.
import * as THREE from 'three';
import { without } from '../render/config.js';
import { rest } from './pose.js';
import { cacheOf, tagged } from './files.js';
import { MOST } from './tidy.js';
import { NAMES, STREAM, VERSION, fetchFrozen, viewOf } from './frozen_worker.js';

/** Bits of `flags` per node. */
export const F = { MESH: 1, COLLIDER: 2, HIDDEN: 4, AUTO: 8, NAMED: 16, JOINT: 32, LIGHT: 64, ENTITY: 128 };
const PORTION = 90;              // objects between two yields: about 0.2 ms on the free machine
const WORDS = ['sets', 'melted', 'keys', 'clear', 'kin', 'prints', 'runs', 'blind', 'moves', 'tidy', 'reader', 'crowd', 'frozen'];      // switches of the address that change what a room is made of

// ------------------------------------------------------------------ objects
let objects = 1 << 24, forms = 1 << 24;          // numbers of their own, far from those of three.js
const own = (o, k, value) => { Object.defineProperty(o, k, { value, writable: true, enumerable: true, configurable: true }); return value; }, quiet = (o, k, value) => { Object.defineProperty(o, k, { value, writable: true, configurable: true }); return value; };
const late = (make, put = own) => (k) => ({ configurable: true, enumerable: false, get() { return put(this, k, make(this)); }, set(v) { put(this, k, v); } });
const accessors = (table) => Object.fromEntries(Object.entries(table).map(([k, f]) => [k, f(k)])), fixed = (value) => () => ({ value, writable: true, configurable: true });
/** The turn as three angles hangs on the quaternion, and the other way round, as in three.js: only for whoever uses it. */
function angles(o) { const q = o.quaternion, e = new THREE.Euler(); e.setFromQuaternion(q, undefined, false); e._onChange(() => { q.setFromEuler(e, false); }); q._onChange(() => { e.setFromQuaternion(q, undefined, false); }); return e; }
const COMMON = { isObject3D: fixed(true), pivot: fixed(null), customDepthMaterial: fixed(undefined), customDistanceMaterial: fixed(undefined), static: fixed(false), uuid: late(() => THREE.MathUtils.generateUUID()), rotation: late(angles), modelViewMatrix: late(() => new THREE.Matrix4(), quiet), normalMatrix: late(() => new THREE.Matrix3(), quiet), up: late(() => THREE.Object3D.DEFAULT_UP.clone()), animations: late(() => []) };

const sample = new THREE.Object3D(); rest(sample); const walk = sample.updateMatrixWorld, climb = sample.updateWorldMatrix;      // pose.js: what every resting node has for a function of its own
/** p: ten numbers per node (place, turn, size), o: where they begin. What rest() of pose.js would add is there from the start, and both matrices are right. */
function body(n, name, data, parent, p, o, auto, shown, bolted) {
  const x = p[o], y = p[o + 1], z = p[o + 2], a = p[o + 3], b = p[o + 4], c = p[o + 5], d = p[o + 6], sx = p[o + 7], sy = p[o + 8], sz = p[o + 9];
  n.id = objects++; n.name = name; n.parent = parent; n.children = []; n.position = new THREE.Vector3(x, y, z); n.quaternion = new THREE.Quaternion(a, b, c, d); n.scale = new THREE.Vector3(sx, sy, sz);
  n.matrix = new THREE.Matrix4(); n.matrixWorld = new THREE.Matrix4(); n.matrixAutoUpdate = auto; n.matrixWorldAutoUpdate = true; n.matrixWorldNeedsUpdate = false; n.layers = new THREE.Layers(); n.visible = shown; n.castShadow = false; n.receiveShadow = false; n.frustumCulled = true; n.renderOrder = 0; n.userData = data;
  n.hsPose = [x, y, z, a, b, c, d, sx, sy, sz]; n.hsTick = 1; n.hsStale = false; n.hsParent = parent; n.hsShown = shown; n.hsBolted = bolted; n.hsCount = -1; n.hsLast = null; n.hsKids = null; n.updateMatrixWorld = walk; n.updateWorldMatrix = climb;
  n.matrix.compose(n.position, n.quaternion, n.scale); n.matrixWorld.multiplyMatrices(parent.matrixWorld, n.matrix); parent.children.push(n);
}
function Knot(name, data, parent, p, o, auto, shown, bolted) { body(this, name, data, parent, p, o, auto, shown, bolted); }
Knot.prototype = Object.create(THREE.Object3D.prototype, accessors({ ...COMMON, type: fixed('Object3D') }));
function Bundle(name, data, parent, p, o, auto, shown, bolted) { body(this, name, data, parent, p, o, auto, shown, bolted); }
Bundle.prototype = Object.create(THREE.Group.prototype, accessors({ ...COMMON, type: fixed('Group'), isGroup: fixed(true) }));
function Piece(name, data, parent, p, o, auto, shown, bolted, geometry, material) { body(this, name, data, parent, p, o, auto, shown, bolted); this.geometry = geometry; this.material = material; }
Piece.prototype = Object.create(THREE.Mesh.prototype, accessors({ ...COMMON, type: fixed('Mesh'), isMesh: fixed(true), count: fixed(1), morphTargetInfluences: fixed(undefined), morphTargetDictionary: fixed(undefined) }));

// ------------------------------------------------------------------ shapes
/** The corners of a room: one view per stream, however many shapes share it. */
class Memory {
  constructor({ lists: { streams, own, shapes, bounds }, blocks, starts }) { this.r = { lists: { streams, own, shapes, bounds }, blocks, starts }; this.made = []; this.n = 0; }
  stream(s) {
    let a = this.made[s]; if (a !== undefined) return a; const { r } = this, v = viewOf(r.lists.streams, s, r.blocks, r.starts, r.lists.own); this.n++;
    a = v.step === v.items ? new THREE.BufferAttribute(v.array, v.items, v.normalized) : new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(v.array, v.step), v.items, 0, v.normalized); this.made[s] = a; return a;
  }
  attributes(i) { const L = this.r.lists.shapes, out = {}; for (let k = 0; k < 4; k++) { const s = L[i * 5 + k]; if (s >= 0) out[NAMES[k]] = this.stream(s); } return out; }
  index(i) { const s = this.r.lists.shapes[i * 5 + 4]; return s < 0 ? null : this.stream(s); }
  box(i) { const b = this.r.lists.bounds, o = i * 10; return b[o] === b[o] ? new THREE.Box3(new THREE.Vector3(b[o], b[o + 1], b[o + 2]), new THREE.Vector3(b[o + 3], b[o + 4], b[o + 5])) : null; }
  ball(i) { const b = this.r.lists.bounds, o = i * 10 + 6; return b[o] === b[o] ? new THREE.Sphere(new THREE.Vector3(b[o], b[o + 1], b[o + 2]), b[o + 3]) : null; }
}
function Shape(memory, nr) { this.id = forms++; this.name = ''; this.memory = memory; this.nr = nr; }
Shape.prototype = Object.create(THREE.BufferGeometry.prototype, accessors({
  isBufferGeometry: fixed(true), type: fixed('BufferGeometry'), uuid: late(() => THREE.MathUtils.generateUUID()), indirect: fixed(null), indirectOffset: fixed(0), morphTargetsRelative: fixed(false), _transformed: fixed(false), morphAttributes: late(() => ({})), groups: late(() => []), drawRange: late(() => ({ start: 0, count: Infinity })), userData: late(() => ({})),
  attributes: late((g) => g.memory.attributes(g.nr)), index: late((g) => g.memory.index(g.nr)), boundingBox: late((g) => g.memory.box(g.nr)), boundingSphere: late((g) => g.memory.ball(g.nr)),
}));

/** As GLTFLoader makes them from a name alone: stand-ins until the world gives a mesh its real material, for good at colliders. */
function plain(name) { const m = new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: 1 }); m.name = name; m.normalScale.y = -1; return m; }

/** Generator: r.group with everything below it, r.nodes and r.shapes by number. r: from frozen_worker.js. */
export function* thawGroup(r) {
  const { head, lists: L } = r, group = new THREE.Group(), nodes = new Array(L.parents.length), memory = (r.memoryOf = new Memory(r)), shapes = new Array(L.shapes.length / 5), mats = head.materials.map(plain), { parents, flags, meshes, looks, poses } = L; let n = 0;
  group.name = head.group.name; group.userData = head.group.userData; rest(group); group.updateMatrixWorld(true);
  for (let i = 0; i < shapes.length; i++) shapes[i] = new Shape(memory, i); yield;
  for (const text of head.texts) {
    const list = JSON.parse(text); yield;
    for (const [name, data] of list) {
      const f = flags[n], up = parents[n], parent = up < 0 ? group : nodes[up], auto = (f & F.AUTO) !== 0, shown = (f & F.HIDDEN) === 0, bolted = (f & F.COLLIDER) !== 0 && (f & F.NAMED) === 0, d = data || {};
      nodes[n] = f & F.MESH ? new Piece(name, d, parent, poses, n * 10, auto, shown, bolted, shapes[meshes[n]], mats[looks[n]]) : meshes[n] === -2 ? new Bundle(name, d, parent, poses, n * 10, auto, shown, bolted) : new Knot(name, d, parent, poses, n * 10, auto, shown, bolted); if (++n % PORTION === 0) yield;
    }
  }
  if (n !== nodes.length) throw new Error(`frozen: ${n} of ${nodes.length} objects`);
  if (r.stored?.length) { const to = group.userData.shapes.shapes; for (const t of r.stored) { for (const [k, v] of JSON.parse(t)) to[k] = v; yield; } }
  r.group = group; r.nodes = nodes; r.shapes = shapes; r.release = () => { r.memory = r.lists = r.nodes = r.shapes = r.blocks = r.stored = null; }; return group;      // release: the shapes keep what they need themselves
}

/** One thing of room.entities. Its hs is read when somebody asks for it. */
class Entity { constructor(node, room, hsOf) { this.node = node; this.id = node.userData.id ?? null; this.asset = node.userData.asset ?? null; this.room = room; this.hsOf = hsOf; } get hs() { return this.hsOf(this.node); } }
Object.defineProperty(Entity.prototype, 'hsOf', { writable: true, enumerable: false });
export function* entitiesOf(r, room, hsOf, each) {
  const { flags } = r.lists; room.entities = []; room.colliders = [];
  for (let i = 0; i < flags.length; i++) { const f = flags[i]; if (f & F.COLLIDER) room.colliders.push(r.nodes[i]); else if (f & F.ENTITY) { room.entities.push(new Entity(r.nodes[i], room, hsOf)); each(r.nodes[i]); } if (i % 600 === 599) yield; }
}

// ------------------------------------------------------------------ which rooms are finished
/** A short number for a text. */
export function digest(text) { let a = 0xdeadbeef, b = 0x41c6ce57; for (let i = 0; i < text.length; i++) { const c = text.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); } a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909); b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909); return ((b >>> 0) * 1048576 + ((a >>> 0) >>> 12)).toString(36); }
/**
 * What build/moves.json and build/tidy.json do to THIS file of a room at this untidiness, in a fixed order. Both files are written again and again while the house is being worked on, and they hold the lines for the
 * next assembly beside those for the one that is shown: what does not touch this file must not make a finished room useless (28 Dec, 02:30: seven rooms did not fit, every one of them was the same number by number).
 * The same choice as madeFor() in moves.js, fit() and goes() in tidy.js.
 */
export function doneTo(m, moves, tidy, level) {
  const v = m.v, l = [moves?.rooms?.[m.id], moves?.older?.[m.id]].filter(Boolean), a = l.find((d) => !v || d.hash === v) ?? l[0], lay = a ? [a.moves ?? 0, a.hide ?? 0, a.cuts ?? 0, a.melted ?? 0] : 0;
  let r = tidy?.rooms?.[m.id], cuts = true; if (r && v && r.v && r.v !== v) { if (r.before?.v === v) r = r.before; else cuts = false; } if (!r || level >= MOST) return [lay, 0];
  const rows = (o, keep) => Object.entries(o ?? {}).map(([k, x]) => [k, keep(x)]).filter(([, x]) => x !== null).sort(([p], [q]) => (p < q ? -1 : 1)), out = (n) => (n > level ? 1 : null), some = (x) => (x.length ? x : null);
  return [lay, [r.raw ? [rows(r.things, (n) => n), r.groups ?? 0, r.rest ?? 0] : rows(r.things, out), rows(r.fixed, out), cuts ? rows(r.cuts, (c) => some(c.filter(([n]) => n > level).map(([, b]) => b))) : 0, rows(r.cords, out), rows(r.skins, (s) => some(rows(s, out)))]];
}
/** What a finished room was made from. m: its entry in the manifest, moves, tidy: the whole files, level: untidiness. */
export function keyOf(m, moves, tidy, level) { return [VERSION, m.v ?? 0, m.glb, level, digest(JSON.stringify([m.lightmaps?.sky ? 1 : 0, Object.keys(m.lightmaps?.groups ?? {}), m.exterior ? 1 : 0, doneTo(m, moves, tidy, level)]))].join('|'); }

export function createFrozen(sys, base, { make = () => new Worker(new URL('./frozen_worker.js', import.meta.url), { type: 'module' }), hands = Math.max(2, Math.min(3, (globalThis.navigator?.hardwareConcurrency ?? 4) >> 2)) } = {}) {
  const off = without(sys), P = sys.params, on = !WORDS.some((w) => off.has(w)) && !['nobatch', 'synthetic', 'crowd'].some((k) => P?.has?.(k)) && ((P?.get?.('try') ?? '').split(',').includes('frozen') || !TRY), S = { on, rooms: 0, other: [], missing: [], failed: [], again: [], beside: 0, page: 0 };          // again: what had to be put together on the page all the same: the materials of a batch are not alike there as they were in node
  let index = null, asked = null, moves = null, tidy = null, level = 0, crew = [], count = 0, timer = 0, broken = false; const open = new Map(), wait = [], early = new Map();
  /** Asked for with the first lists: {rooms: {id: {file, key}}}. */
  const list = () => (asked ??= !on ? Promise.resolve({}) : staff() && fetch(`${base}frozen/index.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((j) => (index = j?.rooms ?? {})).catch(() => (index = {})));
  /** The workers begin to load while the lists are still on their way: a tenth of a second that nobody has to wait for later. */
  function staff() { if (!broken && !off.has('beside')) try { while (crew.length < hands) hire(); } catch { broken = true; close(); } return true; }
  function hire() { const w = make(), h = { w, up: false, busy: 0 }; crew.push(h); w.onmessage = ({ data }) => { if (data.ready) { h.up = true; give(); return; } const j = open.get(data.id); if (!j) return; open.delete(data.id); h.busy--; give(); lull(); if (data.error) j.no(new Error(data.error)); else j.ok(data.r); }; w.onerror = (e) => { e?.preventDefault?.(); broken = true; close(); }; }
  function give() { for (const h of crew) while (wait.length && h.up && h.busy < 1) { const j = wait.shift(); h.busy++; open.set(j.id, j); h.w.postMessage({ id: j.id, ...j.what }); } }
  function close() { clearTimeout(timer); const l = [...open.values(), ...wait]; for (const h of crew) h.w.terminate?.(); crew = []; open.clear(); wait.length = 0; for (const j of l) j.no(Object.assign(new Error('worker gone'), { lost: true })); }
  function lull() { clearTimeout(timer); if (!open.size && !wait.length) { timer = setTimeout(() => { if (!open.size && !wait.length) close(); }, 20000); timer?.unref?.(); } }
  async function read(what) {
    if (!broken && !off.has('beside')) { staff(); if (!broken) try { const r = await new Promise((ok, no) => { wait.push({ id: ++count, what, ok, no }); clearTimeout(timer); give(); }); S.beside++; return r; } catch (e) { if (!e.lost) throw e; } }
    S.page++; return fetchFrozen(what);
  }
  /** The finished room of this entry of the manifest, or null: then it is built from its file. packed: the name of the packed copy when there is one. */
  async function take(m, zip) {
    if (!on) return null; await list(); const e = index?.[m.id]; if (!e) { S.missing.push(m.id); return null; } if (e.key !== keyOf(m, moves, tidy, level)) { S.other.push(m.id); return null; }
    const own = await sys.world?.ready?.room(m.id, e.file); if (own?.head.key === e.key) { S.rooms++; S.ready = (S.ready ?? 0) + 1; own.key = e.key; return own; }
    const href = (p) => new URL(tagged(base, p), globalThis.location?.href ?? 'http://house/').href, room = zip?.[m.glb] && !off.has('packed') ? `${m.glb}.gz` : m.glb;
    try { const r = await read({ frozen: `${href(`frozen/${e.file}`)}${/[?]/.test(href(`frozen/${e.file}`)) ? '' : `?v=${e.file}`}`, room: href(room) }); if (!r || r.head.key !== e.key) throw new Error('does not fit'); S.rooms++; r.key = e.key; return r; } catch (x) { S.failed.push(`${m.id}: ${x.message}`); return null; }
  }
  return {
    on, stats: S, list, close, cacheOf,
    /** The two files the key is made of, as they were read, and how untidy it is. */
    use(m, t, n) { moves = m; tidy = t; level = n; },
    ahead(m, zip) { let p = early.get(m.id); if (!p) { p = take(m, zip); early.set(m.id, p); } return p; },
    take(m, zip) { const p = early.get(m.id); if (!p) return take(m, zip); early.delete(m.id); return p; },
  };
}
/** true: only with ?try=frozen. On for everybody since 27 Dec, 23:31: 21 rooms the same number by number (app/test/frozen.test.mjs), kitchen and garage looked at. */
const TRY = false;
export { STREAM };
