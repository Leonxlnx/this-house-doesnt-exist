// Where dust settles, where hands, feet and water get to, and the single marks in one room: only the numbers, everything that is drawn stands in wear.js and wear_marks.js.
// The same room gives the same numbers. So app/made.mjs runs this once for the whole house (build/made, picked up in wear.js by finished()), and the page only computes a room that has changed since.
// Whoever changes anything here, in wear_marks.js or in wear.json: node app/made.mjs wear. Until then the page computes all of it, as before 28 Dec (about 2.7 s in slices).
import * as THREE from 'three';
import { OUTSIDE } from '../world/plan.js';
import HOUSE from '../../../spec/house.json' with { type: 'json' };
import TABLE from './wear.json' with { type: 'json' };
import { CELL, layMark, placeMarks, volume } from './wear_marks.js';

const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const re = (s) => new RegExp(s, 'i'), STUFF = TABLE.stuff.map(([p, tag]) => [re(p), tag]), _p = new THREE.Vector3(), _m = new THREE.Matrix4();

/** What the untidiness of the house (world/tidy.js, 0 to 5) leaves of dust, prints and marks: share(what), and the kinds of single marks that are not there at all. */
export function tidiness(sys) {
  const n = sys?.world?.tidy?.level ?? 5, M = TABLE.mess ?? {}; return { level: n, share: (k) => M[k]?.[n] ?? 1, without: new Set(Object.entries(M.from ?? {}).filter(([, from]) => from > n).map(([k]) => k)) };
}

// ================================================================ where a place is: the field of the house
/** Empty field around the boxes of a plan, with room for the marks behind it. */
export function createField(bounds, made = null) {
  const lo = [bounds.min.x - 0.375, Math.max(bounds.min.y - 0.35, -1.2), bounds.min.z - 0.375], hi = [bounds.max.x + 0.375, Math.min(bounds.max.y + 0.2, 9.4), bounds.max.z + 0.375];
  const n = [0, 1, 2].map((i) => 2 * Math.ceil((hi[i] - lo[i]) / CELL[i] / 2)), vol = volume(n), data = made ?? new Uint8Array(n[0] * n[1] * vol.depth * 4); return { lo, n, vol, data, touched: null };
}
/** Leaves the browser some air: true when this piece of work took long enough. */
export function clock(ms = 2.5) { let t = performance.now(); return { due: () => performance.now() - t > ms, go: () => { t = performance.now(); } }; }

/**
 * Fills the part of the field that belongs to a room.
 * boxes: [{min, max, floor, ceil}] of the room, meshes: [{geometry, matrixWorld, stair}] everything that stays where it is,
 * hot: [{x, y, z, r, k}] handles and switches, wet: [{x, y, z, r, down}] taps, goals: [[x, z, weight]] places people walk to.
 * A generator: yields when it has worked for a few milliseconds. Returns {box: changed cells [i0, j0, k0, i1, j1, k1], cells: what placeMarks needs}.
 */
export function* roomField(field, { boxes, meshes, hot = [], wet = [], goals = [] }) {
  const { lo, n: G, data } = field, t = clock(), a0 = [0, 1, 2].map((i) => Math.min(...boxes.map((b) => b.min.getComponent(i)))), a1 = [0, 1, 2].map((i) => Math.max(...boxes.map((b) => b.max.getComponent(i))));
  const i0 = a0.map((v, i) => clamp(Math.floor((v - 0.2 - lo[i]) / CELL[i]), 0, G[i] - 1)), i1 = a1.map((v, i) => clamp(Math.ceil((v + 0.2 - lo[i]) / CELL[i]), 1, G[i]));
  const nx = i1[0] - i0[0], ny = i1[1] - i0[1], nz = i1[2] - i0[2], n = nx * ny * nz, sx = 1, sz = nx, sy = nx * nz, ox = lo[0] + i0[0] * CELL[0], oy = lo[1] + i0[1] * CELL[1], oz = lo[2] + i0[2] * CELL[2];
  const X = (i) => ox + (i + 0.5) * CELL[0], Y = (j) => oy + (j + 0.5) * CELL[1], Z = (k) => oz + (k + 0.5) * CELL[2];
  const flags = new Uint8Array(n);       // 1 solid, 2 looks up, 4 stair, 8 inside of the room, 16 reached through open air
  const level = new Float32Array(n);     // height above the floor
  // where the largest upright or level surface of a cell lies, per side it looks to: place inside the cell and its share, and the second largest (a running vote)
  const face = new Uint8Array(6 * n), area = new Uint16Array(6 * n), face2 = new Uint8Array(6 * n), area2 = new Uint16Array(6 * n);
  for (const b of [...boxes].sort((p, q) => p.floor - q.floor)) for (let j = 0; j < ny; j++) {
    const y = Y(j); if (y < b.min.y - 0.1 || y > b.max.y + 0.1) continue;
    for (let k = 0; k < nz; k++) { const z = Z(k); if (z < b.min.z - 0.16 || z > b.max.z + 0.16) continue; for (let i = 0; i < nx; i++) { const x = X(i); if (x < b.min.x - 0.16 || x > b.max.x + 0.16) continue; const c = j * sy + k * sz + i; flags[c] |= 8; level[c] = y - b.floor; } }
  }
  yield;

  // ---- solids: points on every triangle, closer than the cells
  t.go();
  for (const m of meshes) {
    const pos = m.geometry.attributes.position, idx = m.geometry.index, count = idx ? idx.count : pos.count, e = m.matrixWorld.elements, V = new Float32Array(pos.count * 3), src = pos.isInterleavedBufferAttribute || pos.normalized || pos.itemSize !== 3 ? null : pos.array, I = idx ? idx.array : null, bit = 1 | 2 | (m.stair ? 4 : 0);
    // corners in cells
    for (let q = 0, o = 0; q < pos.count; q++, o += 3) {
      const x = src ? src[o] : pos.getX(q), y = src ? src[o + 1] : pos.getY(q), z = src ? src[o + 2] : pos.getZ(q);
      V[o] = (e[0] * x + e[4] * y + e[8] * z + e[12] - ox) / CELL[0]; V[o + 1] = (e[1] * x + e[5] * y + e[9] * z + e[13] - oy) / CELL[1]; V[o + 2] = (e[2] * x + e[6] * y + e[10] * z + e[14] - oz) / CELL[2];
      if ((q & 8191) === 8191 && t.due()) { yield; t.go(); }
    }
    for (let q = 0; q + 2 < count; q += 3) {
      if ((q & 4095) === 0 && t.due()) { yield; t.go(); }
      const a = (I ? I[q] : q) * 3, b = (I ? I[q + 1] : q + 1) * 3, c = (I ? I[q + 2] : q + 2) * 3, ax = V[a], ay = V[a + 1], az = V[a + 2], ex = V[b] - ax, ey = V[b + 1] - ay, ez = V[b + 2] - az, fx = V[c] - ax, fy = V[c + 1] - ay, fz = V[c + 2] - az;
      let cx = (ey * fz - ez * fy) * 0.8, cy = ez * fx - ex * fz, cz = (ex * fy - ey * fx) * 0.8; const len = Math.sqrt(cx * cx + cy * cy + cz * cz); if (len < 1e-9) continue; cx /= len; cy /= len; cz /= len;      // 0.8: cells are lower than wide
      const l = Math.max(ex * ex + ey * ey + ez * ez, fx * fx + fy * fy + fz * fz, (ex - fx) ** 2 + (ey - fy) ** 2 + (ez - fz) ** 2), n1 = l < 0.36 ? 1 : Math.min(200, Math.ceil(Math.sqrt(l) / 0.6)), f = cy > 0.7 ? bit : 1, bx = ax - cx * 0.04, by = ay - cy * 0.04, bz = az - cz * 0.04, along = cx > 0.96 || cx < -0.96 ? 0 : cy > 0.96 || cy < -0.96 ? 1 : cz > 0.96 || cz < -0.96 ? 2 : 3, plus = (along === 0 ? cx : along === 1 ? cy : cz) > 0, side = (along * 2 + (plus ? 1 : 0)) * n, share = Math.min(20000, Math.max(1, Math.round(len * 1562 / (n1 * (n1 + 1)))));          // in 1e-5 m2 per point
      for (let u = 0; u < n1; u++) for (let v = 0; v < n1 - u; v++) {
        const p = (u + 0.3333) / n1, w = (v + 0.3333) / n1, i = Math.floor(bx + ex * p + fx * w), j = Math.floor(by + ey * p + fy * w), k = Math.floor(bz + ez * p + fz * w);
        if (i < 0 || j < 0 || k < 0 || i >= nx || j >= ny || k >= nz) continue; flags[j * sy + k * sz + i] |= f;
        if (along < 3) {
          const o = side + j * sy + k * sz + i, at = clamp(Math.round(((along === 0 ? ax + ex * p + fx * w - i : along === 1 ? ay + ey * p + fy * w - j : az + ez * p + fz * w - k) + 0.1) * 212), 0, 255);
          if (area[o] === 0 || Math.abs(at - face[o]) < 5) { face[o] = at; area[o] = Math.min(65000, area[o] + share); }
          else if (area2[o] === 0 || Math.abs(at - face2[o]) < 5) { face2[o] = at; area2[o] = Math.min(65000, area2[o] + share); if (area2[o] > area[o]) { const x = face[o], y = area[o]; face[o] = face2[o]; area[o] = area2[o]; face2[o] = x; area2[o] = y; } }
          else area2[o] = area2[o] > share ? area2[o] - share : 0;
        }
      }
    }
  }
  yield; t.go();

  // ---- open air: everything that can be reached from below the ceiling without going through anything. Closed cupboards are not.
  const queue = new Int32Array(n); let head = 0, tail = 0;
  for (const b of boxes) { const j = Math.round((b.ceil - 0.3 - oy) / CELL[1] - 0.5); if (j < 0 || j >= ny) continue; for (let c = j * sy; c < (j + 1) * sy; c++) if ((flags[c] & 25) === 8) { flags[c] |= 16; queue[tail++] = c; } }
  while (head < tail) {
    const c = queue[head++], i = c % nx, k = Math.floor((c % sy) / nx), j = Math.floor(c / sy);
    if (i > 0) step(c - sx); if (i < nx - 1) step(c + sx); if (k > 0) step(c - sz); if (k < nz - 1) step(c + sz); if (j > 0) step(c - sy); if (j < ny - 1) step(c + sy);
    if ((head & 16383) === 0 && t.due()) { yield; t.go(); }
  }
  function step(c) { if ((flags[c] & 25) === 8) { flags[c] |= 16; queue[tail++] = c; } }

  // ---- free height above, distance to the nearest upright thing at the same height, width of the gap a place lies in
  const up = new Uint8Array(n), near = new Uint8Array(n), wide = new Uint8Array(n), row = new Uint8Array(Math.max(nx, nz));
  for (let c = n - 1; c >= 0; c--) up[c] = flags[c] & 1 ? 0 : c + sy < n ? Math.min(60, up[c + sy] + 1) : 60;
  yield; t.go();
  for (let j = 0; j < ny; j++) {
    const o = j * sy; for (let c = o; c < o + sy; c++) near[c] = flags[c] & 1 ? 0 : 60;
    for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) { const c = o + k * sz + i; let v = near[c]; if (i) v = Math.min(v, near[c - 1] + 3); if (k) { v = Math.min(v, near[c - sz] + 3); if (i) v = Math.min(v, near[c - sz - 1] + 4); if (i < nx - 1) v = Math.min(v, near[c - sz + 1] + 4); } near[c] = v; }
    for (let k = nz - 1; k >= 0; k--) for (let i = nx - 1; i >= 0; i--) { const c = o + k * sz + i; let v = near[c]; if (i < nx - 1) v = Math.min(v, near[c + 1] + 3); if (k < nz - 1) { v = Math.min(v, near[c + sz] + 3); if (i) v = Math.min(v, near[c + sz - 1] + 4); if (i < nx - 1) v = Math.min(v, near[c + sz + 1] + 4); } near[c] = v; }
    for (let k = 0; k < nz; k++) { for (let i = 0; i < nx; i++) row[i] = near[o + k * sz + i]; for (let i = 0; i < nx; i++) { let v = 0; for (let d = -3; d <= 3; d++) if (i + d >= 0 && i + d < nx) v = Math.max(v, row[i + d]); wide[o + k * sz + i] = v; } }
    for (let i = 0; i < nx; i++) { for (let k = 0; k < nz; k++) row[k] = wide[o + k * sz + i]; for (let k = 0; k < nz; k++) { let v = 0; for (let d = -3; d <= 3; d++) if (k + d >= 0 && k + d < nz) v = Math.max(v, row[k + d]); wide[o + k * sz + i] = v; } }
    if (t.due()) { yield; t.go(); }
  }

  const lane = yield* walkways({ goals, nx, nz, ny, sy, flags, level, near, ox, oz }); t.go();

  // ---- the four numbers of every place in the open air
  const R = new Float32Array(n), H = new Float32Array(n), W = new Float32Array(n), S = new Float32Array(n), stairs = new Uint8Array(nx * nz);
  for (let c = 0; c < n; c++) if (flags[c] & 4 && level[c] > 0.12) { const p = c % sy, i = p % nx, k = (p - i) / nx; for (let v = -2; v <= 2; v++) for (let u = -2; u <= 2; u++) if (i + u >= 0 && i + u < nx && k + v >= 0 && k + v < nz) stairs[p + v * nx + u] = 1; }
  // on a stair everything counts from the step below: the handrail is at the height of a hand, not at the ceiling
  { const step = new Float32Array(nx * nz).fill(-1e3), on = []; for (let p = 0; p < sy; p++) if (stairs[p]) on.push(p);
    if (on.length) for (let j = 0; j < ny; j++) { const o = j * sy; for (const p of on) if (flags[o + p] & 4) step[p] = Y(j); for (const p of on) { let v = step[p]; const i = p % nx, k = (p - i) / nx; for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) if (i + a >= 0 && i + a < nx && k + b >= 0 && k + b < nz) v = Math.max(v, step[p + b * nx + a]); if (v > -1e2) level[o + p] = Math.min(level[o + p], Y(j) - v + 0.05); } if (t.due()) { yield; t.go(); } } }
  for (let c = 0; c < n; c++) {
    if ((c & 8191) === 0 && t.due()) { yield; t.go(); }
    if (!(flags[c] & 16)) continue;
    const h = level[c] - 0.05, p = c % sy, d = Math.max(0, near[c] / 3 - 1) * 0.125, edge = Math.exp(-d / 0.1), close = Math.exp(-d / 0.32), free = up[c] * 0.1, cover = 1 - smooth(0.25, 0.75, free), gap = 1 - smooth(1.1, 2.6, wide[c] / 3);
    let dust;
    if (h < 0.09) dust = 0.02 + 0.15 * edge + 0.06 * close + 0.32 * cover * (1 - lane[p]) + 0.12 * gap;                    // the floor: corners, under and behind things
    else if (h < 0.32) dust = 0.12 + 0.42 * edge + 0.25 * gap;                                                              // top of the baseboard
    else {
      const low = 0.05 + 0.16 * edge + 0.36 * cover * close + 0.12 * gap, mid = 0.12 + 0.22 * close + 0.11 * edge + 0.15 * cover, m = low + (mid - low) * smooth(0.92, 1.2, h);     // tables are wiped, shelves now and then
      dust = m + ((0.44 + 0.38 * close + 0.20 * edge) * (1 - 0.42 * cover) - m) * smooth(1.5, 2.0, h);                                                            // nobody sees what is up there: thick at the wall, thin at the front edge
    }
    R[c] = dust;
    const band = smooth(0.55, 0.85, h) * (1 - smooth(1.45, 1.95, h)); H[c] = 0.05 * band;
    W[c] = h < 0.3 ? lane[p] * (h < 0.1 ? 1 : 1 - smooth(0.1, 0.3, h) * 0.8) + (h > 0.0 && h < 0.25 ? 0.22 * edge : 0) : 0; if (stairs[p] && h > 0.05) W[c] = Math.max(W[c], 0.62 * (0.45 + 0.55 * smooth(0.0, 0.35, d)));
  }
  const around = (list, fn) => { for (const q of list) { const rx = q.r + 0.1, dn = q.down ?? q.r, ii = [q.x - rx, q.x + rx].map((v) => Math.round((v - ox) / CELL[0] - 0.5)), jj = [q.y - dn, q.y + q.r].map((v) => Math.round((v - oy) / CELL[1] - 0.5)), kk = [q.z - rx, q.z + rx].map((v) => Math.round((v - oz) / CELL[2] - 0.5)); for (let j = Math.max(0, jj[0]); j <= Math.min(ny - 1, jj[1]); j++) for (let k = Math.max(0, kk[0]); k <= Math.min(nz - 1, kk[1]); k++) for (let i = Math.max(0, ii[0]); i <= Math.min(nx - 1, ii[1]); i++) fn(j * sy + k * sz + i, q, X(i) - q.x, Y(j) - q.y, Z(k) - q.z); } };
  around(hot, (c, q, x, y, z) => { if (flags[c] & 8) H[c] = Math.max(H[c], (q.k ?? 1) * Math.exp(-(x * x + y * y + z * z) / (q.r * q.r * 0.6))); });
  around(wet, (c, q, x, y, z) => { if (!(flags[c] & 8)) return; const d = Math.hypot(x, z); S[c] = Math.max(S[c], Math.min(1, 1.15 * Math.exp(-((d / (0.42 * q.r)) ** 2)) + 0.14 * (1 - smooth(0.5 * q.r, q.r, d)))); });
  for (let c = 0; c < n; c++) if (S[c] > 0) R[c] *= 1 - 0.95 * smooth(0.1, 0.7, S[c]);            // where water runs nothing stays
  yield; t.go();

  // ---- the surfaces lie inside of solid cells: those take the numbers of the air in front of them, dust that of the air above
  const known = new Uint8Array(n); for (let c = 0; c < n; c++) known[c] = flags[c] & 16 ? 1 : (flags[c] & 9) === 8 ? 3 : 0;         // 3 = closed off and empty: stays clean
  for (let pass = 1; pass <= 2; pass++) for (let j = 0; j < ny; j++) {
    for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) {
      const c = j * sy + k * sz + i; if (known[c]) continue; let r = 0, h = 0, w = 0, m = 0, a = 0, y = 0;
      const look = (e, weight) => { if (known[e] !== 1 && !(pass > 1 && known[e] === 2)) return; h = Math.max(h, H[e]); w = Math.max(w, W[e]); m = Math.max(m, S[e]); r += R[e] * weight; y += weight; a++; };
      if (i > 0) look(c - 1, 1); if (i < nx - 1) look(c + 1, 1); if (k > 0) look(c - sz, 1); if (k < nz - 1) look(c + sz, 1); if (j > 0) look(c - sy, 0.2); if (j < ny - 1) look(c + sy, 12);
      if (!a) continue; const above = j < ny - 1 && known[c + sy] === 1; R[c] = above ? R[c + sy] : (r / Math.max(y, 1e-3)) * 0.6; if (hot.length) H[c] = Math.max(H[c], h); else H[c] = h; W[c] = w; S[c] = Math.max(S[c], m); known[c] = pass + 10;
    }
    if (t.due()) { yield; t.go(); }
    if (j === ny - 1) for (let c = 0; c < n; c++) if (known[c] === pass + 10) known[c] = 2;
  }
  for (let j = 0; j < ny; j++) {
    for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) {
      const c = j * sy + k * sz + i; if (known[c] !== 1 && known[c] !== 2) continue; const o = (((k + i0[2]) * G[1] + j + i0[1]) * G[0] + i + i0[0]) * 4;
      data[o] = Math.round(clamp(R[c]) * 255); data[o + 1] = Math.round(clamp(H[c]) * 255); data[o + 2] = Math.round(clamp(W[c]) * 255); data[o + 3] = Math.round(clamp(S[c]) * 255);
    }
    if (t.due()) { yield; t.go(); }
  }
  return { box: [...i0, ...i1], cells: { nx, ny, nz, sy, ox, oy, oz, flags, level, near, face, area, W, R, stairs, known } };
}

/** Where people walk: the shortest comfortable ways between the doorways and the things they use, on the lowest floor of the room. 0 to 1 per column. */
function* walkways({ goals, nx, nz, ny, sy, flags, level, near, ox, oz }) {
  const N = nx * nz, out = new Float32Array(N); if (goals.length < 2) return out;
  const blocked = new Uint8Array(N).fill(1), cost = new Float32Array(N), t = clock();
  for (let p = 0; p < N; p++) {
    let floor = false, wall = false, d = 60; for (let j = 0; j < ny; j++) { const c = j * sy + p, h = level[c]; if (!(flags[c] & 8) || h < -0.1) continue; if (h < 0.12) { if (flags[c] & 3) floor = true; } else if (h < 1.6) { if (flags[c] & 1) { wall = true; break; } if (h > 0.25) d = Math.min(d, near[c]); } else break; }
    if (floor && !wall) { blocked[p] = 0; cost[p] = 1 + 2.6 * Math.exp(-d / 3 / 2.2); }
  }
  yield; t.go();
  const snap = ([x, z]) => { const ci = (x - ox) / 0.125 - 0.5, ck = (z - oz) / 0.125 - 0.5; let best = -1, dist = 64; for (let k = Math.max(0, Math.floor(ck - 8)); k <= Math.min(nz - 1, ck + 8); k++) for (let i = Math.max(0, Math.floor(ci - 8)); i <= Math.min(nx - 1, ci + 8); i++) { const e = (i - ci) ** 2 + (k - ck) ** 2; if (!blocked[k * nx + i] && e < dist) { dist = e; best = k * nx + i; } } return best; };
  const ends = goals.map((g) => [snap(g), g[2] ?? 1]).filter((e) => e[0] >= 0);
  for (let g = 0; g < ends.length; g++) {
    const dist = new Float64Array(N).fill(1e9), from = new Int32Array(N).fill(-1), heap = [[0, ends[g][0]]]; dist[ends[g][0]] = 0;
    while (heap.length) {
      const [d, p] = pop(heap); if (d > dist[p]) continue; const i = p % nx, k = (p - i) / nx;
      for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { if ((!u && !v) || i + u < 0 || i + u >= nx || k + v < 0 || k + v >= nz) continue; const q = p + v * nx + u; if (blocked[q]) continue; const e = d + cost[q] * (u && v ? 1.414 : 1); if (e < dist[q] - 1e-4) { dist[q] = e; from[q] = p; push(heap, [e, q]); } }
    }
    for (let h = g + 1; h < ends.length; h++) for (let p = ends[h][0], guard = 0; p >= 0 && guard < N && dist[ends[h][0]] < 1e8; p = from[p], guard++) out[p] += ends[g][1] * ends[h][1];
    if (t.due()) { yield; t.go(); }
  }
  // feet do not follow a line: about half a metre wide, softer to the sides
  let a = out; for (let r = 0; r < 4; r++) { const c = new Float32Array(N); for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) { let s = 0, w = 0; for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { if (i + u < 0 || i + u >= nx || k + v < 0 || k + v >= nz) continue; const e = (u ? 1 : 2) * (v ? 1 : 2); s += a[(k + v) * nx + i + u] * e; w += e; } c[k * nx + i] = s / w; } a = c; }
  let top = 1e-6; for (const v of a) top = Math.max(top, v); return a.map((v) => 1 - Math.exp(-2.4 * (v / top)));
}
function push(h, x) { h.push(x); let i = h.length - 1; while (i) { const p = (i - 1) >> 1; if (h[p][0] <= h[i][0]) break; [h[p], h[i]] = [h[i], h[p]]; i = p; } }
function pop(h) { const x = h[0], l = h.pop(); if (h.length) { h[0] = l; let i = 0; for (;;) { const a = 2 * i + 1, b = a + 1; let m = i; if (a < h.length && h[a][0] < h[m][0]) m = a; if (b < h.length && h[b][0] < h[m][0]) m = b; if (m === i) break; [h[m], h[i]] = [h[i], h[m]]; i = m; } } return x; }

// ================================================================ what a room is made of
/** read(room): a generator that gives everything the field of a room is made from. */
export function createReader(sys) {
  const known = Object.values(HOUSE.levels), levelOf = (y) => known.find((l) => Math.abs(l.floor - 0.3 - y) < 0.02);
  /** Everything the field of a room is made from. */
  function* read(room) {
    const plan = sys.world.plan, r = plan.rooms.get(room.id); if (!r) return null;
    const boxes = r.boxes.map((b) => { const l = levelOf(b.min.y); return { min: b.min, max: b.max, floor: l ? l.floor : b.min.y + 0.2, ceil: l ? l.ceil : b.max.y - 0.2 }; }), meshes = [], hot = [], wet = [], goals = [], stuff = [], doors = [], t = clock(), floor = boxes[0].floor;
    for (const q of room.records ?? []) if (q.kind !== 'prop' && !['foliage', 'decal', 'emissive', 'water'].includes(q.type) && !/blocker/.test(q.name)) meshes.push({ geometry: q.mesh.geometry, matrixWorld: q.mesh.matrixWorld, stair: /stair/.test(q.name) });
    for (const j of sys.world.records.joints.values()) { if (!j.recs.some((q) => q.room === room.id)) continue; if (t.due()) { yield; t.go(); } try { handles(j, boxes, hot); } catch (e) { sys.report('wear.handles', e); } }
    room.group.traverse((n) => { const fx = sys.hs(n).fx; if (typeof fx !== 'string') return; const w = TABLE.wet.find(([p]) => re(p).test(n.userData.name ?? n.name) || re(p).test(fx)); if (!w || !/water|shower|outlet|spout|ice/.test(fx)) return; const p = n.getWorldPosition(new THREE.Vector3()); wet.push({ x: p.x, y: p.y, z: p.z, r: w[1], down: w[2] }); });
    const inside = new THREE.Vector3(), u = new THREE.Vector3();
    for (const p of plan.links.get(room.id) ?? []) {
      if (p.points?.length === 4 && !p.open && Math.abs(p.normal.y) < 0.3) { const s = p.a === room.id ? -1 : 1, out = p.a === OUTSIDE || p.b === OUTSIDE; u.subVectors(p.points[1], p.points[0]); const wide = u.length(); u.normalize(); doors.push({ id: p.id, x: p.center.x, z: p.center.z, nx: p.normal.x * s, nz: p.normal.z * s, ux: u.x, uz: u.z, half: wide / 2, sill: p.box.min.y, head: p.box.max.y, floor, out, door: !!p.door, glass: !p.solid && (out || !!p.door) }); } if (!p.open && !p.door) continue; if (p.box.min.y > boxes[0].floor + 0.5) continue; inside.copy(p.normal).multiplyScalar(p.a === room.id ? -0.45 : 0.45).add(p.center); goals.push([inside.x, inside.z, 1]); if (p.radius > 2.4) { const a = p.points[0], b = p.points[1]; for (const k of [0.2, 0.8]) goals.push([a.x + (b.x - a.x) * k + inside.x - p.center.x, a.z + (b.z - a.z) * k + inside.z - p.center.z, 0.6]); } }
    const want = re(TABLE.goals); for (const e of room.entities) if (e.asset && !e.hs?.prop && want.test(e.asset.split('/').pop())) { e.node.localToWorld(inside.set(0, 0, 0.75)); goals.push([inside.x, inside.z, 0.75]); }
    // things that leave something around them, by name or by what they are made of
    for (const q of room.records ?? []) if ((q.type === 'mirror' || q.type === 'screen') && q.radius > (q.type === 'mirror' ? 0.12 : 0.24)) stuff.push({ tag: q.type, box: worldBox(q.mesh), yaw: 0 });
    for (const e of room.entities) {
      if (t.due()) { yield; t.go(); } const name = `${e.asset ?? ''} ${e.hs?.name ?? ''} ${e.node.name}`, tag = STUFF.find(([p]) => p.test(name))?.[1] ?? (e.hs?.prop && e.asset ? 'prop' : null); if (!tag || tag === 'none') continue;
      // the box of a table is measured without the things that stand on it; fixed furniture is melted into the room, only its colliders still know where it is
      let b = new THREE.Box3(); const col = new THREE.Box3(); (function own(o, top) { if (!top && sys.hs(o).prop) return; if (o.isMesh) (/^col_/.test(o.userData.name ?? o.name) ? col : b).union(worldBox(o)); for (const c of o.children) own(c, false); })(e.node, true); if (b.isEmpty()) b = col; if (b.isEmpty()) continue;
      const m = e.node.matrixWorld.elements; stuff.push({ tag, name, box: b, yaw: Math.atan2(m[8], m[10]) });
    }
    return { boxes, meshes, hot, wet, goals, stuff, doors };
  }
  const worldBox = (mesh) => { const g = mesh.geometry; if (!g.boundingBox) g.computeBoundingBox(); return g.boundingBox.clone().applyMatrix4(mesh.matrixWorld); };
  /** Where a hand takes hold of a jointed part: the free edge of a door at a comfortable height, the front of a drawer, a knob itself. */
  function handles(j, boxes, out) {
    const own_ = j.recs.filter((q) => q.chain[q.chain.length - 1] === j), box = new THREE.Box3(), inv = new THREE.Matrix4().copy(j.node.matrixWorld).invert(), one = new THREE.Box3(); for (const q of own_) { const g = q.mesh.geometry; if (!g.boundingBox) g.computeBoundingBox(); box.union(one.copy(g.boundingBox).applyMatrix4(_m.multiplyMatrices(inv, q.mesh.matrixWorld))); }
    if (box.isEmpty()) return; const type = j.hs.joint, c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3()), big = (lo, hi) => (Math.abs(lo) > Math.abs(hi) ? lo : hi);
    let tag = `${j.hs.name ?? ''} ${j.node.name}`; for (let n = j.node; n && !n.isScene; n = n.parent) if (n.userData.asset) { tag += ` ${n.userData.asset}`; break; }
    // which way the part looks: the thin side of its box
    const thin = s.x <= s.y && s.x <= s.z ? 0 : s.z <= s.y ? 2 : 1, look = new THREE.Vector3().setComponent(thin, 1).transformDirection(j.node.matrixWorld), a3 = [look.x, look.y, look.z].map(Math.abs), wx = a3[0] > Math.max(a3[1], a3[2]) ? 0 : a3[2] > a3[1] ? 2 : 1, mid = j.node.localToWorld(c.clone());
    const add = (x, y, z, r, k = 1, more = null) => { const p = j.node.localToWorld(new THREE.Vector3(x, y, z)), to = wx === 0 ? mid.z - p.z : mid.x - p.x; out.push({ x: p.x, y: p.y, z: p.z, r, k, tag, type: 'knob', ax: wx === 1 ? undefined : wx, in: Math.abs(to) < 0.02 ? 0 : Math.sign(to), ...more }); };
    if (type !== 'hinge' && type !== 'slide') { const lock = /lock|crank|latch|bolt/i.test(tag); add(c.x, c.y, c.z, type === 'toggle' ? 0.13 : 0.12, 0.9, { type: type === 'toggle' ? 'switch' : lock ? 'lock' : 'knob', ax: undefined }); return; }
    if (s.length() < 0.12) { add(c.x, c.y, c.z, 0.11, 0.8); return; }
    const ax = sys.axes.axis(j.hs.axis ?? 'z');
    if (type === 'hinge' && Math.abs(ax.y) > 0.7) {
      const y0 = j.node.localToWorld(_p.set(0, box.min.y, 0)).y, y1 = j.node.localToWorld(_p.set(0, box.max.y, 0)).y, floor = Math.max(...boxes.filter((b) => b.floor < y0 + 0.4).map((b) => b.floor), -10), y = clamp(floor + 1.04, y0 + 0.09, y1 - 0.09), ly = box.min.y + (y - y0), wide = s.x > s.z, e = wide ? big(box.min.x, box.max.x) : big(box.min.z, box.max.z), back = e > 0 ? -0.06 : 0.06, kind = { type: y1 - y0 > 1.7 && y0 < floor + 0.12 && !/cabinet|pantry|larder|closet_front|fridge/i.test(tag) ? 'door' : 'front' };
      const [x, z] = wide ? [e + back, c.z] : [c.x, e + back]; add(x, ly, z, 0.15, 1, kind); add(x, ly + 0.16, z, 0.13, 0.55); add(x, ly - 0.16, z, 0.13, 0.4); return;
    }
    if (type === 'hinge') { const y = big(box.min.y, box.max.y), z = s.y > s.z ? c.z : big(box.min.z, box.max.z); for (const k of [0.22, 0.5, 0.78]) add(box.min.x + s.x * k, s.y > s.z ? y : c.y, z, 0.15, k === 0.5 ? 0.9 : 0.7, { type: k === 0.5 ? 'flap' : 'knob' }); return; }
    if (Math.abs(ax.y) > 0.7) { for (const k of [0.3, 0.7]) add(box.min.x + s.x * k, box.min.y + 0.05, c.z, 0.16, 0.8, { type: 'sash' }); return; }      // a sash is pushed up at its lower rail
    const front = (k) => (ax.getComponent(k) > 0 ? box.max : box.min).getComponent(k), fx = Math.abs(ax.x) > 0.7 ? front(0) : c.x, fz = Math.abs(ax.z) > 0.7 ? front(2) : c.z, pull = look.set(ax.x, 0, ax.z).transformDirection(j.node.matrixWorld); add(fx, box.max.y - Math.min(0.08, s.y / 2), fz, 0.13, 0.9, { type: 'drawer', ax: Math.abs(pull.x) > Math.abs(pull.z) ? 0 : 2, in: 0 });
  }
  return { read };
}

/** Field and marks of a room, written into f. A generator. note(mark): every mark that found a place. -> {box, cells, marks: {count, missed}, failed} */
export function* roomWear(f, id, input, { amount = 1, without = null, marks = true, note = null } = {}) {
  const { box, cells } = yield* roomField(f, input), r = { box, cells, marks: null, failed: null }; if (!marks) return r;
  try { r.marks = yield* placeMarks(cells, { ...input, id, amount, without }, (m) => { const yes = layMark(f, m); if (yes) note?.(m); return yes; }); } catch (e) { r.failed = e; } return r;
}
