// One record per drawn mesh: which room it is in, which material variant it wears, how far its door or drawer has moved.
// Reacts to changes made by physics or behaviours: to a moved, hidden or shown thing in the same frame (pose.js), to another material
// within four frames in rooms that are in view, within a quarter of a second elsewhere.
import * as THREE from 'three';
import { OUTSIDE, isExterior } from './plan.js';
import { bolt, moved, rest, restRoom, unrest } from './pose.js';
import { axis } from '../core/axes.js';
import { without } from '../render/config.js';
import { createMoves } from './moves.js';

const _c = new THREE.Vector3(), _q = new THREE.Quaternion();
const NO_SHADOW = new Set(['glass', 'water', 'decal']);
const smooth = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
/** A part that has moved this far is lit by probes only: radians for hinges, metres for drawers. */
const FULL_ANGLE = 0.45, FULL_SLIDE = 0.16;
/** Materials that only the outer side of windows and outside doors wears (or "outside": true in the definition): never lit by the room behind them. */
const OUTER = new Set(['op_clad_black', 'op_garage_paint']);
/**
 * Where the light changes on a part of an opening to the outside, metres outwards from the middle of the wall, and half the width of that blend. The shader
 * asks 14 cm in front of the surface. LEAF: doors, frames, handles: inner sides up to 6 cm outside the middle stay with the room, outer sides down to 9 cm
 * inside it belong to the street. SKIN: the outer sheet alone, up to 25 cm inside (the garage door), so that the open door above the car takes the light of
 * the garage. SASH: a casement that swings out, from 27 cm on. Even one per cent of the open air would double the light of a room.
 */
const LEAF = -0.023, SKIN = -0.16, SASH = 0.22, BLEND = 0.05;

/**
 * What the house is built of has pieces that show nothing from one side: all of a floor looks up (oak boards with their bevels), so somebody below it sees nothing of
 * it, all of a ceiling looks down. And there are slabs inside the walls that only cast shadows (shell_blocker): they matter behind a hole in the wall in front of one,
 * not three rooms away. From the street that is every tenth call. {geo, side: 1 looks up, -1 looks down, 0 a slab, y: its lowest or highest point} or null; read by visibility.js.
 * e: world matrix, nothing that is turned or scaled counts.
 */
export function blindSide(name, g, e) {
  if (name === 'shell_blocker') return { geo: g, side: 0, y: 0 }; if (Math.abs(e[0] - 1) + Math.abs(e[5] - 1) + Math.abs(e[10] - 1) > 1e-4) return null;
  const a = g.attributes.normal; if (!a?.count) return null; const src = a.data ? a.data.array : a.array, step = a.data ? a.data.stride : a.itemSize, one = src instanceof Int16Array ? 32767 : src instanceof Int8Array ? 127 : 1, side = src[(a.offset ?? 0) + 1] > 0 ? 1 : -1, least = 0.5 * one;
  for (let i = (a.offset ?? 0) + 1, n = 0; n < a.count; n++, i += step) if (src[i] * side < least) return null;          // the first corner that looks elsewhere ends it: nearly always one of the first
  if (!g.boundingBox) g.computeBoundingBox(); return { geo: g, side, y: (side > 0 ? g.boundingBox.min.y : g.boundingBox.max.y) + e[13] };
}

/** Draw this mesh in this pass? Installed as intersectsFrustum on every world mesh. */
function intersects(frustum) {
  const r = this.hsRec;
  if (r.batched || (r.culled && frustum === this.hsVis.mainFrustum)) return false;
  return Object.getPrototypeOf(this).intersectsFrustum.call(this, frustum);
}

/**
 * The things of a room, and beside them in one piece of memory what visibility.js asks of each of them in every picture: ball: middle and radius, was: 1 = out of the picture already (r.culled is true, nobody has to
 * write it again), dark: all of them are. Ten thousand objects that lie all over the memory cost more to look at than what is found out about them.
 */
function roomList() { const s = []; s.ball = new Float64Array(4 * 64); s.was = new Uint8Array(64); s.dark = false; return s; }
function join(s, r) {
  const i = s.length; if (i >= s.was.length) { const b = new Float64Array(s.ball.length * 2), w = new Uint8Array(s.was.length * 2); b.set(s.ball); w.set(s.was); s.ball = b; s.was = w; }
  s.push(r); r.list = s; r.at = i; s.was[i] = 0; s.dark = false; weigh(r);
}
function part(r) { const s = r.list, i = r.at; if (s === null) return; const x = s.pop(), n = s.length; if (x !== r) { s[i] = x; x.at = i; s.was[i] = s.was[n]; s.ball.copyWithin(i * 4, n * 4, n * 4 + 4); } r.list = null; r.at = -1; }
const weigh = (r) => { const b = r.list.ball, k = r.at * 4, c = r.center; b[k] = c.x; b[k + 1] = c.y; b[k + 2] = c.z; b[k + 3] = r.radius; };

/** Numbers of a record in a finished room (thaw), what they stand for. */
export const RECORD = 22, KINDS = ['static', 'thing', 'prop', 'part'], SIDES = [null, 'air', 'gate'];

export function createRecords(sys, { materials, lights, batches, occlusion, visibility, plan, hsOf, moves = createMoves(sys) }) {
  const byRoom = new Map(), byMesh = new Map(), joints = new Map(), retired = [], watched = new Set(), pieces = !without(sys).has('sets'), sides = !without(sys).has('blind'); let turn = 0;
  const list = (room) => { let s = byRoom.get(room); if (!s) byRoom.set(room, (s = roomList())); return s; };
  /** Rooms: id -> {guests: nodes of this room that are in another one now, awake: until which frame something moves in it}. */
  const homes = new Map(); let frame = 0;
  const R = { distant: null, homes, byRoom, byMesh, joints, touch, add, fill, thaw, placeAt, remove, update, retint, all: () => byMesh.values() };

  /**
   * The closed pose of a door or drawer, by the rule of physics/joints.js: it was built at rest, which may be open, and shut is the lower end of its way
   * (the upper one for a part that opens to the negative side). gap = how far it is from there, radians or metres * 4.
   */
  function shutPose(n, hs) {
    const lo = Math.min(hs.min ?? 0, hs.max ?? 0), hi = Math.max(hs.min ?? 0, hs.max ?? 0), way = (lo < 0 && hi <= 0 ? hi : lo) - (hs.rest ?? 0), a = axis(hs.axis), q = n.quaternion.clone(), p = n.position.clone();
    if (hs.joint === 'slide') p.addScaledVector(_c.copy(a).applyQuaternion(q), way); else q.multiply(_q.setFromAxisAngle(a, THREE.MathUtils.degToRad(way))); return { p, q };
  }
  function jointOf(n, hs) { const j = { node: n, hs, p0: n.position.clone(), q0: n.quaternion.clone(), p: n.position.clone(), q: n.quaternion.clone(), amount: 0, gap: 0, woke: -1, shut: shutPose(n, hs), mix: 0, recs: [] }; j.gap = apart(j); joints.set(n, j); return j; }
  const apart = (j) => 2 * Math.acos(Math.min(1, Math.abs(j.shut.q.dot(j.node.quaternion)))) + j.shut.p.distanceTo(j.node.position) * 4;

  /** Where a thing is that is lit by probes: its room, and the doorway it stands in with half the width of the blend there. The plan alone decides that, not what is loaded. */
  function placeAt(p, radius, home) {
    const P = plan(); let room = P?.roomAt(p) ?? null; if (!room && P) { room = P.roomAt(p, 0.35); if (room && P.beside(p)) room = null; }
    if (!room) { if (!home || !P?.rooms.has(home)) return { room: OUTSIDE, door: null, width: 0 }; room = home; }      // home: a part of that room that reaches out of its box (the shade in the dormer)
    const d = P.doorAt(p, room, 0.6 + Math.min(radius, 0.5)), width = d?.open ? 0.9 : 0.26; return { room, door: d && (!d.open || d.box.distanceToPoint(p) < width + radius) ? d : null, width };
  }
  /** Lighting context for a mesh that is lit by probes. spot: from placeAt. */
  function contextAt(p, radius, home, spot = placeAt(p, radius, home)) {
    const { room, door: d, width } = spot; if (room === OUTSIDE) return { room, light: lights.openAir(p) };
    if (d) { const l = lights.portal(d.a, d.b, d.center, d.normal, width); if (l?.probes) return { room, light: l }; } return { room, light: lights.rooms.get(room) ?? null };
  }

  /**
   * node: the subtree to register. room: room object or null. jointChain: joints above it.
   * Materials with a known name become world materials, other three.js materials are translated (materials.adopt).
   */
  function add(node, room, options) { const g = fill(node, room, options); for (;;) { const r = g.next(); if (r.done) return r.value; } }
  /** The same as a generator that yields after every child of the node (work.js). */
  function* fill(node, room, { loose = false } = {}) {
    if (room && !loose) yield* moves.lay(node, room);      // spec/moves: what sat inside something else or hung in the air stands right from here on (?no=moves)
    node.updateWorldMatrix(true, true); const out = [], ctx = lights.rooms.get(room?.id), lamp = lampGroups(node), ways = room && !loose ? (plan()?.links.get(room.id) ?? []).filter((p) => p.b === OUTSIDE && !p.open) : []; yield;
    /** Registers one node. Returns what its children inherit, null when nothing below it counts. */
    const enter = (n, chain, prop, g, way) => {
      if (/^col_/.test(n.userData.name ?? n.name)) { n.visible = false; if (rest(n) && !n.children.length) bolt(n); return null; }
      const quiet = !n.isMesh && (n.isPoints || n.isLine || n.isSprite) ? false : rest(n);
      const hs = hsOf(n); if (hs.prop) { prop = true; }
      if (hs.group || n.userData.group) g = hs.group ?? n.userData.group;
      if (!way && ways.length && n.userData.id) way = ways.find((p) => n.userData.id === p.id || n.userData.id.startsWith(`${p.id}_`)) ?? null;      // the window or outside door this belongs to
      if ((hs.joint === 'hinge' || hs.joint === 'slide' || hs.joint === 'rotary' || hs.joint === 'toggle') && !prop) chain = [...chain, jointOf(n, hs)];
      if (n.isMesh && !n.isBatchedMesh && !byMesh.has(n)) { const r = record(n, room, ctx, chain, prop, g ?? lamp.get(rootOf(n)) ?? null, way); out.push(r); if (!quiet) watched.add(r); }
      return [chain, prop, g, way];
    };
    const visit = (n, given) => { const own = enter(n, ...given); if (own) for (const c of n.children) visit(c, own); };
    if (room && !loose) { const h = { guests: new Set(), awake: 0, slot: homes.size }; homes.set(room.id, h); restRoom(node, () => !visibility.visibleRooms.has(room.id) && h.awake < frame && (frame + h.slot) % 8 !== 0, h.guests); }
    const top = enter(node, [], loose, null, null); if (top) for (const c of [...node.children]) { visit(c, top); yield; }
    return out;
  }
  /** Light empties name the group of a lamp: every emissive mesh in the same asset instance follows it. */
  function lampGroups(node) { const m = new Map(); node.traverse((n) => { const l = hsOf(n).light; const g = typeof l === 'object' ? l?.group : null; if (g) { const r = rootOf(n); if (!m.has(r)) m.set(r, g); } }); return m; }
  const rootOf = (n) => { let r = n; for (let o = n; o && !o.isScene; o = o.parent) if (o.userData.id || o.userData.asset) { r = o; if (o.userData.asset) break; } return r; };

  /** Everything a record will ever have, from the start: records of several forms make the browser build a new number object for every radius that is read, thousands per picture. */
  const blank = (mesh, room, name, type, group, chain, kind, shown) => ({ mesh, room: room?.id ?? OUTSIDE, name, type, group, chain, center: new THREE.Vector3(), radius: 0, last: new Float64Array(12), kind, mode: 'env', material: null, own: null, custom: false, mix: 0, culled: false, batched: false, batch: null, instance: -1, shown, base: null, side: null, shift: 0, way: null, changedAt: 0, checked: new THREE.Vector3(1e9, 0, 0), depth: 0,
    doorway: undefined, moved: false, stir: false, card: undefined, cluster: null, home: null, geo: null, out: false, press: false, blind: null, far: false, fars: null, spot: 0, list: null, at: -1 });

  /**
   * The records of a finished room (frozen.js), the same that fill() makes, out of numbers that fill() has found out once (app/freeze.mjs). t: {group, nodes, head, lists}. A generator, returns the list.
   * records: RECORD numbers each: node, name, middle (3), radius, kind, light map 1 or probes 0, group, side, way, shift, press, casts, blind side (9 none), its y, room, doorway, width, first of its chain, length of it, shown.
   */
  function* thaw(t, room) {
    const { nodes, head: K, lists: { records: N, chains, joints: J } } = t, P = plan(), ctx = lights.rooms.get(room.id), out = [], made = [], width = RECORD, types = K.names.map((n) => (materials.has(n) ? materials.typeOf(n) : 'standard')), here = list(room.id); let n = 0;
    const h = { guests: new Set(), awake: 0, slot: homes.size }; homes.set(room.id, h); restRoom(t.group, () => !visibility.visibleRooms.has(room.id) && h.awake < frame && (frame + h.slot) % 8 !== 0, h.guests);
    for (const i of J) { const node = nodes[i], j = jointOf(node, hsOf(node)); made.push(j); if (++n % 30 === 0) yield; } visibility.loose = true; yield;
    for (let o = 0; o < N.length; o += width) {
      const mesh = nodes[N[o]], k = N[o + 1], name = K.names[k], e = mesh.matrixWorld.elements, from = N[o + 19], chain = []; for (let i = from; i < from + N[o + 20]; i++) chain.push(made[chains[i]]);
      const r = blank(mesh, room, name, types[k], N[o + 8] < 0 ? null : K.groups[N[o + 8]], chain, KINDS[N[o + 6]], N[o + 21] === 1); r.center.set(N[o + 2], N[o + 3], N[o + 4]); r.radius = N[o + 5]; for (let i = 0, q = 0; i < 16; i++) if ((i & 3) !== 3) r.last[q++] = e[i];
      byMesh.set(mesh, r); join(here, r); for (const j of chain) j.recs.push(r); r.press = N[o + 12] === 1; r.mode = N[o + 7] === 1 && ctx?.lm ? 'lm' : 'probe'; if (N[o + 9]) { r.side = SIDES[N[o + 9]]; r.shift = N[o + 11]; r.way = N[o + 10] < 0 ? null : P.portals[N[o + 10]]; }
      dress(r, N[o + 16] === -2 ? undefined : { room: N[o + 16] < 0 ? OUTSIDE : K.rooms[N[o + 16]], door: N[o + 17] < 0 ? null : P.portals[N[o + 17]], width: N[o + 18] });
      if (sides && N[o + 14] !== 9) r.blind = { geo: mesh.geometry, side: N[o + 14], y: N[o + 15] };
      mesh.hsRec = r; mesh.hsVis = visibility; mesh.intersectsFrustum = intersects; mesh.castShadow = N[o + 13] === 1; mesh.receiveShadow = true; out.push(r); if (++n % 40 === 0) yield;
    }
    return out;
  }

  function record(mesh, room, ctx, chain, prop, group, way) {
    const old = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material, g = mesh.geometry; let name = (old?.userData?.hs?.name ?? old?.name ?? '').replace(/\.\d{3}$/, '');
    if (!materials.has(name) && !old?.userData?.hs) name = old?.isMaterial && !mesh.userData.fromFile ? materials.adopt(old) : name || 'default';
    const type = materials.typeOf(name), r = blank(mesh, room, name, type, type === 'emissive' || materials.def(name).emissive ? group : null, chain, prop ? 'prop' : chain.length ? 'part' : 'static', isShown(mesh));
    if (!g.boundingSphere) g.computeBoundingSphere(); byMesh.set(mesh, r); join(list(r.room), r); visibility.loose = true; for (const j of chain) j.recs.push(r);
    // a thing of several materials comes from the file as a group of nameless pieces: they belong to its name
    const named = (n) => !!(n.userData.hs || n.userData.id), top = !mesh.userData.hs && !mesh.userData.id && mesh.parent?.isGroup && !mesh.parent.userData.room ? mesh.parent : mesh;
    measure(r); if (!prop && !chain.length && (named(mesh) || (pieces && named(top)))) r.kind = 'thing'; r.press = hsOf(top).joint === 'press';
    r.mode = g.attributes.uv1 && !prop && ctx?.lm ? 'lm' : 'probe'; if (!prop) side(r, room, way); dress(r);
    if (sides && r.kind === 'static' && room && !r.material.transparent && (type === 'screen' || r.material.side === THREE.FrontSide)) r.blind = blindSide(name, g, mesh.matrixWorld.elements);
    mesh.hsRec = r; mesh.hsVis = visibility; mesh.intersectsFrustum = intersects;
    if (mesh.userData.castShadow !== undefined) mesh.castShadow = !!mesh.userData.castShadow; else mesh.castShadow = !NO_SHADOW.has(type) && materials.def(name).castShadow !== false;
    mesh.receiveShadow = true; return r;
  }
  /** Which parts never take the light of a place: 'air' = what stands outdoors for good, 'gate' = openings to the outside, whose two sides see two lights. */
  function side(r, room, way) {
    const skin = OUTER.has(r.name) || materials.def(r.name).outside === true;
    if (isExterior(room)) r.side = 'air'; else if (!way || r.type === 'glass') return;
    else if (way.door && way.kind !== 'door_slider') { r.side = 'gate'; r.shift = skin ? SKIN : LEAF; } else if (skin) r.side = 'air'; else if (r.chain.some((j) => j.hs.joint === 'hinge')) { r.side = 'gate'; r.shift = SASH; } else return;
    r.way = way; if (skin && way) r.mode = 'probe';      // its light map is black: rooms are baked without a sky
  }
  /** Picks the material variant for the place the mesh is in. spot: from placeAt, when it is known already. */
  function dress(r, spot = undefined) {
    let light = null, mode = r.mode;
    if (r.side) {
      const own = lights.rooms.get(r.room);
      if (r.side === 'gate') { light = lights.gate(r.way, r.shift, BLEND) ?? own; if (mode === 'lm') r.doorway = light; } else if (mode === 'lm') light = own; else light = own?.volume && isExterior({ id: r.room }) ? own : lights.openAir(r.center);
      if (mode === 'probe' && (!light?.probes || light === lights.open)) mode = 'env';
    } else if (mode === 'lm' && !r.chain.length) light = lights.rooms.get(r.room);
    else { const c = contextAt(r.center, r.radius, r.kind === 'prop' ? null : r.room, spot); light = c.light; if (r.kind === 'prop' || r.moved) move(r, c.room); if (mode === 'lm') { r.doorway = light?.lm && light.room === r.room ? light : undefined; light = lights.rooms.get(r.room); } if (mode === 'probe' && (!light?.probes || light === lights.open)) mode = 'env'; }
    const m = materials.get(r.name, { mode, light, group: r.group }); r.checked.copy(r.center); if (m === r.material) return;
    const own = r.own; r.material = m; r.own = null; r.mesh.material = m; if (own) retired.push([own, 30]); if (r.mix) setMix(r, r.mix, true);
  }
  function move(r, room) { if (room === r.room) return; part(r); r.room = room; join(list(room), r); visibility.loose = true; visit(r); }
  /** Keeps the guest lists: r is in another room than before. What hangs below the root of its home room must stay awake while it is away. */
  function visit(r) {
    let root = r.mesh; while (root.parent && !root.parent.userData.room) root = root.parent; const base = root.parent?.userData.room ?? null, h = homes.get(base);
    if (r.base !== base) { r.base = base; for (const x of homes.values()) if (x !== h) x.guests.delete(root); } if (!h) return;
    let away = false; root.traverse((n) => { if (n.hsRec && n.hsRec.room !== base) away = true; }); if (away) h.guests.add(root); else h.guests.delete(root);
  }

  const fresh = (r) => { const e = r.mesh.matrixWorld.elements, l = r.last; let d = 0; for (let k = 0, i = 0; i < 16; i++) if ((i & 3) !== 3) d += Math.abs(e[i] - l[k++]); return d > 2e-5; };      // sections of the garage door: moved by a behaviour, without a joint of their own
  /** World sphere and matrix fingerprint. Returns true when the matrix changed. */
  function measure(r) {
    const e = r.mesh.matrixWorld.elements, l = r.last; let d = 0; for (let k = 0, i = 0; i < 16; i++) { if ((i & 3) === 3) continue; d += Math.abs(e[i] - l[k]); l[k++] = e[i]; }
    if (d < 1e-7) return false;
    const s = r.mesh.geometry.boundingSphere; r.center.copy(s.center).applyMatrix4(r.mesh.matrixWorld); r.radius = s.radius * r.mesh.matrixWorld.getMaxScaleOnAxis(); if (r.list !== null) weigh(r); return d > 2e-5;
  }
  function setMix(r, mix, force = false) {
    if (r.custom || r.mode !== 'lm') { r.mix = mix; return; } if (mix < 0.002) mix = 0; if (mix === r.mix && !force) return; r.mix = mix;
    if (mix === 0) { if (r.own) { r.mesh.material = r.material; retired.push([r.own, 30]); r.own = null; } return; }
    if (!r.own) { r.own = materials.unique(r.material, r.doorway ?? r.material.userData.hs.light); r.mesh.material = r.own; }
    r.own.userData.u.uHsMix.value = mix;
  }

  function update() {
    frame++;
    for (let i = retired.length - 1; i >= 0; i--) if (--retired[i][1] < 0) { materials.drop(retired[i][0]); retired.splice(i, 1); }     // a few frames later: temporal effects may still draw it
    // doors, drawers, levers: how far from the pose that was baked
    for (const j of joints.values()) {
      const n = j.node; if (n.position.equals(j.p) && n.quaternion.equals(j.q)) continue; j.p.copy(n.position); j.q.copy(n.quaternion);
      // what it hid is asked for again: every centimetre or half a degree, and only where somebody sees it. The drum of the dryer and a pendulum upstairs did that in every picture for all clusters of the house (1.6 to 2.7 ms)
      const gap = apart(j); if (Math.abs(gap - j.woke) > 0.01) { j.woke = gap; for (const r of j.recs) if (r.radius > 0.05 && visibility.visibleRooms.has(r.room)) occlusion.wake(r.center, r.radius + 0.25); }
      const angle = 2 * Math.acos(Math.min(1, Math.abs(_q.copy(j.q0).dot(n.quaternion)))), slide = _c.copy(n.position).sub(j.p0).length(); j.amount = angle + slide * 4; j.gap = gap; const mix = smooth(Math.max(angle / FULL_ANGLE, slide / FULL_SLIDE));
      if (mix !== j.mix) { j.mix = mix; for (const r of j.recs) { let k = 1; for (const c of r.chain) k *= 1 - c.mix; setMix(r, 1 - k); } }
    }
    for (const r of moved) if (r.mesh.hsRec === r) { if (r.kind === 'static' && fresh(r)) r.kind = 'thing'; check(r); } moved.clear(); for (const r of watched) check(r);
    // new materials (and things hidden together with a group made in code): what is in the picture every fourth frame, everything else in those rooms every eighth, what is in other rooms every 48th: a small part of all of them in each frame
    turn++;
    for (const room of byRoom.keys()) {
      const recs = byRoom.get(room); if (!visibility.visibleRooms.has(room)) { for (let i = recs.length - 1 - (turn % 48); i >= 0; i -= 48) check(recs[i]); continue; }
      const was = recs.was; for (let i = recs.length - 1 - (turn & 3), n = turn >> 2; i >= 0; i -= 4) if (((n + (i >> 2)) & 7) === 0) check(recs[i]); else if (was[i] === 0 || ((n + (i >> 2)) & 1) === 0) { const r = recs[i]; if (other(r)) check(r); }
    }
  }
  /** Does it wear or show something else than at the last look? Cheap: what moves, comes or goes is noted in `moved` by pose.js, the full look follows every eighth round. */
  const other = (r) => { const m = r.mesh, p = m.parent; return r.stir || r.custom || m.material !== (r.own ?? r.material) || (!!r.geo && m.geometry !== r.geo) || (r.fars !== null && r.fars.geo !== m.geometry) || (r.mix !== 0 && r.batched) || (r.shown === true && (!m.visible || p === null || !p.visible)); };
  function check(r) {
    const m = r.mesh; if (r.kind === 'static' && !r.batch && r.fars === null && m.material === r.material) return;      // in a batch also what never moves is watched: it can be taken down, holed or hidden
    if (r.geo && m.geometry !== r.geo) { batches.forget(r); r.changedAt = performance.now(); }      // a behaviour gave it another shape without a word (a hole in the wall): from now on it draws itself
    const shown = isShown(m), wants = r.own ?? r.material; let changed = false;
    if (m.material !== wants) { r.custom = m.material !== r.material && m.material !== r.own; if (r.custom) changed = true; } else if (r.custom) { r.custom = false; changed = true; }      // a behaviour gave it another material: leave it alone. It took it back: the batch has to hear of it, or the thing draws itself for good (seen on a slow machine)
    if (shown !== r.shown) { r.shown = shown; changed = true; }
    if (measure(r)) { changed = true; r.moved = true; r.stir = true; const h = homes.get(r.base ?? (r.base = homeOf(m))); if (h) h.awake = frame + 90; }
    if (r.mix && r.batched) changed = true;
    if (r.fars !== null && (changed || r.fars.geo !== m.geometry)) R.distant.leave(r);      // distant.js: near again, it draws itself
    if (changed) { r.changedAt = performance.now(); if (r.batched) batches.leave(r); if (r.batch) batches.settle(r); }
    if (r.stir) { if (!r.custom && r.kind !== 'static' && r.center.distanceToSquared(r.checked) > 0.0016) dress(r); r.stir = false; }
  }
  /** This subtree moved: look at it in the next frame, also in a room that nobody sees. */
  function touch(node) { node.traverse((n) => { const r = byMesh.get(n); if (r) { r.stir = true; moved.add(r); } }); }
  /** Id of the room whose tree this node hangs in, '' for none. */
  const homeOf = (n) => { for (let o = n; o; o = o.parent) if (o.userData.room) return o.userData.room; return ''; };
  /** Visible, and in the scene (or in a room that is just being built): what a behaviour has taken out must leave its batch too. */
  const isShown = (m) => { for (let o = m; ; o = o.parent) { if (!o.visible) return false; if (!o.parent) return o === sys.scene || !!o.userData.room; } };

  /** Takes a subtree out. later: runs a generator when there is time (a whole room, thousands of nodes that nobody draws any more); without it all of it happens at once. */
  function remove(node, later = null) {
    if (node.userData.room) homes.delete(node.userData.room); for (const h of homes.values()) h.guests.delete(node);
    const dead = new Set(), lists = new Set(), clean = (n) => { unrest(n); if (n.hsRec) { delete n.intersectsFrustum; delete n.hsRec; delete n.hsVis; } }, nodes = [];
    node.traverse((n) => {
      if (later) nodes.push(n); joints.delete(n); const r = byMesh.get(n); if (!r) { if (!later) clean(n); return; } byMesh.delete(n); moved.delete(r); watched.delete(r); batches.forget(r); dead.add(r); lists.add(byRoom.get(r.room));
      if (r.own) retired.push([r.own, 30]); if (!later) clean(n);
    });
    for (const a of lists) { if (!a) continue; let k = 0; for (let i = 0; i < a.length; i++) { const r = a[i]; if (dead.has(r)) { r.list = null; r.at = -1; continue; } if (k !== i) { a[k] = r; r.at = k; a.was[k] = a.was[i]; a.ball.copyWithin(k * 4, i * 4, i * 4 + 4); } k++; } a.length = k; }      // once per list, not once per mesh: a whole room goes in a moment
    if (later) later((function* () { for (let i = 0; i < nodes.length; i++) { clean(nodes[i]); if (i % 60 === 59) yield; } })());
  }
  function again(r) { const before = r.material; dress(r); if (r.material === before) return; if (r.batched) batches.leave(r); if (r.fars !== null) R.distant.leave(r); }
  /** The lighting context of a room came or went: things in it and at its doorways choose again. own: false when the things in it have chosen just now. A generator like fill. */
  function* retint(id, own = true) {
    const P = plan(), next = new Map(); for (const p of P?.links.get(id) ?? []) { const o = p.a === id ? p.b : p.a; next.set(o, [...(next.get(o) ?? []), p]); } if (isExterior({ id })) next.set(OUTSIDE, null);
    for (const [room, doors] of own ? [[id, null], ...next] : next) {
      let n = 0;
      for (const r of [...(byRoom.get(room) ?? [])]) {
        if (r.custom || (r.mode === 'lm' && !r.chain.length && r.side !== 'gate') || (doors && !doors.some((p) => p.box.distanceToPoint(r.center) < 1.2 + r.radius))) continue;
        again(r); if (++n % 40 === 0) yield;
      }
      yield;
    }
    if (isExterior({ id })) for (const recs of [...byRoom.values()]) { let n = 0; for (const r of [...recs]) if (r.side && !r.custom) { again(r); if (++n % 40 === 0) yield; } }      // every window and outside door looks out there
  }
  return R;
}
