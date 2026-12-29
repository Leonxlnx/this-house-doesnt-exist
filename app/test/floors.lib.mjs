// Reads finished rooms (build/scene/<room>.json + .bin) and their light maps (build/lm) without a browser, lays every wall, floor and ceiling flat and looks for dark places.
// Used by floors.test.mjs and by the repair (see cook/lanes/E/loft_floor.md). BLENDER axes, metres.
import fs from 'node:fs';
import { createRequire } from 'node:module';
export const B = new URL('../../build/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1');
export const sharp = createRequire(new URL('../package.json', import.meta.url))('sharp'); sharp.concurrency(1); sharp.cache(false);
export const ROOMS = fs.existsSync(`${B}manifest.json`) ? JSON.parse(fs.readFileSync(`${B}manifest.json`, 'utf8')).rooms.map((r) => r.id) : [];
export const SKIP = /blocker|collider/, CLEAR = /glass|water|lens|bulb|flame/;          // never seen; seen, but throws no shadow
const T = { f32: Float32Array, u32: Uint32Array, u16: Uint16Array, u8: Uint8Array, i16: Int16Array, i8: Int8Array };
const mul = (a, b) => { const o = new Array(16).fill(0); for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) for (let k = 0; k < 4; k++) o[r * 4 + c] += a[r * 4 + k] * b[k * 4 + c]; return o; };
const trs = (n) => { const [x, y, z, w] = n.q ?? [0, 0, 0, 1], s = n.s ?? [1, 1, 1], t = n.t ?? [0, 0, 0]; return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y - z * w) * s[1], 2 * (x * z + y * w) * s[2], t[0], 2 * (x * y + z * w) * s[0], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z - x * w) * s[2], t[1], 2 * (x * z - y * w) * s[0], 2 * (y * z + x * w) * s[1], (1 - 2 * (x * x + y * y)) * s[2], t[2], 0, 0, 0, 1]; };
/** All drawn parts of a room in the world: [{mat, node, prop, P, idx, lm, shell(t)}]. */
export function room(id) {
  const doc = JSON.parse(fs.readFileSync(`${B}scene/${id}.json`, 'utf8')), bin = fs.readFileSync(`${B}scene/${id}.bin`), M = [], out = [];
  const arr = (a) => a && new T[a.t](bin.buffer.slice(bin.byteOffset + a.o, bin.byteOffset + a.o + a.n * a.w * T[a.t].BYTES_PER_ELEMENT));
  const world = (i) => { if (M[i] !== undefined) return M[i]; const n = doc.nodes[i], own = n.t || n.q || n.s ? trs(n) : null, p = n.parent >= 0 ? world(n.parent) : null; return (M[i] = own ? (p ? mul(p, own) : own) : p); };
  const props = []; const isProp = (i) => { if (props[i] !== undefined) return props[i]; const n = doc.nodes[i]; let h = null; try { h = n.extras?.hs ? JSON.parse(n.extras.hs) : null; } catch { /* no metadata */ } return (props[i] = h?.prop ? (h.mass ?? 1) : n.parent >= 0 ? isProp(n.parent) : 0); };
  doc.nodes.forEach((n, i) => {
    if (n.mesh === undefined || n.mesh === null) return; const W = world(i) ?? [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
    for (const p of doc.meshes[n.mesh].prims) {
      if (SKIP.test(p.mat)) continue; const clear = CLEAR.test(p.mat); const s = arr(p.pos), P = new Float32Array(s.length); if (!s.length) continue;
      for (let k = 0; k < s.length; k += 3) { const a = s[k], b = s[k + 1], c = s[k + 2]; P[k] = W[0] * a + W[1] * b + W[2] * c + W[3]; P[k + 1] = -(W[8] * a + W[9] * b + W[10] * c + W[11]); P[k + 2] = W[4] * a + W[5] * b + W[6] * c + W[7]; }
      let shell = 0; for (const [who, k] of p.from ?? []) if (who === 'shell') shell += k; const all = (p.from ?? []).reduce((q, x) => q + x[1], 0);
      out.push({ mat: p.mat, clear, node: n.name, id: i, prop: isProp(i), P, idx: arr(p.idx), lm: arr(p.lm), N: p.nrm ? arr(p.nrm) : null, from: p.from ?? [], shell: all && shell === all ? 2 : shell ? 1 : 0, ref: p });
    }
  });
  return { id, doc, parts: out };
}
export const lightDoc = (id) => JSON.parse(fs.readFileSync(`${B}lm/${id}.json`, 'utf8'));
export async function light(file, scale = 1) { const { data, info } = await sharp(file).removeAlpha().raw().toBuffer({ resolveWithObject: true }), n = info.width * info.height, L = new Float32Array(n), q = new Float32Array(256); for (let i = 0; i < 256; i++) q[i] = (i / 255) ** 2 * scale; for (let i = 0; i < n; i++) L[i] = 0.2126 * q[data[3 * i]] + 0.7152 * q[data[3 * i + 1]] + 0.0722 * q[data[3 * i + 2]]; return { w: info.width, h: info.height, L, data }; }
/** The light of a room as the pack sees it. After an assembly the old light is moved to the new atlas in build/lm/raw/<room>_<group>.npy only; the .png stays the one of the old atlas and shows nonsense there (floors.test.mjs found treads of 0 and 85, 28 Dec). */
export async function lightOf(id, D, group = 'sky') {
  const m = D.maps[group], f = `${B}lm/raw/${id}_${group}.npy`; if (!m.moved || !fs.existsSync(f)) return light(B + m.file, m.scale);
  const b = fs.readFileSync(f), at = 10 + b.readUInt16LE(8), head = b.toString('latin1', 10, at), [h, w, c] = /\((\d+), (\d+), (\d+)\)/.exec(head).slice(1).map(Number); if (!/<f2/.test(head)) throw new Error(`${f}: ${head}`);
  const half = new Uint16Array(b.buffer.slice(b.byteOffset + at, b.byteOffset + at + w * h * c * 2)), v = (x) => { const e = (x >> 10) & 31, q = x & 1023; return (x & 32768 ? -1 : 1) * (e === 0 ? q * 2 ** -24 : e === 31 ? 0 : (1 + q / 1024) * 2 ** (e - 15)); }, L = new Float32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = ((h - 1 - y) * w + x) * c; L[y * w + x] = 0.2126 * v(half[i]) + 0.7152 * v(half[i + 1]) + 0.0722 * v(half[i + 2]); } return { w, h, L };          // rows from the bottom up
}
export function read(m, u, v) { const x = Math.min(m.w - 1.001, Math.max(0, u * m.w - 0.5)), y = Math.min(m.h - 1.001, Math.max(0, v * m.h - 0.5)), i = x | 0, j = y | 0, a = x - i, b = y - j, k = j * m.w + i; return (m.L[k] * (1 - a) + m.L[k + 1] * a) * (1 - b) + (m.L[k + m.w] * (1 - a) + m.L[k + m.w + 1] * a) * b; }

/** Every plane of the shell with at least `least` m2: {n, d, u, v, tris: [part, t], area}. */
export function planes(R, least = 0.4) {
  const G = new Map();
  R.parts.forEach((p, i) => {
    if (!p.shell || !p.lm || p.prop) return; const { P, idx } = p;
    let s = 0, at = 0; const src = p.from; let next = src.length ? src[0][1] : Infinity;
    for (let t = 0; t < idx.length; t += 3) {
      const k = t / 3; while (k >= next && s < src.length - 1) next += src[++s][1]; if (src.length && src[s][0] !== 'shell') continue;
      const [a, b, c] = [idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3], ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz); if (l < 1e-9) continue; nx /= l; ny /= l; nz /= l; if (p.N && nx * p.N[a] - ny * p.N[a + 2] + nz * p.N[a + 1] < 0) { nx = -nx; ny = -ny; nz = -nz; }      // some triangles are wound the other way round, their normals count (static parts are not turned)
      const d = nx * P[a] + ny * P[a + 1] + nz * P[a + 2], key = `${Math.round(nx * 20)},${Math.round(ny * 20)},${Math.round(nz * 20)},${Math.round(d / 0.012)}`; let g = G.get(key); if (!g) G.set(key, (g = { n: [0, 0, 0], d: 0, tris: [], area: 0 })); g.area += l / 2; g.n[0] += nx * l; g.n[1] += ny * l; g.n[2] += nz * l; g.d += d * l / 2; g.tris.push([i, t]); at++;
    }
  });
  // what fell on both sides of a rounded number belongs together
  const by = new Map(); for (const g of [...G.values()].sort((a, b) => b.area - a.area)) { const l = Math.hypot(...g.n), n = g.n.map((x) => x / l), d = g.d / g.area; let to = null; for (const q of by.get(n.map(Math.round).join()) ?? []) if (q.n0[0] * n[0] + q.n0[1] * n[1] + q.n0[2] * n[2] > 0.998 && Math.abs(q.d0 - d) < 0.02) { to = q; break; } if (!to) { g.n0 = n; g.d0 = d; const k = n.map(Math.round).join(); (by.get(k) ?? by.set(k, []).get(k)).push(g); continue; } to.area += g.area; to.d += g.d; for (let k = 0; k < 3; k++) to.n[k] += g.n[k]; for (const t of g.tris) to.tris.push(t); g.area = 0; }
  const out = []; for (const g of G.values()) if (g.area >= least) { const l = Math.hypot(...g.n), n = g.n.map((x) => x / l), v = Math.abs(n[2]) > 0.95 ? [0, 1, 0] : (() => { const k = n[2], q = [-n[0] * k, -n[1] * k, 1 - k * k], m = Math.hypot(...q); return q.map((x) => x / m); })(), u = Math.abs(n[2]) > 0.95 ? [1, 0, 0] : [v[1] * n[2] - v[2] * n[1], v[2] * n[0] - v[0] * n[2], v[0] * n[1] - v[1] * n[0]]; out.push({ n, d: g.d / g.area, u, v, tris: g.tris, area: g.area }); }
  return out.sort((a, b) => b.area - a.area);
}
/** Every triangle [a, b, c] in 2D into f(i, j, w0, w1, w2) for all pixel centres inside. fat: also what lies up to so many pixels outside. */
function fill(x, y, W, H, f, fat = 0) {
  const D = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (Math.abs(D) < 1e-9) return; const e = 1e-4;
  const i0 = Math.max(0, Math.ceil(Math.min(x[0], x[1], x[2]) - 0.5 - fat)), i1 = Math.min(W - 1, Math.floor(Math.max(x[0], x[1], x[2]) - 0.5 + fat)), j0 = Math.max(0, Math.ceil(Math.min(y[0], y[1], y[2]) - 0.5 - fat)), j1 = Math.min(H - 1, Math.floor(Math.max(y[0], y[1], y[2]) - 0.5 + fat));
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const px = i + 0.5, py = j + 0.5, w1 = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / D, w2 = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / D, w0 = 1 - w1 - w2; if (w0 >= -e && w1 >= -e && w2 >= -e) f(i, j, w0, w1, w2); }
}
const slide = (A, W, H, r, max) => {          // largest (or smallest) value in a square of 2r+1, van Herk
  const f = max ? Math.max : Math.min, id = max ? -Infinity : Infinity, k = 2 * r + 1, O = new Float32Array(A.length), run = (n, get, set) => { const m = n + 2 * r, g = new Float32Array(m), h = new Float32Array(m), a = (i) => (i < r || i >= n + r ? id : get(i - r)); for (let i = 0; i < m; i++) g[i] = i % k === 0 ? a(i) : f(g[i - 1], a(i)); for (let i = m - 1; i >= 0; i--) h[i] = (i + 1) % k === 0 || i === m - 1 ? a(i) : f(h[i + 1], a(i)); for (let i = 0; i < n; i++) set(i, f(h[i], g[i + 2 * r])); };
  for (let j = 0; j < H; j++) run(W, (i) => A[j * W + i], (i, v) => { O[j * W + i] = v; }); const Q = O.slice(); for (let i = 0; i < W; i++) run(H, (j) => Q[j * W + i], (j, v) => { O[j * W + i] = v; }); return O;
};
/** Lays a plane flat: L = light at every pixel (-1 = nothing there), near = distance of the nearest thing in front of it (up to `deep`), seen = nothing lies flat on it. */
export function flat(R, pl, maps, { cm = 1, deep = 0.45 } = {}) {
  const s = 100 / cm, dot = (P, k, a) => P[k] * a[0] + P[k + 1] * a[1] + P[k + 2] * a[2]; let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9;
  for (const [i, t] of pl.tris) { const { P, idx } = R.parts[i]; for (let k = 0; k < 3; k++) { const q = idx[t + k] * 3, a = dot(P, q, pl.u), b = dot(P, q, pl.v); if (a < u0) u0 = a; if (a > u1) u1 = a; if (b < v0) v0 = b; if (b > v1) v1 = b; } }
  const W = Math.min(4000, Math.ceil((u1 - u0) * s) + 2), H = Math.min(4000, Math.ceil((v1 - v0) * s) + 2), LL = maps.map(() => new Float32Array(W * H).fill(-1)), near = new Float32Array(W * H).fill(9), own = new Set(), UV = new Float32Array(W * H * 2).fill(-1);
  u0 -= 1 / s; v0 -= 1 / s; const X = [0, 0, 0], Y = [0, 0, 0];
  for (const [i, t] of pl.tris) { const { P, idx, lm } = R.parts[i], q = [idx[t], idx[t + 1], idx[t + 2]]; own.add(i * 4194304 + t); for (let k = 0; k < 3; k++) { X[k] = (dot(P, q[k] * 3, pl.u) - u0) * s; Y[k] = (dot(P, q[k] * 3, pl.v) - v0) * s; }
    fill(X, Y, W, H, (a, b, w0, w1, w2) => { const x = w0 * lm[q[0] * 2] + w1 * lm[q[1] * 2] + w2 * lm[q[2] * 2], y = w0 * lm[q[0] * 2 + 1] + w1 * lm[q[1] * 2 + 1] + w2 * lm[q[2] * 2 + 1], o = b * W + a; UV[o * 2] = x; UV[o * 2 + 1] = y; maps.forEach((m, k) => { LL[k][o] = read(m, x, y); }); }); }
  const span = (p, a) => { const b = (p.span ??= (() => { const o = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], { P } = p; for (let k = 0; k < P.length; k += 3) for (let c = 0; c < 3; c++) { if (P[k + c] < o[c]) o[c] = P[k + c]; if (P[k + c] > o[c + 3]) o[c + 3] = P[k + c]; } return o; })()); let lo = 0, hi = 0; for (let c = 0; c < 3; c++) { lo += a[c] * (a[c] > 0 ? b[c] : b[c + 3]); hi += a[c] * (a[c] > 0 ? b[c + 3] : b[c]); } return [lo, hi]; };      // a part far from the plane is not looked at triangle by triangle
  const near_ = (p) => { const [a, b] = span(p, pl.n), [c, d] = span(p, pl.u), [e, f] = span(p, pl.v); return b > pl.d + 0.004 && a < pl.d + deep && d > u0 && c < u0 + W / s && f > v0 && e < v0 + H / s; };
  R.parts.forEach((p, i) => { if (p.clear || !near_(p)) return; const { P, idx } = p, D = new Float32Array(P.length / 3); let lo = 1e9, hi = -1e9; for (let k = 0; k < D.length; k++) { D[k] = dot(P, k * 3, pl.n) - pl.d; if (D[k] < lo) lo = D[k]; if (D[k] > hi) hi = D[k]; } if (p.clear || hi < 0.004 || lo > deep) return;
    for (let t = 0; t < idx.length; t += 3) { const q = [idx[t], idx[t + 1], idx[t + 2]], d = Math.min(D[q[0]], D[q[1]], D[q[2]]), e = Math.max(D[q[0]], D[q[1]], D[q[2]]); if (e < 0.004 || d > deep || own.has(i * 4194304 + t)) continue; for (let k = 0; k < 3; k++) { X[k] = (dot(P, q[k] * 3, pl.u) - u0) * s; Y[k] = (dot(P, q[k] * 3, pl.v) - v0) * s; } if (Math.max(...X) < 0 || Math.max(...Y) < 0 || Math.min(...X) > W || Math.min(...Y) > H) continue;
      const g = Math.max(0, d), put = (a, b) => { const o = b * W + a; if (near[o] > g) near[o] = g; }; fill(X, Y, W, H, put); for (let k = 0; k < 3; k++) { const l = (k + 1) % 3, n = Math.min(4000, Math.ceil(Math.max(Math.abs(X[k] - X[l]), Math.abs(Y[k] - Y[l])))) + 1; for (let m = 0; m <= n; m++) { const a = Math.floor(X[k] + (X[l] - X[k]) * m / n), b = Math.floor(Y[k] + (Y[l] - Y[k]) * m / n); if (a >= 0 && b >= 0 && a < W && b < H) put(a, b); } } } });
  return { W, H, s, u0, v0, L: LL, near, UV, at: (i, j) => [0, 1, 2].map((k) => pl.n[k] * pl.d + pl.u[k] * (u0 + (i + 0.5) / s) + pl.v[k] * (v0 + (j + 0.5) / s)) };
}
/** Dark places narrower than 2 r pixels: [{at, size, share (how dark, 0 = black), reason, px}]. A place has a reason when something stands or hangs in front of it or right beside it. */
export function dark(F, k = 0, { r = 14, low = 0.55, least = 12, floor = 0 } = {}) {
  const { W, H, near } = F, L = F.L[k], A = new Float32Array(W * H), N = W * H; for (let i = 0; i < N; i++) A[i] = L[i] < 0 ? -Infinity : L[i]; const C0 = slide(A, W, H, r, true); for (let i = 0; i < N; i++) if (C0[i] === -Infinity) C0[i] = Infinity; const C = slide(C0, W, H, r, false), hit = new Uint8Array(N);
  for (let i = 0; i < N; i++) if (L[i] >= 0 && near[i] > 0.0015 && Number.isFinite(C[i]) && C[i] > floor && L[i] < low * C[i]) hit[i] = 1;
  const out = [], q = new Int32Array(N); for (let s = 0; s < N; s++) { if (hit[s] !== 1) continue; let a = 0, b = 0, i0 = W, i1 = 0, j0 = H, j1 = 0, m = 9, sum = 0, top = 0, cov = 0; q[b++] = s; hit[s] = 2;
    while (a < b) { const o = q[a++], i = o % W, j = (o / W) | 0; if (i < i0) i0 = i; if (i > i1) i1 = i; if (j < j0) j0 = j; if (j > j1) j1 = j; const h = L[o] / C[o]; if (h < m) m = h; sum += h; top = Math.max(top, C[o]); let c = false; for (let y = -4; y <= 4 && !c; y += 2) for (let x = -4; x <= 4 && !c; x += 2) { const e = i + x, g = j + y; if (e >= 0 && g >= 0 && e < W && g < H && near[g * W + e] < 1) c = true; } if (c) cov++;
      for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) { const e = i + x, g = j + y; if (e >= 0 && g >= 0 && e < W && g < H && hit[g * W + e] === 1) { hit[g * W + e] = 2; q[b++] = g * W + e; } } }
    if (b >= least) out.push({ at: F.at((i0 + i1) / 2, (j0 + j1) / 2).map((x) => +x.toFixed(2)), size: [(i1 - i0 + 1) / F.s, (j1 - j0 + 1) / F.s].map((x) => +x.toFixed(2)), share: +m.toFixed(2), mean: +(sum / b).toFixed(2), beside: +top.toFixed(5), reason: +(cov / b).toFixed(2), px: b, box: [i0, j0, i1, j1] }); }
  return out.sort((a, b) => b.px - a.px);
}
export const what = (n) => (n[2] > 0.9 ? 'floor' : n[2] < -0.9 ? 'ceiling' : n[2] < -0.3 ? 'slope' : `wall to ${Math.abs(n[0]) > Math.abs(n[1]) ? (n[0] > 0 ? 'E' : 'W') : n[1] > 0 ? 'N' : 'S'}`);

export const STOREYS = { ground: [0, (r) => /^f1/.test(r)], garage: [-0.4, (r) => r === 'garage'], upstairs: [3.4, (r) => /^f2/.test(r)], loft: [6.49, (r) => r === 'f3_loft'] };
/** The floor of a whole storey as one sees it from above: every surface that looks up between z - 6 mm and z + 35 mm (boards, tiles, thresholds, rugs), the uppermost one wins. Rooms one after the other, so little memory. */
export async function storey(name, { cm = 2, group = 'sky', ids = null } = {}) {
  const [z0, mine] = STOREYS[name], s = 100 / cm, rooms = (ids ?? ROOMS).filter(mine), box = JSON.parse(fs.readFileSync(`${B}manifest.json`, 'utf8')).rooms.filter((r) => rooms.includes(r.id)).map((r) => r.aabb), u0 = Math.min(...box.map((b) => b[0][0])), v0 = Math.min(...box.map((b) => b[0][1])), W = Math.ceil((Math.max(...box.map((b) => b[1][0])) - u0) * s), H = Math.ceil((Math.max(...box.map((b) => b[1][1])) - v0) * s);
  const L = new Float32Array(W * H).fill(-1), top = new Float32Array(W * H).fill(-9), near = new Float32Array(W * H).fill(9), who = new Int16Array(W * H).fill(-1), mats = [], X = [0, 0, 0], Y = [0, 0, 0];
  for (const id of rooms) {
    const R = room(id), D = lightDoc(id), g = D.maps[group]; if (!g) continue; const m = await lightOf(id, D, group);
    for (const p of R.parts) { const { P, idx, lm } = p; const mat = mats.push(`${id} ${p.node} ${p.mat}`) - 1;
      for (let t = 0; t < idx.length; t += 3) { const q = [idx[t], idx[t + 1], idx[t + 2]], z = q.map((k) => P[k * 3 + 2]), lo = Math.min(...z), hi = Math.max(...z); if (hi < z0 - 0.006 || lo > z0 + 0.45) continue; for (let k = 0; k < 3; k++) { X[k] = (P[q[k] * 3] - u0) * s; Y[k] = (P[q[k] * 3 + 1] - v0) * s; }
        let up = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (p.N && !p.prop) up *= Math.sign(p.N[q[0] * 3 + 1] + p.N[q[1] * 3 + 1] + p.N[q[2] * 3 + 1]) * Math.sign(up) || 1;
        if (hi <= z0 + 0.035 && !p.prop && lm && !p.clear) { if (up > 0) fill(X, Y, W, H, (i, j, w0, w1, w2) => { const o = j * W + i, h = w0 * z[0] + w1 * z[1] + w2 * z[2]; if (h <= top[o]) return; top[o] = h; who[o] = mat; L[o] = read(m, w0 * lm[q[0] * 2] + w1 * lm[q[1] * 2] + w2 * lm[q[2] * 2], w0 * lm[q[0] * 2 + 1] + w1 * lm[q[1] * 2 + 1] + w2 * lm[q[2] * 2 + 1]); }); }
        else if (!p.clear && !(p.prop && p.prop < 3)) { const e = lo - z0, put = (i, j) => { const o = j * W + i; if (near[o] > e) near[o] = Math.max(0.001, e); }; fill(X, Y, W, H, put); for (let k = 0; k < 3; k++) { const l = (k + 1) % 3, n = Math.min(400, Math.ceil(Math.max(Math.abs(X[k] - X[l]), Math.abs(Y[k] - Y[l])))) + 1; for (let c = 0; c <= n; c++) { const a = Math.floor(X[k] + (X[l] - X[k]) * c / n), b = Math.floor(Y[k] + (Y[l] - Y[k]) * c / n); if (a >= 0 && b >= 0 && a < W && b < H) put(a, b); } } } } }
  }
  return { W, H, s, L: [L], near, who, mats, top, at: (i, j) => [u0 + (i + 0.5) / s, v0 + (j + 0.5) / s, z0] };
}

const NARROW = 0.005, HARD = /^(floor_|tile_|grout_|oak_stair|marble|bath_.*(tile|mosaic|grout))/;
/** The broken edges between boards and tiles (strips up to 5 mm wide that look up): metres in all, and metres that read the dark spot of the light map. The pack takes those out: a black line. rows: the longest ones. */
export function joints(R, size, under = 0.12) {
  let all = 0, dark = 0; const rows = [];
  for (const p of R.parts) { if (!p.lm || !p.shell || !p.N || !HARD.test(p.mat)) continue; const { P, idx, lm, N } = p;
    for (let t = 0; t < idx.length; t += 3) { const q = [idx[t], idx[t + 1], idx[t + 2]]; if ((N[q[0] * 3 + 1] + N[q[1] * 3 + 1] + N[q[2] * 3 + 1]) / 3 < 0.4) continue; const [a, b, c] = q.map((k) => k * 3), ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
      const L = Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz), Math.hypot(ux - vx, uy - vy, uz - vz)), area = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2; if (2 * area > NARROW * L || L < 0.01) continue; all += L / 2;
      if (q.every((k) => Math.abs(lm[k * 2] * size - 1) < 0.6 && Math.abs(lm[k * 2 + 1] * size - (size - 1)) < 0.6)) { dark += L / 2; rows.push({ m: L, mat: p.mat, on: [0.5, 0.2, 0.8].map((f) => { const e = [[a, b], [b, c], [c, a]].sort((s, t2) => Math.hypot(P[t2[0]] - P[t2[1]], P[t2[0] + 1] - P[t2[1] + 1]) - Math.hypot(P[s[0]] - P[s[1]], P[s[0] + 1] - P[s[1] + 1]))[0]; return [P[e[0]] + f * (P[e[1]] - P[e[0]]), P[e[0] + 1] + f * (P[e[1] + 1] - P[e[0] + 1])]; }), at: [0, 1, 2].map((k) => +((P[a + k] + P[b + k] + P[c + k]) / 3).toFixed(2)) }); } } }
  // which of them does anybody see? Not those under a rug, a base, a bed: something less than `under` above the middle and both quarters
  const T3 = []; if (rows.length) for (const p of R.parts) { if (p.clear || (p.prop && p.prop < 3)) continue; const { P, idx } = p; for (let t = 0; t < idx.length; t += 3) { const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, z0 = Math.min(P[a + 2], P[b + 2], P[c + 2]); if (rows.some((r) => z0 > r.at[2] + 0.001 && z0 < r.at[2] + under)) T3.push([P[a], P[a + 1], P[b], P[b + 1], P[c], P[c + 1], z0]); } }
  let open = 0; for (const r of rows) { let k = 0; for (const [x, y] of r.on) if (T3.some((q) => { if (q[6] <= r.at[2] + 0.001 || q[6] >= r.at[2] + under) return false; const D = (q[2] - q[0]) * (q[5] - q[1]) - (q[4] - q[0]) * (q[3] - q[1]); if (Math.abs(D) < 1e-9) return false; const u = ((x - q[0]) * (q[5] - q[1]) - (q[4] - q[0]) * (y - q[1])) / D, v = ((q[2] - q[0]) * (y - q[1]) - (x - q[0]) * (q[3] - q[1])) / D; return u >= 0 && v >= 0 && u + v <= 1; })) k++; r.free = 1 - k / r.on.length; open += (r.m / 2) * r.free; }
  return { all, dark, open, rows: rows.sort((a, b) => b.m * b.free - a.m * a.free) };
}
/** Flights of stairs and how evenly their treads are lit: [{at, light: [mean of every tread, from the lowest], step}]. step = largest ratio between two neighbours. A tread lit by its own chart hops: black and light stripes up the stairs. */
export function treads(R, m) {
  const T = []; for (const p of R.parts) { if (!p.lm || !p.shell || !/^oak_stair/.test(p.mat)) continue; const { P, idx, lm } = p;
    for (let t = 0; t < idx.length; t += 3) { const q = [idx[t], idx[t + 1], idx[t + 2]], [a, b, c] = q.map((k) => k * 3), ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nz = ux * vy - uy * vx, l = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, nz); if (l < 0.01 || Math.abs(nz) < 0.95 * l || (p.N && !p.prop && p.N[a + 1] < 0.5)) continue;
      let L = 0, n = 0; for (let i = 0; i < 12; i++) for (let j = 0; j < 12 - i; j++) { const f = (i + 1 / 3) / 12, g = (j + 1 / 3) / 12, h = 1 - f - g; L += read(m, h * lm[q[0] * 2] + f * lm[q[1] * 2] + g * lm[q[2] * 2], h * lm[q[0] * 2 + 1] + f * lm[q[1] * 2 + 1] + g * lm[q[2] * 2 + 1]); n++; }
      const x = (P[a] + P[b] + P[c]) / 3, y = (P[a + 1] + P[b + 1] + P[c + 1]) / 3, z = (P[a + 2] + P[b + 2] + P[c + 2]) / 3; let o = T.find((e) => Math.abs(e.z - z) < 0.02 && Math.hypot(e.x / e.a - x, e.y / e.a - y) < 0.8); if (!o) T.push((o = { z, x: 0, y: 0, a: 0, L: 0 })); o.x += x * l; o.y += y * l; o.a += l; o.L += (L / n) * l; } }
  const S = T.filter((e) => e.a / 2 > 0.12 && e.a / 2 < 0.7).map((e) => ({ x: e.x / e.a, y: e.y / e.a, z: e.z, L: e.L / e.a })).sort((a, b) => a.z - b.z), used = new Set(), out = [];
  for (const s of S) { if (used.has(s)) continue; const run = [s]; used.add(s); for (const e of S) { const l = run[run.length - 1], d = Math.hypot(e.x - l.x, e.y - l.y); if (!used.has(e) && e.z - l.z > 0.12 && e.z - l.z < 0.23 && d > 0.16 && d < 0.4) { run.push(e); used.add(e); } } if (run.length < 3) continue; let step = 1; for (let i = 1; i < run.length; i++) step = Math.max(step, run[i].L / Math.max(1e-7, run[i - 1].L), run[i - 1].L / Math.max(1e-7, run[i].L)); out.push({ at: [run[0], run[run.length - 1]].map((e) => [e.x, e.y, e.z].map((v) => +v.toFixed(1)).join(' ')), light: run.map((e) => +(e.L * 1e4).toFixed(1)), step: +step.toFixed(2) }); }
  return out;
}
/** Floors and treads in the open whose light map is coarse: assemble.py took them for the inside of something (blender/scene/seen.py) and gave them 16 texels a metre instead of 66. Every such piece is lit by a handful of texels and
 *  has its own shade: the black and orange treads up to the loft (28 Dec). {m2, rows: [{at, m2, dens}]}, in half metres. under: something less than this above it hides it. */
export function coarse(R, size, least = 30, under = 0.6) {
  const T = [], C = new Map(); let m2 = 0;
  for (const p of R.parts) { if (!p.lm || !p.shell || p.prop || p.clear) continue; const { P, idx, lm, N } = p;
    for (let t = 0; t < idx.length; t += 3) { const q = [idx[t], idx[t + 1], idx[t + 2]], [a, b, c] = q.map((k) => k * 3), ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nz = ux * vy - uy * vx, l = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, nz); if (l < 0.004 || Math.abs(nz) < 0.95 * l || (N && N[a + 1] < 0.5) || (!/^(oak_stair|floor_)/.test(p.mat) && P[a + 2] - [6.49, 3.4, 0, -0.4].find((z) => z < P[a + 2] + 0.05) > 1.6)) continue;          // the top of a door or a cabinet is nobody's floor
      const w = Math.abs((lm[q[1] * 2] - lm[q[0] * 2]) * (lm[q[2] * 2 + 1] - lm[q[0] * 2 + 1]) - (lm[q[2] * 2] - lm[q[0] * 2]) * (lm[q[1] * 2 + 1] - lm[q[0] * 2 + 1])) * size * size, dens = Math.sqrt(w / l); if (dens >= least) continue;
      T.push({ dens, area: l / 2, on: [[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [1, 2, 2], [2, 1, 2], [2, 2, 1]].map((f) => { const n = f[0] + f[1] + f[2]; return [0, 1, 2].map((k) => (f[0] * P[a + k] + f[1] * P[b + k] + f[2] * P[c + k]) / n); }), hid: new Uint8Array(7) }); } }
  const G = new Map(), S = 0.25; let zl = 9e9, zh = -9e9; for (const e of T) for (let k = 0; k < 7; k++) { const [x, y, z] = e.on[k], g = Math.floor(x / S) * 4096 + Math.floor(y / S); (G.get(g) ?? G.set(g, []).get(g)).push([x, y, z, e, k]); zl = Math.min(zl, z); zh = Math.max(zh, z); }
  if (T.length) for (const p of R.parts) { if (p.clear || (p.prop && p.prop < 3)) continue; const { P, idx } = p; for (let t = 0; t < idx.length; t += 3) { const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, z0 = Math.min(P[a + 2], P[b + 2], P[c + 2]); if (z0 < zl || z0 > zh + under) continue; const D = (P[b] - P[a]) * (P[c + 1] - P[a + 1]) - (P[c] - P[a]) * (P[b + 1] - P[a + 1]); if (Math.abs(D) < 1e-9) continue;
    const i1 = Math.floor(Math.max(P[a], P[b], P[c]) / S), j0 = Math.floor(Math.min(P[a + 1], P[b + 1], P[c + 1]) / S), j1 = Math.floor(Math.max(P[a + 1], P[b + 1], P[c + 1]) / S);
    for (let i = Math.floor(Math.min(P[a], P[b], P[c]) / S); i <= i1; i++) for (let j = j0; j <= j1; j++) for (const [x, y, z, e, k] of G.get(i * 4096 + j) ?? []) { if (e.hid[k] || z0 < z + 0.001 || z0 > z + under) continue; const u = ((x - P[a]) * (P[c + 1] - P[a + 1]) - (P[c] - P[a]) * (y - P[a + 1])) / D, v = ((P[b] - P[a]) * (y - P[a + 1]) - (x - P[a]) * (P[b + 1] - P[a + 1])) / D; if (u >= 0 && v >= 0 && u + v <= 1) e.hid[k] = 1; } } }
  for (const e of T) { const m = e.area * (1 - e.hid.reduce((q, x) => q + x, 0) / 7); if (m < 0.002) continue; m2 += m; const at = e.on[0], k = at.map((v, i) => (Math.round(v / [0.5, 0.5, 0.1][i]) * [0.5, 0.5, 0.1][i]).toFixed(1)).join(' '), o = C.get(k) ?? { at: k, m2: 0, dens: 99 }; o.m2 += m; o.dens = Math.min(o.dens, e.dens); C.set(k, o); }
  return { m2, rows: [...C.values()].map((o) => ({ at: o.at, m2: +o.m2.toFixed(2), dens: Math.round(o.dens) })).sort((a, b) => b.m2 - a.m2) };
}
/** Surfaces of the shell that look into the room and lie in no box of the plan: the app takes them for outdoors and holds them back by day (render/outside.js), a dark patch with a hard edge. boxes: [x0, y0, z0, x1, y1, z1] in Blender axes. */
export function lost(R, boxes, step = 0.04) {
  const inn = (x, y, z) => { for (const b of boxes) if (x > b[0] && y > b[1] && z > b[2] && x < b[3] && y < b[4] && z < b[5]) return true; return false; }, out = new Map();
  for (const p of R.parts) { if (p.shell !== 2 || !p.lm || p.clear) continue; const { P, idx } = p; for (let t = 0; t < idx.length; t += 3) { const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3; if (inn(P[a], P[a + 1], P[a + 2]) && inn(P[b], P[b + 1], P[b + 2]) && inn(P[c], P[c + 1], P[c + 2]) && Math.hypot(P[a] - P[b], P[a + 1] - P[b + 1], P[a + 2] - P[b + 2]) < 2) continue;
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], n = Math.min(80, Math.ceil(Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz)) / step)), area = Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2 / (n * (n + 1) / 2);
    for (let i = 0; i < n; i++) for (let j = 0; j < n - i; j++) { const f = (i + 1 / 3) / n, g = (j + 1 / 3) / n, x = P[a] + f * ux + g * vx, y = P[a + 1] + f * uy + g * vy, z = P[a + 2] + f * uz + g * vz; if (inn(x, y, z)) continue; const k = `${Math.round(x)} ${Math.round(y)} ${Math.round(z)}`; out.set(k, (out.get(k) ?? 0) + area); } } }
  return [...out].filter(([, m]) => m > 0.004).map(([at, m2]) => ({ at, m2: +m2.toFixed(3) })).sort((a, b) => b.m2 - a.m2);
}
