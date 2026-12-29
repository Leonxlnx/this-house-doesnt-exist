// From scene nodes to Rapier shapes: col_* children, box / hull / cylinder fallbacks, hollow compounds for dishes (vessel.js).
// Everything that takes long comes in small pieces (steps.js) and is kept for the next thing with the same meshes (store.js).
import * as THREE from 'three';
import { hullSteps } from './convex.js';
import { drain } from './steps.js';
import { extent, kept, relative } from './store.js';
import { vesselSteps } from './vessel.js';

const _m = new THREE.Matrix4(), _v = new THREE.Vector3(), _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3();
const ONE = new THREE.Vector3(1, 1, 1);
const IDENT = { x: 0, y: 0, z: 0, w: 1 };

const hsCache = new WeakMap(), NONE = Object.freeze({});
/** Parsed `hs` metadata of a node, never null. */
export function hsOf(node) {
  if (!node) return NONE;
  let h = hsCache.get(node); if (h) return h;
  h = NONE; const raw = node.userData?.hs;
  if (raw) { try { h = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch { h = NONE; } }
  hsCache.set(node, h); return h;
}

export const isCol = (n) => typeof n.name === 'string' && n.name.startsWith('col_');
const ownsBody = (n) => { const h = hsOf(n); return !!(h.joint || h.prop); };

/** World position and rotation of a node without its scale, as a matrix. */
export function poseOf(node, out = new THREE.Matrix4()) { node.matrixWorld.decompose(_p, _q, _s); return out.compose(_p, _q, ONE); }

/** Visible meshes that belong to a part itself: not its colliders, not the jointed parts or props below it. */
export function ownMeshes(node) {
  const out = [];
  const visit = (n) => { if (isCol(n)) return; if (n !== node && ownsBody(n)) return; if (n.isMesh && n.geometry?.attributes?.position) out.push(n); for (const c of n.children) visit(c); };
  visit(node); return out;
}

/** col_* nodes that belong to a part itself. */
export function ownCols(node) {
  const out = [];
  const visit = (n) => { if (isCol(n)) { out.push(n); return; } if (n !== node && ownsBody(n)) return; for (const c of n.children) visit(c); };
  visit(node); return out;
}

/** Vertices of meshes in the frame `inv` (inverse pose of the owner), as a flat Float32Array. `max` thins very dense meshes. */
export const pointsOf = (meshes, inv, max) => drain(pointSteps(relative(meshes, inv), max));
/** The same for a list from store.js `relative`. */
function* pointSteps(rel, max = 30000) {
  let n = 0; for (const { g } of rel) n += g.attributes.position.count; const step = Math.max(1, Math.ceil(n / max));
  let size = 0; for (const { g } of rel) size += Math.ceil(g.attributes.position.count / step); const out = new Float32Array(size * 3); let k = 0, since = 0;
  for (const { g, m } of rel) { const a = g.attributes.position; for (let i = 0; i < a.count; i += step) { k = put(out, k, a, i, m.elements); if (++since > 3000) { since = 0; yield; } } }
  return out;
}
/** Vertex i of an attribute, moved by a matrix without perspective. */
function put(out, k, a, i, e) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i); out[k++] = e[0] * x + e[4] * y + e[8] * z + e[12]; out[k++] = e[1] * x + e[5] * y + e[9] * z + e[13]; out[k++] = e[2] * x + e[6] * y + e[10] * z + e[14]; return k; }

/** Triangle soup (9 numbers per triangle) in the frame `inv`. */
export const trianglesOf = (meshes, inv) => drain(triangleSteps(relative(meshes, inv)));
function* triangleSteps(rel) {
  let size = 0; for (const { g } of rel) size += g.index ? g.index.count : g.attributes.position.count; const out = new Float32Array(size * 3); let k = 0, since = 0;
  for (const { g, m } of rel) { const a = g.attributes.position, ix = g.index, n = ix ? ix.count : a.count; for (let i = 0; i < n; i++) { k = put(out, k, a, ix ? ix.getX(i) : i, m.elements); if (++since > 3000) { since = 0; yield; } } }
  return out;
}

export function bounds(pts) {
  const b = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] };
  for (let i = 0; i < pts.length; i += 3) for (let k = 0; k < 3; k++) { const v = pts[i + k]; if (v < b.min[k]) b.min[k] = v; if (v > b.max[k]) b.max[k] = v; }
  if (!pts.length) { b.min = [-0.01, -0.01, -0.01]; b.max = [0.01, 0.01, 0.01]; }
  return extent(b.min, b.max);
}

const boxPart = (R, b) => ({ shape: new R.Cuboid(b.h[0], b.h[1], b.h[2]), pos: { x: b.c[0], y: b.c[1], z: b.c[2] }, rot: IDENT, vol: 8 * b.h[0] * b.h[1] * b.h[2] });

/** Convex hull part; degenerate (flat or tiny) point sets become a thin box instead of failing inside WASM. */
export const hullPart = (R, pts) => drain(hullPartSteps(R, pts));
function* hullPartSteps(R, pts) {
  const b = bounds(pts), h = Math.min(...b.h) > 0.0004 ? yield* hullSteps(pts) : null; if (!h) return boxPart(R, b);
  try { const raw = new R.ConvexPolyhedron(h.points, null).intoRaw(); if (raw) { const shape = finished(R, raw) ?? new R.ConvexPolyhedron(h.points, null); raw.free(); return { shape, pos: { x: 0, y: 0, z: 0 }, rot: IDENT, vol: h.volume }; } } catch { /* box below */ }
  return boxPart(R, b);
}
/** The hull with the faces Rapier found for it: with them every further collider of this shape costs a third. */
function finished(R, raw) { const d = raw.convexMeshData?.(); if (!d) return null; const v = d.vertices, i = d.indices, k = R.RigidBody.prototype[Symbol.for('house.rapier.decimetres')] ?? 1; d.free(); return new R.ConvexPolyhedron(k === 1 ? v : v.map((x) => x / k), i); }

/** A loose thing without its own colliders: books and boxes become cuboids, cans and candles cylinders (they roll evenly), the rest a hull. */
function* solidSteps(R, pts) {
  const b = bounds(pts), part = yield* hullPartSteps(R, pts), fill = part.vol / (8 * b.h[0] * b.h[1] * b.h[2]); if (fill > 0.94) return boxPart(R, b);
  if (fill > 0.72 && fill < 0.8) { const c = roundPart(R, pts, 'cylinder'); if (c.round < 0.02 && part.vol / c.vol > 0.94) return c; }
  return part;
}

/**
 * Thinner than this (radius in m) a cylinder becomes the hull of its own mesh: pens, pencils, batteries. Rapier's thin cylinders start to roll by themselves on a flat top
 * and never stop, the farther from the origin the sooner; with the twelve sides of the mesh they lie still and roll out after a push (cook/lanes/D/dress_kitchen/roll.mjs).
 */
const ROD = 0.012;
function* rodSteps(R, pts, kind) { const c = roundPart(R, pts, kind); return kind === 'cylinder' && c.r < ROD ? yield* hullPartSteps(R, pts) : c; }

// Rotation that takes the Y axis (Rapier cylinders and capsules) to axis k.
const ROT_Y_TO = [new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(1, 0, 0)), new THREE.Quaternion(), new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1))];

/** Round shapes find their own axis: the one whose two other extents match best (a rolling pin lies along x, a can stands). */
function roundPart(R, pts, kind) {
  const b = bounds(pts), h = b.h; let k = 1, best = Math.abs(h[0] - h[2]) - 1e-4;
  for (const i of [0, 2]) { const [u, v] = [0, 1, 2].filter((j) => j !== i), d = Math.abs(h[u] - h[v]); if (d < best) { best = d; k = i; } }
  const [u, v] = [0, 1, 2].filter((j) => j !== k), r = (h[u] + h[v]) / 2, q = ROT_Y_TO[k], pos = { x: b.c[0], y: b.c[1], z: b.c[2] }, rot = { x: q.x, y: q.y, z: q.z, w: q.w };
  if (kind === 'sphere') { const s = (h[0] + h[1] + h[2]) / 3; return { shape: new R.Ball(s), pos, rot: IDENT, vol: (4 / 3) * Math.PI * s ** 3 }; }
  if (kind === 'capsule') { const hh = Math.max(h[k] - r, 0.0005); return { shape: new R.Capsule(hh, r), pos, rot, vol: Math.PI * r * r * (2 * hh + (4 / 3) * r) }; }
  return { shape: new R.Cylinder(h[k], r), pos, rot, r, vol: Math.PI * r * r * 2 * h[k], round: Math.abs(h[u] - h[v]) / r };
}

/** Shape of one col_* node in the frame `inv`. Box-shaped meshes become exact cuboids, everything else a hull. */
export const colPart = (R, node, inv) => drain(colSteps(R, node, inv));
export function* colSteps(R, node, inv) {
  let mesh = node.isMesh ? node : null; if (!mesh) node.traverse((n) => { if (!mesh && n.isMesh) mesh = n; });
  const g = mesh?.geometry; if (!g?.attributes?.position) return null;
  const kind = hsOf(node).collider;
  if (kind === 'sphere' || kind === 'cylinder' || kind === 'capsule') return yield* rodSteps(R, pointsOf([mesh], inv), kind);
  if (!g.boundingBox) g.computeBoundingBox();
  const bb = g.boundingBox, a = g.attributes.position; let box = kind !== 'hull';
  if (box) {
    const e = 1e-4 + 0.01 * bb.min.distanceTo(bb.max);
    for (let i = 0; i < a.count && box; i++) for (const c of ['x', 'y', 'z']) { const v = c === 'x' ? a.getX(i) : c === 'y' ? a.getY(i) : a.getZ(i); if (Math.min(Math.abs(v - bb.min[c]), Math.abs(v - bb.max[c])) > e) { box = false; break; } }
  }
  if (!box) return (yield* kept(R, 'hull', relative([mesh], inv), function* (rel) { return { parts: [yield* hullPartSteps(R, yield* pointSteps(rel))] }; })).parts[0];
  _m.multiplyMatrices(inv, mesh.matrixWorld).decompose(_p, _q, _s);
  bb.getCenter(_v).multiply(_s).applyQuaternion(_q).add(_p);
  const hx = Math.max(Math.abs((bb.max.x - bb.min.x) * _s.x) / 2, 0.0005), hy = Math.max(Math.abs((bb.max.y - bb.min.y) * _s.y) / 2, 0.0005), hz = Math.max(Math.abs((bb.max.z - bb.min.z) * _s.z) / 2, 0.0005);
  return { shape: new R.Cuboid(hx, hy, hz), pos: { x: _v.x, y: _v.y, z: _v.z }, rot: { x: _q.x, y: _q.y, z: _q.z, w: _q.w }, vol: 8 * hx * hy * hz };
}

/** All col_* nodes of one part. The part may move between two pieces (somebody opens the door it hangs on), so its pose is taken again for each of them. */
export function* colsSteps(R, node, cols) { const l = []; for (const c of cols) { c.updateWorldMatrix(true, true); const p = yield* colSteps(R, c, poseOf(node).invert()); if (p) l.push(p); } return l; }

/** A drawer without col_* children: front panel, bottom, two sides and a back, open at the top. `dir` = opening direction, local. */
export const drawerParts = (R, meshes, inv, dir) => drain(drawerSteps(R, relative(meshes, inv), dir));
function* drawerSteps(R, rel, dir) {
  const k = [0, 1, 2].reduce((b, i) => (Math.abs(dir.getComponent(i)) > Math.abs(dir.getComponent(b)) ? i : b), 0);
  const whole = bounds(yield* pointSteps(rel)); if (k === 1) return [boxPart(R, whole)];
  const sgn = Math.sign(dir.getComponent(k)), w = k === 0 ? 2 : 0, all = whole, T = 0.012;
  if (all.h[k] < 0.05) return [boxPart(R, all)];
  const deep = [], flat = []; for (const m of rel) { const b = bounds(yield* pointSteps([m])); (b.h[k] > 0.05 ? deep : flat).push(b); }
  let body, front;
  if (deep.length && flat.some((b) => b.h[w] > all.h[w] * 0.7 && b.h[1] > 0.03)) {
    body = { min: [0, 1, 2].map((i) => Math.min(...deep.map((b) => b.min[i]))), max: [0, 1, 2].map((i) => Math.max(...deep.map((b) => b.max[i]))) };
    front = flat.filter((b) => b.h[w] > all.h[w] * 0.7 && b.h[1] > 0.03).sort((a, b) => b.h[1] * b.h[w] - a.h[1] * a.h[w])[0];
  } else {
    body = { min: [...all.min], max: [...all.max] }; front = { min: [...all.min], max: [...all.max] };
    if (sgn > 0) front.min[k] = front.max[k] - 0.022; else front.max[k] = front.min[k] + 0.022;
    body.max[1] -= all.h[1] * 0.45; body.min[w] += 0.02; body.max[w] -= 0.02;
  }
  const box = (min, max) => boxPart(R, { c: min.map((v, i) => (v + max[i]) / 2), h: min.map((v, i) => Math.max((max[i] - v) / 2, 0.001)) });
  const cut = (axis, side) => { const min = [...body.min], max = [...body.max]; if (side < 0) max[axis] = min[axis] + T; else min[axis] = max[axis] - T; return box(min, max); };
  return [box(front.min, front.max), cut(1, -1), cut(w, -1), cut(w, 1), cut(k, -sgn)];
}

// ------------------------------------------------------------------------------------------------ whole parts
/** Jointed parts smaller than this (m) are knobs and buttons, never a drawer. */
export const SMALL_JOINT = 0.07;
/**
 * Extent `b` of the meshes of a jointed part in its own frame, how `far` it reaches from its axis, and its shape when it has no col_* children:
 * shape = 'hull', 'tray' (a drawer when it is large enough, else a hull) or null. -> {parts, b, far}
 */
export function jointSteps(R, meshes, inv, axis, shape) {
  const dir = axis.clone(), on = [dir.x, dir.y, dir.z].map((x) => Math.round(x * 1e4)).join(',');
  return kept(R, `joint ${shape} ${on}`, relative(meshes, inv), function* (rel) {
    const own = yield* pointSteps(rel, 6000), b = bounds(own), v = new THREE.Vector3(); let far = 0;
    for (let i = 0; i < own.length; i += 3) { v.set(own[i], own[i + 1], own[i + 2]); far = Math.max(far, v.addScaledVector(dir, -v.dot(dir)).length()); }
    if (!shape) return { parts: [], b, far }; yield;
    return { parts: shape === 'tray' && Math.max(...b.h) * 2 > SMALL_JOINT ? yield* drawerSteps(R, rel, dir) : [yield* hullPartSteps(R, own)], b, far };
  });
}
/** Hull around the meshes of a thing that can only be aimed at. */
export const pickSteps = (R, meshes, inv) => kept(R, 'pick', relative(meshes, inv), function* (rel) { return { parts: [yield* hullPartSteps(R, yield* pointSteps(rel, 4000))] }; });

/**
 * A small thing (half its diagonal under SMALL metres) that was modelled from MERGE parts or more (a jar has 21, a pan 27, a spoon 9) is one compound like a dish of vessel.js. As a collider for each part
 * every pair of parts that touch had contacts of its own, and the solver went through all of them ten times in every piece of a step: the cutlery drawer cost 28 ms of processor time a step with 23 things awake, 9 as compounds
 * (28 Dec, node). What stands on legs (chairs, stools, tables) is larger and keeps its parts apart, see propSteps in index.js, and so does what is not hard: a straw hat and a plastic bucket went on rolling when they were bumped (test/tumble.rest.test.mjs).
 */
const MERGE = 6, SMALL = 0.25, HARD = new Set(['metal', 'metal_thin', 'glass', 'ceramic', 'wood']);
/** Shapes and extent of a prop: its col_* children, or its `collider` kind, or an automatic guess. -> {parts, b (null: no meshes)} */
export function* propSteps(R, node, hs, inv) {
  const meshes = ownMeshes(node), rel = relative(meshes, inv), kind = hs.collider ?? 'hull', l = yield* colsSteps(R, node, ownCols(node));
  if (!meshes.length) return { parts: l.length ? l : [boxPart(R, bounds([]))], b: null };
  const made = yield* kept(R, l.length ? 'size' : `prop ${kind}`, rel, function* () {
    const b = bounds(yield* pointSteps(rel, 1500)); if (l.length) return { parts: [], b }; yield;
    if (kind === 'box') return { parts: [boxPart(R, bounds(yield* pointSteps(rel)))], b };
    if (kind === 'sphere' || kind === 'cylinder' || kind === 'capsule') return { parts: [yield* rodSteps(R, yield* pointSteps(rel), kind)], b };
    return { parts: (yield* vesselSteps((pts) => hullPartSteps(R, pts), yield* triangleSteps(rel))) ?? [yield* solidSteps(R, yield* pointSteps(rel))], b };
  });
  return l.length ? { parts: l, b: made.b, apart: l.length > 1 && !(l.length >= MERGE && Math.hypot(...made.b.h) < SMALL && HARD.has(hs.mat)) } : made;
}
export const propParts = (R, node, hs, inv) => drain(propSteps(R, node, hs, inv)).parts;

/** One collider descriptor for a list of parts: a compound when there are several. */
export function descOf(R, parts) {
  if (parts.length === 1) { const p = parts[0]; return new R.ColliderDesc(p.shape).setTranslation(p.pos.x, p.pos.y, p.pos.z).setRotation(p.rot); }
  return R.ColliderDesc.compound(parts.map((p) => p.shape), parts.map((p) => p.pos), parts.map((p) => p.rot));
}
