// The geometry behind cook/tools/clash.mjs: triangles of one thing in the world (Blender axes, metres), a tree over them, and the questions one can ask it.
// No dependencies. Normals: the outer side of a triangle is where its corners run counter-clockwise, as in the room files.

const LEAF = 6, STACK = new Int32Array(4096), PAIRS = new Int32Array(1 << 18);
/** Not quite along the axes: a ray that runs exactly in the plane of a board or along an edge counts wrong. */
const WAYS = [[1, 0.0173, 0.0291], [-1, 0.0231, -0.0137], [0.0197, 1, 0.0113], [-0.0149, -1, 0.0271], [0.0211, -0.0127, 1], [0.0119, 0.0233, -1]].map((v) => { const l = Math.hypot(...v); return v.map((x) => x / l); });

export class Soup {
  /** P: nine numbers per triangle, M: one small number per triangle (its material). Both are put into the order of the tree. */
  constructor(P, M) {
    const n = (this.n = P.length / 9); this.lo = [Infinity, Infinity, Infinity]; this.hi = [-Infinity, -Infinity, -Infinity]; this.P = P; this.M = M; this.box = null;
    for (let i = 0; i < P.length; i++) { const a = i % 3, v = P[i]; if (v < this.lo[a]) this.lo[a] = v; if (v > this.hi[a]) this.hi[a] = v; } this.n = n;
  }
  /** The tree is made when somebody asks for the first time. */
  tree() {
    if (this.box) return this; const { P, M, n } = this, cap = Math.max(1, Math.ceil((n * 2) / 3) + 2), box = new Float32Array(cap * 6), kid = new Int32Array(cap), num = new Int32Array(cap), ord = new Uint32Array(n), C = new Float32Array(n * 3); let used = 1;
    for (let i = 0; i < n; i++) { ord[i] = i; const o = i * 9; for (let a = 0; a < 3; a++) C[i * 3 + a] = P[o + a] + P[o + 3 + a] + P[o + 6 + a]; }
    const todo = [[0, 0, n]];
    while (todo.length) {
      const [k, from, to] = todo.pop(), o = k * 6; let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity, cx0 = Infinity, cy0 = Infinity, cz0 = Infinity, cx1 = -Infinity, cy1 = -Infinity, cz1 = -Infinity;
      for (let i = from; i < to; i++) {
        const t = ord[i], q = t * 9; for (let c = q; c < q + 9; c += 3) { const x = P[c], y = P[c + 1], z = P[c + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
        const x = C[t * 3], y = C[t * 3 + 1], z = C[t * 3 + 2]; if (x < cx0) cx0 = x; if (x > cx1) cx1 = x; if (y < cy0) cy0 = y; if (y > cy1) cy1 = y; if (z < cz0) cz0 = z; if (z > cz1) cz1 = z;
      }
      box[o] = x0; box[o + 1] = y0; box[o + 2] = z0; box[o + 3] = x1; box[o + 4] = y1; box[o + 5] = z1; const m = to - from; if (m <= LEAF) { kid[k] = from; num[k] = m; continue; }
      const dx = cx1 - cx0, dy = cy1 - cy0, dz = cz1 - cz0, a = dx >= dy && dx >= dz ? 0 : dy >= dz ? 1 : 2, mid = (from + to) >> 1; let l = from, r = to - 1;
      while (l < r) { const v = C[ord[(l + r) >> 1] * 3 + a]; let i = l, j = r; while (i <= j) { while (C[ord[i] * 3 + a] < v) i++; while (C[ord[j] * 3 + a] > v) j--; if (i <= j) { const s = ord[i]; ord[i++] = ord[j]; ord[j--] = s; } } if (mid <= j) r = j; else if (mid >= i) l = i; else break; }
      const c = used; used += 2; kid[k] = c; num[k] = 0; todo.push([c, from, mid], [c + 1, mid, to]);
    }
    const Q = new Float32Array(P.length), N = M ? new Uint8Array(n) : null; for (let i = 0; i < n; i++) { const s = ord[i] * 9, d = i * 9; for (let c = 0; c < 9; c++) Q[d + c] = P[s + c]; if (N) N[i] = M[ord[i]]; }
    this.P = Q; this.M = N; this.box = box.length > used * 6 ? box.slice(0, used * 6) : box; this.kid = kid.slice(0, used); this.num = num.slice(0, used); return this;
  }
  normal(i, out = [0, 0, 0]) { const { P } = this, o = i * 9, ax = P[o + 3] - P[o], ay = P[o + 4] - P[o + 1], az = P[o + 5] - P[o + 2], bx = P[o + 6] - P[o], by = P[o + 7] - P[o + 1], bz = P[o + 8] - P[o + 2]; let x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx; const l = Math.hypot(x, y, z) || 1; out[0] = x / l; out[1] = y / l; out[2] = z / l; return out; }

  /** Goes along a ray. see(t, i, side): side > 0 when the ray leaves the solid there. Give a number back to go no farther than that. */
  ray(x, y, z, dx, dy, dz, max, see) {
    this.tree(); const { P, box, kid, num } = this, ix = 1 / dx, iy = 1 / dy, iz = 1 / dz; let top = 0; STACK[top++] = 0;
    while (top) {
      const k = STACK[--top], o = k * 6; let a = (box[o] - x) * ix, b = (box[o + 3] - x) * ix, t0 = Math.min(a, b), t1 = Math.max(a, b); a = (box[o + 1] - y) * iy; b = (box[o + 4] - y) * iy; t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b)); a = (box[o + 2] - z) * iz; b = (box[o + 5] - z) * iz; t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b));
      if (t1 < Math.max(t0, 0) - 1e-7 || t0 > max) continue; if (!num[k]) { STACK[top++] = kid[k]; STACK[top++] = kid[k] + 1; continue; }
      for (let i = kid[k], e = i + num[k]; i < e; i++) {
        const q = i * 9, e1x = P[q + 3] - P[q], e1y = P[q + 4] - P[q + 1], e1z = P[q + 5] - P[q + 2], e2x = P[q + 6] - P[q], e2y = P[q + 7] - P[q + 1], e2z = P[q + 8] - P[q + 2], hx = dy * e2z - dz * e2y, hy = dz * e2x - dx * e2z, hz = dx * e2y - dy * e2x, det = e1x * hx + e1y * hy + e1z * hz; if (det === 0 || Math.abs(det) < 1e-14) continue;
        const f = 1 / det, sx = x - P[q], sy = y - P[q + 1], sz = z - P[q + 2], u = f * (sx * hx + sy * hy + sz * hz); if (u < 0 || u > 1) continue; const gx = sy * e1z - sz * e1y, gy = sz * e1x - sx * e1z, gz = sx * e1y - sy * e1x, v = f * (dx * gx + dy * gy + dz * gz); if (v < 0 || u + v > 1) continue;
        const t = f * (e2x * gx + e2y * gy + e2z * gz); if (t < 0 || t > max) continue; const m = see(t, i, -det); if (m !== undefined) max = m;
      }
    }
  }
  /** The first thing a ray meets: {t, i, side} or null. */
  first(x, y, z, d, max = 1e9) { let hit = null; this.ray(x, y, z, d[0], d[1], d[2], max, (t, i, side) => { hit = { t, i, side }; return t; }); return hit; }
  /** Straight down: the first surface that looks up and is not steep. {t, i} or null. */
  drop(x, y, z, max) { let hit = null; const n = [0, 0, 0]; this.ray(x, y, z, 0.00011, 0.00007, -1, max, (t, i, side) => { if (side >= 0 || this.normal(i, n)[2] < 0.25) return undefined; hit = { t, i }; return t; }); return hit; }
  /** Is this place within the material? Solids by counting what a ray enters and leaves, so that solids stuck into each other count as one. Four of six ways must agree: furniture has no bottom, a sheet of paper has no inside. */
  holds(p) { let yes = 0, no = 0; for (const d of WAYS) { let sum = 0; this.ray(p[0], p[1], p[2], d[0], d[1], d[2], 1e9, (t, i, side) => { sum += side > 0 ? 1 : -1; }); if (sum > 0) yes++; else no++; if (yes >= 4) return true; if (no >= 3) return false; } return false; }
  /** The same where a thin sheet may lie over the surface (glaze on a bowl, the print of a carton): two skins closer than 0.6 mm are one. For places in front of the nearest surface. */
  inside(p) {
    let yes = 0, no = 0; for (const d of WAYS) { const l = []; this.ray(p[0], p[1], p[2], d[0], d[1], d[2], 1e9, (t, i, side) => { l.push(side > 0 ? t : -t - 1e-9); }); let sum = 0; for (const s of [1, -1]) { let last = -1; for (const t of l.filter((v) => v * s > 0).map(Math.abs).sort((a, b) => a - b)) { if (t - last > 0.0006) { sum += s; last = t; } } } if (sum > 0) yes++; else no++; if (yes >= 4) return true; if (no >= 3) return false; } return false;
  }
  /** The same for walls and floors, which are only sheets that look into the room: behind the nearest one, or enclosed by the backs of all around. */
  behind(p, near) { if (near && near.dot < -0.5 * near.d) return true; let back = 0, front = 0; for (const d of WAYS) { const h = this.first(p[0], p[1], p[2], d, 5); if (h && h.side > 0) back++; else front++; if (front >= 3) return false; } return back >= 4; }
  /** The nearest point of the surface: {d, x, y, z, i, dot: how far p is in front of that triangle} or null when it is farther away than max. */
  closest(p, max = 1e9) {
    this.tree(); const { P, box, kid, num } = this, [x, y, z] = p; let best = max * max, out = null, top = 0; STACK[top++] = 0; const q = [0, 0, 0], nn = [0, 0, 0];
    const far = (k) => { const o = k * 6, dx = Math.max(box[o] - x, 0, x - box[o + 3]), dy = Math.max(box[o + 1] - y, 0, y - box[o + 4]), dz = Math.max(box[o + 2] - z, 0, z - box[o + 5]); return dx * dx + dy * dy + dz * dz; };
    while (top) {
      const k = STACK[--top]; if (far(k) > best + 1e-12) continue; if (!num[k]) { const a = kid[k], da = far(a), db = far(a + 1); if (da < db) { STACK[top++] = a + 1; STACK[top++] = a; } else { STACK[top++] = a; STACK[top++] = a + 1; } continue; }
      for (let i = kid[k], e = i + num[k]; i < e; i++) { const d = onTriangle(P, i * 9, x, y, z, q); if (d > best + 1e-12) continue; this.normal(i, nn); const dot = (x - q[0]) * nn[0] + (y - q[1]) * nn[1] + (z - q[2]) * nn[2]; if (!out || d < best - 1e-12 || Math.abs(dot) > Math.abs(out.dot)) out = { d: 0, x: q[0], y: q[1], z: q[2], i, dot }; if (d < best) best = d; }
    }
    if (out) out.d = Math.hypot(x - out.x, y - out.y, z - out.z); return out;
  }
  /** Triangles that reach into a box. */
  within(lo, hi, see) {
    this.tree(); const { P, box, kid, num } = this; let top = 0; STACK[top++] = 0;
    while (top) { const k = STACK[--top], o = k * 6; if (box[o] > hi[0] || box[o + 1] > hi[1] || box[o + 2] > hi[2] || box[o + 3] < lo[0] || box[o + 4] < lo[1] || box[o + 5] < lo[2]) continue; if (!num[k]) { STACK[top++] = kid[k]; STACK[top++] = kid[k] + 1; continue; } for (let i = kid[k], e = i + num[k]; i < e; i++) { const q = i * 9; let ok = true; for (let a = 0; a < 3 && ok; a++) { const u = P[q + a], v = P[q + 3 + a], w = P[q + 6 + a]; if ((u > hi[a] && v > hi[a] && w > hi[a]) || (u < lo[a] && v < lo[a] && w < lo[a])) ok = false; } if (ok) see(i); } }
  }
}

/** Nearest point of a triangle, squared distance (Ericson, Real-Time Collision Detection 5.1.5). */
function onTriangle(P, o, x, y, z, q) {
  const ax = P[o], ay = P[o + 1], az = P[o + 2], abx = P[o + 3] - ax, aby = P[o + 4] - ay, abz = P[o + 5] - az, acx = P[o + 6] - ax, acy = P[o + 7] - ay, acz = P[o + 8] - az, apx = x - ax, apy = y - ay, apz = z - az, d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz; let u = 0, v = 0;
  if (d1 > 0 || d2 > 0) {
    const bpx = apx - abx, bpy = apy - aby, bpz = apz - abz, d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz;
    if (d3 >= 0 && d4 <= d3) u = 1; else {
      const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) u = d1 / (d1 - d3 || 1); else {
        const cpx = apx - acx, cpy = apy - acy, cpz = apz - acz, d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz;
        if (d6 >= 0 && d5 <= d6) v = 1; else { const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) v = d2 / (d2 - d6 || 1); else { const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { v = (d4 - d3) / (d4 - d3 + (d5 - d6) || 1); u = 1 - v; } else { const s = 1 / (va + vb + vc || 1); u = vb * s; v = vc * s; } } }
      }
    }
  }
  q[0] = ax + abx * u + acx * v; q[1] = ay + aby * u + acy * v; q[2] = az + abz * u + acz * v; return (x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2;
}

const apart = (A, i, B, j, e) => { for (let a = 0; a < 3; a++) { const u = A[i + a], v = A[i + 3 + a], w = A[i + 6 + a], x = B[j + a], y = B[j + 3 + a], z = B[j + 6 + a]; if (Math.min(u, v, w) > Math.max(x, y, z) + e || Math.max(u, v, w) < Math.min(x, y, z) - e) return true; } return false; };
/** All pairs of triangles nearer than e by their boxes. see(i, j): true ends it. */
function pairs(A, B, e, see) {
  A.tree(); B.tree(); const a = A.box, b = B.box, PA = A.P, PB = B.P; let top = 0; PAIRS[top++] = 0; PAIRS[top++] = 0;
  while (top) {
    const l = PAIRS[--top], k = PAIRS[--top], o = k * 6, q = l * 6; if (a[o] > b[q + 3] + e || a[o + 1] > b[q + 4] + e || a[o + 2] > b[q + 5] + e || a[o + 3] < b[q] - e || a[o + 4] < b[q + 1] - e || a[o + 5] < b[q + 2] - e) continue;
    const na = A.num[k], nb = B.num[l];
    if (na && nb) { for (let i = A.kid[k], ie = i + na; i < ie; i++) for (let j = B.kid[l], je = j + nb; j < je; j++) if (!apart(PA, i * 9, PB, j * 9, e) && see(i, j)) return; continue; }
    const wide = (x, p) => x[p + 3] - x[p] + x[p + 4] - x[p + 1] + x[p + 5] - x[p + 2], open = nb || (!na && wide(a, o) >= wide(b, q)); if (top > PAIRS.length - 8) return;
    if (open) { PAIRS[top++] = A.kid[k]; PAIRS[top++] = l; PAIRS[top++] = A.kid[k] + 1; PAIRS[top++] = l; } else { PAIRS[top++] = k; PAIRS[top++] = B.kid[l]; PAIRS[top++] = k; PAIRS[top++] = B.kid[l] + 1; }
  }
}
/** Where an edge goes through a triangle. */
function pierce(E, e, f, T, t, out) {
  const px = E[e], py = E[e + 1], pz = E[e + 2], dx = E[f] - px, dy = E[f + 1] - py, dz = E[f + 2] - pz, e1x = T[t + 3] - T[t], e1y = T[t + 4] - T[t + 1], e1z = T[t + 5] - T[t + 2], e2x = T[t + 6] - T[t], e2y = T[t + 7] - T[t + 1], e2z = T[t + 8] - T[t + 2], hx = dy * e2z - dz * e2y, hy = dz * e2x - dx * e2z, hz = dx * e2y - dy * e2x, det = e1x * hx + e1y * hy + e1z * hz; if (Math.abs(det) < 1e-16) return false;
  const g = 1 / det, sx = px - T[t], sy = py - T[t + 1], sz = pz - T[t + 2], u = g * (sx * hx + sy * hy + sz * hz); if (u < 0 || u > 1) return false; const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, v = g * (dx * qx + dy * qy + dz * qz); if (v < 0 || u + v > 1) return false; const s = g * (e2x * qx + e2y * qy + e2z * qz); if (s < 0 || s > 1) return false;
  out.push(px + dx * s, py + dy * s, pz + dz * s); return true;
}
/** Where two surfaces go through each other: {n, a: Map(triangle of A -> points), b: Map, points} or null. */
export function crossing(A, B, most = 6000) {
  const a = new Map(), b = new Map(), all = []; let n = 0;
  pairs(A, B, 0, (i, j) => { const p = [], I = i * 9, J = j * 9; for (const [e, f] of [[0, 3], [3, 6], [6, 0]]) { pierce(A.P, I + e, I + f, B.P, J, p); pierce(B.P, J + e, J + f, A.P, I, p); } if (!p.length) return false; for (const [m, k] of [[a, i], [b, j]]) { let l = m.get(k); if (!l) m.set(k, (l = [])); if (l.length < 120) l.push(...p); } if (all.length < 9000) all.push(...p); return ++n >= most; });
  return n ? { n, a, b, points: all } : null;
}
/** Nearest points of two edges: from corner i to k of P, from corner j to l of Q. Squared distance, the two points in out. */
function near2(P, i, k, Q, j, l, out) {
  const ax = P[i], ay = P[i + 1], az = P[i + 2], ux = P[k] - ax, uy = P[k + 1] - ay, uz = P[k + 2] - az, bx = Q[j], by = Q[j + 1], bz = Q[j + 2], vx = Q[l] - bx, vy = Q[l + 1] - by, vz = Q[l + 2] - bz, rx = ax - bx, ry = ay - by, rz = az - bz, a = ux * ux + uy * uy + uz * uz, e = vx * vx + vy * vy + vz * vz, f = vx * rx + vy * ry + vz * rz; let s = 0, t = 0;
  if (a <= 1e-14 && e <= 1e-14) { /* two points */ } else if (a <= 1e-14) t = clamp(f / e); else {
    const c = ux * rx + uy * ry + uz * rz; if (e <= 1e-14) s = clamp(-c / a); else { const b = ux * vx + uy * vy + uz * vz, den = a * e - b * b; s = den > 1e-14 ? clamp((b * f - c * e) / den) : 0; t = (b * s + f) / e; if (t < 0) { t = 0; s = clamp(-c / a); } else if (t > 1) { t = 1; s = clamp((b - c) / a); } }
  }
  out[0] = ax + ux * s; out[1] = ay + uy * s; out[2] = az + uz * s; out[3] = bx + vx * t; out[4] = by + vy * t; out[5] = bz + vz * t; return (out[0] - out[3]) ** 2 + (out[1] - out[4]) ** 2 + (out[2] - out[5]) ** 2;
}
const clamp = (v) => (v < 0 ? 0 : v > 1 ? 1 : v), ROUND = [0, 3, 6, 0];
/** Does B carry A at this contact: is there, a hair beside it, an underside of A just above an upper side of B? (the lower edge of a mug that touches a wall is no support). Pressed into it by up to 5 cm counts. */
function carries(A, B, i, j, p, e) {
  const dir = (S, k) => { const P = S.P, o = k * 9, x = (P[o] + P[o + 3] + P[o + 6]) / 3 - p[0], y = (P[o + 1] + P[o + 4] + P[o + 7]) / 3 - p[1], l = Math.hypot(x, y) || 1; return [x / l, y / l]; }, a = dir(A, i), b = dir(B, j), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], n = [0, 0, 0];
  for (const w of [0.001, 0.0003, 0.004]) for (const d of [m, a, b]) {
    const x = p[0] + d[0] * w, y = p[1] + d[1] * w, h = B.drop(x, y, p[2] + e + 0.002, 2 * e + 0.004); if (!h) continue; const z = p[2] + e + 0.002 - h.t; let under = false;
    A.ray(x, y, z - 0.05, 0.00011, 0.00007, 1, 0.052 + e, (t, k, side) => { if (side >= 0 || A.normal(k, n)[2] > -0.25) return undefined; under = true; return 0; }); if (under) return true;
  }
  return false;
}
/** Do A and B come nearer to each other than e? {d, p: the place on A, q: on B, up: 1 when B holds A from below, -1 from above, 0 at the side, i, j}. The one from below is looked for first. any: the first place that is near enough will do. */
export function touching(A, B, e, any = false) {
  let best = null; const e2 = e * e, q = [0, 0, 0], six = [0, 0, 0, 0, 0, 0], na = [0, 0, 0], nb = [0, 0, 0], pa = [0, 0, 0], pb = [0, 0, 0]; let tries = 0, asked = 0;
  pairs(A, B, e, (i, j) => {
    const I = i * 9, J = j * 9, P = A.P, Q = B.P; let d = Infinity; if (++tries > 60000) return true;
    for (let c = 0; c < 9; c += 3) { let v = onTriangle(Q, J, P[I + c], P[I + c + 1], P[I + c + 2], q); if (v < d) { d = v; pa[0] = P[I + c]; pa[1] = P[I + c + 1]; pa[2] = P[I + c + 2]; pb[0] = q[0]; pb[1] = q[1]; pb[2] = q[2]; } v = onTriangle(P, I, Q[J + c], Q[J + c + 1], Q[J + c + 2], q); if (v < d) { d = v; pa[0] = q[0]; pa[1] = q[1]; pa[2] = q[2]; pb[0] = Q[J + c]; pb[1] = Q[J + c + 1]; pb[2] = Q[J + c + 2]; } }
    if (d > 1e-12 && !(any && d <= e2)) for (let a = 0; a < 3; a++) for (let c = 0; c < 3; c++) { const v = near2(P, I + ROUND[a], I + ROUND[a + 1], Q, J + ROUND[c], J + ROUND[c + 1], six); if (v < d) { d = v; pa[0] = six[0]; pa[1] = six[1]; pa[2] = six[2]; pb[0] = six[3]; pb[1] = six[4]; pb[2] = six[5]; } }
    if (d > e2) return false; if (any) { best = { d: Math.sqrt(d), p: [...pa], q: [...pb], up: 0, i, j }; return true; }
    A.normal(i, na); B.normal(j, nb); const flat = Math.abs(nb[2]) > Math.abs(na[2]) ? nb[2] : -na[2], up = flat > 0.35 ? (asked < 80 && (asked < 24 || tries % 17 === 0) && ++asked && carries(A, B, i, j, pa, e) ? 1 : 0) : flat < -0.35 ? -1 : 0;
    if (!best || up > best.up || (up === best.up && d < best.d ** 2)) best = { d: Math.sqrt(d), p: [...pa], q: [...pb], up, i, j }; return best.up === 1;
  });
  return best;
}
/** Places where A is nearer to B than e, at most `most` of them. */
export function contacts(A, B, e, most = 400) {
  const out = [], q = [0, 0, 0], e2 = e * e; let tries = 0;
  pairs(A, B, e, (i, j) => { const I = i * 9, J = j * 9, P = A.P, Q = B.P; for (let c = 0; c < 9; c += 3) { if (onTriangle(Q, J, P[I + c], P[I + c + 1], P[I + c + 2], q) <= e2) out.push([q[0], q[1], q[2]]); if (onTriangle(P, I, Q[J + c], Q[J + c + 1], Q[J + c + 2], q) <= e2) out.push([q[0], q[1], q[2]]); } return out.length >= most || ++tries > 60000; });
  return out;
}
export { WAYS };
