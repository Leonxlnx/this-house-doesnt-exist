// Voronoi fracture of render meshes into closed shards. Written as a generator so it can run in small slices while a glass is in the air.
import * as THREE from 'three';

const S = 8;                                                 // numbers per vertex: position 3, normal 3, uv 2

/** Small deterministic random generator. */
export function rng(seed) { let a = (seed * 2654435761) >>> 0 || 1; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** Mesh list to flat triangle vertices in the frame `inv`. */
function gather(meshes, inv) {
  const m = new THREE.Matrix4(), nm = new THREE.Matrix3(), v = new THREE.Vector3(), out = [];
  for (const mesh of meshes) {
    const g = mesh.geometry, P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, ix = g.index, n = ix ? ix.count : P.count; m.multiplyMatrices(inv, mesh.matrixWorld); nm.getNormalMatrix(m);
    const t = new Array(n * S), flip = m.determinant() < 0; let k = 0;
    for (let i = 0; i < n; i++) {
      const j = flip ? i - (i % 3) + (2 - (i % 3)) : i, a = ix ? ix.getX(j) : j;
      v.fromBufferAttribute(P, a).applyMatrix4(m); t[k++] = v.x; t[k++] = v.y; t[k++] = v.z;
      if (N) v.fromBufferAttribute(N, a).applyMatrix3(nm).normalize(); else v.set(0, 1, 0); t[k++] = v.x; t[k++] = v.y; t[k++] = v.z;
      t[k++] = U ? U.getX(a) : 0; t[k++] = U ? U.getY(a) : 0;
    }
    out.push({ tris: t, material: mesh.material, name: mesh.name });
  }
  return out;
}

const D = [0, 0, 0];
const less = (t, a, b) => t[a] !== t[b] ? t[a] < t[b] : t[a + 1] !== t[b + 1] ? t[a + 1] < t[b + 1] : t[a + 2] < t[b + 2];

/** Keeps the part of the triangles with n.p <= d and closes the cut. */
function clip(t, n, d) {
  const out = [], seg = []; let any = false;
  for (let i = 0; i < t.length; i += 3 * S) {
    let inside = 0; for (let k = 0; k < 3; k++) { const a = i + k * S; D[k] = t[a] * n.x + t[a + 1] * n.y + t[a + 2] * n.z - d; if (D[k] <= 0) inside++; }
    if (inside === 3) { for (let k = 0; k < 3 * S; k++) out.push(t[i + k]); continue; }
    if (inside === 0) continue; any = true;
    const poly = []; let enter = null, exit = null;
    for (let k = 0; k < 3; k++) {
      const l = (k + 1) % 3, a = i + k * S, b = i + l * S; if (D[k] <= 0) poly.push(t.slice(a, a + S));
      if (D[k] <= 0 !== D[l] <= 0) {                                       // same order of end points for both neighbours: the cut points match exactly
        const sw = less(t, b, a), p = sw ? b : a, q = sw ? a : b, dp = sw ? D[l] : D[k], dq = sw ? D[k] : D[l], f = dp / (dp - dq), v = new Array(S); for (let c = 0; c < S; c++) v[c] = t[p + c] + (t[q + c] - t[p + c]) * f;
        poly.push(v); if (D[k] <= 0) exit = v; else enter = v;
      }
    }
    for (let k = 1; k + 1 < poly.length; k++) out.push(...poly[0], ...poly[k], ...poly[k + 1]);
    if (enter && exit) seg.push([enter, exit]);
  }
  if (any && seg.length > 2) cap(seg, n, out);
  return out;
}

/** Joins cut segments to loops and fills them. */
function cap(seg, n, out) {
  const key = (v) => `${v[0]},${v[1]},${v[2]}`, from = new Map(); for (const s of seg) { const k = key(s[0]); if (k !== key(s[1])) (from.get(k) ?? from.set(k, []).get(k)).push(s); }
  const u = Math.abs(n.x) > 0.7 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0), w = new THREE.Vector3().crossVectors(n, u).normalize(); u.crossVectors(w, n).normalize();
  const loops = [];
  for (const [k0, list] of from) while (list.length) {
    const loop = []; let s = list.pop(), guard = 0; while (s && guard++ < 5000) { loop.push(s[0]); const k = key(s[1]); if (k === k0) { s = null; break; } const nx = from.get(k); if (!nx?.length) { loop.length = 0; break; } s = nx.pop(); }
    if (loop.length > 2) { const pts = loop.map((v) => new THREE.Vector2(v[0] * u.x + v[1] * u.y + v[2] * u.z, v[0] * w.x + v[1] * w.y + v[2] * w.z)); loops.push({ v: loop, pts, area: THREE.ShapeUtils.area(pts) }); }
  }
  if (!loops.length) return;
  const big = loops.reduce((a, b) => (Math.abs(b.area) > Math.abs(a.area) ? b : a)), sign = Math.sign(big.area) || 1, outer = loops.filter((l) => l.area * sign > 0), holes = loops.filter((l) => l.area * sign < 0);
  for (const o of outer) o.holes = [];
  for (const h of holes) { let best = null; for (const o of outer) if (Math.abs(o.area) > Math.abs(h.area) && inside(h.pts[0], o.pts) && (!best || Math.abs(o.area) < Math.abs(best.area))) best = o; best?.holes.push(h); }
  for (const o of outer) {
    let faces; try { faces = THREE.ShapeUtils.triangulateShape(o.pts.slice(), o.holes.map((h) => h.pts.slice())); } catch { continue; }
    const v = [o.v, ...o.holes.map((h) => h.v)].flat(), p = [o.pts, ...o.holes.map((h) => h.pts)].flat();
    for (const f of faces) {
      if (f.some((i) => !v[i])) continue;
      const a = v[f[0]], b = v[f[1]], c = v[f[2]], cx = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), cy = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), cz = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
      const order = cx * n.x + cy * n.y + cz * n.z >= 0 ? f : [f[0], f[2], f[1]]; for (const i of order) out.push(v[i][0], v[i][1], v[i][2], n.x, n.y, n.z, p[i].x, p[i].y);
    }
  }
}
function inside(p, poly) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if (a.y > p.y !== b.y > p.y && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) c = !c; } return c; }

/**
 * Splits meshes into about `cells` closed pieces. A generator: it yields after every piece, the final return value is the list
 * [{ parts: [{geometry, material}], center: Vector3, volume, points: Float32Array }] in the frame `inv`; geometries and points are relative to `center`.
 * `focus` (Vector3, optional) = where it was hit: pieces are smaller there.
 */
export function* fracture(meshes, inv, { cells = 12, seed = 1, focus = null } = {}) {
  const src = gather(meshes, inv), rand = rng(seed), all = src.flatMap((s) => (s.tris.length ? [s] : [])); if (!all.length) return [];
  yield;
  // seeds on the surface, chosen by area so that thin walls split evenly; a part of them close to the hit
  const pts = [], main = all.reduce((a, b) => (b.tris.length > a.tris.length ? b : a)).tris, nt = main.length / (3 * S), cum = new Float64Array(nt); let sum = 0;
  for (let i = 0; i < nt; i++) { const o = i * 3 * S, ax = main[o + S] - main[o], ay = main[o + S + 1] - main[o + 1], az = main[o + S + 2] - main[o + 2], bx = main[o + 2 * S] - main[o], by = main[o + 2 * S + 1] - main[o + 1], bz = main[o + 2 * S + 2] - main[o + 2]; sum += Math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx); cum[i] = sum; }
  const pick = () => { const r = rand() * sum; let lo = 0, hi = nt - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (cum[m] < r) lo = m + 1; else hi = m; } let a = rand(), b = rand(); if (a + b > 1) { a = 1 - a; b = 1 - b; } const o = lo * 3 * S, f = (k) => main[o + k] + (main[o + S + k] - main[o + k]) * a + (main[o + 2 * S + k] - main[o + k]) * b; return new THREE.Vector3(f(0), f(1), f(2)); };
  const hot = focus ?? pick(); let size = 0; for (let i = 0; i < 12; i++) size = Math.max(size, pick().distanceTo(hot));
  for (let i = 0; i < cells; i++) { let best = null, score = -1; for (let k = 0; k < 5; k++) { const p = pick(); let d = Infinity; for (const q of pts) d = Math.min(d, p.distanceTo(q)); if (!pts.length) d = 1; const s = d / (0.35 + p.distanceTo(hot) / (size || 1)); if (s > score) { score = s; best = p; } } pts.push(best); }
  const out = [], n = new THREE.Vector3();
  for (let i = 0; i < pts.length; i++) {
    const near = pts.map((p, j) => [p.distanceTo(pts[i]), j]).filter(([, j]) => j !== i).sort((a, b) => a[0] - b[0]), piece = [];
    for (const s of all) { let t = s.tris; for (const [dist, j] of near) { if (!t.length || dist < 1e-6) continue; n.copy(pts[j]).sub(pts[i]).multiplyScalar(1 / dist); t = clip(t, n, n.dot(pts[i]) + dist / 2); } if (t.length >= 4 * 3 * S) piece.push({ t, material: s.material, name: s.name }); }
    if (piece.length) out.push(finish(piece));
    yield;
  }
  return out;
}

function finish(piece) {
  let vol = 0, cx = 0, cy = 0, cz = 0, n = 0; const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const { t } of piece) for (let i = 0; i < t.length; i += 3 * S) {
    const a = i, b = i + S, c = i + 2 * S, v = (t[a] * (t[b + 1] * t[c + 2] - t[b + 2] * t[c + 1]) - t[a + 1] * (t[b] * t[c + 2] - t[b + 2] * t[c]) + t[a + 2] * (t[b] * t[c + 1] - t[b + 1] * t[c])) / 6;
    vol += v; cx += (v * (t[a] + t[b] + t[c])) / 4; cy += (v * (t[a + 1] + t[b + 1] + t[c + 1])) / 4; cz += (v * (t[a + 2] + t[b + 2] + t[c + 2])) / 4;
    for (const o of [a, b, c]) { n++; for (let k = 0; k < 3; k++) { min[k] = Math.min(min[k], t[o + k]); max[k] = Math.max(max[k], t[o + k]); } }
  }
  const box = (max[0] - min[0]) * (max[1] - min[1]) * (max[2] - min[2]), ok = vol > 1e-3 * box && vol < box, mid = (k) => (min[k] + max[k]) / 2;
  const center = ok ? new THREE.Vector3(cx / vol, cy / vol, cz / vol) : new THREE.Vector3(mid(0), mid(1), mid(2)), points = new Float32Array(n * 3); let p = 0;
  for (let k = 0; k < 3; k++) center.setComponent(k, Math.min(max[k], Math.max(min[k], center.getComponent(k))));
  const parts = piece.map(({ t, material, name }) => {
    const c = t.length / S, P = new Float32Array(c * 3), N = new Float32Array(c * 3), U = new Float32Array(c * 2);
    for (let i = 0; i < c; i++) { const o = i * S; P[i * 3] = points[p++] = t[o] - center.x; P[i * 3 + 1] = points[p++] = t[o + 1] - center.y; P[i * 3 + 2] = points[p++] = t[o + 2] - center.z; N[i * 3] = t[o + 3]; N[i * 3 + 1] = t[o + 4]; N[i * 3 + 2] = t[o + 5]; U[i * 2] = t[o + 6]; U[i * 2 + 1] = t[o + 7]; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.computeBoundingSphere();
    return { geometry: g, material, name };
  });
  return { parts, center, volume: ok ? vol : box * 0.2, points };
}

/** Runs a generator for at most `ms` milliseconds. Returns {done, value}. */
export function runFor(gen, ms) { const end = performance.now() + ms; let r; do r = gen.next(); while (!r.done && performance.now() < end); return r; }
