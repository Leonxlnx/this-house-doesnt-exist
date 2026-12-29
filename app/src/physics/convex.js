// Convex hulls that Rapier can stand on.
//
// For a flat contact Rapier (parry) clips two faces against each other, but it only ever uses the FIRST FOUR vertices of a face. The round
// bottom of a bottle or the bevelled bottom of a box has 16 or more, so four neighbours on one side would carry everything and the thing
// tips over or sinks. So every flat face with more than four corners is given four that span it, and the others are lifted by a hair:
// the outline stays, and the thing stands on its four outermost points.
import * as THREE from 'three';
import { ConvexHull } from 'three/examples/jsm/math/ConvexHull.js';
import { drain } from './steps.js';

const FLAT = Math.cos((2.2 * Math.PI) / 180);                 // faces closer than this count as one plane
const THIN = 0.35;                                            // at most this part of the thickness may be lifted
const LIFT = Math.tan((3 * Math.PI) / 180);                   // slope of the lifted rim: more than what Rapier merges into one face
const HAIR = 0.006, MOST = 0.00025, WIDE = 0.04;              // corners this near to a flat face (part of its size, at most a quarter of a millimetre) belong to it, when the face is at least this part of the surface: the narrow bevel round a foot

// Directions for thinning: rings of 16, dense near the poles so that flat bases and rims keep their full outline.
const DIRS = (() => {
  const d = [];
  for (const e of [-89.5, -78, -55, -30, -8, 8, 30, 55, 78, 89.5]) for (let i = 0; i < 16; i++) {
    const a = ((i + (Math.abs(e) > 20 ? 0 : 0.5)) / 16) * Math.PI * 2, c = Math.cos((e * Math.PI) / 180);
    d.push(c * Math.cos(a), Math.sin((e * Math.PI) / 180), c * Math.sin(a));
  }
  return new Float32Array(d);
})();

/** At most 160 extreme points of a flat xyz array: the hull stays true to the outline but is cheap to collide. */
export const extremePoints = (pts) => drain(extremeSteps(pts));
function* extremeSteps(pts) {
  if (pts.length <= 96) return pts;
  const keep = new Set(), slice = Math.max(1, Math.floor(75000 / pts.length)); let n = 0;     // about 0.1 ms in one go
  for (let d = 0; d < DIRS.length; d += 3) {
    if (n++ === slice) { n = 1; yield; }
    let best = -Infinity, at = 0; const x = DIRS[d], y = DIRS[d + 1], z = DIRS[d + 2];
    for (let i = 0; i < pts.length; i += 3) { const v = pts[i] * x + pts[i + 1] * y + pts[i + 2] * z; if (v > best) { best = v; at = i; } }
    keep.add(at);
  }
  const out = new Float32Array(keep.size * 3); let k = 0;
  for (const i of keep) { out[k++] = pts[i]; out[k++] = pts[i + 1]; out[k++] = pts[i + 2]; }
  return out;
}

/**
 * Hull corners prepared for Rapier, and the volume of the hull.
 * @param {ArrayLike<number>} pts flat xyz array
 * @returns {{points: Float32Array, volume: number} | null} null when the points have no volume
 */
export const standingHull = (pts) => drain(hullSteps(pts));
export function* hullSteps(pts) {
  const src = yield* extremeSteps(pts), list = [];
  for (let i = 0; i < src.length; i += 3) list.push(new THREE.Vector3(src[i], src[i + 1], src[i + 2]));
  if (list.length < 4) return null;
  let hull; try { hull = new ConvexHull().setFromPoints(list); } catch { return null; }
  if (hull.faces.length < 4) return null;
  if (list.length > 40) yield;
  // triangles with their corners
  const tris = [], used = new Set(), o = list[0], e1 = new THREE.Vector3(), e2 = new THREE.Vector3(); let volume = 0;
  for (const f of hull.faces) {
    const c = []; let e = f.edge; do { c.push(e.head().point); e = e.next; } while (e !== f.edge && c.length < 64);
    for (const p of c) used.add(p);
    let area = 0; for (let i = 1; i + 1 < c.length; i++) { e1.subVectors(c[i], c[0]); e2.subVectors(c[i + 1], c[0]); area += e1.cross(e2).length() / 2; }
    tris.push({ n: f.normal.clone(), c, area }); volume += (area * e1.subVectors(c[0], o).dot(f.normal)) / 3;
  }
  if (!(volume > 1e-12)) return null;
  // flat faces, largest first
  tris.sort((a, b) => b.area - a.area); const planes = [];
  for (const t of tris) { const p = planes.find((q) => q.n.dot(t.n) > FLAT); if (p) { p.area += t.area; for (const c of t.c) p.c.add(c); } else planes.push({ n: t.n, c: new Set(t.c), area: t.area }); }
  const surface = tris.reduce((m, t) => m + t.area, 0); for (const p of planes) if (p.area > WIDE * surface) widen(p, used);
  const shift = new Map(), drop = new Set(), held = new Set();      // held: the four corners a larger face stands on, no smaller face may move them
  const wide = planes.filter((p) => p.level !== undefined);
  for (const p of planes) if (p.c.size > 4 && !wide.some((w) => w !== p && w.area > p.area && [...p.c].every((c) => w.c.has(c)))) spanWithFour(p, shift, drop, held, used);      // a bevel whose corners all belong to a foot has been seen to with it
  const out = [];
  for (const p of used) { if (drop.has(p)) continue; const s = shift.get(p); if (s) out.push(p.x + s.x, p.y + s.y, p.z + s.z); else out.push(p.x, p.y, p.z); }
  return { points: new Float32Array(out), volume };
}

/**
 * The corners a hair behind a flat face are part of it. A foot with a bevel of 0.2 mm on 4 mm is two rings: with four corners of the inner one kept and the rest lifted, the outer
 * ring carried the thing, with eight corners in one plane (Rapier takes four neighbours: it tips) or on facets of half a degree (it rocks).
 */
function widen(p, used) {
  let level = -Infinity; const lo = new THREE.Vector3(Infinity, Infinity, Infinity), hi = new THREE.Vector3(-Infinity, -Infinity, -Infinity); for (const c of p.c) { level = Math.max(level, p.n.dot(c)); lo.min(c); hi.max(c); }
  const size = lo.distanceTo(hi); let far = level; for (const q of used) far = Math.min(far, p.n.dot(q)); if (level - far < 0.6 * size) return;      // only what stands upright: cutlery and napkins lie on their real curve
  p.level = level; const near = Math.min(MOST, HAIR * size); for (const q of used) if (level - p.n.dot(q) < near) p.c.add(q);
}

/** Picks four corners of a flat face that span it; the others are lifted off the plane (shift) or left out when they lie on an edge (drop). */
function spanWithFour({ n, c, level }, shift, drop, held, all) {
  const p = [...c], far = (score) => p.reduce((b, q) => (score(q) > score(b) ? q : b), p[0]), v = new THREE.Vector3(), side = new THREE.Vector3();
  const a = far((q) => q.distanceToSquared(p[0])), b = far((q) => q.distanceToSquared(a));
  side.subVectors(b, a).cross(n); const off = (q) => v.subVectors(q, a).dot(side), l = far(off), r = far((q) => -off(q));
  const four = [...new Set([a, l, b, r])], size = a.distanceTo(b); if (four.length < 3) return;
  const outside = (q) => {                                     // distance beyond the edges of the four, 0 inside
    let d = -Infinity; for (let i = 0; i < four.length; i++) { const s = four[i], t = four[(i + 1) % four.length]; side.subVectors(t, s).cross(n).normalize(); d = Math.max(d, v.subVectors(q, s).dot(side)); } return d;
  };
  const flat = (q) => (level === undefined ? 0 : level - n.dot(q));      // up to the face itself
  // a sheet or the thin floor of a steel bowl: lifted by 3 degrees the corners of the foot would pass those of the top side, the bowl then stood on what was its top; they go instead
  let high = -Infinity, deep = Infinity, most = 0; for (const q of all) { const d = n.dot(q); high = Math.max(high, d); deep = Math.min(deep, d); } for (const q of p) if (!four.includes(q)) { const d = outside(q); most = Math.max(most, d * (1 + (0.5 * d) / size)); } const thin = LIFT * most > THIN * (high - deep);
  for (const q of p) {
    if (held.has(q)) continue;
    if (four.includes(q)) { const f = flat(q); if (f > 1e-7) shift.set(q, (shift.get(q) ?? new THREE.Vector3()).addScaledVector(n, f)); continue; } const d = outside(q);
    if (thin || d < 1e-3 * size) drop.add(q);
    else { const s = shift.get(q) ?? new THREE.Vector3(); shift.set(q, s.addScaledVector(n, flat(q) - LIFT * d * (1 + (0.5 * d) / size))); }   // a little more further out: no second flat face
  }
  for (const q of four) held.add(q);
}
