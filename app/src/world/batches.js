// Draws many resting things with few calls. Every mesh that shares a look with others goes into a BatchedMesh; the original mesh stays in the scene graph as
// the handle everybody works with and draws itself again as soon as it changes (records.js notices: moved, hidden, another material, another shape).
// What may go together (every step has its word in the address, '?no=sets,melted,keys,clear,kin', to find a fault; '?nobatch' switches all of it off):
//   sets    the pieces of a thing with several materials (records.js, kind 'thing')
//   melted  what the house is built of: trim, frames, tiles, walls. It never moves, but it can be taken down, holed and hidden like everything else
//   keys    the printed signs on touch keys, which are pressed one by one
//   clear   glass: farthest first instead of nearest first
//   runs    neighbours in the buffer are drawn in one go. On Windows the browser turns every member of a multi draw into a call of its own (gl_DrawID), so 300 members
//           in view are 300 calls for the driver. Each corner carries the number of its member instead (hsMember), and one call covers whole stretches
//   kin     several materials that only differ in colour, roughness and metal: the member brings those along (materials.js, kin())
import * as THREE from 'three';
import { without } from '../render/config.js';
import { Note } from './late.js';
import { rest } from './pose.js';

const _pv = new THREE.Matrix4(), _f = new THREE.Frustum(), _s = new THREE.Sphere(), _c = new THREE.Vector3(), _k = new THREE.Vector4(), _b = new THREE.Box3();
const MIN_MEMBERS = 2, MAX_TRIS = 60000;      // one call instead of two is already a gain; a single huge mesh gains nothing from a batch
const MAX_VERTS = 65000;                      // per batch: 16 bit indices, and one upload never holds up a picture
const RESORT = 1.5 * 1.5;                     // metres (squared) the eye walks before the members are put in a new order, nearest first
const COPY = 1500;                            // corners: a second thing of the same shape gets corners of its own up to this size, so that it can be part of a run
export const GAP = 1500 * 3;                         // corners of triangles that nobody would see but that may be drawn to keep a run together: cheaper than another call
const LARGE = 2.5;                            // metres of radius: walls, floors, ceilings. render/index.js draws them after everything that stands in front of them (15.6 -> 11.9 ms), as a batch too

// Number of the member + 2 in every corner; 0 and 1 (what a shape without this attribute gets: nothing, or the last value three.js has set for a missing colour) stand for "look it up in the table with gl_DrawID", as three.js does it.
// Changed for all materials at once: shadows, mirrors and probes draw the same batches with shaders of their own.
const FROM = 'float getIndirectIndex( const in int i ) {';
if (!THREE.ShaderChunk.batching_pars_vertex.includes('hsMember')) THREE.ShaderChunk.batching_pars_vertex = THREE.ShaderChunk.batching_pars_vertex.replace(FROM, `attribute float hsMember;\n\t${FROM}\n\t\tif ( hsMember > 1.5 ) return hsMember - 2.0;`);
/** The same shape with the number of its member in every corner (0 = several things share it). */
export function numbered(g, member) {
  const out = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) out.attributes[k] = a; out.index = g.index; out.boundingBox = g.boundingBox; out.boundingSphere = g.boundingSphere;
  out.attributes.hsMember = new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(member), 1); return out;
}
/** Order along a curve through the room: what stands together lies together in the buffer, and is seen or hidden together. */
const spread = (x) => { x &= 1023; x = (x | (x << 16)) & 0x30000ff; x = (x | (x << 8)) & 0x300f00f; x = (x | (x << 4)) & 0x30c30c3; return (x | (x << 2)) & 0x9249249; };
export const placeOf = (c) => spread(Math.floor(c.x / 0.7) + 512) | (spread(Math.floor(c.z / 0.7) + 512) << 1) | (spread(Math.floor(c.y / 1.4) + 512) << 2);

/** Its shadow is drawn by a far batch (distant.js, shade()): in the views of the sun, the only ones without perspective, nobody else draws it. */
export const shaded = (r) => r.fars !== null && r.fars !== undefined && r.fars.cast;

/** Same attributes in the same layout can share one vertex buffer. */
const layouts = new WeakMap();
export const layoutOf = (g) => { let k = layouts.get(g); if (!k) layouts.set(g, (k = Object.entries(g.attributes).map(([n, a]) => `${n}${a.itemSize}${a.normalized ? 'n' : ''}${a.array.constructor.name}`).sort().join() + (g.index ? '|i' : ''))); return k; };
export const triangles = (g) => (g.index ? g.index.count : g.attributes.position.count) / 3;

/**
 * The same shape with every attribute in an array of its own. Our rooms come with padded rows (interleaved), and three.js copies those number by number through
 * two functions each: 65,000 corners take 12 ms that way, 1 ms this way. Index and bounds are shared with the original.
 */
export function tight(g) {
  if (!Object.values(g.attributes).some((a) => a.isInterleavedBufferAttribute)) return g; const out = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(g.attributes)) {
    if (!a.isInterleavedBufferAttribute) { out.attributes[name] = a; continue; } const n = a.count, w = a.itemSize, src = a.data.array, step = a.data.stride, to = new src.constructor(n * w);
    for (let c = 0; c < w; c++) for (let i = 0, o = c, p = a.offset + c; i < n; i++, o += w, p += step) to[o] = src[p]; out.attributes[name] = new THREE.BufferAttribute(to, w, a.normalized);
  }
  out.index = g.index; out.boundingBox = g.boundingBox; out.boundingSphere = g.boundingSphere; return out;
}
/** A table of colours from the start, also for batches of one material: with some that have it and some that have not three.js would change the shader of the shadows from batch to batch. */
export const colours = (b) => { if (!b._colorsTexture) b._initColorsTexture(); return b; };

/**
 * BatchedMesh whose drawn members differ between the camera and the shadow passes. The card keeps one list of all members, nearest first,
 * and a member that is not drawn has the length 0 in it: nothing has to be sent again while the eye stays near the place it was sorted for.
 */
class Batch extends THREE.BatchedMesh {
  constructor(...a) { super(...a); this.recs = []; this.order = []; this.lengths = []; this.list = { stale: true, eye: new THREE.Vector3(), note: new Note() }; this.clear = false; this.veiled = false; this.runs = false; this.solo = []; this.froms = []; this.frustumCulled = true; this.perObjectFrustumCulled = false; this.sortObjects = false; this.raycast = nothing; colours(this); }      // picking finds the things themselves
  /** Sets the order. The shadow passes draw through copies of this object, so state that has to last sits in objects. */
  arrange(eye) {
    const { order, lengths, list, froms } = this, bytes = this.geometry.index ? this.geometry.index.array.BYTES_PER_ELEMENT : 1, ids = this._indirectTexture.image.data; order.length = 0;
    for (const r of this.recs) if (r) { r.depth = eye.distanceToSquared(r.center); order.push(r); }
    order.sort(this.clear ? farther : this.runs ? along : nearer); list.stale = false; list.eye.copy(eye);
    for (let i = 0; i < order.length; i++) { const g = this._geometryInfo[this._instanceInfo[order[i].instance].geometryIndex]; this._multiDrawStarts[i] = g.start * bytes; froms[i] = g.start; lengths[i] = g.count; ids[i] = order[i].instance; }
    this._indirectTexture.needsUpdate = true; this._multiDrawBytesPerElement = bytes;
  }
  /** main: the camera the visibility system has worked for. Other cameras get every member in their view. */
  collect(camera, main) {
    const { note } = this.list; if (main) { if (!this.list.stale && note.holds(this.visibility, this)) { this._multiDrawCount = note.n; return; } } else note.spoil(); this.fresh(camera, main); if (main) note.take(this.visibility, this);
  }
  fresh(camera, main) {
    const { order, lengths, list, clear } = this, counts = this._multiDrawCounts; let n = 0; _c.setFromMatrixPosition(camera.matrixWorld);
    if (list.stale || (main && _c.distanceToSquared(list.eye) > RESORT)) this.arrange(_c);
    if (!main) { _pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); _f.setFromProjectionMatrix(_pv, camera.coordinateSystem, camera.reversedDepth); }
    const sun = !main && camera.projectionMatrix.elements[15] === 1; if (this.runs) { this.join(main, sun); return; }
    for (let i = 0; i < order.length; i++) {
      const r = order[i]; let seen = r.batched && !(sun && shaded(r)); if (seen) { if (main) seen = !(clear ? r.out : r.culled || r.far); else { _s.center.copy(r.center); _s.radius = r.radius; seen = _f.intersectsSphere(_s); } }
      counts[i] = seen ? lengths[i] : 0; if (seen) n = i + 1;
    }
    this._multiDrawCount = n;
  }
  /** The same with runs: the first member of a stretch draws all of it. Between two that are seen there may lie a few that are not, as long as they are at rest here (a thing that has left draws itself). */
  join(main, sun) {
    const { order, lengths, solo, froms } = this, starts = this._multiDrawStarts, counts = this._multiDrawCounts, bytes = this.geometry.index ? this.geometry.index.array.BYTES_PER_ELEMENT : 1; let n = 0, run = -1, end = 0, last = 0;
    for (let i = 0; i < order.length; i++) {
      const r = order[i], from = froms[i], own = solo[r.instance]; counts[i] = 0;
      const other = main ? r.far : sun && shaded(r); if (!r.batched || !own || other || (run >= 0 && from !== end)) run = -1;
      if (!r.batched || other) { end = from + lengths[i]; continue; }
      let seen; if (main) seen = !r.culled; else { _s.center.copy(r.center); _s.radius = r.radius; seen = _f.intersectsSphere(_s); }
      if (seen) { if (run >= 0) counts[run] = from + lengths[i] - froms[run]; else { starts[i] = from * bytes; counts[i] = lengths[i]; n = i + 1; if (own) run = i; } last = from + lengths[i]; }
      else if (run >= 0 && from + lengths[i] - last > GAP) run = -1;
      end = from + lengths[i];
    }
    this._multiDrawCount = dense(starts, counts, n, (i) => solo[order[i].instance]);
  }
  intersectsFrustum(f) { return !(this.culled && f === this.visibility.mainFrustum) && super.intersectsFrustum(f); }
  onBeforeRender(renderer, scene, camera) { this.collect(camera, camera === this.mainCamera()); }
  onBeforeShadow(renderer, object, camera, shadowCamera) { this.collect(shadowCamera, false); }
}
/**
 * Moves what is drawn to the front of the list. Windows makes a call of its own of every line of it, also of the empty ones, and they were hundreds. Only a stretch whose corners carry the
 * number of their member may move (own): for the others the number of the line says who it is. Returns the length of the list.
 */
export function dense(starts, counts, n, own) {
  let to = 0, end = 0;
  for (let i = 0; i < n; i++) {
    if (!(counts[i] > 0)) continue; let at = i; if (own(i)) { while (to < i && counts[to] > 0) to++; if (to < i) { starts[to] = starts[i]; counts[to] = counts[i]; counts[i] = 0; at = to; } } if (at >= end) end = at + 1;
  }
  return end;
}
const nothing = () => {}, nearer = (a, b) => a.depth - b.depth, farther = (a, b) => b.depth - a.depth, along = (a, b) => a.instance - b.instance;

/** Numbers of a member in a finished room (frozen.js, app/freeze.mjs): record, number of its shape in the batch, 1 it is drawn by the batch, 1 its corners carry its number. */
export const MEMBER = 4;
/** Numbers of a shape in the buffers of a batch, as frozen_worker.js has them (PART). */
const PART = 6;
/**
 * Takes the finished memory of a batch over: d what freeze.mjs has written about it, memory its arrays (frozen_worker.js), parts the table of its shapes. Everything is as if addGeometry() had been called for each of them.
 */
export function adopt(b, d, memory, parts) {
  const g = b.geometry; memory.names.forEach((n, i) => { g.attributes[n] = new THREE.BufferAttribute(memory.arrays[i], memory.items[i], memory.normalized[i]); }); if (memory.index) g.index = new THREE.BufferAttribute(memory.index, 1);
  b._geometryInitialized = true; const [from, to] = d.parts, list = b._geometryInfo, indexed = !!memory.index; let v = 0, i = 0;
  for (let p = from; p < to; p++) { const o = p * PART, vs = parts[o + 1], vn = parts[o + 2], is = parts[o + 3], n = parts[o + 4], room = d.room?.[p - from] ?? n; list.push({ vertexStart: vs, vertexCount: vn, reservedVertexCount: vn, indexStart: indexed ? is : -1, indexCount: indexed ? n : -1, reservedIndexCount: indexed ? room : -1, start: indexed ? is : vs, count: indexed ? n : vn, boundingBox: null, boundingSphere: null, active: true }); v = vs + vn; i = is + room; }
  b._geometryCount = to - from; b._nextVertexStart = v; b._nextIndexStart = indexed ? i : 0;
}

export function createBatches(sys, { visibility, materials }) {
  const batches = new Set(), queue = new Set(), enabled = !sys.params.has('nobatch'), off = without(sys), melted = !off.has('melted'), glass = !off.has('clear'), keys = !off.has('keys'), prints = !off.has('prints'), runs = !off.has('runs');

  /** What is seen through, may it be one of many? Glass always, prints on keys and on loose things (they lie on their own thing only; ?no=prints), others not: two prints may lie on each other, and their order counts. */
  const sheer = (r) => (r.type === 'glass' ? glass : r.type === 'decal' && (r.kind === 'prop' ? prints : r.press && keys));
  /** Shapes that anybody could draw in one call with others of their look: no matter who asks, batches or flocks (crowd.js). */
  const plain = (r) => simple(r) && triangles(r.mesh.geometry) < MAX_TRIS && r.mesh.geometry.attributes.position.count < MAX_VERTS;
  /** The same for anybody who can take a large thing apart (distant.js). */
  const simple = (r) => {
    const m = r.mesh; return m.isMesh && !m.isInstancedMesh && !m.isSkinnedMesh && !m.isBatchedMesh && !m.morphTargetInfluences?.length && !Array.isArray(m.material) && r.type !== 'mirror' && r.type !== 'screen'
      && m.renderOrder === 0 && !own.call(m, 'onBeforeRender') && !own.call(m, 'onAfterRender');
  };
  const eligible = (r) => !r.custom && !r.mix && r.shown && (r.kind !== 'static' || melted) && plain(r) && (!r.material.transparent || sheer(r)) && r.mesh.matrixWorld.determinant() > 0;
  /** Things with the same key can be one batch. */
  const lookOf = (r) => `${materials.kin?.(r.material) ?? r.material.id}|${layoutOf(r.mesh.geometry)}|${r.mesh.castShadow ? 1 : 0}${r.mesh.receiveShadow ? 1 : 0}`;
  const keyOf = (r) => `${lookOf(r)}|${!r.material.transparent && r.radius > LARGE ? 'large' : r.press && r.material.transparent ? 'key' : ''}`;

  /** Builds the batches of a loaded room. recs: records of that room. A generator (work.js). */
  function* build(room, recs) {
    if (!enabled) return; const sets = new Map(); let n = 0;
    for (const r of recs) { if (++n % 80 === 0) yield; if (!eligible(r)) continue; const k = keyOf(r); let s = sets.get(k); if (!s) sets.set(k, (s = [])); s.push(r); }
    for (const [key, list] of sets) for (const part of portions(list)) { try { yield* make(part, room, key); } catch (e) { sys.report('batch', e); } yield; }
  }
  /** As few batches as the size of one allows. Things with the same shape stay together. */
  function portions(list) {
    const out = []; list.sort((a, b) => a.mesh.geometry.id - b.mesh.geometry.id); let part = [], verts = 0, last = null;
    for (const r of list) { const g = r.mesh.geometry, v = g === last ? 0 : g.attributes.position.count; if (part.length && verts + v > MAX_VERTS) { out.push(part); part = []; verts = 0; } part.push(r); verts += v; last = g; }
    out.push(part); return out.filter((p) => p.length >= MIN_MEMBERS);
  }

  function* make(list, room, key) {
    // a run needs corners that belong to one member alone: small shapes are copied for every thing that has them, large ones stay shared and are drawn one by one
    const source = list[0].material, joined = runs && !source.transparent, uses = new Map(); for (const r of list) uses.set(r.mesh.geometry, (uses.get(r.mesh.geometry) ?? 0) + 1);
    let verts = 0, idx = 0, spare = MAX_VERTS; const shared = new Set(); for (const [g, k] of uses) { verts += g.attributes.position.count; idx += g.index?.count ?? 0; } spare -= verts;
    if (joined) for (const [g, k] of [...uses].sort((x, y) => x[0].attributes.position.count - y[0].attributes.position.count)) { if (k < 2) continue; const c = g.attributes.position.count, more = c * (k - 1); if (c > COPY || more > spare) { shared.add(g); continue; } spare -= more; verts += more; idx += (g.index?.count ?? 0) * (k - 1); }
    if (joined) { for (const r of list) r.spot = placeOf(r.center); list.sort((x, y) => (shared.has(y.mesh.geometry) ? 1 : 0) - (shared.has(x.mesh.geometry) ? 1 : 0) || x.spot - y.spot); }
    const shapes = list.map((r) => r.mesh.geometry);      // a behaviour may give a mesh another one while this is under way
    const b = new Batch(list.length, verts, Math.max(idx, 1), (materials.flock ?? materials.batched)(source)); setUp(b, list[0], room, key, joined);
    const ids = [], packed = new Map(), slim = new Map(); let n = 0;
    for (let i = 0; i < list.length; i++) {
      const g = shapes[i]; if (packed.has(g)) { ids.push(packed.get(g)); continue; }
      let t = slim.get(g); if (!t) slim.set(g, (t = tight(g))); const own = joined && !shared.has(g), id = b.addGeometry(joined ? numbered(t, own ? i + 2 : 0) : t); ids.push(id); if (!own) packed.set(g, id);
      if ((n += g.attributes.position.count) > 12000) { n = 0; yield; }
    }
    for (const a of [...Object.values(b.geometry.attributes), b.geometry.index]) a?.clearUpdateRanges();      // the first upload sends everything anyway
    // from here on in one go: a thing is drawn by its batch or by itself, never by both and never by nobody
    for (let i = 0; i < list.length; i++) { const r = list[i]; r.instance = b.addInstance(ids[i]); if (joined && r.instance !== i) throw new Error('batch: members out of step'); b.solo[r.instance] = joined && !shared.has(shapes[i]); r.batch = b; b.recs[r.instance] = r; r.geo = shapes[i]; if (r.mesh.geometry === shapes[i] && eligible(r) && keyOf(r) === key) place(r); }
    bound(b); room.group.add(b); rest(b); b.updateMatrixWorld(true); batches.add(b);
  }
  /**
   * The batches of a finished room, the same that build() makes, out of memory that is laid out already. t: {head, lists, memory}, recs: its records in the order of the file. What would no longer be one batch
   * (another material than on the day it was made) is built as always. A generator.
   */
  function* thaw(room, t, recs) {
    if (!enabled) return; const again = []; let n = 0;
    for (const [k, d] of t.head.batches.entries()) {
      if (d.flock) continue; const L = t.lists.members, [from, to] = d.members, { first, fits, odd } = kinsmen(recs, L, from, to), source = first.material;
      if (odd * 2 > to - from) { (t.odd ??= []).push(first.name); for (let m = from; m < to; m++) again.push(recs[L[m * MEMBER]]); continue; }
      const joined = d.runs, key = keyOf(first), b = new Batch(to - from, d.verts, Math.max(d.idx, 1), (materials.flock ?? materials.batched)(source)); setUp(b, first, room, key, joined); adopt(b, d, t.memory[k], t.lists.parts);
      for (let m = from; m < to; m++) { const o = m * MEMBER, r = recs[L[o]], i = b._instanceInfo.length; b._instanceInfo.push({ visible: true, active: true, geometryIndex: L[o + 1] }); r.instance = i; b.solo[i] = L[o + 3] === 1; r.batch = b; b.recs[i] = r; r.geo = r.mesh.geometry; if (L[o + 2] === 1 && (odd === 0 || fits(r.material))) place(r); if (++n % 60 === 0) yield; }
      b.boundingBox = new THREE.Box3(new THREE.Vector3(...d.box.slice(0, 3)), new THREE.Vector3(...d.box.slice(3))); b.boundingSphere = b.boundingBox.getBoundingSphere(new THREE.Sphere()); room.group.add(b); rest(b); b.updateMatrixWorld(true); batches.add(b); yield;
    }
    if (again.length) { t.again = (t.again ?? 0) + again.length; yield* build(room, again); }
  }
  /**
   * Members of a finished batch whose material is not that of the others in this visit: beside a doorway a thing takes the light of both rooms when the other one is there already, and app/freeze.mjs knew only one
   * room. They keep their place and draw themselves, as after leave(). Because of one such pane all 47 things of its batches in the study were put together anew on the page (28 Dec).
   */
  function kinsmen(recs, L, from, to) {
    const look = (m) => materials.kin?.(m) ?? m.id, n = new Map(); let first = recs[L[from * MEMBER]], source = first.material, plain = true; for (let m = from + 1; m < to && plain; m++) plain = recs[L[m * MEMBER]].material === source; if (plain) return { first, fits: () => true, odd: 0 };
    let most = 0; for (let m = from; m < to; m++) { const x = recs[L[m * MEMBER]].material, k = `${look(x)}|${x.transparent}`, c = (n.get(k) ?? 0) + 1; n.set(k, c); if (c > most) most = c; }
    for (let m = from; m < to; m++) { const r = recs[L[m * MEMBER]]; if (n.get(`${look(r.material)}|${r.material.transparent}`) === most) { first = r; break; } } source = first.material; const own = look(source);
    return { first, fits: (x) => x === source || (look(x) === own && x.transparent === source.transparent), odd: to - from - most };
  }
  /** What every batch of a room needs besides its members. first: one of them. */
  function setUp(b, first, room, key, joined) {
    const { material: source, mesh } = first; b.source = source; b.key = key; b.mainCamera = visibility.camera; b.name = `batch ${source.name}`; b.userData.batch = true; b.userData.room = room.id; b.culled = false; b.visibility = visibility; b.runs = joined;
    b.castShadow = mesh.castShadow; b.receiveShadow = mesh.receiveShadow; b.matrixAutoUpdate = false; b.clear = !!source.transparent; b.renderOrder = key.endsWith('|large') ? 0.5 : key.endsWith('|key') ? 1 : 0;      // keys: after the glass they are printed on
  }
  function bound(b) { const box = (b.boundingBox ??= new THREE.Box3()).makeEmpty(); for (const r of b.recs) if (r?.batched) { _s.center.copy(r.center); _s.radius = r.radius; box.union(_s.getBoundingBox(_b)); } b.boundingSphere = box.getBoundingSphere(b.boundingSphere ?? new THREE.Sphere()); }
  /** r.geo: the shape the batch draws. records.js compares it, because a behaviour may give the mesh another one without a word. */
  function place(r) { const b = r.batch; b.setMatrixAt(r.instance, r.mesh.matrixWorld); b.setColorAt(r.instance, materials.paint ? materials.paint(r.material, _k) : _k.set(1, 1, 1, 1)); r.geo = r.mesh.geometry; taken(r); }
  /** From now on somebody else draws it. The pass for glass (render/index.js) asks for `culled` alone, so that stands for a member there, and what the eye sees of it is in `out`. */
  function taken(r) { r.batched = true; visibility.loose = true; r.mesh.userData.batched = true; if (r.batch.clear) { r.out = r.culled; r.culled = true; r.batch.veiled = false; } }
  function given(r) { r.batched = false; visibility.loose = true; r.mesh.userData.batched = false; if (r.batch?.clear) { r.culled = r.out; r.out = false; } }

  return {
    build, thaw, kinsmen, batches, plain, simple, sheer, lookOf, paint: (r, b) => b.setColorAt(r.instance, materials.paint ? materials.paint(r.material, _k) : _k.set(1, 1, 1, 1)), taken, given,
    /** The mesh changed: it draws itself from now on. */
    leave(r) { if (!r.batched) return; given(r); r.batch._matricesTexture.needsUpdate = true; },
    /** The thing is at rest again: back into its batch when the material still fits, checked a little later. */
    settle(r) { if (r.batch) queue.add(r); },
    forget(r) { queue.delete(r); r.geo = null; if (r.batch) { const b = r.batch; if (r.batched) given(r); b.recs[r.instance] = null; b.list.stale = true; b._matricesTexture.needsUpdate = true; r.batch = null; r.instance = -1; } },
    update() {
      if (!queue.size) return; const now = performance.now(), full = new Set(); let n = 0;
      for (const r of queue) {
        if (n >= 60) break;      // a whole cupboard that comes to rest at once: the others go in with the next pictures
        if (!r.batch || r.batched) { queue.delete(r); continue; }
        if (now - r.changedAt < 1500) continue; queue.delete(r);
        if (r.mesh.geometry === r.geo && eligible(r) && keyOf(r) === r.batch.key) { place(r); n++; full.add(r.batch); }
      }
      for (const b of full) bound(b);
    },
    /** After visibility.apply(): see taken(). A batch of glass without a member in view is passed over in the pass for glass (layers). */
    veil() { for (const b of batches) { if (!b.clear || (b.culled && b.veiled)) continue; b.veiled = b.culled; b.layers.mask = b.culled ? 0 : 1; for (const r of b.recs) if (r?.batched) { r.out = r.culled; r.culled = true; } } },
    /** The room goes, its batches with it. */
    remove(room) {
      for (const b of batches) if (b.parent === room.group) {
        for (const r of b.recs) if (r) { queue.delete(r); if (r.batched) given(r); r.batch = null; r.geo = null; }        // its textures are gone below: nobody may write to it any more
        b.recs.length = 0; batches.delete(b); b.removeFromParent(); b.dispose();
      }
    },
    /** batchCalls: batches in view, batchRuns: what the card is really told to draw for them. */
    stats() { let members = 0, calls = 0, heads = 0; for (const b of batches) { for (const r of b.recs) if (r?.batched) members++; if (b.culled) continue; calls++; for (let i = 0; i < b._multiDrawCount; i++) if (b._multiDrawCounts[i] > 0) heads++; } return { batches: batches.size, batched: members, batchCalls: calls, batchRuns: heads }; },
  };
}
const own = Object.prototype.hasOwnProperty;
