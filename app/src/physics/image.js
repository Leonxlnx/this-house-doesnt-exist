// The physics of the whole house as one finished block (build/rest/, made by app/rest.mjs). It is the memory of the engine as it was when every room stood and everything had come to rest: copied over the memory of the
// engine in the page, all walls, doors and things are there at once, asleep, with their contacts, under the same numbers (handles). Nothing is created and nothing settles. house.json says which number is what.
// Rooms whose nodes are not there yet are solid all the same. When a room comes, attach() ties its nodes to what is there: records and joints as build() in index.js makes them, only without the engine's part.
// A room that is not the one the block was made from (its file, tidy.json, moves.json: stampOf) is taken out of the block and built the old way. No block, another engine: everything as it was. '?no=image' switches it off.
import * as THREE from 'three';
import { Joint, opensBackwards } from './joints.js';
import { hsOf, isCol, poseOf } from './shapes.js';
import { axis as axisOf } from '../core/axes.js';
import { doneTo } from '../world/frozen.js';

/** Count up when the block or the list changes its form, or when old blocks must not be used any more. */
export const FORMAT = 1;
const SLICE = 2 ** 21;           // bytes that go into the engine at a time: well below a millisecond
const FRESH = 0.6;               // so many of the rooms have to be the ones the block was made from
const WALL = 0, PICK = 1, JOINT = 2, PROP = 3, OWN = 4, MODES = ['body', 'linked', 'control'];
const _m = new THREE.Matrix4(), _w = new THREE.Vector3(), HOUSE = Object.assign(new THREE.Object3D(), { name: 'house' });      // HOUSE: the node of everything whose room is not there yet

/** What a room was made of: its file and what tidy.json and moves.json really do to it at this untidiness (lines for the next assembly do not count). */
export function stampOf(id, v, tidy, moves, level) { const s = `${v}|${JSON.stringify(doneTo({ id, v }, moves, tidy, level))}`; let a = 0xdeadbeef, b = 0x41c6ce57; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); } return ((a ^ (a >>> 16)) >>> 0).toString(36) + ((b ^ (b >>> 13)) >>> 0).toString(36); }

/**
 * The memory of the engine. The package does not hand it out, but it writes the corners of a hull into it with Float32Array.set: whoever listens there for a moment knows the buffer. grow: reserveMemory() asks for
 * so much at once that the engine has to take new memory.
 */
export function engineOf(R) {
  const buffer = () => { let b = null; const P = Float32Array.prototype, plain = P.set; Object.defineProperty(P, 'set', { configurable: true, writable: true, value: function (...a) { b ??= this.buffer; return plain.apply(this, a); } }); try { new R.ConvexPolyhedron(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]), null).intoRaw()?.free(); } finally { delete P.set; } if (!b || b.byteLength % 65536) throw new Error('the memory of the engine was not found'); return b; };
  return { buffer, size: () => buffer().byteLength, copy: () => new Uint8Array(buffer()).slice(), grow(n) { for (let i = 0; i < 4 && buffer().byteLength < n; i++) R.reserveMemory(n - buffer().byteLength); return buffer().byteLength >= n; } };
}

/**
 * The engine asks the page for its clock in its first step and remembers under which number the page keeps it. So the tool and the page both do that step before anything else, and the number is the same. Without it the first
 * step in the block ended with "Cannot read properties of undefined (reading 'now')".
 */
export function wind(R) { const w = new R.World({ x: 0, y: 0, z: 0 }), q = new R.EventQueue(true); w.step(q); q.free(); w.free(); }

/** Every node of a room that is not a collider gets a name of its own: its id or name, and a number when there are several. The same tree gives the same names in the tool and in the page. */
export function* keySteps(root) {
  const node = new Map(), many = new Map(); let n = 0; const stack = [root];
  while (stack.length) { const o = stack.pop(); if (o !== root && isCol(o)) continue; const base = o === root ? '' : o.userData.id ?? o.userData.name ?? o.name, k = many.get(base) ?? 0; many.set(base, k + 1); node.set(k ? `${base}#${k}` : base, o); for (let i = o.children.length - 1; i >= 0; i--) stack.push(o.children[i]); if (++n % 400 === 0) yield; }
  return node;
}
export function keysOf(root) { const g = keySteps(root); let r; do r = g.next(); while (!r.done); return new Map([...r.value].map(([k, o]) => [o, k])); }

// ------------------------------------------------------------------------------------------------ for the tool: what the page has to know about a room
/** L: {root, statics, moving, keys} as build() went through them. note(rec) and place(collider): their numbers in the lists of the block. */
export function partsOf(L, { note, place, own, core, phys }) {
  const F = (x) => +x.toPrecision(7), V = (v) => [F(v.x), F(v.y), F(v.z)], parts = [], walls = new Map(), lost = [], key = (n) => { const k = L.keys.get(n); if (k === undefined) lost.push(n?.name); return k; };
  for (const r of L.walls) { const k = L.keys.get(r.node) ?? ''; let l = walls.get(k); if (!l) walls.set(k, (l = [])); l.push(note(r)); }
  for (const x of L.moving) {
    const k = key(x.node); if (k === undefined) continue; if (own(x)) { parts.push([OWN, k]); continue; }
    if (x.make === 'pick') { if (x.rec) parts.push([PICK, k, note(x.rec)]); continue; }
    const r = phys.byNode.get(x.node); if (!r) continue; const j = r.joint;
    if (j) parts.push([JOINT, k, note(r), MODES.indexOf(j.mode), F(j.arm), F(j.extent), V(j.bc), V(j.bh), j.q, (j.braced ? 1 : 0) | (j.follow ? 2 : 0), j.mode === 'control' ? j.colliders.map((c, i) => { const { pos: p, rot: q } = j.parts[i]; return [place(c), F(p.x), F(p.y), F(p.z), F(q.x), F(q.y), F(q.z), F(q.w)]; }) : 0, j.rapier?.handle ?? null]);
    else parts.push([PROP, k, note(r), F(r.mass), F(r.vol), r.parts, V(r.bc), V(r.bh), r.groups?.[0] ?? 0, core(r)]);
  }
  return { parts, walls: [...walls], seats: L.seats.map((n) => key(n)).filter((k) => k !== undefined), lost };
}

// ------------------------------------------------------------------------------------------------ in the page
const get = (name, early) => early ?? fetch(name, { cache: /[?&]v=/.test(name) ? 'default' : 'no-cache' });
const at = (name) => { const t = globalThis.__start?.tags?.[`rest/${name}`]; return t ? `/build/rest/${name}?v=${t}` : `/build/rest/${name}`; };
const json = async (r) => { r = await r; return r?.ok ? r.json() : null; };

/**
 * The start calls this before anything of the engine is there (main.js, loadRapier): the block is fetched and unpacked beside the page meanwhile, so that createPhysics() finds it ready. What is not wanted in the end is thrown away.
 */
let early = null;
/** given(bytes): the block out of the pieces of build/ready, not packed (world/ready.js, houseBlock), or null: then it is unpacked here. */
export function catchMemory(given = null) {
  if (!globalThis.document || !globalThis.__restlist) return; const q = new URLSearchParams(location.search), off = (q.get('no') ?? '').split(','); if (off.includes('image') || off.includes('physics') || off.includes('early')) return;
  early = Promise.resolve(globalThis.__restlist).then(async (l) => { if (l?.format !== FORMAT) return null; const all = await given?.(l.bytes); return all ? { done: Promise.resolve(all), stop() {} } : unpack(at('house.bin.gz'), l.bytes); }).catch(() => null);
}

/**
 * Brings the block into the engine. Before anything else is made in it: whatever lived there is gone afterwards. Resolves with the Image, or null when there is none that fits. breath: waits for the next picture when this slice is used up.
 * It is unpacked beside the page (unpack) and goes into the engine piece by piece.
 */
export async function bringImage(sys, { list = null, body = null, stamps = null, breath = sys.breath } = {}) {
  const R = sys.RAPIER, begun = await early; early = null; list ??= globalThis.__restlist ? await globalThis.__restlist : await json(get(at('house.json'))); const level = sys.world?.tidy?.level; if (!list || list.format !== FORMAT || list.engine !== R.version() || (level !== undefined && level !== list.level)) { begun?.stop(); return null; }
  const no = (sys.params?.get('no') ?? '').split(','); if (list.firm && no.includes('near')) { begun?.stop(); return null; }      // its things are fixed bodies (near.js)
  const work = body || (globalThis.__rest && !globalThis.document) ? null : begun ?? unpack(at('house.bin.gz'), list.bytes);      // __rest: a test in node has it already
  if (stamps) { const m = await stamps, l = Object.keys(list.rooms).filter((k) => m.has(k)), good = l.filter((k) => list.rooms[k].of === m.get(k)).length; if (good < l.length * FRESH) { console.info(`[physics] the finished house fits ${good} of ${l.length} rooms only: node app/rest.mjs makes a new one`); work?.stop(); return null; } }      // taking most of it out again is more work than building
  wind(R); const engine = engineOf(R), before = engine.copy(), start = list.start; if (!engine.grow(list.memory)) { work?.stop(); throw new Error('no memory for the block'); }
  const to = new Uint8Array(engine.buffer()), tables = new Uint8Array(start), put = (v, n) => { let from = 0; if (n < start) { from = Math.min(v.byteLength, start - n); tables.set(from === v.byteLength ? v : v.subarray(0, from), n); } if (from < v.byteLength) to.set(from ? v.subarray(from) : v, n + from - start); };
  try {
    let n = 0; const all = await work?.done; if (all) for (; n < all.byteLength; n += SLICE) { put(all.subarray(n, n + SLICE), n); await breath?.(); }
    else {
      const r = await (body ?? globalThis.__rest ?? get(at('house.bin.gz'))); if (!r?.ok) return null; const reader = (r.headers?.get?.('content-encoding') === 'gzip' ? r.body : r.body.pipeThrough(new DecompressionStream('gzip'))).getReader();
      for (let since = 0; ;) { const { done, value } = await reader.read(); if (done) break; put(value, n); n += value.byteLength; if ((since += value.byteLength) > SLICE) { since = 0; await breath?.(); } }
    }
    n = Math.min(n, all?.byteLength ?? n); if (n !== list.bytes) throw new Error(`the block has ${n} bytes instead of ${list.bytes}`); const image = new Image(R, list, tables.buffer); image.world.step(image.queue); return image;
  } catch (e) { const all = new Uint8Array(engine.buffer()); all.fill(0); all.set(before); throw e; }       // the engine as it was before: the house is built the old way
}

/**
 * Fetches and unpacks the block in a worker: in the page itself DecompressionStream works on the thread of the page, in a thousand small pieces, and each of them waits its turn (27 Dec, full machine: 45 s from the first
 * to the last). done: the bytes, or null when it did not work out there (then the page does it itself).
 */
function unpack(url, bytes) {
  if (!globalThis.document || !globalThis.Worker) return null; let w = null, own = null, ok; const done = new Promise((r) => { ok = r; }), stop = (v = null) => { w?.terminate(); if (own) URL.revokeObjectURL(own); w = own = null; ok(v); };
  try {
    own = URL.createObjectURL(new Blob([`onmessage = async ({ data: [url, bytes, cache] }) => { try { const r = await fetch(url, { cache }); if (!r.ok) throw r.status; const s = (r.headers.get('content-encoding') === 'gzip' ? r.body : r.body.pipeThrough(new DecompressionStream('gzip'))).getReader(), out = new Uint8Array(bytes); let n = 0; for (;;) { const { done, value } = await s.read(); if (done) break; out.set(value, n); n += value.byteLength; } if (n !== bytes) throw n; postMessage(out, [out.buffer]); } catch (e) { postMessage(String(e)); } };`], { type: 'text/javascript' }));
    w = new Worker(own); w.onmessage = ({ data }) => stop(typeof data === 'string' ? null : data); w.onerror = () => stop(); w.postMessage([new URL(url, location.href).href, bytes, /[?&]v=/.test(url) ? 'default' : 'no-cache']);
  } catch { stop(); }
  return { done, stop };
}

export class Image {
  constructor(R, list, tables) {
    const [nb, nc, nr] = (this.counts = list.counts); this.R = R; this.list = list; this.rooms = new Map(Object.entries(list.rooms)); this.numbers = new Float64Array(tables, 0, nb + nc); this.links = new Int32Array(tables, (nb + nc) * 8, nb + nc * 2 + nr * 4);
    // a world of the package around the parts that lie in the block already
    const w = (this.world = new R.World({ x: 0, y: -9.81, z: 0 })); for (const [k, p] of Object.entries(list.raw)) w[k].raw.__wbg_ptr = p; this.queue = new R.EventQueue(true); this.queue.raw.__wbg_ptr = list.queue; this.bodies = new Array(nb); this.recs = new Array(nr); this.colliders = new Array(nc); this.ready = false;
  }
  /** The objects of the package for every body and collider, and a record for every wall. In portions. */
  *open(phys) {
    const { R, world: w, numbers, links, list } = this, [nb, nc, nr] = this.counts, base = nb + nc * 2, shared = new Map();
    for (let i = 0; i < nb; i++) { const h = numbers[i]; w.bodies.map.set(h, (this.bodies[i] = new R.RigidBody(w.bodies.raw, w.colliders, h))); if (i % 1000 === 999) yield; } yield;
    for (let i = 0; i < nr; i++) {        // whatever is no wall is one for the moment, until its room is there
      const o = base + i * 4, room = list.roomIds[links[o + 1]] ?? null, mat = list.mats[links[o + 2]]; let r; if (links[o] === 0) r = { kind: 'static', node: HOUSE, mat, room, body: null, id: links[o + 3] }; else { const k = `${links[o + 1]}|${links[o + 2]}`; r = shared.get(k); if (!r) shared.set(k, (r = { kind: 'static', node: HOUSE, mat, room, body: null, id: links[o + 3] })); } this.recs[i] = r; if (i % 1500 === 1499) yield;
    } yield;
    for (let i = 0; i < nc; i++) { const h = numbers[nb + i], c = new R.Collider(w.colliders, h, this.bodies[links[nb + i * 2]] ?? null), r = this.recs[links[nb + i * 2 + 1]]; w.colliders.map.set(h, (this.colliders[i] = c)); if (r) { phys.recs.set(h, r); if (links[base + links[nb + i * 2 + 1] * 4] === 0) (r.colliders ??= []).push(c); } if (i % 700 === 699) yield; } yield;
    const J = w.impulseJoints; J.raw.forEachJointHandle((h) => { J.map.set(h, R.ImpulseJoint.newTyped(J.raw, w.bodies, h)); });
    // which body and which colliders belong to a record
    this.bodyOf = new Int32Array(nr).fill(-1); for (let i = 0; i < nb; i++) if (links[i] >= 0) this.bodyOf[links[i]] = i; this.first = new Int32Array(nr).fill(-1); this.next = new Int32Array(nc).fill(-1); for (let i = nc - 1; i >= 0; i--) { const r = links[nb + i * 2 + 1]; if (r >= 0) { this.next[i] = this.first[r]; this.first[r] = i; } }
    // tumble.js nails pictures to the wall and gives cushions a harder core when it meets them. What lies still stays asleep then, and the core is there already
    const make = w.createCollider, tie = w.createImpulseJoint; w.createCollider = function (d, parent) { const r = parent?.userData, c = r?.core; if (!c) return make.call(this, d, parent); r.core = null; return c; }; w.createImpulseJoint = function (d, a, b, wake) { return tie.call(this, d, a, b, wake && !a.userData?.rested && !b.userData?.rested); };
    phys.nextId = list.next; phys.ground = this.bodies[list.ground]; this.ready = true;
  }
  has(room) { return this.rooms.has(room); }
  /** How many things of the block this room does not have. Any at all: it is another room than the one the block was made from, whatever its stamp says (a room file is written before the list of the rooms is). */
  *lacks(root, room) { const D = this.rooms.get(room), node = (D.node = yield* keySteps(root)); let n = 0; for (const p of JSON.parse(D.parts)) if (!node.has(p[1])) n++; return n; }
  /** The colliders of record i. */
  own(i) { const l = []; for (let c = this.first[i]; c >= 0; c = this.next[c]) l.push(this.colliders[c]); return l; }

  /** Takes a room out: it is not the one the block was made from. Its bodies and colliders go. */
  *drop(phys, room) {
    const D = this.rooms.get(room); if (!D) return; this.rooms.delete(room); const { links } = this, [nb, nc] = this.counts, base = nb + nc * 2, k = this.list.roomIds.indexOf(room), w = this.world; let n = 0;
    for (let i = 0; i < nc; i++) { const r = links[nb + i * 2 + 1]; if (r < 0 || links[base + r * 4 + 1] !== k) continue; const c = this.colliders[i]; phys.recs.delete(this.numbers[nb + i]); const b = links[nb + i * 2]; if ((b < 0 || links[b] < 0) && c.isValid()) w.removeCollider(c, false); if (++n % 150 === 0) yield; }
    for (let i = 0; i < nb; i++) { const r = links[i]; if (r < 0 || links[base + r * 4 + 1] !== k) continue; const b = this.bodies[i]; if (b.isValid()) w.removeRigidBody(b); if (++n % 80 === 0) yield; }
  }

  /** The nodes of a room that has come meet what lies there already. phys: index.js. Gives back the things the block does not have (soft cushions, cloth): they are built the old way. */
  *attach(phys, root, room) {
    const D = this.rooms.get(room), node = D.node ?? (yield* keySteps(root)), { world: w } = this, left = []; D.node = null; let n = 0; const of = (i) => this.bodies[this.bodyOf[i]] ?? null;
    const walls = JSON.parse(D.walls), parts = JSON.parse(D.parts); yield; for (const [k, l] of walls) { const o = node.get(k) ?? root; for (const i of l) this.recs[i].node = o; if (++n % 300 === 0) yield; } yield; for (const k of JSON.parse(D.seats)) { const o = node.get(k); if (o) phys.seats.push({ node: o, hs: hsOf(o), room }); }
    const place = (i, r) => { r.colliders = this.own(i); for (const c of r.colliders) phys.recs.set(c.handle, r); }, mat = (i) => this.recs[i].mat;
    for (const p of parts) {
      const o = node.get(p[1]); if (++n % 24 === 0) yield; if (!o) { phys.report('image', new Error(`${room}: ${p[1]} is not there`)); if (p[0] > PICK && p[0] < OWN && of(p[2])) w.removeRigidBody(of(p[2])); continue; } if (phys.byNode.has(o)) continue;
      try {
        if (p[0] === OWN) left.push(o);
        else if (p[0] === PICK) { const l = this.own(p[2]), b = l[0]?.parent(), r = { kind: 'pick', node: o, mat: mat(p[2]), room, body: b?.userData ? b : null, id: this.recs[p[2]].id }; place(p[2], r); }
        else if (p[0] === JOINT) this.joint(phys, o, room, p, of(p[2]), mat(p[2]), place);
        else this.prop(phys, o, root, room, p, of(p[2]), mat(p[2]), place);
      } catch (e) { phys.report(`image, ${p[1]}`, e); }
    }
    return left;
  }
  joint(phys, node, room, [, , i, mode, arm, extent, c, h, q, flags, parts, rail], body, mat, place) {
    const hs = hsOf(node), sign = opensBackwards(hs) ? -1 : 1; let up = null; for (let n = node.parent; n && !up; n = n.parent) up = phys.byNode.get(n) ?? null; const uj = up?.joint, ob = up ? (uj && uj.mode === 'control' ? uj.owner.body : up.body) : null, on = up ? (uj && uj.mode === 'control' ? uj.owner.node : up.node) : null;
    const j = new Joint(phys, node, { hs, axis: axisOf(hs.axis).clone().multiplyScalar(sign), sign, owner: { body: ob ?? null, node: on ?? undefined, home: up?.home ?? null }, arm, extent, com: new THREE.Vector3(...c), parts: parts ? parts.map(([, x, y, z, a, b, d, e]) => ({ pos: { x, y, z }, rot: { x: a, y: b, z: d, w: e } })) : [], mode: MODES[mode] });
    j.id = phys.nextId++; j.room = room; j.parentJoint = uj ?? null; j.bc = new THREE.Vector3(...c); j.bh = new THREE.Vector3(...h); j.hsNode = node; uj?.children.push(j); phys.list.push(j); if (uj && j.feel.name === 'lever_handle') uj.lever ??= j;
    const r = { kind: 'joint', node, joint: j, mat, room, body: null, id: phys.nextId++ }; j.rec = r; phys.byNode.set(node, r); place(i, r); if (Math.abs(q - j.q) > 1e-7) { j.q = j.qPrev = j.goal = j.lastEmit = q; if (j.closes) { j.atClosed = q <= j.lo + 1e-5; j.latched = j.atClosed && !!j.feel.latch; } j.showPose(q); }
    if (j.mode === 'control') { j.follow = !!(flags & 2); r.body = ob ?? null; j.colliders = parts.map(([k]) => this.colliders[k]); return; }
    j.body = r.body = body; body.userData = r; j.braced = !!(flags & 1); j.shownV = 0; j.rails(); if (rail !== null) j.rapier = this.world.impulseJoints.get(rail);
  }
  prop(phys, node, root, room, [, , i, mass, vol, parts, c, h, groups, core], body, mat, place) {
    const hs = hsOf(node), p = new THREE.Vector3(), q = new THREE.Quaternion(); poseOf(node, _m).decompose(p, q, _w); const r = phys.propRec({ node, hs, mat, room, body, mass, vol, parts, bc: new THREE.Vector3(...c), bh: new THREE.Vector3(...h), p, q }); body.userData = r; place(i, r); if (core >= 0) { r.core = this.colliders[core]; r.colliders = r.colliders.filter((x) => x !== r.core); } else if (groups) r.groups = r.colliders.map(() => groups);
    r.id = phys.nextId++; phys.byNode.set(node, r); phys.props.add(r); r.placed = r.rested = true; const asset = node.userData?.asset; if (asset && !phys.templates.has(asset)) phys.templates.set(asset, node);
    phys.read(r); r.p0.copy(r.p1); r.q0.copy(r.q1); if (phys.movingAncestor(node)) root.attach(node); phys.firm?.meets(r); if (phys.strays(r)) phys.active.add(r);      // drawn where it lies, if that is more than a hair away from where the file has it
  }
}
