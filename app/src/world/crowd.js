// Thousands of small things, cheap. Nothing here is a new way to be in the house: every thing keeps its node, its record and its body, and
// everybody goes on working with those. What this file changes is who draws a thing and whether the solver knows about it.
//   Flocks  resting things of a room that share a material are one BatchedMesh with an id per thing and three sizes of detail. A thing leaves
//           its flock in the frame it changes (records.js notices) and comes back when it sleeps, also in another room or as a new thing.
//   Lids    what lies in a closed drawer or behind a closed door is found with rays through the collision shapes. It is not drawn at all.
//   Naps    bodies in closed drawers, far away or behind walls are taken out of the solver, whole stacks at a time, and put back before a
//           drawer, a door, a person or a flying ball gets there. (Things of a new room join in small groups, physics/index.js arrive().)
// Started by one line in world/index.js, off with ?crowd=0 or sys.state 'crowd' = false. Notes and numbers: cook/lanes/D/crowd.md.
import * as THREE from 'three';
import { G, groups } from '../physics/groups.js';
import { OUTSIDE } from './plan.js';
import { GAP, MEMBER, adopt, colours, dense, layoutOf, numbered, placeOf, tight, triangles, shaded } from './batches.js';
import { without } from '../render/config.js';
import { rest } from './pose.js';
import { Note } from './late.js';

const _pv = new THREE.Matrix4(), _m = new THREE.Matrix4(), _f = new THREE.Frustum(), _s = new THREE.Sphere(), _b = new THREE.Box3(), _q = new THREE.Quaternion();
const _eye = new THREE.Vector3(), _c = new THREE.Vector3(), _h = new THREE.Vector3(), _v = new THREE.Vector3(), _w = new THREE.Vector3();
const nothing = () => {};

// ------------------------------------------------------------------ numbers
const MIN_MEMBERS = 2, MAX_TRIS = 60000;       // one call instead of two is already a gain; a single huge mesh gains nothing
const MAX_VERTS = 65000, MAX_THINGS = 1024;    // per flock: 16 bit indices, and one upload never holds up a picture
const RESORT = 1.5 * 1.5, SORTS = 6;           // metres (squared) the eye walks before a flock gets a new order, nearest first; flocks per picture
const PIXEL = 0.4, SHADOW = 0.0015;            // a coarser shape may be off by this much: pixels in a picture, metres in a shadow map (a texel is 4 to 9 mm)
const STAY = 0.8;                              // it must be off by less than this share of that before it is taken, so nothing flips back and forth
const LEAST_TRIS = 120, PART = 1800;           // below this there is nothing to save; triangles that are simplified in one go at most (1 to 2 ms; with 1300 large shapes lose the third size, the borders of the pieces stay as they are)
const SIZES = [[0.4, 0.015], [0.12, 0.05]];    // detail 2 and 3: share of the triangles, largest error as a share of the size
const ROOM_FOR = 0.55;                         // index space kept free for them, as a share of the full shape

const CELL = 1;                                // metres, grid of the bodies that nap
const REACH = 0.95;                            // metres to each side, above and below (slanting looks go to the edge of that box: the pantry is 0.91 wide and 1.3 across): in a cupboard every look ends within this, in the smallest room of the house not every one does
const LOOK = 0.12;                             // seconds a moving thing is looked ahead (the look is taken every fourth step, 0.033 s)
const ARM = 2.9, NEAR = 3.8, FAR = 5.5;        // metres from the person: must be solid at once (a hand reaches 2.4), solid soon, may nap
const AWAKE = 60;                              // bodies: no more are woken on purpose while so many move (0.013 ms each and step)
const ROLLS = 3;                               // how often a round thing in the open is put back at most
const LARGEST = 160;                           // bodies in one heap that naps together
const GRID = 16, GAPS = 0.02;                  // looks through a front (GRID x GRID of them): more than this share of them get through, then one can see what is behind it
const FRONT = 0.09;                            // metres: handle and front of a drawer, what is farther back (its back, its dividers) hides nothing
const SLIT = 0.015;                            // metres: the crack between two doors is no window, a gap this far to both sides is one
const ROOM_DOOR = /^(door_|garage_door|window)/;                    // feels of parts that close rooms, not cupboards

/** Rays from the middle of a thing: up first, because a thing that lies in the open is found out by it. */
const RAYS = [[0, 1, 0], [0, -1, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]]; for (const x of [-1, 0, 1]) for (const y of [1, 0, -1]) for (const z of [-1, 0, 1]) if (Math.abs(x) + Math.abs(y) + Math.abs(z) > 1) { const l = Math.hypot(x, y, z); RAYS.push([x / l, y / l, z / l]); }
const HOUSE = groups(G.ASK, G.STATIC | G.JOINT | G.CONTROL);
const BESIDE = [[SLIT, 0], [-SLIT, 0], [0, SLIT], [0, -SLIT]];
const PLACES = [[0, 0], [0.8, 0.8], [-0.8, -0.8], [0.8, -0.8], [-0.8, 0.8]];      // on a door, and in the box of a thing: the middle and near the corners, as shares of half its size

const nearer = (a, b) => a.depth - b.depth, farther = (a, b) => b.depth - a.depth, along = (a, b) => a.card.shape.nr - b.card.shape.nr || a.instance - b.instance;

// ================================================================== flocks
/**
 * Many resting things in one call. The card keeps one list of all members, nearest first; per pass only the lengths and starts in it change
 * (plain arguments of the call), so nothing is sent while the eye stays near the place it was sorted for. The shadow passes draw through
 * flat copies of this object (render/shadows.js), so everything that lasts sits in objects and arrays, never in a plain field.
 */
class Flock extends THREE.BatchedMesh {
  constructor(slots, verts, indices, material, lens) {
    super(slots, verts, indices, material); this.flock = true; this.recs = []; this.order = []; this.shapes = new Map(); this.lens = lens; this.list = { stale: true, eye: new THREE.Vector3(), start: new Int32Array(slots), count: new Int32Array(slots), note: new Note() };      // start, count: the full shape of every place in the order
    this.frustumCulled = true; this.perObjectFrustumCulled = false; this.sortObjects = false; this.culled = false; this.matrixAutoUpdate = false; this.userData.batch = true; this.raycast = nothing; this.clear = false; this.veiled = false; this.runs = false; this.tail = null; colours(this);      // picking finds the things themselves. clear: glass, farthest first
  }
  arrange(eye) {
    const { order, list } = this, ids = this._indirectTexture.image.data; order.length = 0;
    for (const r of this.recs) if (r) { r.depth = eye.distanceToSquared(r.center); order.push(r); } order.sort(this.clear ? farther : this.runs ? along : nearer);
    for (let i = 0; i < order.length; i++) { const r = order[i], s = r.card.shape; ids[i] = r.instance; list.start[i] = s.starts[0]; list.count[i] = s.counts[0]; } this._indirectTexture.needsUpdate = true; list.stale = false; list.eye.copy(eye);
  }
  /** main: the camera the visibility system has worked for. Other cameras get every member in their view. */
  collect(camera, main) {
    const { list, lens } = this, { note } = list; if (main) { if (!list.stale && note.exact === lens.exact && note.pixels === lens.pixels && note.holds(this.visibility, this)) { this._multiDrawCount = note.n; return; } } else note.spoil();
    this.fresh(camera, main); if (main) { note.take(this.visibility, this); note.exact = lens.exact; note.pixels = lens.pixels; if (this.clear && _eye.distanceToSquared(list.eye) > RESORT) note.spoil(); }      // glass that waits for its turn to be put in order asks again
  }
  fresh(camera, main) {
    const { order, list, lens, clear } = this, starts = this._multiDrawStarts, counts = this._multiDrawCounts, e = camera.projectionMatrix.elements; _eye.setFromMatrixPosition(camera.matrixWorld);
    if (list.stale) this.arrange(_eye); else if (main && !this.runs && lens.sorts > 0 && _eye.distanceToSquared(list.eye) > RESORT) { lens.sorts--; this.arrange(_eye); }
    if (!main) { _pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); _f.setFromProjectionMatrix(_pv, camera.coordinateSystem, camera.reversedDepth); }
    const flat = e[15] === 1, per = (PIXEL * 2) / (Math.abs(e[5]) * lens.pixels), exact = lens.exact; let n = 0;      // per: metres a shape may be off, one metre away
    if (this.runs) { this.join(main, flat, per); return; }
    for (let i = 0; i < order.length; i++) {
      const r = order[i]; if (!r.batched || (main && (clear ? r.out : r.culled || r.far))) { counts[i] = 0; continue; } const c = r.card; let seen = !c.shut && !(flat && !main && shaded(r)); if (seen && !main) { _s.center.copy(r.center); _s.radius = r.radius; seen = _f.intersectsSphere(_s); }
      if (!seen) { counts[i] = 0; continue; } n = i + 1; const s = c.shape; let l = exact ? 0 : s.starts.length - 1;
      if (l > 0) { const off = (flat ? SHADOW : per * Math.max(_eye.distanceTo(r.center) - r.radius, 0.01)) / c.scale; while (l > 0 && s.errors[l] > (main && l > c.size ? off * STAY : off)) l--; }
      if (main) c.size = l; if (l) { starts[i] = s.starts[l]; counts[i] = s.counts[l]; } else { starts[i] = list.start[i]; counts[i] = list.count[i]; }
    }
    this._multiDrawCount = n;
  }
  /**
   * The same with runs (batches.js): shapes that belong to one thing alone carry its number in their corners, and neighbours of the same size are drawn in one go. Between
   * two that are seen there may lie a few that are not. A shape that several things share, one that has lost its thing, or a thing that draws itself end the run.
   */
  join(main, flat, per) {
    const { order, list, lens } = this, starts = this._multiDrawStarts, counts = this._multiDrawCounts, bytes = this._multiDrawBytesPerElement || 2, exact = lens.exact; let n = 0, run = -1, level = 0, end = 0, nr = -2;
    for (let i = 0; i < order.length; i++) {
      const r = order[i], c = r.card, s = c.shape, own = s.only === r.instance; counts[i] = 0; if (!r.batched || !own || s.nr !== nr + 1) run = -1; nr = s.nr; if (!r.batched) continue; if (main ? r.far : flat && shaded(r)) { run = -1; continue; }
      let seen = !c.shut; if (seen) { if (main) seen = !r.culled; else { _s.center.copy(r.center); _s.radius = r.radius; seen = _f.intersectsSphere(_s); } } if (!seen) continue;
      let l = exact ? 0 : s.starts.length - 1; if (l > 0) { const off = (flat ? SHADOW : per * Math.max(_eye.distanceTo(r.center) - r.radius, 0.01)) / c.scale; while (l > 0 && s.errors[l] > (main && l > c.size ? off * STAY : off)) l--; }
      if (main) c.size = l; const from = (l ? s.starts[l] : list.start[i]) / bytes, many = l ? s.counts[l] : list.count[i];
      if (run >= 0 && l === level && from >= end && from - end <= GAP) counts[run] = from + many - starts[run] / bytes; else { starts[i] = from * bytes; counts[i] = many; n = i + 1; run = own ? i : -1; level = l; }
      end = from + many;
    }
    this._multiDrawCount = dense(starts, counts, n, (i) => { const r = order[i]; return r.card.shape.only === r.instance; });
  }
  intersectsFrustum(f) { return !(this.culled && f === this.visibility.mainFrustum) && super.intersectsFrustum(f); }
  onBeforeRender(renderer, scene, camera) { this.collect(camera, camera === this.visibility.camera()); }
  onBeforeShadow(renderer, object, camera, shadowCamera) { this.collect(shadowCamera, false); }
}
/** Where a thing without a place in a flock waits, so that records.js tells when it has changed. */
const LOBBY = Object.freeze({ flock: true, lobby: true, key: '' });

/**
 * Two coarser index lists over the same vertices. Nothing is made up for it: they are chosen in collect() by how far they are off, measured in
 * pixels, so the change is smaller than what anybody can see. Large shapes are cut in pieces whose borders stay as they are. A generator.
 */
function* coarser(S, g) {
  const p = g.attributes.position, n = p.count, src = g.index, nor = g.attributes.normal, uv = g.attributes.uv, none = { lists: [], errors: [] }; if (!src || src.count / 3 < LEAST_TRIS) return none;
  const pos = new Float32Array(n * 3), att = new Float32Array(n * 5), idx = Uint32Array.from(src.array.length === src.count ? src.array : src.array.subarray(0, src.count));
  for (let i = 0; i < n; i++) {
    pos[i * 3] = p.getX(i); pos[i * 3 + 1] = p.getY(i); pos[i * 3 + 2] = p.getZ(i);
    if (nor) { att[i * 5] = nor.getX(i); att[i * 5 + 1] = nor.getY(i); att[i * 5 + 2] = nor.getZ(i); } if (uv) { att[i * 5 + 3] = uv.getX(i); att[i * 5 + 4] = uv.getY(i); }
    if (i % 4000 === 3999) yield;
  }
  const size = S.getScale(pos, 3); if (!(size > 0)) return none;
  // a picture that slides over the shape counts half as much as the shape itself: metres per unit of uv, from the two areas
  let A = 0, B = 0; if (uv) for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2], x1 = pos[b * 3] - pos[a * 3], y1 = pos[b * 3 + 1] - pos[a * 3 + 1], z1 = pos[b * 3 + 2] - pos[a * 3 + 2], x2 = pos[c * 3] - pos[a * 3], y2 = pos[c * 3 + 1] - pos[a * 3 + 1], z2 = pos[c * 3 + 2] - pos[a * 3 + 2];
    A += Math.hypot(y1 * z2 - z1 * y2, z1 * x2 - x1 * z2, x1 * y2 - y1 * x2); B += Math.abs((att[b * 5 + 3] - att[a * 5 + 3]) * (att[c * 5 + 4] - att[a * 5 + 4]) - (att[c * 5 + 3] - att[a * 5 + 3]) * (att[b * 5 + 4] - att[a * 5 + 4])); if (i % 12000 === 11997) yield;
  }
  const slide = B > 1e-12 ? Math.min((0.5 * Math.sqrt(A / B)) / size, 20) : 0, weights = [0.03, 0.03, 0.03, slide, slide], whole = idx.length <= PART * 3, piece = Math.ceil(idx.length / 3 / Math.ceil(idx.length / 3 / PART)) * 3, flags = whole ? ['ErrorAbsolute'] : ['LockBorder', 'Sparse', 'ErrorAbsolute'], out = { lists: [], errors: [] };
  // pieces of one size: a small rest is nearly all border and saves nothing
  for (const [share, cap] of SIZES) {
    const parts = []; let off = 0, count = 0;
    for (let o = 0; o < idx.length; o += piece) { yield; const part = idx.subarray(o, Math.min(o + piece, idx.length)), [list, err] = S.simplifyWithAttributes(part, pos, 3, att, 5, weights, null, Math.floor((part.length * share) / 3) * 3, cap * size, flags); parts.push(list); count += list.length; off = Math.max(off, err); }
    const before = out.lists.at(-1)?.length ?? idx.length; if (count < 12 || count > before * 0.7) continue; const all = new Uint32Array(count); let k = 0; for (const x of parts) { all.set(x, k); k += x.length; }
    out.lists.push(all); out.errors.push(Math.max(off, out.errors.at(-1) ?? 0));
  }
  return out;
}

// ================================================================== the crowd
export function createCrowd(sys, W = sys.world) {
  const { batches, occlusion, visibility, records, materials } = W, word = sys.params?.get?.('crowd') ?? '', barred = /^(0|off|no|false)$/i.test(word), unbatched = !!sys.params?.has?.('nobatch');      // ?crowd=3000 is something else: that many more things in the test house
  const lens = { pixels: 900, exact: !!sys.shot, sorts: SORTS }, now = () => performance.now(), report = (w, e) => sys.report?.(`crowd ${w}`, e);
  const C = {
    on: !barred && sys.state?.get?.('crowd', true) !== false, lens,
    /** Waiting times in ms. rest: a thing lies still this long before it goes back into a flock; flush: flocks are changed at most this often. */
    times: { rest: 1200, flush: 500, shut: 1500, far: 6000, look: 1000 },
    set, frame, drain, stats, hold, free, wake: (node) => { const p = sys.physics?.recOf?.(node); if (p?.thing?.out) bring(p.thing); },
    /** The mesh behind an id of a flock. */
    pick: (flock, id) => flock.recs?.[id]?.mesh ?? null, longest: 0, born: 0, /** What the work in the background came in: kind -> pieces, how many took over 4 ms, the longest. */ pieces: {}, coarser,
    /** Share of a door or a drawer one can look through, 0 to 1 (more than GAPS: its contents are always drawn). */
    front: (joint) => { const g = gaps(joint); for (;;) { const r = g.next(); if (r.done) return r.value; } },
  };
  sys.crowd = W.crowd = C;

  // ---------------------------------------------------------------- flocks of a room
  /** Room id -> {room, flocks: Map key -> [Flock], single: Map key -> Set of records that wait for company}. */
  const runs = !without(sys).has('runs'), nests = new Map(), queue = new Set(), jobs = [], chores = [], looks = [], shapes = new WeakMap(); let flushed = -1e9, S = null, asked = false, parked = 0, era = 0;
  const plain = {}; for (const k of ['build', 'thaw', 'leave', 'settle', 'forget', 'update', 'remove', 'stats']) plain[k] = batches[k];
  const drawing = () => C.on && !unbatched;

  const card = (r) => (r.card ??= { shape: null, geo: null, size: 0, scale: 1, shut: false, by: null, held: false, single: null, thing: undefined });
  /** Could this mesh ever go into a flock, and may it now? */
  const simple = (r) => { const m = r.mesh; return r.kind === 'prop' && m.isMesh && !m.isInstancedMesh && !m.isSkinnedMesh && !m.isBatchedMesh && !m.morphTargetInfluences?.length && triangles(m.geometry) < MAX_TRIS && r.type !== 'mirror' && r.type !== 'screen'; };
  const fits = (r) => simple(r) && !Array.isArray(r.mesh.material) && !r.custom && (!r.material.transparent || batches.sheer(r)) && r.shown && !r.card?.held && r.mesh.matrixWorld.determinant() > 0;
  const keyOf = batches.lookOf;       // several materials that only differ in colour, roughness and metal are one flock (materials.js, kin())

  function nestOf(id) {
    let room = W.rooms.get(id); if (!room?.group && id === OUTSIDE) for (const r of W.rooms.values()) if (r.exterior && r.group) { room = r; break; } if (!room?.group) return null;
    let n = nests.get(room.id); if (!n || n.room !== room) nests.set(room.id, (n = { room, flocks: new Map(), single: new Map() })); return n;
  }
  /** A loose thing is lit by the probes wherever it is: how far the drawer is open that it was modelled in does not matter to it. */
  function loosen(r) { for (const j of r.chain) { const i = j.recs.indexOf(r); if (i >= 0) j.recs.splice(i, 1); } if (r.chain.length) r.chain = []; r.mix = 0; }

  /** The props of a room that has just been loaded, or of one that is changed over. A generator. */
  function* gather(room, recs) {
    const n = nestOf(room.id), sets = new Map(); if (!n) return; let k = 0;
    for (const r of recs) {
      if (++k % 60 === 0) yield; card(r); loosen(r); if (!simple(r)) continue; r.batch ??= LOBBY; if (r.batch !== LOBBY || !fits(r)) continue;
      const key = keyOf(r), s = sets.get(key); if (s) s.push(r); else sets.set(key, [r]);
    }
    for (const [key, list] of sets) if (list.length >= MIN_MEMBERS) yield* portions(n, key, list); else for (const r of list) wait(n, key, r);
  }
  /** As few flocks as the size of one allows. Things with the same shape stay together. */
  function* portions(n, key, list) {
    list.sort((a, b) => a.mesh.geometry.id - b.mesh.geometry.id); let part = [], verts = 0, last = null;
    for (const r of list) { const g = r.mesh.geometry, v = g === last ? 0 : g.attributes.position.count; if (part.length && (verts + v > MAX_VERTS || part.length >= MAX_THINGS)) { yield* make(n, key, part); part = []; verts = 0; } part.push(r); verts += v; last = g; }
    yield* make(n, key, part);
  }
  function* make(n, key, list) {
    if (list.length < MIN_MEMBERS) { for (const r of list) wait(n, key, r, true); return; }
    const forms = new Map(); let verts = 0, idx = 0; for (const r of list) { const g = r.mesh.geometry; if (forms.has(g)) continue; const i = g.index?.count ?? 0, more = !lens.exact && r.type !== 'foliage' && i / 3 >= LEAST_TRIS ? Math.ceil((i * ROOM_FOR) / 3) * 3 : 0; forms.set(g, more); verts += g.attributes.position.count; idx += i + more; }
    const source = list[0].material, b = new Flock(list.length + Math.max(4, list.length >> 2), verts, Math.max(idx, 1), materials.flock(source), lens); b.clear = !!source.transparent; b.renderOrder = list[0].type === 'decal' ? -1 : 0; b.runs = runs && !b.clear;
    let parts = [...forms], nr = 0;
    if (b.runs) {
      // what stands together lies together in the buffer, shapes with several things first. The coarser sizes follow behind all of them, each size in a stretch of its own
      const uses = new Map(), spot = new Map(); for (const r of list) { const g = r.mesh.geometry; uses.set(g, (uses.get(g) ?? 0) + 1); if (!spot.has(g)) spot.set(g, placeOf(r.center)); }
      parts.sort((x, y) => (uses.get(y[0]) > 1 ? 1 : 0) - (uses.get(x[0]) > 1 ? 1 : 0) || spot.get(x[0]) - spot.get(y[0]));
      const more = parts.reduce((s, x) => s + x[1], 0), full = Math.max(idx, 1) - more, first = Math.floor((more * 0.76) / 3) * 3; b.tail = [{ at: full, end: full + first }, { at: full + first, end: full + more }];
    }
    setUp(b, list[0], n, key); yield;
    for (const [g, more] of parts) {
      const id = b.addGeometry(b.runs ? numbered(tight(g), 0) : tight(g), -1, g.index ? g.index.count + (b.runs ? 0 : more) : -1), i = b._geometryInfo[id], bytes = g.index ? b.geometry.index.array.BYTES_PER_ELEMENT : 1; if (!g.boundingSphere) g.computeBoundingSphere();
      b.shapes.set(g, { id, radius: g.boundingSphere.radius || 1, starts: [i.start * bytes], counts: [i.count], errors: [0], nr: nr++, things: 0, only: -1 }); b._multiDrawBytesPerElement = bytes; if (more) chores.push({ b, g }); yield;
    }
    for (const a of [...Object.values(b.geometry.attributes), b.geometry.index]) a?.clearUpdateRanges();      // the first upload sends everything anyway
    if (n.room.loaded) { const p = ahead(b); if (p) yield p; }      // while a room is loading, world/warmup.js does this
    // from here on in one go: a thing is drawn by its flock or by itself, never by both and never by nobody
    const again = () => { for (const r of list) if (r.batch === LOBBY && !r.card.single) queue.add(r); };
    if (nests.get(n.room.id) !== n || !drawing()) { end(b); again(); return; }
    for (const r of list) if (r.batch === LOBBY && fits(r) && keyOf(r) === key && b.shapes.has(r.mesh.geometry)) enter(b, r);
    b.geometry.attributes.hsMember?.clearUpdateRanges();
    again(); if (!b.recs.some(Boolean)) { end(b); return; }
    bound(b); n.room.group.add(b); rest(b); b.updateMatrixWorld(true); batches.batches.add(b); const f = n.flocks.get(key); if (f) f.push(b); else n.flocks.set(key, [b]); yield;
  }
  function setUp(b, first, n, key) { const { material: source, mesh } = first; b.source = source; b.key = key; b.nest = n; b.name = `flock ${source.name}`; b.userData.room = n.room.id; b.visibility = visibility; b.castShadow = mesh.castShadow; b.receiveShadow = mesh.receiveShadow; }
  /** The flocks of a finished room (frozen.js), the same that gather() makes, with their coarser sizes in place. What is in none of them is gathered as always. */
  function* thaw(room, t, recs) {
    const n = nestOf(room.id); if (!n) return; const { members: L, parts } = t.lists, left = new Set(); let k = 0; for (const r of recs) if (r.kind === 'prop') left.add(r); yield;
    for (const [q, d] of t.head.batches.entries()) {
      if (!d.flock) continue; const [from, to] = d.members, { first, fits, odd } = batches.kinsmen(recs, L, from, to), source = first.material, away = []; if (odd * 2 > to - from) { (t.odd ??= []).push(first.name); t.again = (t.again ?? 0) + to - from; continue; }
      const key = keyOf(first), b = new Flock(d.slots, d.verts, Math.max(d.idx, 1), materials.flock(source), lens); b.clear = !!source.transparent; b.renderOrder = first.type === 'decal' ? -1 : 0; b.runs = d.runs; b.tail = d.tail; setUp(b, first, n, key); adopt(b, d, t.memory[q], parts);
      const list = d.shapes.map(([shape, radius, starts, counts, errors, things, only], i) => { const s = { id: i, radius, starts, counts, errors, nr: i, things, only }; b.shapes.set(t.shapes[shape], s); return s; }); b._multiDrawBytesPerElement = d.bytes; yield;
      for (let m = from; m < to; m++) { const o = m * MEMBER, r = recs[L[o]], c = card(r), s = list[L[o + 1]], i = b._instanceInfo.length; b._instanceInfo.push({ visible: true, active: true, geometryIndex: s.id }); r.instance = i; b.recs[i] = r; r.batch = b; c.shape = s; c.geo = r.mesh.geometry; place(r); if (odd === 0 || fits(r.material)) left.delete(r); else away.push(r); if (++k % 60 === 0) yield; }
      b.boundingBox = new THREE.Box3(new THREE.Vector3(...d.box.slice(0, 3)), new THREE.Vector3(...d.box.slice(3))); b.boundingSphere = b.boundingBox.getBoundingSphere(new THREE.Sphere()); room.group.add(b); rest(b); b.updateMatrixWorld(true); batches.batches.add(b); const f = n.flocks.get(key); if (f) f.push(b); else n.flocks.set(key, [b]); for (const r of away) { quit(r); queue.delete(r); } yield;          // away: see kinsmen() in batches.js
    }
    yield* gather(room, [...left]);
  }
  /** A flock that comes up while somebody walks around: its shader is built first, meanwhile its things go on drawing themselves. A promise, or null when nothing has to be built. */
  function ahead(b) {
    const r = sys.renderer, s = sys.scene; if (!r?.compileAsync || sys.shot || sys.render?.parts?.quick?.on) return null; const all = s.children, old = r.getRenderTarget?.() ?? null;
    try { s.children = all.filter((o) => o.isLight && o.visible); r.setRenderTarget(sys.render?.compileTarget ?? null); return Promise.race([r.compileAsync(b, sys.camera, s), new Promise((ok) => setTimeout(ok, 5000))]); }      // three.js reads the lights of the scene, not the thousands of things in it
    catch (e) { report('shader', e); return null; } finally { s.children = all; r.setRenderTarget(old); }
  }
  /** alone: it was tried, and it is too large to share a flock with what is there. Only when more come it is tried again. */
  function wait(n, key, r, alone = false) { const c = card(r); unlist(r); let s = n.single.get(key); if (!s) { n.single.set(key, (s = new Set())); s.tried = 0; } s.add(r); if (alone) s.tried++; s.due = now() + 3 * C.times.flush; c.single = s; }
  const unlist = (r) => { const c = r.card; if (c?.single) { if (c.single.delete(r) && c.single.tried > 0) c.single.tried--; c.single = null; } };

  /** From now on this shape belongs to this thing alone, or (-1) to several or to nobody. */
  function own(b, s, instance) {
    if (!b.runs || s.only === instance) return; s.only = instance; const a = b.geometry.attributes.hsMember, i = b._geometryInfo[s.id];
    a.array.fill(instance < 0 ? 0 : instance + 2, i.vertexStart, i.vertexStart + i.vertexCount); a.addUpdateRange(i.vertexStart, i.vertexCount); a.needsUpdate = true;
  }
  function enter(b, r) { const s = b.shapes.get(r.mesh.geometry), c = card(r); unlist(r); r.instance = b.addInstance(s.id); b.recs[r.instance] = r; r.batch = b; c.shape = s; c.geo = r.mesh.geometry; c.size = 0; own(b, s, ++s.things === 1 ? r.instance : -1); place(r); }
  function place(r) { const b = r.batch; b.setMatrixAt(r.instance, r.mesh.matrixWorld); batches.paint(r, b); r.card.scale = r.radius / r.card.shape.radius || 1; batches.taken(r); b.list.stale = true; }
  function leave(r) { if (!r.batched) return; batches.given(r); r.batch._matricesTexture.needsUpdate = true; queue.add(r); }      // the picture of the shadows looks at this number
  /** Gives its place up: another material, another shape, another room. */
  function quit(r) { const b = r.batch; if (b === LOBBY) return; leave(r); if (r.card.shape) { r.card.shape.things--; own(b, r.card.shape, -1); } b.recs[r.instance] = null; b.deleteInstance(r.instance); b.list.stale = true; r.instance = -1; r.batch = LOBBY; if (!b.recs.some(Boolean)) drop(b); }
  function drop(b) { const f = b.nest.flocks.get(b.key), i = f?.indexOf(b) ?? -1; if (i >= 0) f.splice(i, 1); end(b); }
  /** For good. The shadows keep a copy of it for up to two seconds (render/sceneindex.js): without a layer they pass over it, or its buffers would be sent once more. */
  function end(b) { b.gone = true; b.list.stale = true; b.layers.mask = 0; batches.batches.delete(b); b.removeFromParent(); b.dispose(); }
  function bound(b) { const box = (b.boundingBox ??= new THREE.Box3()).makeEmpty(); for (const r of b.recs) if (r?.batched) { _s.center.copy(r.center); _s.radius = r.radius; box.union(_s.getBoundingBox(_b)); } b.boundingSphere = box.getBoundingSphere(b.boundingSphere ?? new THREE.Sphere()); }

  function join(r) {
    const n = nestOf(r.room); if (!n) return null; const key = keyOf(r), g = r.mesh.geometry;
    for (const b of n.flocks.get(key) ?? []) if (b.shapes.has(g) && b.instanceCount < b.maxInstanceCount) { enter(b, r); return b; }
    wait(n, key, r); return null;
  }
  /** Is the thing this mesh belongs to still on its way? */
  function moving(r) { const p = sys.physics; if (!p?.active) return false; const c = r.card; if (c.thing === undefined || (c.thing && !c.thing.body)) c.thing = p.recOf?.(r.mesh) ?? null; return !!c.thing && (c.thing.held || p.active.has(c.thing)); }
  function flush(t) {
    if (!queue.size && t - flushed < 3 * C.times.flush) return; if (t - flushed < C.times.flush) return; flushed = t; const changed = new Set();
    if (!drawing()) { for (const r of queue) if (r.batch === LOBBY) r.batch = null; queue.clear(); return; }      // it was switched off while a room was loading: those draw themselves
    for (const r of queue) {
      const b = r.batch; if (!b || r.batched || r.card.held) { queue.delete(r); continue; } if (t - r.changedAt < C.times.rest || moving(r)) continue; queue.delete(r);
      if (!fits(r)) { if (b !== LOBBY && (r.mesh.geometry !== r.card.geo || keyOf(r) !== b.key)) quit(r); queue.delete(r); continue; }      // it says so when that changes
      if (b !== LOBBY && b.key === keyOf(r) && r.card.geo === r.mesh.geometry) { place(r); changed.add(b); continue; }
      if (b !== LOBBY) { quit(r); queue.delete(r); } const to = join(r); if (to) changed.add(to);
    }
    for (const b of changed) bound(b);
    for (const n of nests.values()) {
      for (const [key, s] of n.single) for (const r of s) if (keyOf(r) !== key) { unlist(r); queue.add(r); }      // the light of a doorway came or went: another material
      for (const [key, s] of n.single) if (s.size >= MIN_MEMBERS && s.size > s.tried && t >= s.due) { const list = [...s]; for (const r of list) unlist(r); n.single.delete(key); jobs.push(portions(n, key, list)); }
      // many small flocks of one kind that came one after the other: together again
      for (const [key, f] of n.flocks) if (f.length > 4) { const small = f.filter((b) => b.maxInstanceCount < MAX_THINGS / 4), list = []; if (small.length < 4) continue; for (const b of small) for (const r of [...b.recs]) if (r) { quit(r); queue.delete(r); list.push(r); } if (list.length) jobs.push(portions(n, key, list)); break; }
    }
  }

  // ---------------------------------------------------------------- hung into batches.js, records.js, occlusion.js
  batches.build = function* build(room, recs) { if (!drawing()) { yield* plain.build(room, recs); return; } yield* plain.build(room, recs.filter((r) => r.kind !== 'prop')); yield* gather(room, recs.filter((r) => r.kind === 'prop')); };
  batches.thaw = function* takeOver(room, t, recs) { yield* plain.thaw(room, t, recs); if (drawing()) yield* thaw(room, t, recs); else yield* plain.build(room, recs.filter((r) => r.kind === 'prop')); };
  batches.leave = (r) => { if (r.card?.shut) unseal(r.card.by); if (r.batch?.flock) leave(r); else plain.leave(r); };      // it moved although it counts as hidden: a behaviour took it out of the closed drawer
  batches.settle = (r) => { if (r.card?.shut) unseal(r.card.by); if (r.batch?.flock) queue.add(r); else plain.settle(r); };
  /** For good: a behaviour bends this shape itself from now on, or the thing is gone. */
  batches.forget = (r) => { queue.delete(r); unlist(r); if (!r.batch?.flock) return plain.forget(r); quit(r); queue.delete(r); r.batch = null; };
  batches.update = () => { plain.update(); try { frame(); } catch (e) { report('frame', e); } };
  batches.remove = (room) => {
    const n = nests.get(room.id); nests.delete(room.id);
    if (n) { for (const s of n.single.values()) for (const r of [...s]) { unlist(r); queue.add(r); } for (const f of n.flocks.values()) for (const b of f) { for (const r of b.recs) if (r) { if (r.batched) batches.given(r); r.batch = LOBBY; r.instance = -1; queue.add(r); } b.recs.length = 0; end(b); } }      // what somebody carried here from another room stays
    plain.remove(room);
  };
  batches.stats = () => ({ ...plain.stats(), crowd: C.on ? stats() : null });
  const add = records.add; records.add = (node, room, options) => { const out = add(node, room, options); if (options?.loose && drawing()) for (const r of out) if (r.kind === 'prop' && !r.batch) { card(r); if (simple(r)) { r.batch = LOBBY; queue.add(r); } } return out; };
  const hides = occlusion.hides; occlusion.hides = (r) => (r.card !== undefined && r.card.shut) || hides(r); if (occlusion.usual === hides) occlusion.usual = occlusion.hides;

  /** Somebody wants to draw this thing in a special way: it draws itself until free(). */
  function hold(node) { node.traverse((n) => { const r = n.hsRec; if (r?.card) { r.card.held = true; if (r.batched) batches.leave(r); } }); }
  function free(node) { node.traverse((n) => { const r = n.hsRec; if (r?.card?.held) { r.card.held = false; if (r.batch) batches.settle(r); } }); }

  /** Things whose shape was exchanged without a word, and things that left the scene without one: a few per picture. */
  function* members() { for (;;) { for (const n of [...nests.values()]) if (n.room.loaded) for (const f of [...n.flocks.values()]) for (const b of [...f]) for (const r of b.recs) if (r?.batched) yield r; yield null; } }
  const everybody = members();
  function audit(k = 40) { while (k-- > 0) { const r = everybody.next().value; if (!r) return; if (r.mesh.geometry !== r.card.geo) { leave(r); continue; } let o = r.mesh; while (o.parent) o = o.parent; if (o !== sys.scene) batches.forget(r); } }

  // ---------------------------------------------------------------- three sizes
  function* detail({ b, g }) {
    if (b.gone) return; let c = shapes.get(g); if (!c) { c = yield* coarser(S, g); shapes.set(g, c); } const s = b.shapes.get(g), i = b._geometryInfo[s.id], index = b.geometry.index; if (b.gone || !index || s.starts.length > 1 || !c.lists.length) return;
    if (b.runs) {
      const by = index.array.BYTES_PER_ELEMENT, starts = [s.starts[0]], counts = [s.counts[0]], errors = [0];
      for (const [k, l] of c.lists.entries()) { const t = b.tail[k]; if (!t || t.at + l.length > t.end) continue; for (let q = 0; q < l.length; q++) index.array[t.at + q] = l[q] + i.vertexStart; index.addUpdateRange(t.at, l.length); starts.push(t.at * by); counts.push(l.length); errors.push(c.errors[k]); t.at += l.length; }
      if (starts.length > 1) { index.needsUpdate = true; s.counts = counts; s.errors = errors; s.starts = starts; } return;
    }
    let at = i.indexStart + i.indexCount; const from = at, end = i.indexStart + i.reservedIndexCount, bytes = index.array.BYTES_PER_ELEMENT, starts = [s.starts[0]], counts = [s.counts[0]], errors = [0];
    for (const [k, l] of c.lists.entries()) { if (at + l.length > end) continue; for (let q = 0; q < l.length; q++) index.array[at + q] = l[q] + i.vertexStart; starts.push(at * bytes); counts.push(l.length); errors.push(c.errors[k]); at += l.length; }
    if (at === from) return; index.addUpdateRange(from, at - from); index.needsUpdate = true; s.counts = counts; s.errors = errors; s.starts = starts;
  }
  function ask() { if (asked) return; asked = true; import('meshoptimizer/simplifier').then(async (m) => { await m.MeshoptSimplifier.ready; if (m.MeshoptSimplifier.supported === false) throw new Error('no WebAssembly'); S = m.MeshoptSimplifier; }).catch((e) => { chores.length = 0; S = null; report('detail', e); }); }

  /** Runs generators for about ms milliseconds, oldest first. One that hands out a promise goes on when that is there. */
  let chore = null, sort = '';
  function toil(ms) {
    const t0 = now(), end = t0 + ms; let t = t0;
    while (jobs.length || chore || looks.length || (S && chores.length)) {
      const kind = jobs.length ? 'flocks' : chore ? sort : (sort = looks.length ? 'fronts' : 'detail'), g = jobs[0] ?? (chore ??= looks.length ? peer(looks.shift()) : detail(chores.shift())); let done = true, value; try { ({ done, value } = g.next()); } catch (e) { report('work', e); } if (done) { if (jobs[0] === g) jobs.shift(); else chore = null; }
      else if (value?.then && jobs[0] === g) { jobs.shift(); parked++; const mine = era, back = () => { parked--; if (mine === era) jobs.push(g); }; value.then(back, back); }
      const n = now(), w = (C.pieces[kind] ??= { n: 0, over4: 0, longest: 0 }); w.n++; if (n - t > 4) w.over4++; w.longest = Math.max(w.longest, n - t); C.longest = Math.max(C.longest, n - t); t = n; if (n >= end) return;
    }
  }

  // ================================================================ lids and naps
  let phys = null; const things = [], sealed = new Set(), byLid = new Map(), heard = new WeakSet(); let outs = 0, turn = 0, tick = 0, released = 0, known = -1;
  const person = { at: new THREE.Vector3(1e9, 0, 0), due: 0, reach: null, seen: 0 };

  /** What the crowd knows about a loose thing (rec.thing). */
  class Thing {
    constructor(p) { this.p = p; this.out = false; this.group = null; this.shut = false; this.lids = null; this.test = true; this.later = 0; this.leaky = false; this.at = new THREE.Vector3(Infinity, 0, 0); this.since = 0; this.slow = 1; this.room = null; this.keep = undefined; this.round = undefined; this.rolled = 0; this.fails = 0; this.unmet = false; this.stamp = 0; this.peeked = -1; this.c = new THREE.Vector3(); this.h = new THREE.Vector3(); this.cells = []; this.boss = naps; }
  }
  const naps = { wake: (t) => bring(t) };
  const thingOf = (p) => { if (!p.thing) { p.thing = new Thing(p); things.push(p); } return p.thing; };

  /** World box of a part of the house or a thing from its own box (bc, bh). */
  function boxOf(p, bc, bh, pos, turnQ, c, h) { const e = _m.makeRotationFromQuaternion(turnQ).elements; c.copy(bc).applyQuaternion(turnQ).add(pos); h.set(Math.abs(e[0]) * bh.x + Math.abs(e[4]) * bh.y + Math.abs(e[8]) * bh.z, Math.abs(e[1]) * bh.x + Math.abs(e[5]) * bh.y + Math.abs(e[9]) * bh.z, Math.abs(e[2]) * bh.x + Math.abs(e[6]) * bh.y + Math.abs(e[10]) * bh.z); }
  const boxOfThing = (p, c, h) => boxOf(p, p.bc, p.bh, p.p1, p.q1, c, h);
  const _jp = new THREE.Vector3(), _jq = new THREE.Quaternion();
  const boxOfJoint = (j, c, h) => { j.updateFrame(); j.poseAt(j.q, _jp, _jq); _q.copy(_jq); boxOf(null, j.bc, j.bh, _jp, _q, c, h); };

  // grid of what is out
  const grid = new Map(), cell = (x, y, z) => (((x + 512) * 1024 + (z + 512)) * 64 + (y + 16)), at = (v) => Math.floor(v / CELL); let stamp = 0;
  function lay(t) { boxOfThing(t.p, t.c, t.h); const { c, h } = t; for (let x = at(c.x - h.x); x <= at(c.x + h.x); x++) for (let y = at(c.y - h.y); y <= at(c.y + h.y); y++) for (let z = at(c.z - h.z); z <= at(c.z + h.z); z++) { const k = cell(x, y, z); let s = grid.get(k); if (!s) grid.set(k, (s = new Set())); s.add(t); t.cells.push(k); } outs++; }
  function lift(t) { for (const k of t.cells) { const s = grid.get(k); s?.delete(t); if (s && !s.size) grid.delete(k); } t.cells.length = 0; outs--; }
  /** fn(thing) for everything that is out and touches the box. */
  function query(c, h, fn) {
    if (!outs) return; const n = ++stamp; for (let x = at(c.x - h.x); x <= at(c.x + h.x); x++) for (let z = at(c.z - h.z); z <= at(c.z + h.z); z++) for (let y = at(c.y - h.y); y <= at(c.y + h.y); y++) {
      const s = grid.get(cell(x, y, z)); if (s) for (const t of s) { if (t.stamp === n) continue; t.stamp = n; if (Math.abs(t.c.x - c.x) <= t.h.x + h.x && Math.abs(t.c.y - c.y) <= t.h.y + h.y && Math.abs(t.c.z - c.z) <= t.h.z + h.z) fn(t); }
    }
  }

  // ---------------------------------------------------------------- out of the solver and back
  /** Things that something else holds on to, pulls or bends all the time (cords, nails, cushions), and things with a drawer of their own. */
  const keeps = (p) => { const h = p.hs ?? {}, b = [].concat(h.behavior ?? []); return !!(h.hang || h.strip || p.strip || h.balloon || h.soft || h.cord || b.includes('lamp') || b.includes('sofa_cushion') || carriers().has(p.body)); };
  let owners = new Set(), listed = -1;
  const carriers = () => { if (listed !== phys.list.length) { listed = phys.list.length; owners = new Set(); for (const j of phys.list) if (j.body && j.owner.body) owners.add(j.owner.body); } return owners; };
  /** Balls, apples, oranges: they rest on one corner of their hull and roll on for some millimetres when they are put back. Out of sight they may always nap, else only ROLLS times, or one would roll off its table in the end. */
  const round = (p) => { const { x, y, z } = p.bh, a = Math.max(x, y, z), b = Math.min(x, y, z), fill = p.vol / (8 * x * y * z); return !!p.hs?.rolls || p.hs?.collider === 'sphere' || (b > a * 0.88 && fill > 0.42 && fill < 0.62); };
  const rolls = (t, p) => (t.round ??= round(p)) && !t.shut && t.rolled >= ROLLS;
  const lies = (p) => !!p.body && p.placed && !p.held && !phys.active.has(p) && p.body.isSleeping() && p.body.isEnabled();      // not enabled: physics lets it join later
  const reachable = (t) => !person.reach || person.reach.has(t.room);
  const away = (t) => t.shut || (!!sys.player?.position && (distance(t) > FAR || !reachable(t)));
  /** From the person, feet to eyes, to the thing. */
  function distance(t) { const p = sys.player.position, q = t.p.p1, dy = q.y < p.y ? p.y - q.y : Math.max(0, q.y - p.y - 1.7); return Math.max(0, Math.hypot(q.x - p.x, dy, q.z - p.z) - t.p.radius); }

  /**
   * Everything that touches this thing, directly or through others: it goes together or not at all. What lies in one drawer goes together too, because
   * Rapier wakes the drawer, and with it the rest, whenever something in it is switched off. Null when something in there is awake or in use: then nobody in it
   * is asked again soon, or a drawer with one cushion among forty things would be gone through forty times a second.
   */
  function heap(p) {
    const list = [p], seen = new Set(list), take = (o) => { if (o.kind === 'prop' && !seen.has(o)) { seen.add(o); list.push(o); } }, l = gatherHeap(list, seen, take);
    if (!l) { const t0 = now(); for (const q of list) { const t = thingOf(q); t.since = t0; t.fails = Math.min(t.fails + 1, 3); } } return l;
  }
  function gatherHeap(list, seen, take) {
    for (const q of list) {
      if (list.length > LARGEST) return null; const t = thingOf(q); t.room ??= roomAt(q.p1); if ((t.keep ??= keeps(q)) || rolls(t, q) || !lies(q) || !away(t)) return null; boxOfThing(q, _c, _h); _h.addScalar(0.003);
      for (const o of near.call(phys, _c, _h)) { if (o.kind === 'shard' || (o.joint && !o.joint.idle)) return null; take(o); if (o.joint?.body && !seen.has(o)) { seen.add(o); boxOfJoint(o.joint, _c, _h); for (const x of near.call(phys, _c, _h)) take(x); } }
    }
    return list;
  }
  function goOut(list) { const g = { list, gone: false }; for (const p of list) { const t = p.thing; p.body.setEnabled(false); t.out = true; t.group = g; t.fails = 0; if (t.round) t.rolled++; lay(t); } return g; }
  /**
   * Things of a room that has just come. In the files they stand where they belong, a hair above it, and each of them would be simulated for half a second until it sleeps: 2700 of them took
   * the largest part of the start and the steps of the first minutes. What is far away or behind closed doors begins as if it had been napping for a long time, and settles when somebody comes near.
   * list: everything that touches or nearly touches each other (groupsOf in physics).
   */
  let must = false;
  const mayWait = (list) => C.on && !must && list.length > 0 && list.length <= LARGEST && list.every((p) => { if (!p.placed || p.held || p.moved) return false; const t = thingOf(p); t.room ??= roomAt(p.p1); return !t.out && !(t.keep ??= keeps(p)) && !rolls(t, p) && away(t); });
  function born(p) {
    locate(); const list = []; for (const r of p.props) if (r.body && p.unsettled.has(r.room) && r.body.isEnabled()) list.push(r); if (!list.length) return;
    for (const g of p.groupsOf(list)) { const l = g.map((x) => x.r); if (mayWait(l)) { goOut(l); C.born += l.length; } }
  }
  /** Awake again, all of them at once: the contacts are found new, and they fall asleep by themselves like after every small touch. */
  function comeIn(g) {
    if (!g || g.gone) return; g.gone = true; const f = sys.tumble?.fresh;
    for (const p of g.list) { const t = p.thing; if (!t.out) continue; t.out = false; t.group = null; t.since = 0; lift(t); if (t.shut) unseal(t); if (!p.body?.isValid()) continue; p.body.setEnabled(true); p.body.wakeUp(); released++; if (t.unmet) { t.unmet = false; f?.push(p); } }
  }
  /** Something came by. If that happens again and again, the heap stays in for longer each time. */
  const disturb = (t) => { const g = t.group; if (!g || g.gone) return; for (const p of g.list) p.thing.slow = Math.min(p.thing.slow * 2, 10); comeIn(g); };

  const bring = (t) => comeIn(t.group);

  const roomAt = (p) => W.plan?.roomAt?.(p, 0.35) ?? OUTSIDE;
  /** Rooms from which something can get to the person: through two open doorways at most. Null without a plan. */
  function openRooms(p) { const plan = W.plan; if (!plan?.links) return null; const out = new Set([plan.roomAt(p, 0.5) ?? OUTSIDE]); for (let d = 0; d < 2; d++) for (const r of [...out]) for (const q of plan.links.get(r) ?? []) if (!q.closed) { out.add(q.a); out.add(q.b); } return out; }

  /** A look at where the person is, four times a second or after a step of the feet. True when something changed. */
  function locate() { const p = sys.player?.position, t = now(); if (!p || (person.at.distanceToSquared(p) < 0.02 && t < person.due)) return false; person.at.copy(p); person.due = t + 250; person.reach = openRooms(p); return true; }
  /** Awake is not enough: Rapier wakes a drawer when what lies in it is switched off. */
  const goes = (j) => !!j.hand || !!j.motor || Math.abs(j.v) * j.arm >= 1e-3;
  /** Every fourth step, before the world moves: who gets close to something that is out? */
  function watch() {
    released = 0; if (!outs) return; const found = [];
    for (const r of phys.active) {
      if (!r.awake || !r.body || !r.bc) continue; boxOfThing(r, _c, _h); const l = r.lv; _c.addScaledVector(l, LOOK / 2); _h.x += Math.abs(l.x) * LOOK * 0.5 + 0.06; _h.y += Math.abs(l.y) * LOOK * 0.5 + 0.1; _h.z += Math.abs(l.z) * LOOK * 0.5 + 0.06;
      query(_c, _h, (t) => { if (!t.shut) found.push(t); });
    }
    for (const j of phys.stepped) { if (!j.bc || !goes(j)) continue; boxOfJoint(j, _c, _h); const d = Math.min(Math.abs(j.v) * j.arm * LOOK, 0.5) + 0.06; _h.addScalar(d); query(_c, _h, (t) => { if (!t.shut || t.lids.includes(j)) found.push(t); }); }
    for (const t of found) if (t.out) disturb(t);
    const p = sys.player?.position; if (!p) return; locate(); if (person.seen === person.due) return; person.seen = person.due;
    const list = []; _c.set(p.x, p.y + 0.85, p.z); _h.set(NEAR, NEAR, NEAR); query(_c, _h, (t) => { if (t.shut || !reachable(t)) return; const d = distance(t); if (d < NEAR) list.push([d, t]); }); list.sort((a, b) => a[0] - b[0]);
    for (const [d, t] of list) { if (!t.out) continue; if (d > ARM && phys.awake + released >= AWAKE) { person.due = 0; person.seen = -1; break; } bring(t); }
  }

  // ---------------------------------------------------------------- behind a lid
  /** Fronts nobody has looked through yet, and whether the last look met one of those. A fridge door has twenty thousand triangles, so it is done in pieces (toil) and until then nothing behind it is hidden. */
  let pending = false;
  /** Glass, wire and slats stop a hand, not the eye. hs {"see": true or false} on the part says it better. */
  function seeThrough(rec) {
    if (rec.see !== undefined) return rec.see; const hs = sys.hs?.(rec.node) ?? {}; if (hs.see !== undefined) return (rec.see = !!hs.see); if (rec.mat === 'glass') return (rec.see = true); if (!rec.joint?.closes) return (rec.see = false);
    pending = true; if (!rec.looked) { rec.looked = true; looks.push(rec); } return true;
  }
  function* peer(rec) { let share = 1; try { share = yield* gaps(rec.joint); } catch (e) { report('look through', e); } rec.see = share > GAPS; }      // rec.see stays open until the end, or a thing that is tested meanwhile counts as visible for good
  /** Is this drawn so that nothing behind it shows? What the material is called does not matter: a cabinet has a "net" in its name and is no net. */
  const solid = (n) => { const m = [].concat(n.material)[0], k = n.hsRec?.type; return !!m && !m.transparent && !(m.alphaTest > 0) && m.visible !== false && k !== 'glass' && k !== 'water' && k !== 'decal'; };
  /** Which way a part closes: [k, u, v, way], the direction across its front (0 x, 1 y, 2 z), the two along it, and to which end of it the front of a drawer lies (0 for a door, which is all front). */
  function faceOf(j) {
    const h = j.bh.toArray(), ax = j.axis.toArray(), main = ax.reduce((q, v, i) => (Math.abs(v) > Math.abs(ax[q]) ? i : q), 0), k = j.angular ? [0, 1, 2].filter((i) => i !== main).sort((x, y) => h[x] - h[y])[0] : main;
    return [k, ...[0, 1, 2].filter((i) => i !== k), j.angular ? 0 : Math.sign(ax[k]) || 1];
  }
  /** Share of the front of a door or a drawer that no solid triangle covers, seen from straight ahead: panes, slats, a frame of wire, a tray with a low front. A generator. */
  function* gaps(j) {
    const { node, bc, bh } = j, c = bc.toArray(), h = bh.toArray(), [k, u, v, way] = faceOf(j), front = way * c[k] + h[k] - FRONT, hit = new Uint8Array(GRID * GRID), list = []; let left = hit.length;
    const at0 = (w) => c[w] + h[w] * 0.94 * (1 / GRID - 1), step = (w) => (h[w] * 0.94 * 2) / GRID, first = [at0(u), at0(v)], one = [step(u), step(v)], home = new THREE.Matrix4(), here = new THREE.Matrix4(), size = new THREE.Vector3(1, 1, 1);
    const find = (n) => { if (n !== node && phys.byNode.has(n)) return; for (const o of n.children) find(o); if (n.isMesh && !/^col_/.test(n.userData.name ?? n.name) && solid(n)) list.push(n); }; find(node); list.sort((a, b) => triangles(a.geometry) - triangles(b.geometry));      // the plain panel first: mostly it answers for the whole door
    for (const n of list) {
      yield; if (!left) break; home.compose(node.getWorldPosition(new THREE.Vector3()), node.getWorldQuaternion(new THREE.Quaternion()), size).invert(); n.updateWorldMatrix(true, false);
      const p = n.geometry.attributes.position, ix = n.geometry.index, e = here.multiplyMatrices(home, n.matrixWorld).elements, X = new Float32Array(p.count), Y = new Float32Array(p.count), ahead = new Uint8Array(p.count);
      for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), f = (w) => e[w] * x + e[4 + w] * y + e[8 + w] * z + e[12 + w]; X[i] = (f(u) - first[0]) / one[0]; Y[i] = (f(v) - first[1]) / one[1]; ahead[i] = !way || way * f(k) >= front ? 1 : 0; if (i % 3000 === 2999) yield; }      // in steps of the grid
      for (let i = 0, l = ix ? ix.count : p.count; i < l && left; i += 3) {
        if (i % 9000 === 8997) yield; const a = ix ? ix.getX(i) : i, b = ix ? ix.getX(i + 1) : i + 1, d = ix ? ix.getX(i + 2) : i + 2; if (!(ahead[a] && ahead[b] && ahead[d])) continue;
        const x1 = X[a], y1 = Y[a], x2 = X[b], y2 = Y[b], x3 = X[d], y3 = Y[d], r0 = Math.max(0, Math.ceil(Math.min(x1, x2, x3))), r1 = Math.min(GRID - 1, Math.floor(Math.max(x1, x2, x3))), q0 = Math.max(0, Math.ceil(Math.min(y1, y2, y3))), q1 = Math.min(GRID - 1, Math.floor(Math.max(y1, y2, y3))); if (r0 > r1 || q0 > q1) continue;      // most triangles of a rack are smaller than the grid
        const area = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1); if (Math.abs(area) < 1e-9) continue; const s = Math.sign(area);
        for (let q = q0; q <= q1; q++) for (let r = r0; r <= r1; r++) {
          if (hit[q * GRID + r]) continue; if (s * ((x2 - x1) * (q - y1) - (r - x1) * (y2 - y1)) >= -1e-6 && s * ((x3 - x2) * (q - y2) - (r - x2) * (y3 - y2)) >= -1e-6 && s * ((x1 - x3) * (q - y3) - (r - x3) * (y1 - y3)) >= -1e-6) { hit[q * GRID + r] = 1; left--; }
        }
      }
    }
    return left / hit.length;
  }
  /** Parts of the house that stand on the house, not on a thing that can be carried away. */
  const fixedTo = (j) => { for (let o = j; o; o = o.parentJoint) if (o.owner.body && !o.owner.body.userData?.joint) return false; return true; };
  const opaque = (c) => { const r = phys.recs.get(c.handle); return !r || (!seeThrough(r) && (!r.joint || fixedTo(r.joint))); };
  let ray = null;
  function cast(from, x, y, z, max) { const R = phys.R; ray ??= new R.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: 1, z: 0 }); const o = ray.origin, d = ray.dir; o.x = from.x; o.y = from.y; o.z = from.z; d.x = x; d.y = y; d.z = z; return phys.world.castRay(ray, max, true, R.QueryFilterFlags.EXCLUDE_SENSORS, HOUSE, undefined, undefined, opaque); }
  /** What a look meets, or one a finger's breadth left, right, above or below it: the crack between two doors is no window, not even the one a look from the egg box finds between the doors of the fridge. */
  function meets(from, x, y, z, max) {
    let h = cast(from, x, y, z, max); if (h) return h; const l = Math.hypot(x, z), level = l > 1e-3, u = level ? z / l : 0, v = level ? x / l : 1;
    for (const [a, b] of BESIDE) { _s.center.set(from.x - u * a - v * y * b, from.y + l * b, from.z + v * a - u * y * b); if ((h = cast(_s.center, x, y, z, max))) return h; } return null;
  }
  /** The closed parts that hide this thing from every side, null when it can be seen from somewhere, 'wait' while one of them still moves. */
  function enclosed(p) { pending = false; const l = shutIn(p); return pending ? 'wait' : l; }
  function shutIn(p) {
    boxOfThing(p, _c, _h); const lids = new Set();
    for (const [x, y, z] of RAYS) {
      const h = meets(_c, x, y, z, REACH / Math.max(Math.abs(x), Math.abs(y), Math.abs(z))); if (!h || h.timeOfImpact < 1e-4) return null; const j = phys.recs.get(h.collider.handle)?.joint; if (!j) continue;
      if (!j.idle) return 'wait'; if (!j.closes) continue; if (!j.atClosed) return null; if (!ROOM_DOOR.test(j.hs.feel ?? '')) lids.add(j);
    }
    if (!lids.size) return null; return others(p, lids);
  }
  /**
   * A cupboard has two doors, and no look may have met the second one: with that one open the thing would stay hidden although one sees it. So every other part
   * around it that closes is looked at where its front is when it is shut, in the middle and at four places: what can be reached in a straight line covers the
   * thing too when it is closed, and shows it when it is open.
   */
  function others(p, lids) {
    boxOfThing(p, _c, _h); const out = [...lids], from = _c.clone(), q = new THREE.Vector3(); _h.addScalar(REACH);
    for (const { joint: j } of near.call(phys, _c, _h)) {
      if (!j?.closes || lids.has(j) || ROOM_DOOR.test(j.hs.feel ?? '') || !fixedTo(j) || (j.atClosed && seeThrough(j.rec))) continue; j.updateFrame(); j.poseAt(j.lo, _jp, _jq); const [k, u, v, way] = faceOf(j), h = j.bh;
      for (const [a, b] of PLACES) {
        q.setComponent(k, way * h.getComponent(k)).setComponent(u, a * h.getComponent(u)).setComponent(v, b * h.getComponent(v)).add(j.bc).applyQuaternion(_jq).add(_jp).sub(from); const d = q.length(); if (d < 1e-3 || d > REACH * 1.4) continue;
        const x = cast(from, q.x / d, q.y / d, q.z / d, d + 0.05), its = !!x && phys.recs.get(x.collider.handle)?.joint === j; if (j.atClosed ? !its : !!x && !its && x.timeOfImpact < d - 0.02) continue; if (!j.idle) return 'wait'; if (!j.atClosed) return null; out.push(j); break;
      }
    }
    return out;
  }
  const recsOf = (p, fn) => p.node.traverse((n) => { if (n.hsRec) fn(n.hsRec); });
  const YES = () => true;
  /** Nobody has to ask the card about a cluster that is not drawn at all: it counts as busy for occlusion.js as long as every thing in it is hidden. */
  function still(k) { const all = k.recs.every((r) => r.card?.shut); if (all === !!k.still) return; k.still = all; Object.defineProperty(k, 'busy', all ? { get: YES, set: nothing, configurable: true, enumerable: true } : { value: false, writable: true, configurable: true, enumerable: true }); }
  function seal(t, lids) {
    if (t.shut) return; t.shut = true; t.lids = lids; sealed.add(t); for (const j of lids) { let s = byLid.get(j); if (!s) byLid.set(j, (s = new Set())); s.add(t); }
    recsOf(t.p, (r) => { const c = card(r); if (c.shut) return; c.shut = true; c.by = t; if (r.cluster) still(r.cluster); visibility.stir?.(r); });
  }
  function unseal(t) {
    if (!t.shut) return; t.shut = false; sealed.delete(t); for (const j of t.lids) byLid.get(j)?.delete(t); t.lids = null; t.test = true; t.later = now() + C.times.look;
    recsOf(t.p, (r) => { const c = card(r); if (!c.shut) return; c.shut = false; c.by = null; const k = r.cluster; if (k) { still(k); k.hidden = false; } visibility.stir?.(r); if (r.batched) r.batch._matricesTexture.needsUpdate = true; });      // its shadow is missing in the map
  }
  function opened(j) { const s = byLid.get(j); if (s?.size) for (const t of [...s]) { unseal(t); if (t.out) bring(t); } }
  function closed(j) { boxOfJoint(j, _c, _h); _h.addScalar(0.65); const t0 = now() + C.times.look; for (const r of phys.near(_c, _h)) if (r.kind === 'prop') { const t = thingOf(r); t.test = true; t.leaky = false; t.fails = 0; t.later = t0; } }      // a cupboard is no deeper than this
  function listen(j) { if (!j.closes || heard.has(j)) return; heard.add(j); if (ROOM_DOOR.test(j.hs.feel ?? '')) { j.on('open', () => { person.due = 0; }); return; } j.on('open', () => opened(j)); j.on('close', () => closed(j)); seeThrough(j.rec); }

  /** A few things per picture, in turn: did it move, can it be seen, may it nap? */
  let hand = 0;
  function rounds(ms) {
    if (sys.shot) return; if (phys.nextId !== known) { known = phys.nextId; for (const p of phys.props) thingOf(p); for (const j of phys.list ?? []) listen(j); }      // rooms come and go, so nobody has to tell
    if (!things.length) return; locate(); const t0 = now(), end = t0 + ms, playing = phys.playing !== false; let tests = 0;
    for (let k = Math.min(things.length, 60); k > 0; k--) {
      if (hand >= things.length) hand = 0; const p = things[hand], t = p.thing; if (!p.body || !phys.props.has(p)) { lose(p); things[hand] = things[things.length - 1]; things.pop(); continue; } hand++;
      if (!t.out && !lies(p)) { t.since = 0; if (t.shut && phys.active.has(p)) unseal(t); continue; } if (!t.since) t.since = t0;
      if (_v.setFromMatrixPosition(p.node.matrixWorld).distanceToSquared(p.p1) > 4e-4) { if (t.shut) unseal(t); t.test = true; continue; }      // a behaviour carries its node about while the body lies in the drawer
      if (t.at.distanceToSquared(p.p1) > 2.5e-5) { t.at.copy(p.p1); t.test = true; t.leaky = false; t.fails = 0; t.room = roomAt(p.p1); if (t.shut) unseal(t); t.later = Math.max(t.later, t0); }
      if (t.test && !t.leaky && t0 >= t.later && p.radius < 0.4) { const l = enclosed(p); if (l === 'wait') t.later = t0 + C.times.look; else { t.test = false; if (l) { if (t.shut && (l.length !== t.lids.length || l.some((j) => !t.lids.includes(j)))) unseal(t); seal(t, l); t.test = false; } else if (t.shut) { unseal(t); t.test = false; } } tests++; }
      if (playing && !t.out && t0 - t.since > (t.shut ? C.times.shut : C.times.far * t.slow) * 2 ** t.fails && away(t)) { const l = heap(p); if (l) goOut(l); tests += 2; }
      if (tests > 1 && now() > end) return;
    }
  }
  /** Look from the eye itself: is something hidden that could be seen after all, through a gap no ray has found? */
  let peek = null;
  function verify() {
    if (!sealed.size) return; let t = null; for (let i = 0; i < 6 && !t; i++) { const x = (peek ??= sealed.values()).next(); if (x.done) { peek = null; break; } if (x.value.shut && (!visibility.visibleRooms.size || visibility.visibleRooms.has(x.value.room))) t = x.value; } if (!t) return;
    boxOfThing(t.p, _c, _h); const [a, b] = PLACES[(t.peeked = (t.peeked + 1) % PLACES.length)]; _c.x += _h.x * 0.8 * a; _c.y += _h.y * 0.8 * b; _c.z += _h.z * 0.8 * a * b;      // another place on it every time: the rim of a bowl shows before its middle does
    sys.camera.getWorldPosition(_v); const d = _w.subVectors(_c, _v).length(); if (d > 8 || d < 0.05) return; pending = false; if (meets(_v, _w.x / d, _w.y / d, _w.z / d, d - 0.005) || pending) return;
    unseal(t); t.leaky = true; if (t.out) bring(t);
  }
  /** It is gone: broken, eaten, or its room was unloaded. */
  function lose(p) { const t = p.thing; if (!t) return; if (t.out) { t.out = false; const l = t.group?.list; if (l) { const i = l.indexOf(p); if (i >= 0) l.splice(i, 1); } lift(t); } if (t.shut) unseal(t); }      // its node may go on without physics (a rope, a television that is hung up again): then it must be drawn
  /** behaviors/tumble.js looks at new things one after the other and passes over those that are out: many of those would cost it time in every step. */
  function park() { const f = sys.tumble?.fresh; if (!outs || !f || f.length < 12) return; let n = 0; for (const p of f) if (p.thing?.out) p.thing.unmet = true; else f[n++] = p; f.length = n; }

  // ---------------------------------------------------------------- hung into physics
  let near = null, blind = false;      // blind: only what lies in the open is asked for
  /** Physics comes after the world. Called with the first room, before physics itself builds it. */
  function attach(p) {
    if (!(p?.props instanceof Set) || !p.world || typeof p.near !== 'function' || phys || barred || sys.shot) return; phys = p; near = p.near; const { fixed, raycast, wakeAround, dropProp, forget, settle, come, comeNow } = p;
    guardBodies(p.R); try { splitGround(p); } catch (e) { report('ground', e); }
    if (fixed) p.fixed = function (h) { if (outs && ++tick % 4 === 0) { try { watch(); } catch (e) { report('watch', e); } } return fixed.call(this, h); };
    if (settle && p.unsettled && p.groupsOf) p.settle = function () { if (this.unsettled.size) try { born(this); } catch (e) { report('born', e); } return settle.call(this); };
    if (come && comeNow) {
      p.come = function (group) { const l = []; for (const { r } of group) if (r.body) l.push(r); let yes = false; try { yes = mayWait(l); if (yes) { goOut(l); C.born += l.length; } } catch (e) { report('come', e); } return yes ? 1 : come.call(this, group); };      // 1: a few of them per step
      p.comeNow = function (c, half) { must = true; try { return comeNow.call(this, c, half); } finally { must = false; } };
    }
    // whoever asks what is there gets the things that are out too; asking does not wake them, touching does
    p.near = function (c, half) { const out = near.call(this, c, half); if (outs) query(c, half, (t) => { if (!blind || !t.shut) out.add(t.p); }); return out; };
    if (raycast) p.raycast = function (o, d, max = 10, opts = {}) { const hit = raycast.call(this, o, d, max, opts); return outs ? through(o, d, max, opts, hit) : hit; };
    if (wakeAround) p.wakeAround = function (body, margin = 0.03) {
      const r = body?.userData, j = r?.joint; if (j) opened(j); if (outs && r) { if (j) boxOfJoint(j, _c, _h); else if (r.bc) boxOfThing(r, _c, _h); if (j || r.bc) { _h.addScalar(margin + 0.07); const l = []; query(_c, _h, (t) => { if (!t.shut) l.push(t); }); for (const t of l) if (t.out) bring(t); } }
      blind = true; try { return wakeAround.call(this, body, margin); } finally { blind = false; }
    };
    if (dropProp) p.dropProp = function (r) { lose(r); return dropProp.call(this, r); };
    if (forget) p.forget = function (r) { forget.call(this, r); r.node?.traverse((n) => { if (n.hsRec) batches.forget(n.hsRec); }); };      // a splinter that makes room for new ones
  }
  /** Rapier does not see what is switched off: the same ray against the shapes of those things. */
  const rc = new THREE.Vector3(), rh = new THREE.Vector3();
  function through(o, d, max, { exclude, filter }, hit) {
    const l = Math.hypot(d.x, d.y, d.z) || 1, dx = d.x / l, dy = d.y / l, dz = d.z / l, len = hit ? hit.distance : max; rc.set(o.x + dx * len * 0.5, o.y + dy * len * 0.5, o.z + dz * len * 0.5); rh.set(Math.abs(dx) * len * 0.5, Math.abs(dy) * len * 0.5, Math.abs(dz) * len * 0.5);
    let best = hit, dist = len; const ex = exclude ? [].concat(exclude).map((n) => phys.recOf(n) ?? n) : null, r = new phys.R.Ray({ x: o.x, y: o.y, z: o.z }, { x: dx, y: dy, z: dz });
    const list = []; query(rc, rh, (t) => { list.push(t); });
    for (const t of list) {
      const p = t.p, x = t.c.x - o.x, y = t.c.y - o.y, z = t.c.z - o.z, s = Math.max(0, x * dx + y * dy + z * dz), R = t.h.length(); if ((x - dx * s) ** 2 + (y - dy * s) ** 2 + (z - dz * s) ** 2 > R * R || (ex && (ex.includes(p) || ex.includes(p.node))) || (filter && !filter(p))) continue;
      for (const c of p.colliders ?? []) { const h = c.castRayAndGetNormal(r, dist, true); if (!h || h.timeOfImpact > dist) continue; dist = h.timeOfImpact; best = { node: p.node, point: new THREE.Vector3(o.x + dx * dist, o.y + dy * dist, o.z + dz * dist), normal: new THREE.Vector3(h.normal.x, h.normal.y, h.normal.z), distance: dist, body: p.body, rec: p, collider: c }; }
    }
    return best;
  }

  // ================================================================ a picture
  function frame() {
    lens.pixels = sys.canvas?.height || 900; lens.sorts = SORTS; lens.exact = !!sys.shot || !C.on; if (!phys && sys.physics) attach(sys.physics);
    const t = now(), spare = sys.loop?.ms ? Math.min(4, Math.max(0.6, Math.min(2, 12 - sys.loop.ms), sys.loop.ms * 0.05)) : 2; flush(t); if (drawing()) audit(); if (chores.length && !lens.exact) ask();
    if (phys && C.on) { if (sealed.size && phys.stepped) for (const j of phys.stepped) if (byLid.get(j)?.size && goes(j)) opened(j);      // the event comes 0.7 degrees or 2 mm later, a crack of 5 mm at a wide door
      park(); rounds(0.8); verify(); } else if (outs && ++turn % 4 === 0) for (const s of [...grid.values()].slice(0, 1)) for (const x of [...s].slice(0, 40)) bring(x);      // switched off: everybody back, a few at a time
    toil(spare);
  }
  /** Finishes all work at once, for tests and for a console that measures. */
  async function drain() { if (chores.length && !lens.exact) { ask(); for (let i = 0; i < 200 && asked && !S && chores.length; i++) await new Promise((ok) => setTimeout(ok, 5)); } for (let i = 0; i < 1e5 && (jobs.length || parked || chore || looks.length || (S && chores.length)); i++) { if (parked && !jobs.length && !chore) await new Promise((ok) => setTimeout(ok, 5)); toil(50); } }

  /** On or off while somebody plays. The things change over a few at a time. */
  function set(on) {
    on = !!on && !barred; if (on === C.on) return; C.on = on; if (!on) { for (const t of [...sealed]) unseal(t); for (const s of byLid.values()) s.clear(); }
    jobs.length = 0; era++; if (unbatched) return;
    for (const room of W.rooms.values()) {
      if (!room.loaded || !room.group) continue; const n = nests.get(room.id), mine = [...records.all()].filter((r) => r.kind === 'prop' && (r.batch?.nest ? r.batch.nest === n : r.room === room.id));
      if (on) { for (const r of mine) if (r.batch && !r.batch.flock) plain.forget(r); jobs.push(gather(room, mine)); }
      else { for (const r of mine) { unlist(r); if (r.batch?.flock) { quit(r); r.batch = null; } queue.delete(r); } nests.delete(room.id); jobs.push(plain.build(room, mine.filter((r) => r.room === room.id))); }
    }
  }
  sys.state?.watch?.('crowd', (v) => set(v !== false));

  function stats() {
    let flocks = 0, members = 0, sizes = 0, shapesN = 0; for (const n of nests.values()) for (const f of n.flocks.values()) for (const b of f) { flocks++; for (const r of b.recs) if (r?.batched) members++; for (const s of b.shapes.values()) { shapesN++; if (s.starts.length > 1) sizes++; } }
    return { flocks, members, shapes: shapesN, withDetail: sizes, sealed: sealed.size, napping: outs, born: C.born, waiting: queue.size, work: jobs.length + parked + looks.length + chores.length, longest: +C.longest.toFixed(1) };
  }

  if (!barred) W.onRoom?.(() => { if (!phys && sys.physics) attach(sys.physics); });      // first in the list, so before physics builds its first room
  return C;
}

/**
 * Physics hangs every wall, floor and pane of the house on one fixed body, and Rapier 0.21 wakes whatever touches any collider of a fixed body when
 * one is added to it or taken away: a room that loads or a window that breaks woke every thing in the whole house (measured: 200 of 200 asleep things
 * by one new box 20 m away, 0 with a body of its own). So each room gets a fixed body, and what comes later (panes, splinters) one for itself.
 */
function splitGround(phys) {
  const w = phys.world, R = phys.R, rooms = new Map(), alone = new WeakSet(), { createCollider, removeCollider } = w, fixed = () => { const b = w.createRigidBody(R.RigidBodyDesc.fixed()); b.userData = null; return b; }; let room = null;
  w.createCollider = function (desc, parent) {
    if (!parent || parent !== phys.ground) return createCollider.call(this, desc, parent); let b;
    if (room !== null) { b = rooms.get(room); if (!b?.isValid()) rooms.set(room, (b = fixed())); } else alone.add((b = fixed())); return createCollider.call(this, desc, b);
  };
  w.removeCollider = function (c, wake) { const b = c?.parent?.(); removeCollider.call(this, c, wake); if (b && alone.has(b)) { alone.delete(b); this.removeRigidBody(b); } };
  for (const k of ['staticSteps', 'pickSteps']) { const plain = phys[k]; if (typeof plain === 'function') phys[k] = function* (node, owner, id) { const g = plain.call(this, node, owner, id); for (;;) { let r; room = id ?? null; try { r = g.next(); } finally { room = null; } if (r.done) return r.value; yield r.value; } }; }
}

const GUARDED = Symbol('naps');
/** Whoever pushes, moves or wakes a body that is out gets its whole heap back first: an impulse from a behaviour, a pour, the hand. */
function guardBodies(R) {
  const P = R.RigidBody.prototype; if (P[GUARDED]) return; Object.defineProperty(P, GUARDED, { value: true });
  for (const name of Object.getOwnPropertyNames(P)) {
    const plain = Object.getOwnPropertyDescriptor(P, name).value; if (name === 'setEnabled' || typeof plain !== 'function' || !/^(set|add|apply|reset|enable|lock|wakeUp|recompute)/.test(name)) continue;
    P[name] = function (...a) { const t = this.userData?.thing; if (t !== undefined && t.out) t.boss.wake(t); return plain.apply(this, a); };
  }
}
