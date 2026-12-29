// Small position-based cloth solver (XPBD, many small steps) for the packs bedroom and closet. SI units. Run by node, results go to blender/assets/bedroom/_data/<name>.f32 + .json,
// read by bed_common.simdata(). World.add() takes quads; rest lengths come from flat pattern coordinates, so pieces that share seam vertices sew themselves together.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
export const DATA = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '_data');
export const rng = (s) => { let a = (s * 2654435761) >>> 0 || 1; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
/** Smooth noise in 3D, about -1 .. 1, wavelength about 1 / f. */
export function noise3(x, y, z, seed = 0) {
  const h = (i, j, k) => { let n = Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(k, 1274126177) + Math.imul(seed + 7, 1103515245) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 2147483648 - 1; };
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), s = (t) => t * t * (3 - 2 * t), a = s(x - i), b = s(y - j), c = s(z - k), l = (p, q, t) => p + (q - p) * t; let r = [];
  for (const K of [0, 1]) r.push(l(l(h(i, j, k + K), h(i + 1, j, k + K), a), l(h(i, j + 1, k + K), h(i + 1, j + 1, k + K), a), b)); return l(r[0], r[1], c);
}
/** Lattice of m rows and n columns of quads. ids(j, i) -> vertex number. */
export const quads = (m, n, id, flip = false) => { const F = []; for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const q = [id(j, i), id(j, i + 1), id(j + 1, i + 1), id(j + 1, i)]; F.push(flip ? q.reverse() : q); } return F; };

// ---------------------------------------------------------------- colliders: push(x, k, gap) moves vertex k out, returns the depth and leaves the normal in .n
export class RBox { // rounded box, optionally turned about z
  constructor(lo, hi, r, mu = 0.5) { this.c = lo.map((a, i) => (a + hi[i]) / 2); this.h = lo.map((a, i) => (hi[i] - a) / 2 - r); this.r = r; this.mu = mu; this.n = [0, 0, 0]; this.v = [0, 0, 0]; }
  push(x, k, gap) {
    const R = this.r + gap, dx = x[k] - this.c[0], dy = x[k + 1] - this.c[1], dz = x[k + 2] - this.c[2], qx = Math.abs(dx) - this.h[0], qy = Math.abs(dy) - this.h[1], qz = Math.abs(dz) - this.h[2]; if (qx > R || qy > R || qz > R) return 0;
    const n = this.n; let d; if (qx <= 0 && qy <= 0 && qz <= 0) { n[0] = n[1] = n[2] = 0; if (qx > qy && qx > qz) { n[0] = Math.sign(dx); d = R - qx; } else if (qy > qz) { n[1] = Math.sign(dy); d = R - qy; } else { n[2] = Math.sign(dz) || 1; d = R - qz; } }
    else { const a = Math.max(qx, 0), b = Math.max(qy, 0), c = Math.max(qz, 0), l = Math.hypot(a, b, c); d = R - l; if (d <= 0) return 0; n[0] = a / l * Math.sign(dx); n[1] = b / l * Math.sign(dy); n[2] = c / l * Math.sign(dz); }
    x[k] += n[0] * d; x[k + 1] += n[1] * d; x[k + 2] += n[2] * d; return d;
  }
}
export class Plane { constructor(n, d, mu = 0.5) { this.n = n; this.d = d; this.mu = mu; } push(x, k, gap) { const n = this.n, s = this.d + gap - (x[k] * n[0] + x[k + 1] * n[1] + x[k + 2] * n[2]); if (s <= 0) return 0; x[k] += n[0] * s; x[k + 1] += n[1] * s; x[k + 2] += n[2] * s; return s; } }
export class Tube { // thick polyline with a radius per point, flattened by fy in y (a hanger)
  constructor(P, r, mu = 0.5) { this.P = P; this.r = r; this.mu = mu; this.n = [0, 0, 0]; this.lo = Math.min(...P.map((p) => p[2])) - Math.max(...r) - 0.02; }
  push(x, k, gap) {
    if (x[k + 2] < this.lo) return 0; let best = 1e9, bx = 0, by = 0, bz = 0, br = 0;
    for (let i = 0; i + 1 < this.P.length; i++) { const a = this.P[i], b = this.P[i + 1], ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], t = Math.max(0, Math.min(1, ((x[k] - a[0]) * ux + (x[k + 1] - a[1]) * uy + (x[k + 2] - a[2]) * uz) / (ux * ux + uy * uy + uz * uz))), dx = x[k] - a[0] - ux * t, dy = x[k + 1] - a[1] - uy * t, dz = x[k + 2] - a[2] - uz * t, r = this.r[i] + (this.r[i + 1] - this.r[i]) * t, l = Math.sqrt(dx * dx + dy * dy + dz * dz) - r; if (l < best) { best = l; bx = dx; by = dy; bz = dz; br = r; } }
    if (best >= gap) return 0; const l = Math.hypot(bx, by, bz) || 1e-9, d = gap - best, n = this.n; n[0] = bx / l; n[1] = by / l; n[2] = bz / l; x[k] += n[0] * d; x[k + 1] += n[1] * d; x[k + 2] += n[2] * d; return d;
  }
}

export class Surface { // smooth surface through fixed points with normals (moving least squares): no lattice locks into it
  constructor(P, N, r, mu = 0.5) { this.P = P; this.N = N; this.r = r; this.mu = mu; this.n = [0, 0, 0]; this.H = 1 << 16; this.st = new Int32Array(this.H + 1); const m = P.length / 3, c = new Int32Array(m); this.en = new Int32Array(m); for (let i = 0; i < m; i++) { c[i] = this.h(Math.floor(P[3 * i] / r), Math.floor(P[3 * i + 1] / r), Math.floor(P[3 * i + 2] / r)); this.st[c[i]]++; } let q = 0; for (let i = 0; i <= this.H; i++) { q += this.st[i]; this.st[i] = q; } for (let i = 0; i < m; i++) this.en[--this.st[c[i]]] = i; }
  h(i, j, k) { return (Math.imul(i, 92837111) ^ Math.imul(j, 689287499) ^ Math.imul(k, 283923481)) & (this.H - 1); }
  push(x, k, gap) {
    const { P, N, r, st, en, n } = this, X = x[k], Y = x[k + 1], Z = x[k + 2], a = Math.floor(X / r), b = Math.floor(Y / r), c = Math.floor(Z / r), r2 = r * r; let W = 0, nx = 0, ny = 0, nz = 0, d = 0;
    for (let i = a - 1; i <= a + 1; i++) for (let j = b - 1; j <= b + 1; j++) for (let l = c - 1; l <= c + 1; l++) { const q = this.h(i, j, l); for (let e = st[q]; e < st[q + 1]; e++) { const m = 3 * en[e], dx = X - P[m], dy = Y - P[m + 1], dz = Z - P[m + 2], u = 1 - (dx * dx + dy * dy + dz * dz) / r2; if (u <= 0) continue; const w = u * u * u; W += w; nx += w * N[m]; ny += w * N[m + 1]; nz += w * N[m + 2]; d += w * (dx * N[m] + dy * N[m + 1] + dz * N[m + 2]); } }
    if (W < 1e-6) return 0; d = gap - d / W; if (d <= 0) return 0; const L = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1e-9; if (d > 0.01) d = 0.01; n[0] = nx / L; n[1] = ny / L; n[2] = nz / L; x[k] += n[0] * d; x[k + 1] += n[1] * d; x[k + 2] += n[2] * d; return d;
  }
}
export function load(name) { const j = JSON.parse(fs.readFileSync(path.join(DATA, name + '.json'), 'utf8')), b = fs.readFileSync(path.join(DATA, name + '.f32')), a = new Float32Array(b.buffer, b.byteOffset, b.length / 4), out = { meta: j }; for (const [k, v] of Object.entries(j.arrays)) out[k] = { data: a.slice(v.at, v.at + v.shape.reduce((p, q) => p * q, 1)), shape: v.shape }; return out; }

// ---------------------------------------------------------------- one step, split into small functions so that the engine compiles them well
function integrate(x, p, v, w, f, n, alive, g, h, k, vmax) { for (let i = 0; i < n; i++) { const a = 3 * i; if (!alive[i] || w[i] === 0) { p[a] = x[a]; p[a + 1] = x[a + 1]; p[a + 2] = x[a + 2]; continue; } for (let d = 0; d < 3; d++) { let q = (v[a + d] + (g[d] + f[a + d] * w[i]) * h) * k; q = q > vmax ? vmax : q < -vmax ? -vmax : q; p[a + d] = x[a + d]; x[a + d] += q * h; } } }
function solveEdges(x, w, ea, er, ih2) { for (let e = 0; e < ea.length; e += 2) { const i = ea[e], j = ea[e + 1], wi = w[i], wj = w[j], W = wi + wj; if (W === 0) continue; const a = 3 * i, b = 3 * j, dx = x[a] - x[b], dy = x[a + 1] - x[b + 1], dz = x[a + 2] - x[b + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-9, c = (l - er[e]) / (l * (W + er[e + 1] * ih2)); x[a] -= dx * c * wi; x[a + 1] -= dy * c * wi; x[a + 2] -= dz * c * wi; x[b] += dx * c * wj; x[b + 1] += dy * c * wj; x[b + 2] += dz * c * wj; } }
function solveBends(x, w, ba, br, ih2) { for (let e = 0, q = 0; e < ba.length; e += 3, q++) { const i = ba[e], j = ba[e + 1], l = ba[e + 2], wi = w[i], wj = w[j], wl = w[l], W = wi + 4 * wj + wl; if (W === 0) continue; const a = 3 * i, b = 3 * j, c = 3 * l, z = 1 / (W + br[q] * ih2), dx = (x[a] + x[c] - 2 * x[b]) * z, dy = (x[a + 1] + x[c + 1] - 2 * x[b + 1]) * z, dz = (x[a + 2] + x[c + 2] - 2 * x[b + 2]) * z; x[a] -= dx * wi; x[a + 1] -= dy * wi; x[a + 2] -= dz * wi; x[c] -= dx * wl; x[c + 1] -= dy * wl; x[c + 2] -= dz * wl; x[b] += 2 * dx * wj; x[b + 1] += 2 * dy * wj; x[b + 2] += 2 * dz * wj; } }
function solveLinks(x, w, la, lr, ih2) { for (let e = 0, q = 0; e < la.length; e += 2, q += 3) { const i = la[e], j = la[e + 1], a = 3 * i, b = 3 * j, dx = x[a] - x[b], dy = x[a + 1] - x[b + 1], dz = x[a + 2] - x[b + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-9; let c; if (l < lr[q]) c = (l - lr[q]) / (l * (w[i] + w[j] + lr[q + 2] * ih2)); else if (l > lr[q + 1]) c = (l - lr[q + 1]) / (l * (w[i] + w[j] + 1e-9)); else continue; x[a] -= dx * c * w[i]; x[a + 1] -= dy * c * w[i]; x[a + 2] -= dz * c * w[i]; x[b] += dx * c * w[j]; x[b + 1] += dy * c * w[j]; x[b + 2] += dz * c * w[j]; } }
function solvePairs(x, p, w, P, th, mu) { for (let e = 0; e < P.length; e += 2) { const i = P[e], j = P[e + 1], a = 3 * i, b = 3 * j, dx = x[a] - x[b], dy = x[a + 1] - x[b + 1], dz = x[a + 2] - x[b + 2], l2 = dx * dx + dy * dy + dz * dz; if (l2 >= th * th) continue; const l = Math.sqrt(l2) || 1e-9, W = w[i] + w[j], c = (th - l) / (l * W); x[a] += dx * c * w[i]; x[a + 1] += dy * c * w[i]; x[a + 2] += dz * c * w[i]; x[b] -= dx * c * w[j]; x[b + 1] -= dy * c * w[j]; x[b + 2] -= dz * c * w[j]; const s1 = mu * w[i] / W, s2 = mu * w[j] / W; for (let d = 0; d < 3; d++) { const r = (x[a + d] - p[a + d]) - (x[b + d] - p[b + d]); x[a + d] -= r * s1; x[b + d] += r * s2; } } }
function solveCol(x, p, w, C, n, alive, gap) { for (let i = 0; i < n; i++) { if (w[i] === 0 || !alive[i]) continue; const a = 3 * i, d = C.push(x, a, gap); if (d <= 0) continue; const q = C.n, ox = x[a] - p[a], oy = x[a + 1] - p[a + 1], oz = x[a + 2] - p[a + 2], t = ox * q[0] + oy * q[1] + oz * q[2], tx = ox - q[0] * t, ty = oy - q[1] * t, tz = oz - q[2] * t, l = Math.sqrt(tx * tx + ty * ty + tz * tz), c = l > 1e-12 ? Math.min(1, C.mu * d / l) : 0; x[a] -= tx * c; x[a + 1] -= ty * c; x[a + 2] -= tz * c; } }
function finish(x, p, v, n, h) { for (let i = 0; i < 3 * n; i++) v[i] = (x[i] - p[i]) / h; }

// ---------------------------------------------------------------- world
export class World {
  constructor({ gap = 0.003, self = 0.010, mu = 0.35, seed = 1 } = {}) { Object.assign(this, { gap, self, mu, seed }); this.V = []; this.R = []; this.W = []; this.bodies = []; this.E = []; this.B = []; this.L = []; this.col = []; this.T = []; this.g = [0, 0, -9.81]; }
  /** V start positions, U flat pattern (2 numbers), Q quads, o: { density kg/m2, stretch, shear N/m, bend N m, panel(q) group of a quad (no bending across groups), stiff(i) factor of the bending at a vertex, volume m3, press Pa, ref resting distances for contact } */
  add(name, V, U, Q, o = {}) {
    const off = this.V.length / 3, body = { name, off, n: V.length, Q, o, on: true, p: null }; o = { density: 0.18, stretch: 2500, shear: 60, bend: 1e-5, ...o }; const mass = new Float64Array(V.length), d2 = (a, b) => Math.hypot(U[a][0] - U[b][0], U[a][1] - U[b][1]);
    for (const q of Q) { const A = Math.abs((U[q[2]][0] - U[q[0]][0]) * (U[q[3]][1] - U[q[1]][1]) - (U[q[3]][0] - U[q[1]][0]) * (U[q[2]][1] - U[q[0]][1])) / 2; for (const i of q) mass[i] += A * o.density / 4; }
    V.forEach((p, i) => { this.V.push(...p); this.R.push(...(o.ref ? o.ref[i] : [U[i][0], U[i][1], 0])); this.W.push(mass[i] > 0 ? 1 / mass[i] : 0); });
    const N = V.length, edge = new Map(), key = (a, b) => a < b ? a * N + b : b * N + a, tri = new Set();
    Q.forEach((q, f) => { for (let k = 0; k < 4; k++) { const a = q[k], b = q[(k + 1) % 4], e = key(a, b); const L = edge.get(e); if (L) L.push([f, k]); else edge.set(e, [[f, k]]); } this.E.push([off + q[0], off + q[2], d2(q[0], q[2]), 1 / o.shear, body], [off + q[1], off + q[3], d2(q[1], q[3]), 1 / o.shear, body]); });
    const pan = o.panel || (() => 0), st = o.stiff || (() => 1);
    for (const [, L] of edge) {
      const [f, k] = L[0], a = Q[f][k], b = Q[f][(k + 1) % 4]; this.E.push([off + a, off + b, d2(a, b), 1 / o.stretch, body]); if (L.length !== 2 || pan(f) !== pan(L[1][0])) continue;
      const P = Q[f], G = Q[L[1][0]], other = (q, v, not) => { const i = q.indexOf(v), p = q[(i + 1) % 4], r = q[(i + 3) % 4]; return p === not ? r : p; };
      for (const [v, w] of [[a, b], [b, a]]) { const p = other(P, v, w), r = other(G, v, w), t = v * N * 8 + Math.min(p, r) * 1; const id = v + ':' + Math.min(p, r) + ':' + Math.max(p, r); if (tri.has(id)) continue; tri.add(id); const c2 = Math.max(d2(p, v), 1e-4) * Math.max(d2(v, r), 1e-4); this.B.push([off + p, off + v, off + r, c2 / (o.bend * st(v)), body]); }
    }
    if (o.volume) { for (const q of Q) body.tri = (body.tri || []).concat([]); body.vol = o.volume; body.press = o.press; }
    this.bodies.push(body); this.ready = false; return body;
  }
  /** Keeps vertices a[k], b[k] of a body between lo[k] and hi[k] apart. soft = compliance of the lower limit. */
  links(body, a, b, lo, hi, soft = 1e-3) { for (let k = 0; k < a.length; k++) this.L.push([body.off + a[k], body.off + b[k], lo[k], hi[k], soft, body]); this.ready = false; }
  freeze(body, w = 0) { for (let i = 0; i < body.n; i++) { if (w === 0) this.w[body.off + i] = 0; } }
  prep() {
    const n = this.V.length / 3; if (!this.x) { this.x = new Float64Array(this.V); this.w = new Float64Array(this.W); this.v = new Float64Array(n * 3); } else if (this.x.length < n * 3) { const g = (o, s) => { const a = new Float64Array(s.length); a.set(s); a.set(o); return a; }; this.x = g(this.x, this.V); this.w = g(this.w, this.W); const v = new Float64Array(n * 3); v.set(this.v); this.v = v; }
    this.p = new Float64Array(this.x); this.f = new Float64Array(n * 3); this.n = n; const r = rng(this.seed); const mix = (A) => { for (let i = A.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [A[i], A[j]] = [A[j], A[i]]; } return A; };
    const act = (e) => e[e.length - 1].on, E = mix(this.E.filter(act)), B = mix(this.B.filter(act)), L = mix(this.L.filter(act)); this.ea = new Int32Array(E.length * 2); this.er = new Float64Array(E.length * 2); E.forEach((e, i) => { this.ea[2 * i] = e[0]; this.ea[2 * i + 1] = e[1]; this.er[2 * i] = e[2]; this.er[2 * i + 1] = e[3]; });
    this.ba = new Int32Array(B.length * 3); this.br = new Float64Array(B.length); B.forEach((e, i) => { this.ba[3 * i] = e[0]; this.ba[3 * i + 1] = e[1]; this.ba[3 * i + 2] = e[2]; this.br[i] = e[3]; }); this.la = new Int32Array(L.length * 2); this.lr = new Float64Array(L.length * 3); L.forEach((e, i) => { this.la[2 * i] = e[0]; this.la[2 * i + 1] = e[1]; this.lr[3 * i] = e[2]; this.lr[3 * i + 1] = e[3]; this.lr[3 * i + 2] = e[4]; });
    this.alive = new Uint8Array(n); this.id = new Int32Array(n); this.bodies.forEach((b, q) => { for (let i = 0; i < b.n; i++) { this.alive[b.off + i] = b.on ? 1 : 0; this.id[b.off + i] = q; } }); this.ready = true;
  }
  pressure() {
    const { x, f } = this; f.fill(0);
    for (const b of this.bodies) {
      if (!b.vol || !b.on) continue; let V = 0; const o = b.off;
      for (const q of b.Q) for (let s = 0; s < 2; s++) { const i = (o + q[0]) * 3, j = (o + q[s + 1]) * 3, k = (o + q[s + 2]) * 3; V += x[i] * (x[j + 1] * x[k + 2] - x[j + 2] * x[k + 1]) + x[i + 1] * (x[j + 2] * x[k] - x[j] * x[k + 2]) + x[i + 2] * (x[j] * x[k + 1] - x[j + 1] * x[k]); }
      V /= 6; const P = Math.max(0, Math.min(3, (b.vol - V) / b.vol * 6)) * b.press; b.V = V; if (!P) continue;
      for (const q of b.Q) { const a = (o + q[0]) * 3, c = (o + q[1]) * 3, d = (o + q[2]) * 3, e = (o + q[3]) * 3, ux = x[d] - x[a], uy = x[d + 1] - x[a + 1], uz = x[d + 2] - x[a + 2], wx = x[e] - x[c], wy = x[e + 1] - x[c + 1], wz = x[e + 2] - x[c + 2], nx = (uy * wz - uz * wy) * P / 8, ny = (uz * wx - ux * wz) * P / 8, nz = (ux * wy - uy * wx) * P / 8; for (const k of [a, c, d, e]) { f[k] += nx; f[k + 1] += ny; f[k + 2] += nz; } }
    }
  }
  /** Pairs of vertices nearer than r that are farther apart than that on the flat pattern. */
  pairs(r) {
    const { x, n, alive, w, R, id } = this, H = 1 << 17, start = this.hs || (this.hs = new Int32Array(H + 1)), cell = r, h = (i, j, k) => (Math.imul(i, 92837111) ^ Math.imul(j, 689287499) ^ Math.imul(k, 283923481)) & (H - 1); start.fill(0); const c = this.hc && this.hc.length === n ? this.hc : (this.hc = new Int32Array(n)), ent = this.he && this.he.length === n ? this.he : (this.he = new Int32Array(n));
    for (let i = 0; i < n; i++) { c[i] = h(Math.floor(x[3 * i] / cell), Math.floor(x[3 * i + 1] / cell), Math.floor(x[3 * i + 2] / cell)); if (alive[i]) start[c[i]]++; } let s = 0; for (let i = 0; i <= H; i++) { s += start[i]; start[i] = s; } for (let i = 0; i < n; i++) if (alive[i]) ent[--start[c[i]]] = i;
    const out = [], r2 = r * r, th = this.self;
    for (let i = 0; i < n; i++) {
      if (!alive[i]) continue; const X = Math.floor(x[3 * i] / cell), Y = Math.floor(x[3 * i + 1] / cell), Z = Math.floor(x[3 * i + 2] / cell);
      for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let g = -1; g < 2; g++) { const q = h(X + a, Y + b, Z + g); for (let e = start[q]; e < start[q + 1]; e++) { const j = ent[e]; if (j <= i || w[i] + w[j] === 0) continue; const dx = x[3 * i] - x[3 * j], dy = x[3 * i + 1] - x[3 * j + 1], dz = x[3 * i + 2] - x[3 * j + 2]; if (dx * dx + dy * dy + dz * dz > r2) continue; if (id[i] === id[j]) { const u = R[3 * i] - R[3 * j], v = R[3 * i + 1] - R[3 * j + 1], t = R[3 * i + 2] - R[3 * j + 2]; if (u * u + v * v + t * t < th * th * 1.7) continue; } out.push(i, j); } }
    }
    this.pr = Int32Array.from(out);
  }
  run({ seconds = 1, h = 1 / 1200, damp = 2, every = 10, reach = 0.0024, tick = null, label = '' } = {}) {
    if (!this.ready) this.prep(); const { x, p, v, w, f, n, ea, er, ba, br, la, lr, alive } = this, N = Math.round(seconds / h), ih2 = 1 / (h * h), k = Math.exp(-damp * h), th = this.self, vmax = 0.25 * (th || 0.01) / h, t0 = Date.now(); let g = this.g;
    for (let s = 0; s < N; s++) {
      if (tick) tick(s * h, s); if (s % 4 === 0) this.pressure(); if (th && s % every === 0) this.pairs(th + reach);
      integrate(x, p, v, w, f, n, alive, g, h, k, vmax); solveEdges(x, w, ea, er, ih2); solveBends(x, w, ba, br, ih2); if (la.length) solveLinks(x, w, la, lr, ih2); if (th) solvePairs(x, p, w, this.pr, th, this.mu);
      for (const C of this.col) solveCol(x, p, w, C, n, alive, this.gap); finish(x, p, v, n, h);
    }
    let m = 0, q = 0; for (let i = 0; i < n; i++) if (w[i] && alive[i]) { m += Math.hypot(v[3 * i], v[3 * i + 1], v[3 * i + 2]); q++; } console.log(`${label} ${seconds} s in ${((Date.now() - t0) / 1000).toFixed(1)} s, ${n} vertices, ${ea.length / 2} edges, mean speed ${(m / Math.max(q, 1) * 1000).toFixed(1)} mm/s${this.bodies.filter((b) => b.vol && b.on).map((b) => `, ${b.name} ${(b.V * 1000).toFixed(1)} l`).join('')}`);
  }
  pos(body) { return this.x.slice(body.off * 3, (body.off + body.n) * 3); }
}
/** Saves named arrays: { name: { data, shape } } as one .f32 file with a .json table. */
export function save(name, arrays, meta = {}) { fs.mkdirSync(DATA, { recursive: true }); const T = {}, L = []; let o = 0; for (const [k, { data, shape }] of Object.entries(arrays)) { T[k] = { at: o, shape }; o += data.length; L.push(Float32Array.from(data)); } fs.writeFileSync(path.join(DATA, name + '.f32'), Buffer.concat(L.map((a) => Buffer.from(a.buffer)))); fs.writeFileSync(path.join(DATA, name + '.json'), JSON.stringify({ arrays: T, ...meta })); console.log('saved', name, o); }
