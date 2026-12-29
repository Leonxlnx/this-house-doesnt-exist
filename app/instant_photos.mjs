// What a room mirrors, for the small house of the first second: one small picture in all directions from its middle (six squares), taken with the finished files of build/instant (their corners, baked
// light, the sun), and the same picture softer and softer, as rough things see it. src/world/instant.js reads it like render/probes.js reads its photographs: with the walls of the room, so that a window
// stands in the floor where it belongs. Called by app/instant.mjs after the rooms and the sun; no card, no browser, about 3 s a picture.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { room as readRoom } from './src/world/instant_worker.js';
import { decodeBC6H } from './src/world/bc6h.js';
import { halfToFloat } from '../tools/lightmap_pack.mjs';

export const SIZE = 32, LEVELS = 5, FINE = 128;        // points along a square, sizes 32 .. 2, points along the square it is made of
/** place: three axes. free: the open air, seen without walls. */
const PLACES = [      // as render/probes.js: kitchen, dining and living are one space with a photograph each, and near the line between two of them both are mixed (beside: [room at smaller x, room at larger x])
  { id: 'f1_kitchen', rooms: ['f1_kitchen'], place: [4.0, 1.5, -8.6], space: 'open', beside: [null, 'f1_dining'] }, { id: 'f1_dining', rooms: ['f1_dining'], place: [7.7, 1.75, -7.4], space: 'open', beside: ['f1_kitchen', 'f1_living'] }, { id: 'f1_living', rooms: ['f1_living'], place: [12.6, 1.5, -8.9], space: 'open', beside: ['f1_dining', null] }, { id: 'f1_foyer', rooms: ['f1_foyer'], place: [5.8, 1.7, -2.6] }, { id: 'garage', rooms: ['garage'], place: [19.5, 1.9, -3.2] },
  { id: 'back', rooms: ['ext_yard', 'ext_house'], place: [9, 1.6, -19], free: true }, { id: 'front', rooms: ['ext_street'], place: [8, 1.4, 9], free: true },
];
// square by square as OpenGL has them: direction of a point (s, t), t downwards
const FACES = [[[0, 0, -1], [0, -1, 0], [1, 0, 0]], [[0, 0, 1], [0, -1, 0], [-1, 0, 0]], [[1, 0, 0], [0, 0, 1], [0, 1, 0]], [[1, 0, 0], [0, 0, -1], [0, -1, 0]], [[1, 0, 0], [0, -1, 0], [0, 0, 1]], [[-1, 0, 0], [0, -1, 0], [0, 0, -1]]];
const LIN = Float32Array.from({ length: 256 }, (_, i) => { const c = i / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
/** Mean colour of a layer of BC1 blocks out of its smallest size (one block). */
function mean(b, o) { const c = [b[o] | (b[o + 1] << 8), b[o + 2] | (b[o + 3] << 8)], un = (v) => [LIN[Math.round(((v >> 11) * 255) / 31)], LIN[Math.round((((v >> 5) & 63) * 255) / 63)], LIN[Math.round(((v & 31) * 255) / 31)]], A = un(c[0]), B = un(c[1]), P = c[0] > c[1] ? [A, B, A.map((v, i) => (2 * v + B[i]) / 3), A.map((v, i) => (v + 2 * B[i]) / 3)] : [A, B, A.map((v, i) => (v + B[i]) / 2), null], s = [0, 0, 0]; let n = 0; for (let i = 0; i < 16; i++) { const p = P[(b[o + 4 + (i >> 2)] >> ((i & 3) * 2)) & 3]; if (!p) continue; n++; for (let q = 0; q < 3; q++) s[q] += p[q]; } return n ? s.map((v) => v / n) : [0.2, 0.25, 0.1]; }
/** A room as plain numbers. */
export async function plainRoom(file) {
  const f = fs.readFileSync(file), g = zlib.gunzipSync(f), r = readRoom(g.buffer.slice(g.byteOffset, g.byteOffset + g.length)), V = r.vertices, n = r.corners, pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), lit = new Float32Array(n * 3), mat = new Uint16Array(n), map = new Uint8Array(n), I = new Int16Array(V.buffer), H = new Float32Array(65536); for (let i = 0; i < 0x7c00; i++) H[i] = halfToFloat(i);
  for (let i = 0, o = 0, w = 0; i < n; i++, o += 10, w += 3) {
    for (let q = 0; q < 3; q++) pos[w + q] = r.min[q] + (V[o + q] / 65535) * r.span[q]; mat[i] = V[o + 3] & 16383; map[i] = V[o + 3] & 32768 ? 0 : 1; let x = I[o + 4] / 32767, z = I[o + 5] / 32767; const y = 1 - Math.abs(x) - Math.abs(z); if (y < 0) { const a = (1 - Math.abs(z)) * (x >= 0 ? 1 : -1); z = (1 - Math.abs(x)) * (z >= 0 ? 1 : -1); x = a; } const l = Math.hypot(x, y, z) || 1; nor[w] = x / l; nor[w + 1] = y / l; nor[w + 2] = z / l;
    if (map[i]) { lit[w] = V[o + 8] / 65535; lit[w + 1] = V[o + 9] / 65535; } else { const q = (V[o + 8] | (V[o + 9] << 16)) >>> 0, s = 2 ** ((q >>> 27) - 24); lit[w] = (q & 511) * s; lit[w + 1] = ((q >>> 9) & 511) * s; lit[w + 2] = ((q >>> 18) & 511) * s; }
  }
  const pics = {}; for (const p of r.pictures) { let o = 0; for (let k = 0; k < p.levels - 1; k++) o += ((p.size >> k) ** 2 / 2) * p.layers; pics[p.size] = Array.from({ length: p.layers }, (_, l) => mean(p.data, o + l * 8)); }
  const col = new Float32Array(r.materials * 3); for (let m = 0; m < r.materials; m++) { const t = r.table.subarray(m * 12, m * 12 + 12), p = t[7] >= 0 ? pics[[512, 256, 128][Math.floor(t[7] / 256)]]?.[t[7] % 256] : null; for (let q = 0; q < 3; q++) col[m * 3 + q] = t[q] * (p ? p[q] : 1); }
  let light = null; if (r.light) { const px = decodeBC6H(r.light.data, r.light.w, r.light.h); light = { w: r.light.w, h: r.light.h, at: (u, v, o) => { const X = Math.min(r.light.w - 1, Math.max(0, Math.floor(u * r.light.w))), Y = Math.min(r.light.h - 1, Math.max(0, Math.floor(v * r.light.h))), i = (Y * r.light.w + X) * 4; o[0] = H[px[i]]; o[1] = H[px[i + 1]]; o[2] = H[px[i + 2]]; } }; }
  return { pos, nor, lit, mat, map, col, light, idx: r.wide ? new Uint32Array(r.index.buffer, r.index.byteOffset, r.index.byteLength / 4) : r.index, min: r.min, max: r.min.map((v, q) => v + r.span[q]) };
}
/** The garden behind a window, seen from a room: the panes and the bright haze take most of its green (measured against pictures of the app: a sheen on the floor is nearly white). Colour, share, and brighter: with the numbers of the garden alone the sheen before a door was half as strong. */
const PALE = [0.99, 1, 1.07, 0.96, 1.35];
/** One more when photographs are made in another way. */
export const SHOT = 5;
/** The photo of the sky from the horizon up, [points round, points up], as the page shows it: [azimuth as render/sky.js, height even over the angle, first row at the horizon], one word a point (9995). */
export const SKY = [512, 128];
export function skyOf(b, gain = 1, turn = 0) {
  let o = 0; const line = () => { let s = ''; while (b[o] !== 10) s += String.fromCharCode(b[o++]); o++; return s; }; let size = null; for (let i = 0; i < 40 && !size; i++) size = line().match(/^-Y (\d+) \+X (\d+)$/); if (!size) throw new Error('not a picture of the kind .hdr'); const H = +size[1], W = +size[2], px = new Uint8Array(W * H * 4), row = new Uint8Array(W * 4);
  for (let y = 0; y < H; y++) { if (b[o] !== 2 || b[o + 1] !== 2 || b[o + 2] & 128) { px.set(b.subarray(o, o + (H - y) * W * 4), y * W * 4); break; } o += 4; for (let c = 0; c < 4; c++) for (let x = 0; x < W; ) { let n = b[o++]; if (n > 128) { n -= 128; const v = b[o++]; while (n--) row[c * W + x++] = v; } else while (n--) row[c * W + x++] = b[o++]; } for (let x = 0; x < W; x++) for (let c = 0; c < 4; c++) px[(y * W + x) * 4 + c] = row[c * W + x]; }
  const [w, h] = SKY, out = new Uint32Array(w * h), step = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const s = [0, 0, 0]; let m = 0; const y0 = H / 2 - ((j + 1) / h) * (H / 2), y1 = H / 2 - (j / h) * (H / 2), k = turn / (2 * Math.PI), x0 = (i / w - k) * W, x1 = ((i + 1) / w - k) * W; for (let y = Math.floor(y0); y < y1 - 1e-6; y++) for (let x = Math.floor(x0); x < x1 - 1e-6; x++) { const q = (Math.max(0, y) * W + ((x % W) + W) % W) * 4, e = px[q + 3] ? 2 ** (px[q + 3] - 136) : 0; for (let c = 0; c < 3; c++) s[c] += Math.min(px[q + c] * e * gain, 24); m++; } let [r, g, u] = s.map((v) => v / m);
    // render/sky.js, summer(): blue as a phone shows it, white clouds with cool undersides
    const d = Math.max(u - Math.min(r, g), 0); r -= 0.03 * d; g += 0.08 * d; const a = Math.max(r - u, 0), pink = Math.max(0.5 * (r + u) - g, 0), calm = (1 - step(0.25, 0.55, a / Math.max(r, 1e-5))) * (1 - step(1.1, 1.35, u / Math.max(r, 1e-5))); out[j * w + i] = enc(r + calm * (-0.55 * a - 0.4 * pink), g + calm * (-0.1 * a + 0.8 * pink), u + calm * (0.45 * a - 0.2 * pink));
  }
  return out;
}
/** Radiance in all directions from `eye`: Float32Array 6 x N x N x 3. sunAt(x, y, z): share of the sun there. */
export function photograph(list, eye, { sunAt, toSun, sun, N = FINE, pale = null, sky = null }) {
  const dome = (d, l, h, o) => { const i = Math.floor((Math.atan2(d[2], d[0]) / (2 * Math.PI) + 0.5) * SKY[0]) % SKY[0], j = Math.min(SKY[1] - 1, Math.floor((Math.asin(Math.min(h, 1)) / (Math.PI / 2)) * SKY[1])), q = sky[j * SKY[0] + i], s = 2 ** ((q >>> 27) - 24); void l; o[0] = (q & 511) * s; o[1] = ((q >>> 9) & 511) * s; o[2] = ((q >>> 18) & 511) * s; return o; };
  const out = new Float32Array(6 * N * N * 3), zb = new Float32Array(N * N), ib = new Int32Array(N * N), rb = new Uint8Array(N * N), NEAR = 0.05, q = new Float64Array(9), px = new Float64Array(4), py = new Float64Array(4), pz = new Float64Array(4), L = [0, 0, 0];
  for (let f = 0; f < 6; f++) {
    const [S, T, D] = FACES[f], ax = (q) => q.findIndex((x) => x !== 0), sg = (q) => q[ax(q)]; zb.fill(0); ib.fill(-1); const [iu, iv, id, su, sv, sd] = [ax(S), ax(T), ax(D), sg(S), sg(T), sg(D)], eu = eye[iu], ev = eye[iv], ed = eye[id];
    list.forEach((R, ri) => {
      if ((sd > 0 ? R.max[id] - ed : ed - R.min[id]) < NEAR) return; const { pos, idx } = R, nt = idx.length;
      for (let t = 0; t < nt; t += 3) {
        const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, da = (pos[a + id] - ed) * sd, db = (pos[b + id] - ed) * sd, dc = (pos[c + id] - ed) * sd; if (da < NEAR && db < NEAR && dc < NEAR) continue; const ua = (pos[a + iu] - eu) * su, ub = (pos[b + iu] - eu) * su, uc = (pos[c + iu] - eu) * su, va = (pos[a + iv] - ev) * sv, vb = (pos[b + iv] - ev) * sv, vc = (pos[c + iv] - ev) * sv; if ((ua > da && ub > db && uc > dc) || (-ua > da && -ub > db && -uc > dc) || (va > da && vb > db && vc > dc) || (-va > da && -vb > db && -vc > dc)) continue;
        q[0] = ua; q[1] = va; q[2] = da; q[3] = ub; q[4] = vb; q[5] = db; q[6] = uc; q[7] = vc; q[8] = dc; let m = 0; const put = (x, y, z) => { px[m] = ((x / z + 1) * N) / 2; py[m] = ((y / z + 1) * N) / 2; pz[m++] = 1 / z; };
        for (let k = 0; k < 3; k++) { const g = k * 3, h = ((k + 1) % 3) * 3, d0 = q[g + 2], d1 = q[h + 2]; if (d0 >= NEAR) put(q[g], q[g + 1], d0); if (d0 >= NEAR !== d1 >= NEAR) { const s = (NEAR - d0) / (d1 - d0); put(q[g] + (q[h] - q[g]) * s, q[g + 1] + (q[h + 1] - q[g + 1]) * s, NEAR); } }
        for (let e = 2; e < m; e++) {
          const x0 = px[0], y0 = py[0], x1 = px[e - 1], y1 = py[e - 1], x2 = px[e], y2 = py[e], area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); if (area === 0) continue; const inv = 1 / area, lx = Math.max(0, Math.ceil(Math.min(x0, x1, x2) - 0.5)), hx = Math.min(N - 1, Math.floor(Math.max(x0, x1, x2) - 0.5)), ly = Math.max(0, Math.ceil(Math.min(y0, y1, y2) - 0.5)), hy = Math.min(N - 1, Math.floor(Math.max(y0, y1, y2) - 0.5));
          for (let y = ly; y <= hy; y++) for (let x = lx; x <= hx; x++) { const w0 = ((x1 - x - 0.5) * (y2 - y - 0.5) - (x2 - x - 0.5) * (y1 - y - 0.5)) * inv, w1 = ((x2 - x - 0.5) * (y0 - y - 0.5) - (x0 - x - 0.5) * (y2 - y - 0.5)) * inv, w2 = 1 - w0 - w1; if (w0 < 0 || w1 < 0 || w2 < 0) continue; const z = w0 * pz[0] + w1 * pz[e - 1] + w2 * pz[e], o = y * N + x; if (z > zb[o]) { zb[o] = z; ib[o] = t; rb[o] = ri; } }
        }
      }
    });
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const s = (2 * (x + 0.5)) / N - 1, t = (2 * (y + 0.5)) / N - 1, dir = [0, 1, 2].map((k) => S[k] * s + T[k] * t + D[k]), o = y * N + x, w = (f * N * N + o) * 3;
      if (ib[o] < 0) { const l = Math.hypot(...dir), h = dir[1] / l; if (h < 0) { out[w] = 0.25; out[w + 1] = 0.27; out[w + 2] = 0.25; } else if (sky) { dome(dir, l, h, L); const g = pale ? PALE[4] : 1; for (let c = 0; c < 3; c++) out[w + c] = Math.min(L[c] * g, 24); } else { const k = Math.sqrt(h), g = pale ? PALE[4] : 1; out[w] = 1.15 + (0.42 - 1.15) * k; out[w + 1] = 1.25 + (0.68 - 1.25) * k; out[w + 2] = 1.35 + (1.2 - 1.35) * k; for (let c = 0; c < 3; c++) out[w + c] *= g; } continue; }
      const R = list[rb[o]], z = 1 / zb[o], p = dir.map((k, c) => eye[c] + k * z), i = ib[o], [A, B, C] = [R.idx[i] * 3, R.idx[i + 1] * 3, R.idx[i + 2] * 3], P = R.pos, e1 = [0, 1, 2].map((k) => P[B + k] - P[A + k]), e2 = [0, 1, 2].map((k) => P[C + k] - P[A + k]), g = [0, 1, 2].map((k) => p[k] - P[A + k]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      const d00 = dot(e1, e1), d01 = dot(e1, e2), d11 = dot(e2, e2), d20 = dot(g, e1), d21 = dot(g, e2), den = d00 * d11 - d01 * d01 || 1e-12; let wb = (d11 * d20 - d01 * d21) / den, wc = (d00 * d21 - d01 * d20) / den; wb = Math.min(1, Math.max(0, wb)); wc = Math.min(1 - wb, Math.max(0, wc)); const wa = 1 - wb - wc, m = R.mat[A / 3] * 3;
      for (let k = 0; k < 3; k++) L[k] = R.lit[A + k] * wa + R.lit[B + k] * wb + R.lit[C + k] * wc; if (R.map[A / 3] && R.light) R.light.at(L[0], L[1], L);
      let nx = R.nor[A] * wa + R.nor[B] * wb + R.nor[C] * wc, ny = R.nor[A + 1] * wa + R.nor[B + 1] * wb + R.nor[C + 1] * wc, nz = R.nor[A + 2] * wa + R.nor[B + 2] * wb + R.nor[C + 2] * wc; const nn = Math.hypot(nx, ny, nz) || 1; nx /= nn; ny /= nn; nz /= nn; if (nx * dir[0] + ny * dir[1] + nz * dir[2] > 0) { nx = -nx; ny = -ny; nz = -nz; } const nl = nx * toSun[0] + ny * toSun[1] + nz * toSun[2], v = nl > 0 ? nl * sunAt(p[0] + nx * 0.03, p[1] + ny * 0.03, p[2] + nz * 0.03) * 0.31831 : 0; for (let k = 0; k < 3; k++) out[w + k] = R.col[m + k] * (L[k] + sun[k] * v); if (pale && pale[rb[o]]) { const l = out[w] * 0.2126 + out[w + 1] * 0.7152 + out[w + 2] * 0.0722; for (let k = 0; k < 3; k++) out[w + k] = PALE[4] * (out[w + k] + (l * PALE[k] - out[w + k]) * PALE[3]); }
    }
  }
  return out;
}
const dirs = (S) => { const a = new Float32Array(6 * S * S * 4); let i = 0; for (let f = 0; f < 6; f++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++, i += 4) { const s = (2 * (x + 0.5)) / S - 1, t = (2 * (y + 0.5)) / S - 1, l = Math.hypot(1, s, t); for (let k = 0; k < 3; k++) a[i + k] = (FACES[f][0][k] * s + FACES[f][1][k] * t + FACES[f][2][k]) / l; a[i + 3] = 1 / (l * l * l); } return a; };
const halve = (a, N, S) => { const q = N / S, o = new Float32Array(6 * S * S * 3); for (let f = 0; f < 6; f++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) for (let c = 0; c < 3; c++) { let s = 0; for (let j = 0; j < q; j++) for (let i = 0; i < q; i++) s += a[(f * N * N + (y * q + j) * N + x * q + i) * 3 + c]; o[(f * S * S + y * S + x) * 3 + c] = s / (q * q); } return o; };
/** Which roughness a size shows: the one of instant.js (lod = (LEVELS - 1) * r * (2 - r)). */
export const roughOf = (k) => 1 - Math.sqrt(1 - Math.min(k / (LEVELS - 1), 1));
/** All sizes, softer and softer: [Float32Array]. */
export function soften(fine, N = FINE) {
  const base = halve(fine, N, SIZE), D = dirs(SIZE), out = [base], n = 6 * SIZE * SIZE;
  for (let k = 1; k < LEVELS; k++) { const S = SIZE >> k, T = dirs(S), a = Math.max(roughOf(k) ** 2, 0.02), a2 = a * a, o = new Float32Array(6 * S * S * 3); for (let i = 0; i < 6 * S * S; i++) { const x = T[i * 4], y = T[i * 4 + 1], z = T[i * 4 + 2]; let r = 0, g = 0, b = 0, w = 0; for (let j = 0; j < n; j++) { const nl = x * D[j * 4] + y * D[j * 4 + 1] + z * D[j * 4 + 2]; if (nl <= 0.001) continue; const h2 = (1 + nl) / 2, e = h2 * (a2 - 1) + 1, m = (nl * D[j * 4 + 3]) / (e * e); r += base[j * 3] * m; g += base[j * 3 + 1] * m; b += base[j * 3 + 2] * m; w += m; } o[i * 3] = r / w; o[i * 3 + 1] = g / w; o[i * 3 + 2] = b / w; } out.push(o); }
  return out;
}
/** Every place a photograph is taken from: {id, rooms, place, free}. */
export function placesOf(index, boxes) { const all = PLACES.filter((p) => p.rooms.some((id) => index.rooms[id])); for (const id of Object.keys(index.rooms)) if (!all.some((p) => p.rooms.includes(id))) { const b = boxes.find((x) => x[6] === id); if (b) all.push({ id, rooms: [id], place: [(b[0] + b[3]) / 2, Math.max(b[1], id === 'f3_loft' ? 6.5 : b[1]) + 1.75, (b[2] + b[5]) / 2] }); } return all; }
/** The rooms that can be in it. */
export const nearOf = (own, links) => new Set([...own, ...own.flatMap((id) => links(id)), 'ext_yard', 'ext_house', 'ext_street']);
const enc = (r, g, b) => { const m = Math.max(r, g, b, 0); if (!(m > 1e-9)) return 0; let e = Math.max(-16, Math.floor(Math.log2(Math.min(m, 65000)))) + 1, d = 2 ** (e - 9); if (Math.round(m / d) > 511) { d *= 2; e++; } const q = (v) => Math.min(511, Math.max(0, Math.round(v / d))); return (q(r) | (q(g) << 9) | (q(b) << 18) | ((e + 15) << 27)) >>> 0; };
/** All photographs: {data: Uint32Array one after the other, list: [{rooms, place, box}]}. */
export async function photos(index, suns, dir, { boxes, links, only = null, sky = null, log = () => {} }) {
  const all = placesOf(index, boxes), have = new Map(), get = async (id) => { if (!have.has(id)) have.set(id, index.rooms[id] ? await plainRoom(path.join(dir, index.rooms[id].file)) : null); return have.get(id); }, F = index.sun.frames, [d0, d1] = index.sun.deep;
  const sunAt = (x, y, z) => { for (let i = 0; i < F.length; i++) { const f = F[i], u = (x * f.x[0] + y * f.x[1] + z * f.x[2] - f.lo[0]) / (f.hi[0] - f.lo[0]), v = (x * f.y[0] + y * f.y[1] + z * f.y[2] - f.lo[1]) / (f.hi[1] - f.lo[1]); if (u <= 0.004 || v <= 0.004 || u >= 0.996 || v >= 0.996) continue; return ((x * f.d[0] + y * f.d[1] + z * f.d[2] - d0) / (d1 - d0)) * 65535 + (i ? 60 : 8) >= suns[i][Math.floor(v * f.size) * f.size + Math.floor(u * f.size)] ? 1 : 0; } return 1; };
  const words = [], list = []; for (const p of all) {
    const own = p.rooms.filter((id) => index.rooms[id]); if (!own.length) continue; if (only && !only.includes(p.id)) continue; const room = p.space ? all.filter((x) => x.space === p.space).flatMap((x) => x.rooms) : own, near = nearOf(room, links), t = Date.now(), rs = []; for (const id of near) { const r = await get(id); if (r) rs.push(r); }
    const s = soften(photograph(rs, p.place, { sunAt, toSun: F[0].d, sun: index.sky.sun, sky, pale: p.free ? null : [...near].filter((id) => have.get(id)).map((id) => id.startsWith('ext_')) })), b = boxes.filter((x) => room.includes(x[6])), box = p.free || !b.length ? null : [0, 1, 2].map((k) => Math.min(...b.map((x) => x[k]))).concat([3, 4, 5].map((k) => Math.max(...b.map((x) => x[k])))); for (const a of s) { const w = new Uint32Array(a.length / 3); for (let i = 0; i < w.length; i++) w[i] = enc(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]); words.push(w); }
    const mine = boxes.find((x) => x[6] === own[0]); list.push({ rooms: own, place: p.place, box, ...(p.beside && mine ? { beside: { rooms: p.beside, x: [mine[0], mine[3]] } } : null) }); log(`photograph ${p.id}: ${rs.length} rooms, ${((Date.now() - t) / 1000).toFixed(1)} s`);
  }
  const data = new Uint32Array(words.reduce((n, w) => n + w.length, 0)); let o = 0; for (const w of words) { data.set(w, o); o += w.length; } return { data, list, size: SIZE, levels: LEVELS };
}
