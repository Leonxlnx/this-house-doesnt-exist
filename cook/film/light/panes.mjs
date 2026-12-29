// Daylight through single window panes, reckoned over the static things of a room: for a window the bake left dark (east window of the upper hall, 28 Dec). Sky light straight from the pane, with shadows,
// and what floor and walls throw back once (the rest of the bounces as a share). Same unit as the light maps: irradiance / pi. Used by mend.mjs (how: 'panes') and probes.mjs.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const D = JSON.parse(fs.readFileSync(path.join(ROOT, 'build', 'materials.json'))), DEFS = D.materials ?? D;
export const albedo = (mat) => { const d = DEFS[mat] ?? {}; if (/oak|walnut|beech|wood/.test(mat)) return [0.5, 0.37, 0.24]; if (d.color) return d.color; if (/white|cream|paper/.test(mat)) return [0.8, 0.79, 0.76]; if (/black|dark/.test(mat)) return [0.03, 0.03, 0.03]; return [0.35, 0.33, 0.3]; };
let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };

/** Triangles of the room in a tree of boxes. cast(o, d, far): distance and triangle of the first hit or null; free(o, d, far): nothing in between. */
export function tree(list, box, { but = /glass|shell_blocker|sheer|liv_water/ } = {}) {
  const T = []; list.forEach((s, m) => { if (but.test(`${s.name}|${s.mat}`)) return; const { pos: P, idx } = s; for (let t = 0; t < idx.length; t += 3) { let in0 = false; for (let k = 0; k < 3 && !in0; k++) { const o = idx[t + k] * 3; in0 = P[o] > box[0] && P[o] < box[1]; } if (!in0) { const l = [0, 1, 2].map((k) => P[idx[t + k] * 3]); if (Math.min(...l) > box[1] || Math.max(...l) < box[0]) continue; } T.push(m, t); } });
  const n = T.length / 2, V = new Float32Array(n * 9), C = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const { pos: P, idx } = list[T[i * 2]], t = T[i * 2 + 1]; for (let k = 0; k < 3; k++) for (let c = 0; c < 3; c++) { V[i * 9 + k * 3 + c] = P[idx[t + k] * 3 + c]; C[i * 3 + c] += P[idx[t + k] * 3 + c] / 3; } }
  const order = Uint32Array.from({ length: n }, (_, i) => i), B = [], N = [];           // B: six numbers a node, N: [left or first, right or -count]
  const build = (a, b) => {
    const at = N.length / 2; N.push(0, 0); const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], cl = [1e9, 1e9, 1e9], ch = [-1e9, -1e9, -1e9]; for (let i = a; i < b; i++) { const o = order[i]; for (let c = 0; c < 3; c++) { for (let k = 0; k < 3; k++) { const v = V[o * 9 + k * 3 + c]; if (v < lo[c]) lo[c] = v; if (v > hi[c]) hi[c] = v; } const v = C[o * 3 + c]; if (v < cl[c]) cl[c] = v; if (v > ch[c]) ch[c] = v; } } B.push(...lo, ...hi);
    if (b - a <= 4) { N[at * 2] = a; N[at * 2 + 1] = -(b - a); return at; } const ax = [0, 1, 2].reduce((x, c) => (ch[c] - cl[c] > ch[x] - cl[x] ? c : x), 0), part = Array.from(order.subarray(a, b)).sort((x, y) => C[x * 3 + ax] - C[y * 3 + ax]); order.set(part, a); const mid = (a + b) >> 1; N[at * 2] = build(a, mid); N[at * 2 + 1] = build(mid, b); return at;
  }; if (n) build(0, n); const stack = new Int32Array(128), hit = { t: 0, i: -1, u: 0, v: 0 };
  const cast = (ox, oy, oz, dx, dy, dz, far, any) => {
    let sp = 0, best = far, id = -1, bu = 0, bv = 0; stack[sp++] = 0; const ix = 1 / (dx || 1e-12), iy = 1 / (dy || 1e-12), iz = 1 / (dz || 1e-12);
    while (sp) {
      const q = stack[--sp], b = q * 6; let t0 = (B[b] - ox) * ix, t1 = (B[b + 3] - ox) * ix, lo = Math.min(t0, t1), hi = Math.max(t0, t1); t0 = (B[b + 1] - oy) * iy; t1 = (B[b + 4] - oy) * iy; lo = Math.max(lo, Math.min(t0, t1)); hi = Math.min(hi, Math.max(t0, t1)); t0 = (B[b + 2] - oz) * iz; t1 = (B[b + 5] - oz) * iz; lo = Math.max(lo, Math.min(t0, t1)); hi = Math.min(hi, Math.max(t0, t1)); if (hi < Math.max(lo, 0) || lo > best) continue;
      const c = N[q * 2 + 1]; if (c >= 0) { stack[sp++] = N[q * 2]; stack[sp++] = c; continue; }
      for (let i = N[q * 2], e = i - c; i < e; i++) { const o = order[i] * 9, e1x = V[o + 3] - V[o], e1y = V[o + 4] - V[o + 1], e1z = V[o + 5] - V[o + 2], e2x = V[o + 6] - V[o], e2y = V[o + 7] - V[o + 1], e2z = V[o + 8] - V[o + 2], px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x, det = e1x * px + e1y * py + e1z * pz; if (Math.abs(det) < 1e-14) continue; const f = 1 / det, sx = ox - V[o], sy = oy - V[o + 1], sz = oz - V[o + 2], u = f * (sx * px + sy * py + sz * pz); if (u < 0 || u > 1) continue; const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, v = f * (dx * qx + dy * qy + dz * qz); if (v < 0 || u + v > 1) continue; const t = f * (e2x * qx + e2y * qy + e2z * qz); if (t > 1e-4 && t < best) { if (any) return hit; best = t; id = order[i]; bu = u; bv = v; } }
    } if (id < 0) return null; hit.t = best; hit.i = id; hit.u = bu; hit.v = bv; return hit;
  }; return { cast, T, n };
}
/** Straight light of the panes at a point: {x, y0, y1, z0, z1, side: way the light goes along x, or axis 'y'}, radiance [r, g, b] each. */
export function straight(K, panes, p, n, many = 5) {
  let e = 0; for (const w of panes) { const nu = many, nv = many, dA = (w.b1 - w.b0) * (w.z1 - w.z0) / (nu * nv); for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
    const b = w.b0 + (w.b1 - w.b0) * (i + rnd()) / nu, z = w.z0 + (w.z1 - w.z0) * (j + rnd()) / nv, q = w.axis === 'y' ? [b, w.at, z] : [w.at, b, z], d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], r2 = d[0] * d[0] + d[1] * d[1] + d[2] * d[2], r = Math.sqrt(r2) || 1e-6; for (let c = 0; c < 3; c++) d[c] /= r; const a = n ? n[0] * d[0] + n[1] * d[1] + n[2] * d[2] : 1, c = -(w.axis === 'y' ? d[1] : d[0]) * w.side; if (a <= 0 || c <= 0) continue;
    if (K.cast(p[0] + (n ? n[0] * 0.004 : 0), p[1] + (n ? n[1] * 0.004 : 0), p[2] + (n ? n[2] * 0.004 : 0), d[0], d[1], d[2], r - 0.02, true)) continue; e += a * c / r2 * dA / Math.PI;
  } } return e;
}
/** Everything for the texels `list` of a map: Float32Array of three numbers a texel. say: what it does. */
export function panes(R, list, { panes: W, light = [1, 1, 1], box, rays = 20, more = 1.35 }, gather) {
  const { own, pos: p, nor: n } = R.A, K = tree(R.list, box), direct = new Float32Array(R.W * R.H), out = new Float32Array(R.W * R.H * 3); console.log(`    ${K.n} triangles, ${list.length} texels`);
  for (const i of list) direct[i] = straight(K, W, p.subarray(i * 3, i * 3 + 3), n.subarray(i * 3, i * 3 + 3));
  const A = R.list.map((s) => albedo(s.mat)), some = list.filter((i) => ((i % R.W) + ((i / R.W) | 0) * 2) % 5 === 0), b1 = new Float32Array(R.W * R.H * 3), at = (h) => { const s = R.list[K.T[h.i * 2]], t = K.T[h.i * 2 + 1], [a, b, c] = [s.idx[t], s.idx[t + 1], s.idx[t + 2]], w = 1 - h.u - h.v, x = Math.floor((s.uv1[a * 2] * w + s.uv1[b * 2] * h.u + s.uv1[c * 2] * h.v) * R.W), y = Math.floor((s.uv1[a * 2 + 1] * w + s.uv1[b * 2 + 1] * h.u + s.uv1[c * 2 + 1] * h.v) * R.H); return y * R.W + x; };
  for (const i of some) { const o = i * 3, N = [n[o], n[o + 1], n[o + 2]], u = Math.abs(N[2]) < 0.9 ? [N[1], -N[0], 0] : [0, N[2], -N[1]], l = Math.hypot(...u); for (let c = 0; c < 3; c++) u[c] /= l; const v = [N[1] * u[2] - N[2] * u[1], N[2] * u[0] - N[0] * u[2], N[0] * u[1] - N[1] * u[0]];
    for (let k = 0; k < rays; k++) { const r = Math.sqrt((k + rnd()) / rays), f = 2 * Math.PI * ((k * 0.61803 + rnd() * 0.3) % 1), a = r * Math.cos(f), b = r * Math.sin(f), c = Math.sqrt(1 - r * r), d = [0, 1, 2].map((q) => u[q] * a + v[q] * b + N[q] * c), h = K.cast(p[o] + N[0] * 0.004, p[o + 1] + N[1] * 0.004, p[o + 2] + N[2] * 0.004, d[0], d[1], d[2], 30, false); if (!h) continue; const e = direct[at(h)], m = A[K.T[h.i * 2]]; for (let q = 0; q < 3; q++) b1[o + q] += e * m[q] / rays; } }
  const soft = gather(R, b1, list, some, { sigma: 0.07, power: 3, far: 1 }), first = new Float32Array(R.W * R.H * 3); list.forEach((i) => { first[i * 3] = direct[i]; }); const clean = gather(R, first, list, list, { sigma: 0.025, power: 6, far: 0.5 });
  list.forEach((i, j) => { for (let c = 0; c < 3; c++) out[i * 3 + c] = (clean[j * 3] + soft[j * 3 + c] * more) * light[c]; }); return out;
}
