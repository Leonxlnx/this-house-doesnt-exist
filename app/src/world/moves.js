// The quick cure for things that sit inside each other or hang in the air: spec/moves/<room>.json says by how much a thing has to move, or that it goes, and
// cook/tools/clash.mjs makes build/moves.json out of it (README in spec/moves). Here the room gets it while it is being loaded, before a record, a batch, a light
// or a body is made of anything: so the picture, the collider, the soft shadow and the things that stand on it are all at the new place, and nothing is done per picture.
//   build/moves.json: {rooms: {room: {moves: [[id, place it had, degrees, way], ...], melted: {mesh: [[id, degrees, way, boxes, but], ...]}, hide: [[id, place], ...], cuts: {mesh: [[id, boxes, but], ...]}}}, older: {room: the same}}
//   in three axes, metres. New place = turned about the vertical of the world by the degrees, then the way. Whatever rides along has its own line.
// Every part of the file knows the assembly it was made for (hash = v in build/manifest.json). Between an assembly and the moment it is shown the file holds both.
// A thing that is not (or no longer) where the file remembers it, by a millimetre, is left alone: after the next assembly the layout is right by itself.
// Hook: one line at the beginning of fill() in records.js. ?no=moves switches it off.
import * as THREE from 'three';
import { without } from '../render/config.js';

const SAME = 0.001, NEAR = 0.0015;             // metres: still at that place; packing moves a corner by less than this
const WAIT = 5000;                             // ms a room waits for the file at most
const _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _v = new THREE.Vector3(), _m = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0);

/** Turn about the vertical by degrees, then the way. */
const poseOf = (deg, way) => new THREE.Matrix4().makeRotationAxis(UP, THREE.MathUtils.degToRad(deg)).setPosition(...way);
const loose = (hs) => (typeof hs === 'string' ? /"prop":\s*true/.test(hs) : !!hs?.prop);
/** All corners of a mesh in the world, three numbers each. */
export function worldOf(position, matrix) { const at = new Float32Array(position.count * 3), e = matrix.elements; for (let i = 0, o = 0; i < position.count; i++, o += 3) { const x = position.getX(i), y = position.getY(i), z = position.getZ(i); at[o] = e[0] * x + e[4] * y + e[8] * z + e[12]; at[o + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; at[o + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; } return at; }
/**
 * Is a triangle, given by its three corners, wholly in ONE of the boxes of a thing, and not one of the few of others that lie in there (but: their middles, or null)?
 * Corners in different boxes are a neighbour that reaches across. at: from worldOf.
 */
export function insideOf(boxes, but, at) {
  const n = boxes.length, B = new Float32Array(n), all = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]; for (let o = 0; o < n; o++) { const a = o % 6; B[o] = boxes[o] + (a < 3 ? -NEAR : NEAR); all[a] = a < 3 ? Math.min(all[a], B[o]) : Math.max(all[a], B[o]); } const [x0, y0, z0, x1, y1, z1] = all; let last = 0;
  const within = (a, o) => at[a] > B[o] && at[a] < B[o + 3] && at[a + 1] > B[o + 1] && at[a + 1] < B[o + 4] && at[a + 2] > B[o + 2] && at[a + 2] < B[o + 5], holds = (a, b, c, o) => within(a, o) && within(b, o) && within(c, o);
  const other = (a, b, c) => { if (!but) return false; const x = (at[a] + at[b] + at[c]) / 3, y = (at[a + 1] + at[b + 1] + at[c + 1]) / 3, z = (at[a + 2] + at[b + 2] + at[c + 2]) / 3; for (let o = 0; o < but.length; o += 3) if ((x - but[o]) ** 2 + (y - but[o + 1]) ** 2 + (z - but[o + 2]) ** 2 < SAME * SAME * 2.3) return true; return false; };
  return (i, j, k) => { const a = i * 3, x = at[a], y = at[a + 1], z = at[a + 2]; if (!(x > x0 && x < x1 && y > y0 && y < y1 && z > z0 && z < z1)) return false; const b = j * 3, c = k * 3; if (holds(a, b, c, last)) return !other(a, b, c); for (let o = 0; o < n; o += 6) if (holds(a, b, c, o)) { last = o; return !other(a, b, c); } return false; };
}

export function createMoves(sys, file = null) {
  let told = () => {}; const known = new Promise((ok) => { told = ok; });      // the file as it was read, for whoever wants to know what a room was laid out with (frozen.js)
  const off = without(sys).has('moves'), S = { off, moved: 0, hidden: 0, corners: 0, triangles: 0, stale: [], other: [], ms: 0, most: 0 }, gone = new Set(); let rooms = off ? {} : file?.rooms ?? null, older = off ? {} : file?.older ?? {};
  if (!rooms && (sys.params?.has?.('synthetic') || !globalThis.document)) rooms = {};              // the small test house, and tests in node
  if (rooms) told({ rooms, older }); else fetch('/build/moves.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : r.status === 404 ? null : Promise.reject(new Error(`${r.status}`)))).then((f) => { older = f?.older ?? {}; rooms = f?.rooms ?? {}; }).catch((e) => { rooms = {}; sys.report?.('moves.json', e); }).finally(() => told({ rooms, older }));

  /** What the file has for the assembly of this room that was loaded. Neither of the two: the newest, thing by thing where the places still agree (stats.other names the room: run the tool). */
  function madeFor(room) { const l = [rooms?.[room.id], older[room.id]].filter(Boolean), v = room.info?.v, hit = l.find((d) => !v || d.hash === v); if (l.length && !hit) S.other.push(room.id); return hit ?? l[0]; }

  /** Every node of a room under the name the tool gives it: its id, or <id of what it is part of>/<name>. Several of one name are told apart by their place. */
  function names(group) {
    const m = new Map(), look = (n, base) => { const u = n.userData, name = u.name ?? n.name; if (/^col_/.test(name) && !u.id) return; const key = u.id ?? (base && loose(u.hs) ? `${base}/${name}` : name), l = m.get(key); if (l) l.push(n); else m.set(key, [n]); for (const c of n.children) look(c, u.id ?? base); };
    for (const c of group.children) look(c, ''); return m;
  }
  /** The node of this name that still stands where the file remembers it, or null. */
  function at(all, id, place) {
    const l = all.get(id) ?? all.get(id.replace(/~\d+$/, '')); if (!l) return null;                 // not there at this level of untidiness: nothing to say about it
    for (const n of l) { n.updateWorldMatrix(true, false); const e = n.matrixWorld.elements; if (Math.abs(e[12] - place[0]) < SAME && Math.abs(e[13] - place[1]) < SAME && Math.abs(e[14] - place[2]) < SAME) return n; } S.stale.push(id); return null;
  }

  /**
   * The corners of melted things (a cable, the seat of a sofa) in a big mesh. Several lists of triangles may use the same corners: each corner moves once.
   * First all of them are found, then they are moved: a shrub that comes to stand where another one was must not go along with that one too.
   */
  function* shift(meshes, things) {
    const position = meshes[0].geometry.attributes.position, { normal } = meshes[0].geometry.attributes, box = new THREE.Box3(), world = meshes[0].matrixWorld, owner = new Uint16Array(position.count), at = worldOf(position, world); let any = false, k = 0;
    for (const [, , , boxes, but] of things) { k++; const inside = insideOf(boxes, but, at); for (const { geometry: { index } } of meshes) { const l = index.array; for (let i = 0; i < l.length; i += 3) if (inside(l[i], l[i + 1], l[i + 2])) owner[l[i]] = owner[l[i + 1]] = owner[l[i + 2]] = k; } yield; }
    const ways = things.map(([, deg, way]) => { const local = new THREE.Matrix4().copy(world).invert().multiply(poseOf(deg, way)).multiply(world); return { local, turn: deg ? new THREE.Matrix3().getNormalMatrix(local) : null }; });
    for (let i = 0; i < owner.length; i++) { if (!owner[i]) continue; const { local, turn } = ways[owner[i] - 1]; any = true; S.corners++; _v.fromBufferAttribute(position, i).applyMatrix4(local); position.setXYZ(i, _v.x, _v.y, _v.z); box.expandByPoint(_v); if (turn && normal) { _v.fromBufferAttribute(normal, i).applyMatrix3(turn).normalize(); normal.setXYZ(i, _v.x, _v.y, _v.z); } }
    if (any) for (const { geometry: g } of meshes) { if (!g.boundingBox) g.computeBoundingBox(); g.boundingBox.union(box); g.boundingSphere = g.boundingBox.getBoundingSphere(g.boundingSphere ?? new THREE.Sphere()); }
  }
  /** Takes the triangles of melted things out. The corners stay, only the list gets shorter. */
  function cut(mesh, things) {
    const g = mesh.geometry, before = g.index.array, at = worldOf(g.attributes.position, mesh.matrixWorld); let list = before;
    for (const [, boxes, but] of things) { const inside = insideOf(boxes, but, at), next = new list.constructor(list.length); let k = 0; for (let i = 0; i < list.length; i += 3) { if (inside(list[i], list[i + 1], list[i + 2])) { S.triangles++; continue; } next[k++] = list[i]; next[k++] = list[i + 1]; next[k++] = list[i + 2]; } list = next.slice(0, k); }
    if (list.length === before.length) return; if (!list.length) { mesh.removeFromParent(); return; } g.setIndex(new THREE.BufferAttribute(list, 1)); for (const q of g.groups) q.count = Math.min(q.count, Math.max(0, list.length - q.start));
  }

  /** Lays the file over a room that is not in the scene yet. A generator like the rest of loading. room: its lists of things are corrected too. */
  function* lay(group, room) {
    // what it costs while loading: S.ms altogether, S.most the longest portion
    for (const g = steps(group, room); ;) { const t = performance.now(), r = g.next(), d = performance.now() - t; S.ms += d; if (d > S.most) S.most = d; if (r.done) return; yield; }
  }
  function* steps(group, room) {
    for (const end = performance.now() + WAIT; !rooms && performance.now() < end;) yield; const d = madeFor(room); if (!d) return;
    const all = names(group), live = new Set(), jobs = [], out = []; yield;
    for (const [id, place, deg, way] of d.moves ?? []) { const n = at(all, id, place); if (n) { live.add(id); let depth = 0; for (let o = n; o; o = o.parent) depth++; jobs.push({ n, depth, to: poseOf(deg, way).multiply(n.matrixWorld) }); } }
    for (const [id, place] of d.hide ?? []) { const n = at(all, id, place); if (n) { live.add(id); out.push([id, n]); } }
    // the triangles first: their boxes are those of the old place
    for (const [table, work] of [[d.cuts, cut], [d.melted, shift]]) for (const [name, list] of Object.entries(table ?? {})) {
      const things = list.filter(([id]) => live.has(id)); if (!things.length) continue; const bags = new Map();
      for (const n of all.get(name) ?? []) n.traverse((m) => { if (!m.isMesh || !m.geometry.index || (m !== n && !/^tuck_/.test(m.userData.name ?? m.name) && m.parent !== n)) return; m.updateWorldMatrix(true, false); const key = work === shift ? m.geometry.attributes.position : m, l = bags.get(key); if (l) l.push(m); else bags.set(key, [m]); });
      for (const meshes of bags.values()) { if (work === shift) yield* shift(meshes, things); else cut(meshes[0], things); yield; }
    }
    // from the top down: what hangs on a thing that has moved finds its own place in the new frame of it
    jobs.sort((a, b) => a.depth - b.depth); for (const { n, to } of jobs) { n.parent.updateWorldMatrix(true, false); _m.copy(n.parent.matrixWorld).invert().multiply(to).decompose(_p, _q, _s); n.position.copy(_p); n.quaternion.copy(_q); n.updateMatrix(); S.moved++; }
    if (!out.length) return; const dead = new Set(); for (const [id, n] of out) { if (n.parent) n.removeFromParent(); n.traverse((o) => dead.add(o)); gone.add(id); S.hidden++; }
    if (room.entities) room.entities = room.entities.filter((e) => !dead.has(e.node)); if (room.colliders) room.colliders = room.colliders.filter((n) => !dead.has(n)); hush();
  }
  let asked = false;
  /** Whoever asks for a hidden thing by its name hears that there is none. */
  function hush() { if (asked) return; asked = true; for (const o of [sys, sys.world]) { const find = o?.find; if (find) o.find = (q) => (gone.has(q) ? null : find.call(o, q)); } }

  return (sys.moves = { lay, stats: S, file: known });
}
