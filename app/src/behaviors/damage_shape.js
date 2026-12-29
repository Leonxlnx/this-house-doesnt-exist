// Shapes that give way: dents, crushed corners, squeezed bread, and cuts through a mesh with closed ends. Used by physics/damage.js.
// Geometry is SHARED between all copies of an asset: a Shape takes its own float copy first and gives the old one back with dispose().
// Everything is computed in the frame of the thing (its pose without scale, metres), like the colliders.
import * as THREE from 'three';
import { bounds, ownMeshes, poseOf } from '../physics/shapes.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), _n = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3();

// ------------------------------------------------------------------------------------------------ noise
const hash = (x, y, z) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 2147483647 - 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const fade = (t) => t * t * (3 - 2 * t);
/** Smooth value noise, 0..1. */
export function noise(x, y, z = 0) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), u = fade(x - i), v = fade(y - j), w = fade(z - k), l = (a, b, t) => a + (b - a) * t;
  return l(l(l(hash(i, j, k), hash(i + 1, j, k), u), l(hash(i, j + 1, k), hash(i + 1, j + 1, k), u), v), l(l(hash(i, j, k + 1), hash(i + 1, j, k + 1), u), l(hash(i, j + 1, k + 1), hash(i + 1, j + 1, k + 1), u), v), w);
}

// ------------------------------------------------------------------------------------------------ soup: triangles with all their attributes
/**
 * Triangles of a mesh as one flat list of numbers. {keys: [[name, size, offset]], w (numbers per corner), d (numbers)}; position at 0, normal at 3, uv at 6.
 * rel: matrix from the mesh to the frame that is wanted.
 */
export function soupOf(geometry, rel) {
  const A = geometry.attributes, keys = [['position', 3, 0], ['normal', 3, 3], ['uv', 2, 6]]; let w = 8;
  for (const [k, a] of Object.entries(A)) if (!['position', 'normal', 'uv', 'tangent'].includes(k)) { keys.push([k, a.itemSize, w]); w += a.itemSize; }
  const ix = geometry.index, n = ix ? ix.count : A.position.count, d = new Float32Array(n * w), nm = new THREE.Matrix3().getNormalMatrix(rel), flip = rel.determinant() < 0;
  for (let i = 0; i < n; i++) {
    const j = flip ? i - (i % 3) + (2 - (i % 3)) : i, a = ix ? ix.getX(j) : j, o = i * w;
    _v.fromBufferAttribute(A.position, a).applyMatrix4(rel); d[o] = _v.x; d[o + 1] = _v.y; d[o + 2] = _v.z;
    if (A.normal) _n.fromBufferAttribute(A.normal, a).applyMatrix3(nm).normalize(); else _n.set(0, 1, 0); d[o + 3] = _n.x; d[o + 4] = _n.y; d[o + 5] = _n.z;
    if (A.uv) { d[o + 6] = A.uv.getX(a); d[o + 7] = A.uv.getY(a); } for (let k = 3; k < keys.length; k++) { const [name, size, at] = keys[k]; for (let c = 0; c < size; c++) d[o + at + c] = A[name].getComponent(a, c); }
  }
  return { keys, w, d };
}
export const trianglesIn = (soup) => soup.d.length / soup.w / 3;
/** The closed bodies a soup consists of (corners that fall into the same 25 um are one): [{at: where its triangles begin, box}]. The bricks of a toy house, the vase and each flower in it. For things under 1.6 m. */
export function islandsOf({ d, w }) {
  const n = d.length / w, up = new Int32Array(n), first = new Map(), find = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, q = (x) => Math.round(x * 4e4) + 32768;
  for (let i = 0; i < n; i++) { const o = i * w, k = (q(d[o]) * 65536 + q(d[o + 1])) * 65536 + q(d[o + 2]), f = first.get(k); if (f === undefined) { first.set(k, i); up[i] = i; } else up[i] = f; }
  for (let t = 0; t + 2 < n; t += 3) { const a = find(t); up[find(t + 1)] = a; up[find(t + 2)] = a; }
  const by = new Map(); for (let t = 0; t + 2 < n; t += 3) { const r = find(t); let e = by.get(r); if (!e) by.set(r, (e = { at: [], box: new THREE.Box3() })); e.at.push(t * w); for (let k = 0; k < 3; k++) { const o = (t + k) * w; e.box.expandByPoint(_v.set(d[o], d[o + 1], d[o + 2])); } } return [...by.values()];
}
/** The triangles of a soup that begin at these places. */
export function pickOf({ keys, w, d }, at) { const o = new Float32Array(at.length * 3 * w); at.forEach((i, k) => o.set(d.subarray(i, i + 3 * w), k * 3 * w)); return { keys, w, d: o }; }

/** Geometry from a soup. back: matrix from the frame of the soup to the frame of the mesh that will wear it (null = the same). */
export function geometryOf(soup, back = null) {
  const { keys, w, d } = soup, n = d.length / w, g = new THREE.BufferGeometry(), nm = back ? new THREE.Matrix3().getNormalMatrix(back) : null;
  for (const [name, size, at] of keys) {
    const a = new Float32Array(n * size); for (let i = 0; i < n; i++) for (let c = 0; c < size; c++) a[i * size + c] = d[i * w + at + c];
    if (back && name === 'position') for (let i = 0; i < a.length; i += 3) { _v.fromArray(a, i).applyMatrix4(back).toArray(a, i); }
    if (name === 'normal') for (let i = 0; i < a.length; i += 3) { _v.fromArray(a, i); if (nm) _v.applyMatrix3(nm); _v.normalize().toArray(a, i); }
    g.setAttribute(name, new THREE.BufferAttribute(a, size));
  }
  g.computeBoundingSphere(); return g;
}

const before = (d, a, b) => (d[a] !== d[b] ? d[a] < d[b] : d[a + 1] !== d[b + 1] ? d[a + 1] < d[b + 1] : d[a + 2] <= d[b + 2]);
/** Distance of a point from the edge between two corners. Asked from both sides of an edge with the same order of its ends, so both give the same answer. */
function edgeOf(d, a, b, at) {
  if (!before(d, a, b)) { const t = a; a = b; b = t; }
  const ex = d[b] - d[a], ey = d[b + 1] - d[a + 1], ez = d[b + 2] - d[a + 2], l2 = ex * ex + ey * ey + ez * ez; if (l2 < 1e-14) { edgeOf.len = 0; return 0; }
  const t = clamp(((at.x - d[a]) * ex + (at.y - d[a + 1]) * ey + (at.z - d[a + 2]) * ez) / l2, 0, 1), x = d[a] + ex * t - at.x, y = d[a + 1] + ey * t - at.y, z = d[a + 2] + ez * t - at.z; edgeOf.len = Math.sqrt(l2); return Math.sqrt(x * x + y * y + z * z);
}
/**
 * Cuts long edges in half until the triangles near `at` have edges of about `edge` metres. An edge may be as long as its distance from the place,
 * so the size grows softly outwards. The rule looks at the edge alone: neighbours always agree and no gap opens.
 */
export function refine(soup, at, radius, edge, max = 9000) {
  const { w } = soup, long = (d, a, b) => { const r = edgeOf(d, a, b, at); return edgeOf.len > edge + 0.9 * Math.max(0, r - radius); }, done = []; let d = soup.d, size = 0;
  for (let round = 0; round < 16 && d.length; round++) {
    const out = [], fine = []; const put = (a) => { for (let c = 0; c < w; c++) out.push(d[a + c]); }, mid = (a, b) => { for (let c = 0; c < w; c++) out.push((d[a + c] + d[b + c]) / 2); };
    for (let i = 0; i < d.length; i += 3 * w) {
      const a = i, b = i + w, c = i + 2 * w, m = (long(d, a, b) ? 1 : 0) | (long(d, b, c) ? 2 : 0) | (long(d, c, a) ? 4 : 0);
      if (m === 0) fine.push(i);                                                                                         // none of its edges is ever cut: finished
      else if (m === 7) { put(a); mid(a, b); mid(c, a); mid(a, b); put(b); mid(b, c); mid(c, a); mid(b, c); put(c); mid(a, b); mid(b, c); mid(c, a); }
      else {
        const [p, q, r] = m === 1 || m === 6 ? [a, b, c] : m === 2 || m === 5 ? [b, c, a] : [c, a, b];                         // one cut: pq. two cuts: all but pq
        if (m === 1 || m === 2 || m === 4) { put(p); mid(p, q); put(r); mid(p, q); put(q); put(r); } else { put(p); put(q); mid(q, r); put(p); mid(q, r); mid(r, p); mid(r, p); mid(q, r); put(r); }
      }
    }
    const f = new Float32Array(fine.length * 3 * w); fine.forEach((i, k) => f.set(d.subarray(i, i + 3 * w), k * 3 * w)); done.push(f); size += f.length; d = Float32Array.from(out); if ((size + d.length) / w / 3 > max) break;
  }
  const all = new Float32Array(size + d.length); let k = 0; for (const f of done) { all.set(f, k); k += f.length; } all.set(d, k); soup.d = all; return soup;
}

/**
 * Divides a soup along fn(x, y, z) = 0. -> {keep (fn >= 0), gone (fn < 0), loops: closed lists of points on the cut, in the direction in which they run round `keep`}
 */
export function divide(soup, fn) {
  const { w, d, keys } = soup, keep = [], gone = [], seg = [], S = [0, 0, 0], poly = (list, out) => { for (let k = 1; k + 1 < list.length; k++) out.push(...list[0], ...list[k], ...list[k + 1]); };
  for (let i = 0; i < d.length; i += 3 * w) {
    let pos = 0; for (let k = 0; k < 3; k++) { const a = i + k * w; S[k] = fn(d[a], d[a + 1], d[a + 2]); if (S[k] >= 0) pos++; }
    if (pos === 3) { for (let k = 0; k < 3 * w; k++) keep.push(d[i + k]); continue; } if (pos === 0) { for (let k = 0; k < 3 * w; k++) gone.push(d[i + k]); continue; }
    const P = [], G = []; let enter = null, exit = null;
    for (let k = 0; k < 3; k++) {
      const l = (k + 1) % 3, a = i + k * w, b = i + l * w, own = Array.prototype.slice.call(d, a, a + w); (S[k] >= 0 ? P : G).push(own);
      if (S[k] >= 0 !== S[l] >= 0) { const o = before(d, a, b), p = o ? a : b, q = o ? b : a, sp = o ? S[k] : S[l], sq = o ? S[l] : S[k], f = sp / (sp - sq), v = new Array(w); for (let c = 0; c < w; c++) v[c] = d[p + c] + (d[q + c] - d[p + c]) * f; P.push(v); G.push(v); if (S[k] >= 0) exit = v; else enter = v; }
    }
    poly(P, keep); poly(G, gone); if (enter && exit) seg.push([exit, enter]);                              // the way round `keep` runs from where it leaves to where it comes back
  }
  const make = (l) => ({ keys, w, d: Float32Array.from(l) }); return { keep: make(keep), gone: make(gone), loops: loopsOf(seg) };
}
/** Joins the pieces of a cut to closed lines. A line that does not close (an open sheet) is dropped when its gap is large. */
function loopsOf(seg) {
  const key = (v) => `${Math.round(v[0] * 5e4)},${Math.round(v[1] * 5e4)},${Math.round(v[2] * 5e4)}`, from = new Map(), loops = [];
  for (const s of seg) { const k = key(s[0]); if (k !== key(s[1])) (from.get(k) ?? from.set(k, []).get(k)).push(s); }
  for (const [k0, list] of from) while (list.length) {
    const loop = []; let s = list.pop(), guard = 0, closed = false; while (s && guard++ < 20000) { loop.push(new THREE.Vector3(s[0][0], s[0][1], s[0][2])); const k = key(s[1]); if (k === k0) { closed = true; break; } const nx = from.get(k); if (!nx?.length) { loop.push(new THREE.Vector3(s[1][0], s[1][1], s[1][2])); break; } s = nx.pop(); }
    if (loop.length < 3) continue; if (!closed) { let len = 0; for (let i = 1; i < loop.length; i++) len += loop[i].distanceTo(loop[i - 1]); if (loop[0].distanceTo(loop[loop.length - 1]) > 0.35 * len) continue; } loops.push(loop);
  }
  return loops;
}
/**
 * Closes the ends of a cut. side 1: the end of `keep`, -1: of `gone`. n: direction in which the end of this side looks. uv: [u0, v0, u1, v1], a cell of the atlas, filled by `size` metres.
 * jag: how far the broken face goes in and out (m), 0 = a clean slice; dome: how far its middle stands out. -> geometry in the frame of the soup, or null
 */
export function capOf(loops, side, n, uv, { size = 0.05, jag = 0, dome = 0, rand = Math.random } = {}) {
  const P = [], N = [], U = []; const e1 = _a.set(Math.abs(n.x) < 0.8 ? 1 : 0, Math.abs(n.x) < 0.8 ? 0 : 1, 0).cross(n).normalize().clone(), e2 = new THREE.Vector3().crossVectors(n, e1);
  for (const loop of loops) {
    const c = new THREE.Vector3(); for (const p of loop) c.add(p); c.multiplyScalar(1 / loop.length); let r = 0; for (const p of loop) r = Math.max(r, p.distanceTo(c)); const k = Math.min(1 / size, 1 / (2 * r || 1));
    const inner = jag > 0 ? loop.map((p) => p.clone().lerp(c, 0.42 + 0.2 * rand()).addScaledVector(n, (rand() - 0.42) * jag + dome * 0.7)) : null; c.addScaledVector(n, dome + (rand() - 0.5) * jag);
    const tri = (a, b, d) => { if (side < 0) { const t = b; b = d; d = t; } _b.subVectors(b, a).cross(_c.subVectors(d, a)); if (_b.lengthSq() < 1e-18) return; _b.normalize(); for (const p of [a, b, d]) { P.push(p.x, p.y, p.z); N.push(_b.x, _b.y, _b.z); _v.subVectors(p, c); U.push(uv[0] + (uv[2] - uv[0]) * clamp(0.5 + _v.dot(e1) * k, 0, 1), uv[1] + (uv[3] - uv[1]) * clamp(0.5 + _v.dot(e2) * k, 0, 1)); } };
    for (let i = 0; i < loop.length; i++) { const j = (i + 1) % loop.length, p = loop[i], q = loop[j]; if (inner) { tri(q, p, inner[i]); tri(q, inner[i], inner[j]); tri(inner[j], inner[i], c); } else tri(q, p, c); }
  }
  return P.length ? flatGeometry(P, N, U) : null;
}
export function flatGeometry(P, N, U, I = null) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(P), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(N), 3)); g.setAttribute('uv', new THREE.BufferAttribute(Float32Array.from(U), 2)); if (I) g.setIndex(I); g.computeBoundingSphere(); return g;
}

/**
 * The surface of some soups around a point, as a thin skin that carries a picture: a bruise, a crack, a wet spot. n: outwards. uv: cell of the atlas, turn: of the picture.
 * -> geometry in the frame of the soups or null
 */
export function skinOf(soups, at, n, radius, uv, { turn = 0, lift = 0.00025, aspect = 1 } = {}) {
  const e1 = new THREE.Vector3(Math.abs(n.y) < 0.8 ? 0 : 1, Math.abs(n.y) < 0.8 ? 1 : 0, 0).cross(n).normalize(), e2 = new THREE.Vector3().crossVectors(n, e1), c = Math.cos(turn), s = Math.sin(turn), u = e1.clone().multiplyScalar(c).addScaledVector(e2, s), v = e2.clone().multiplyScalar(c).addScaledVector(e1, -s), rv = radius * aspect, P = [], N = [], U = [];
  const side = (x, y, z, e, r) => r - ((x - at.x) * e.x + (y - at.y) * e.y + (z - at.z) * e.z), m = u.clone().negate(), k = v.clone().negate();
  for (const soup of soups) {
    const { d, w } = soup, near = [];
    for (let i = 0; i < d.length; i += 3 * w) {
      _n.set(d[i + 3] + d[i + w + 3] + d[i + 2 * w + 3], d[i + 4] + d[i + w + 4] + d[i + 2 * w + 4], d[i + 5] + d[i + w + 5] + d[i + 2 * w + 5]); if (_n.dot(n) < 0.6) continue;                  // looks away
      let out = 0, deep = true; for (const [e, r] of [[u, radius], [m, radius], [v, rv], [k, rv]]) if (side(d[i], d[i + 1], d[i + 2], e, r) < 0 && side(d[i + w], d[i + w + 1], d[i + w + 2], e, r) < 0 && side(d[i + 2 * w], d[i + 2 * w + 1], d[i + 2 * w + 2], e, r) < 0) out++;
      for (let q = 0; q < 3; q++) { const o = i + q * w; if (Math.abs((d[o] - at.x) * n.x + (d[o + 1] - at.y) * n.y + (d[o + 2] - at.z) * n.z) < radius * 1.2) deep = false; } if (out || deep) continue; for (let q = 0; q < 3 * w; q++) near.push(d[i + q]);
    }
    if (!near.length) continue; let part = { keys: soup.keys, w, d: Float32Array.from(near) }; for (const [e, r] of [[u, radius], [m, radius], [v, rv], [k, rv]]) part = divide(part, (x, y, z) => side(x, y, z, e, r)).keep;
    for (let i = 0; i < part.d.length; i += w) {
      const D = part.d; _n.set(D[i + 3], D[i + 4], D[i + 5]).normalize(); _v.set(D[i], D[i + 1], D[i + 2]); const a = 0.5 + ((_v.x - at.x) * u.x + (_v.y - at.y) * u.y + (_v.z - at.z) * u.z) / (2 * radius), b = 0.5 + ((_v.x - at.x) * v.x + (_v.y - at.y) * v.y + (_v.z - at.z) * v.z) / (2 * rv);
      _v.addScaledVector(_n, lift); P.push(_v.x, _v.y, _v.z); N.push(_n.x, _n.y, _n.z); U.push(uv[0] + (uv[2] - uv[0]) * a, uv[1] + (uv[3] - uv[1]) * b);
    }
  }
  return P.length ? flatGeometry(P, N, U) : null;
}

// ------------------------------------------------------------------------------------------------ dents
/**
 * One dent: every point moves by dir * f(p). Because the direction is the same everywhere, the new normal is exact: n' = n - g (dir.n) / (1 + dir.g), g = gradient of f.
 *   press  {at, dir (inwards), depth, radius, reach}    a round dent, soft at its edge; `reach`: how deep below the surface it still pushes
 *   crush  {dir (inwards), depth, keep, wrinkle, bulge, low?}   everything beyond a plane is pushed back to it: a corner that was hit, bread on the floor
 *   flat   {axis: 0..2, k, at}                          thinner along an axis (a bag without air)
 *   crumple {size, amount}                              the whole surface wrinkled
 */
const FN = {
  press(D, p, n) {
    const { at, dir, depth, radius: R } = D, x = p.x - at.x, y = p.y - at.y, z = p.z - at.z, t = x * dir.x + y * dir.y + z * dir.z, rx = x - dir.x * t, ry = y - dir.y * t, rz = z - dir.z * t, r2 = rx * rx + ry * ry + rz * rz; if (r2 >= R * R) return;
    const reach = D.reach ?? Math.max(R * 0.7, depth * 3), far = t <= 0 ? 0 : t / reach; if (far >= 1) return; const u = 1 - r2 / (R * R), a = 1 - far, k = depth * u * u * a, gr = (-4 * depth * u * a) / (R * R), ga = t > 0 ? (-depth * u * u) / reach : 0;
    turn(n, dir, gr * rx + ga * dir.x, gr * ry + ga * dir.y, gr * rz + ga * dir.z); p.addScaledVector(dir, k);
  },
  crush(D, p, n) {
    const { dir, depth } = D, s = D.low + depth - (p.x * dir.x + p.y * dir.y + p.z * dir.z); if (s <= 0) return; const keep = D.keep ?? 0.93, k = keep * s, f = s / depth;
    turn(n, dir, -keep * dir.x, -keep * dir.y, -keep * dir.z);
    if (D.bulge) { _a.set(p.x - D.mid.x, p.y - D.mid.y, p.z - D.mid.z); _a.addScaledVector(dir, -_a.dot(dir)); p.addScaledVector(_a, D.bulge * f); }
    if (D.wrinkle) { const q = 1 / (D.grain ?? 0.012), w = noise(p.x * q + 7, p.y * q, p.z * q) - 0.5, w2 = noise(p.x * q, p.y * q + 31, p.z * q) - 0.5, w3 = noise(p.x * q, p.y * q, p.z * q + 57) - 0.5, a = D.wrinkle * Math.min(1, f * 2); p.x += dir.x * k + w * a; p.y += dir.y * k + w2 * a; p.z += dir.z * k + w3 * a; n.x += w * 0.9; n.y += w2 * 0.9; n.z += w3 * 0.9; n.normalize(); } else p.addScaledVector(dir, k);
  },
  flat(D, p, n) { const c = D.axis === 0 ? 'x' : D.axis === 1 ? 'y' : 'z'; p[c] = D.at[c] + (p[c] - D.at[c]) * D.k; n[c] /= D.k; n.normalize(); },
  crumple(D, p, n) { const q = 1 / D.size, e = 0.35, h = (x, y, z) => noise(x * q + D.seed, y * q, z * q) - 0.5, v = h(p.x, p.y, p.z), s = D.size * e, k = D.amount / s; _a.set((h(p.x + s, p.y, p.z) - v) * k, (h(p.x, p.y + s, p.z) - v) * k, (h(p.x, p.y, p.z + s) - v) * k); _a.addScaledVector(n, -_a.dot(n)); p.addScaledVector(n, v * D.amount); n.sub(_a).normalize(); },
};
function turn(n, dir, gx, gy, gz) { const c = 1 + dir.x * gx + dir.y * gy + dir.z * gz, k = (dir.x * n.x + dir.y * n.y + dir.z * n.z) / (Math.abs(c) < 0.04 ? 0.04 : c); n.x -= gx * k; n.y -= gy * k; n.z -= gz * k; n.normalize(); }

/** The visible meshes of a thing as something soft. */
export class Shape {
  /** filter: which of its meshes give way (default all). */
  constructor(sys, node, filter = null) {
    this.sys = sys; this.node = node; node.updateWorldMatrix(true, true); const inv = poseOf(node).invert(); this.dents = [];
    this.parts = ownMeshes(node).filter((m) => !m.userData.dmgSkin && (!filter || filter(m))).map((mesh) => { const rel = new THREE.Matrix4().multiplyMatrices(inv, mesh.matrixWorld); return { mesh, old: mesh.geometry, rel, back: rel.clone().invert(), soup: soupOf(mesh.geometry, rel), geo: null }; });
    this.size = bounds(this.points(4000, false));
  }
  /** Makes the surface near a place fine enough for a dent of this radius. */
  prepare(at, radius, edge, max = 5000) { for (const p of this.parts) { const n = p.soup.d.length; refine(p.soup, at, radius, edge, max); if (p.soup.d.length !== n && p.geo) { p.geo.dispose(); p.geo = null; } } }
  /** Lowest value of p.dir over the thing as it was made (dents that came later do not count: the same corner hit twice is crushed to the deeper of the two). */
  low(dir) { let l = Infinity; for (const { soup: { d, w } } of this.parts) for (let i = 0; i < d.length; i += w) { const s = d[i] * dir.x + d[i + 1] * dir.y + d[i + 2] * dir.z; if (s < l) l = s; } return l; }
  press(at, dir, depth, radius, o = {}) { const D = { type: 'press', at: at.clone(), dir: dir.clone(), depth, radius, ...o }; this.add(D); return D; }
  crush(dir, depth, o = {}) { const D = { type: 'crush', dir: dir.clone(), depth, low: this.low(dir), mid: new THREE.Vector3(...this.size.c), ...o }; this.add(D); return D; }
  add(D) { this.dents.push(D); if (this.dents.length > 14) this.bake(this.dents.shift()); }
  /** A dent becomes part of the shape for good. */
  bake(D) { const f = FN[D.type]; for (const { soup: { d, w } } of this.parts) for (let i = 0; i < d.length; i += w) { _v.set(d[i], d[i + 1], d[i + 2]); _n.set(d[i + 3], d[i + 4], d[i + 5]); f(D, _v, _n); d[i] = _v.x; d[i + 1] = _v.y; d[i + 2] = _v.z; d[i + 3] = _n.x; d[i + 4] = _n.y; d[i + 5] = _n.z; } }
  /** Writes the shape as it is now into the meshes. */
  draw() {
    for (const p of this.parts) {
      const { soup: { d, w } } = p; if (!p.geo) { p.geo = geometryOf(p.soup, p.back); this.wear(p.mesh, p.geo); }
      const P = p.geo.attributes.position, N = p.geo.attributes.normal, nm = _m3.getNormalMatrix(p.back);
      for (let i = 0, k = 0; i < d.length; i += w, k++) { _v.set(d[i], d[i + 1], d[i + 2]); _n.set(d[i + 3], d[i + 4], d[i + 5]); for (const D of this.dents) FN[D.type](D, _v, _n); _v.applyMatrix4(p.back); _n.applyMatrix3(nm).normalize(); P.setXYZ(k, _v.x, _v.y, _v.z); N.setXYZ(k, _n.x, _n.y, _n.z); }
      P.needsUpdate = N.needsUpdate = true; p.geo.computeBoundingSphere(); p.geo.boundingBox = null;
    }
    this.sys.world?.touch?.(this.node); return this;
  }
  wear(mesh, geo) { if (mesh.hsRec) this.sys.world?.batches?.forget?.(mesh.hsRec); mesh.userData.batched = false; mesh.geometry = geo; }
  /** Points of the thing as it is now (metres, its frame), at most `max`. */
  points(max = 1500, bent = true) {
    let n = 0; for (const { soup: { d, w } } of this.parts) n += d.length / w; const step = Math.max(1, Math.ceil(n / max)), out = [];
    for (const { soup: { d, w } } of this.parts) for (let i = 0; i < d.length; i += w * step) { _v.set(d[i], d[i + 1], d[i + 2]); if (bent) { _n.set(0, 1, 0); for (const D of this.dents) FN[D.type](D, _v, _n); } out.push(_v.x, _v.y, _v.z); }
    return Float32Array.from(out);
  }
  /** The soups with all dents baked in, for cuts and skins. */
  soups() { return this.parts.map((p) => { const d = p.soup.d.slice(), w = p.soup.w; for (let i = 0; i < d.length; i += w) { _v.set(d[i], d[i + 1], d[i + 2]); _n.set(d[i + 3], d[i + 4], d[i + 5]); for (const D of this.dents) FN[D.type](D, _v, _n); d[i] = _v.x; d[i + 1] = _v.y; d[i + 2] = _v.z; d[i + 3] = _n.x; d[i + 4] = _n.y; d[i + 5] = _n.z; } return { keys: p.soup.keys, w, d, part: p }; }); }
  /** Cuts a piece off for good: what lies where fn < 0. -> loops of the cut per part, null when nothing was cut. */
  cut(fn) { const loops = []; let any = false; for (const D of this.dents.splice(0)) this.bake(D); for (const p of this.parts) { const x = divide(p.soup, fn); if (!x.gone.d.length) continue; any = true; p.soup = x.keep; if (p.geo) { p.geo.dispose(); p.geo = null; } loops.push(...x.loops); } return any ? loops : null; }
  /** Everything as it was made. */
  dispose() { for (const p of this.parts) { if (p.geo) { this.wear(p.mesh, p.old); p.geo.dispose(); p.geo = null; } } this.dents.length = 0; this.sys.world?.touch?.(this.node); }
}
const _m3 = new THREE.Matrix3();

/** Depth (m) of a flattened cap of a body with the mean radius R when the volume V (m3) is pressed in: V = pi d^2 (3R - d) / 3. */
export function capDepth(V, R) { let lo = 0, hi = R; for (let i = 0; i < 24; i++) { const d = (lo + hi) / 2; if ((Math.PI * d * d * (3 * R - d)) / 3 < V) lo = d; else hi = d; } return (lo + hi) / 2; }
