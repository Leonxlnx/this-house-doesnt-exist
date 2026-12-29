// Corners and triangles of a room. First the places (who touches whom), then what every corner has of its own: normal, place in the picture, light. Everything is guessed from what is known already, and only
// the difference is written. Used in both directions (coder.js).
import { num, plus, pick, NUM } from './coder.js';
const EDGES = 32, NEAR = 32;
let top = 0; const take = (n) => { const k = top; top += n; return k; };
const HIT = take(8), WHICH = take(4 * 32), FRESH = take(4 * 8), RECENT = take(8), RANK = take(4 * 32), FAR = take(NUM), SPOT = take(NUM * 3 * 4 * 3), SAMEMAT = take(4), MAT = take(256), SAME = take(2 * 3 * 3 * 9), NMODE = take(2 * 3 * 5 * 4 * 2), NDELTA = take(NUM * 2 * 4 * 2), UV = take(NUM * 2 * 6 * 2), LM = take(NUM * 2 * 6 * 2), LSAME = take(16), LIGHT = take(NUM * 3 * 6 * 2), END = take(4);
export const PLACES = top;
/** Octahedral, whole numbers up to q. */
export function octa(x, y, z, q, o) { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let a = x / s, b = z / s; if (y < 0) { const t = (1 - Math.abs(b)) * (a >= 0 ? 1 : -1); b = (1 - Math.abs(a)) * (b >= 0 ? 1 : -1); a = t; } o[0] = Math.round(a * q); o[1] = Math.round(b * q); return o; }
/**
 * H: {step: [3], pieces: [{n: triangles, shift, q: steps of a normal}], mats: [{tex, lm...}], np, nv}. D (writing only): per piece a list of corners; a corner is an index into D.V (rows of 9: place nr, material row, nx, ny, u, v, l0, l1, l2) and D.P places.
 * Material row: number * 2 + 1 when its light comes from the map.
 * Gives {P: places, V: corners, I: indices}.
 */
export function* mesh(C, H, D = null, every = 1500) {
  const P = new Int32Array(H.np * 3), V = new Int32Array(H.nv * 9), I = new Uint32Array(H.pieces.reduce((n, p) => n + p.n, 0) * 3), head = new Int32Array(H.np).fill(-1), next = new Int32Array(H.nv).fill(-1), R = !D; let np = 0, nv = 0, ni = 0;
  const [sx, sy, sz] = H.step, E = new Int32Array(EDGES * 5), near = new Int32Array(NEAR).fill(-1), lastOf = new Map(), toP = D ? new Int32Array(D.P.length / 3).fill(-1) : null, toV = D ? new Int32Array(D.V.length / 9).fill(-1) : null; let ne = 0;
  const p = [0, 0, 0], v = [0, 0, 0], q = [0, 0, 0], g = [0, 0], g2 = [0, 0], isNew = [false, false, false]; let h1 = 0, h2 = 0, w1 = 0, mat = 0, f1 = 0, mode1 = 0, from = 0, lastP = -1, lastV = -1, sm = 0;
  const touch = (x) => { let k = near.indexOf(x); if (k < 0) k = NEAR - 1; for (; k > 0; k--) near[k] = near[k - 1]; near[0] = x; };
  /** A place seen for the first time: difference to the guess. */
  const spot = (kind, gx, gy, gz, src, shift) => { const b = SPOT + kind * 9 * NUM, m = 1 << shift; let dx = 0, dy = 0, dz = 0; if (D) { dx = D.P[src * 3] - gx; dy = D.P[src * 3 + 1] - gy; dz = D.P[src * 3 + 2] - gz; } gx = (gx >> shift) * m; gy = (gy >> shift) * m; gz = (gz >> shift) * m; if (D) { dx = (D.P[src * 3] - gx) / m; dy = (D.P[src * 3 + 1] - gy) / m; dz = (D.P[src * 3 + 2] - gz) / m; }
    dx = num(C, b, dx); let z = dx ? 1 : 0; dy = num(C, b + (1 + z) * NUM, dy); z += dy ? 1 : 0; dz = num(C, b + (3 + z) * NUM, dz); const o = np * 3; P[o] = gx + dx * m; P[o + 1] = gy + dy * m; P[o + 2] = gz + dz * m; if (D) toP[src] = np; lastP = np; return np++; };
  /** Slope of two columns over the triangle a b c, seen from a: guess for place r. */
  const slope = (a, b, c, ref, place, col, out) => {
    const A = V[a * 9] * 3, B = V[b * 9] * 3, K = V[c * 9] * 3, ax = P[A] * sx, ay = P[A + 1] * sy, az = P[A + 2] * sz, e1x = P[B] * sx - ax, e1y = P[B + 1] * sy - ay, e1z = P[B + 2] * sz - az, e2x = P[K] * sx - ax, e2y = P[K + 1] * sy - ay, e2z = P[K + 2] * sz - az, nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x, nn = nx * nx + ny * ny + nz * nz, r = V[ref * 9] * 3, u = V[ref * 9 + col], t = V[ref * 9 + col + 1]; if (!(nn > 1e-18)) { out[0] = u; out[1] = t; return; }
    const dx = P[place * 3] * sx - P[r] * sx, dy = P[place * 3 + 1] * sy - P[r + 1] * sy, dz = P[place * 3 + 2] * sz - P[r + 2] * sz, k1 = (dx * (e2y * nz - e2z * ny) + dy * (e2z * nx - e2x * nz) + dz * (e2x * ny - e2y * nx)) / nn, k2 = (dx * (ny * e1z - nz * e1y) + dy * (nz * e1x - nx * e1z) + dz * (nx * e1y - ny * e1x)) / nn;
    const u0 = V[a * 9 + col], t0 = V[a * 9 + col + 1], x = u + k1 * (V[b * 9 + col] - u0) + k2 * (V[c * 9 + col] - u0), y = t + k1 * (V[b * 9 + col + 1] - t0) + k2 * (V[c * 9 + col + 1] - t0); out[0] = Math.abs(x) < 1e6 ? Math.round(x) : u; out[1] = Math.abs(y) < 1e6 ? Math.round(y) : t; };
  for (let pi = 0; pi < H.pieces.length; pi++) {
    const { n, shift, q: Q } = H.pieces[pi], T = D?.pieces[pi], cut = H.pieces[pi].cut ? 1 : 0; ne = 0;
    for (let t = 0; t < n; t++) {
      if (t % every === every - 1) yield;
      let a = 0, b = 0, c = 0, hit = 0, e = 0, opp = -1, va = -1, vb = -1, vo = -1;
      if (D) { a = T[t * 3]; b = T[t * 3 + 1]; c = T[t * 3 + 2]; for (e = 0; e < ne && !hit; e++) { const x = E[e * 5], y = E[e * 5 + 1]; for (let r = 0; r < 3; r++) { if (toP[D.V[a * 9]] === x && toP[D.V[b * 9]] === y) { hit = 1; break; } const s = a; a = b; b = c; c = s; } if (hit) break; } }
      hit = ne ? C.bit(HIT + h1 + h2 * 2, hit) : 0; h2 = h1; h1 = hit; let known = 0;
      if (hit) {
        e = pick(C, WHICH + w1 * 32, 5, e); w1 = e === 0 ? 0 : e === 1 ? 1 : e < 5 ? 2 : 3; const k = e * 5; p[0] = E[k]; p[1] = E[k + 1]; opp = E[k + 2]; va = E[k + 3]; vb = E[k + 4]; vo = E[EDGES * 0 + k + 2]; for (let i = e; i < ne - 1; i++) for (let z = 0; z < 5; z++) E[i * 5 + z] = E[i * 5 + 5 + z]; ne--; isNew[0] = isNew[1] = false; known = 2; vo = opp; opp = V[vo * 9];
      } else if (D) { const k = (x) => (toP[D.V[x * 9]] >= 0 ? 1 : 0); for (let r = 0; r < 2; r++) if (!(k(a) >= k(b) && k(b) >= k(c)) && !(k(a) && !k(b) && !k(c))) { const s = a; a = b; b = c; c = s; } }
      q[0] = a; q[1] = b; q[2] = c;
      for (let i = known; i < 3; i++) {
        const src = D ? D.V[q[i] * 9] : 0; let x = D ? toP[src] : 0; const fresh = C.bit(FRESH + (hit ? 0 : 1 + i) * 8 + f1 + (i && isNew[i - 1] ? 4 : 0), x < 0); f1 = ((f1 << 1) | fresh) & 3; isNew[i] = !!fresh;
        if (fresh) { if (hit) { const A = p[0] * 3, B = p[1] * 3, O = opp * 3; x = spot(0, P[A] + P[B] - P[O], P[A + 1] + P[B + 1] - P[O + 1], P[A + 2] + P[B + 2] - P[O + 2], src, shift); } else if (i) { const A = p[i - 1] * 3; x = spot(i, P[A], P[A + 1], P[A + 2], src, shift); } else { const A = from * 3; x = np ? spot(3, P[A], P[A + 1], P[A + 2], src, shift) : spot(3, 0, 0, 0, src, shift); } }
        else { let k = D ? near.indexOf(x) : 0; if (C.bit(RECENT + (hit ? 0 : 1 + i), k >= 0)) { k = pick(C, RANK + (hit ? 0 : 1 + i) * 32, 5, k); x = near[k]; } else x = np - 1 - plus(C, FAR, np - 1 - x); }
        p[i] = x; if (!i) from = x;
      }
      for (let i = hit ? 2 : 0; i < 3; i++) touch(p[i]);
      // material
      let w = D ? D.V[a * 9 + 1] : 0; { const near_ = hit ? V[va * 9 + 1] : mat; if (C.bit(SAMEMAT + hit * 2 + sm, w === near_)) { w = near_; sm = 0; } else { w = pick(C, MAT, 8, w >> 1) * 2; w += C.bit(END, D ? D.V[a * 9 + 1] & 1 : 0); sm = 1; } mat = w; }
      const M = H.mats[w >> 1], lm = w & 1, old = lastOf.get(w), sameEdge = hit && V[vo * 9 + 1] === w && V[va * 9 + 1] === w && V[vb * 9 + 1] === w; let was = 0, G = null;
      for (let i = 0; i < 3; i++) {
        const src = q[i]; let k = -1;
        if (!isNew[i]) { let r = 0; const nb = hit && i < 2 ? (i ? vb : va) : -1, want = D ? toV[src] : -1, base = SAME + (hit ? 0 : 27) * 1 + i * 9; const ask = (x) => { const y = C.bit(base * 1 + was * 27 * 0 + Math.min(r, 2) * 3 + was, x === want); r++; if (y) k = x; return y; }; if (nb >= 0 && V[nb * 9 + 1] === w) ask(nb); for (let x = head[p[i]]; x >= 0 && k < 0 && r < 12; x = next[x]) if (x !== nb && V[x * 9 + 1] === w) ask(x); was = k >= 0 ? 1 : 2; } else was = 0;
        if (k < 0) {
          k = nv++; const o = k * 9, s = D ? src * 9 : 0, pl = p[i]; V[o] = pl; V[o + 1] = w; next[k] = head[pl]; head[pl] = k; if (D) toV[src] = k;
          // normal
          const nb = hit && i < 2 ? (i ? vb : va) : -1; if (!G) { const A = p[0] * 3, B = p[1] * 3, K = p[2] * 3, e1x = (P[B] - P[A]) * sx, e1y = (P[B + 1] - P[A + 1]) * sy, e1z = (P[B + 2] - P[A + 2]) * sz, e2x = (P[K] - P[A]) * sx, e2y = (P[K + 1] - P[A + 1]) * sy, e2z = (P[K + 2] - P[A + 2]) * sz; octa(e1y * e2z - e1z * e2y, e1z * e2x - e1x * e2z, e1x * e2y - e1y * e2x, Q, g2); G = g2; }
          const before = i ? v[i - 1] : nb >= 0 ? nb : lastV; let mode = 0, gx = G[0], gy = G[1]; if (i === 2) { gx = (V[v[0] * 9 + 2] + V[v[1] * 9 + 2]) >> 1; gy = (V[v[0] * 9 + 3] + V[v[1] * 9 + 3]) >> 1; } else if (i === 1) { gx = V[v[0] * 9 + 2]; gy = V[v[0] * 9 + 3]; } else if (nb >= 0) { gx = V[nb * 9 + 2]; gy = V[nb * 9 + 3]; }
          if (D) { const x = D.V[s + 2], y = D.V[s + 3], is = (z) => z >= 0 && V[z * 9 + 2] === x && V[z * 9 + 3] === y, tol = cut ? 2 : 1; mode = is(before) ? 0 : Math.abs(G[0] - x) <= tol && Math.abs(G[1] - y) <= tol ? 1 : is(nb) ? 3 : 2; }
          mode = pick(C, NMODE + ((((hit * 3 + i) * 5 + mode1) * 2 + cut) << 2), 2, mode); mode1 = mode; if (mode === 0) { V[o + 2] = V[before * 9 + 2]; V[o + 3] = V[before * 9 + 3]; } else if (mode === 1) { V[o + 2] = G[0]; V[o + 3] = G[1]; } else if (mode === 3) { V[o + 2] = V[nb * 9 + 2]; V[o + 3] = V[nb * 9 + 3]; } else { const kind = (i === 2 ? 0 : i === 1 ? 1 : nb >= 0 ? 2 : 3) * 2 + cut, d = num(C, NDELTA + kind * 2 * NUM, D ? D.V[s + 2] - gx : 0); V[o + 2] = gx + d; V[o + 3] = gy + num(C, NDELTA + (kind * 2 + 1) * NUM, D ? D.V[s + 3] - gy : 0); }
          // place in the picture and in the light map: as if the neighbour went on
          const kind = sameEdge ? (i === 2 ? 0 : 1) : old ? (i === 0 ? 2 : i === 1 ? 3 : 4) : 5;
          const guess = (col) => { if (sameEdge) { slope(vo, va, vb, i === 2 ? va : i ? vb : va, pl, col, g); if (i === 1 && v[0] !== va) { slope(vo, va, vb, v[0], pl, col, g); } else if (i === 2 && v[0] !== va) slope(vo, va, vb, v[0], pl, col, g); } else if (old) { slope(old[0], old[1], old[2], i ? v[0] : old[0], pl, col, g); if (i === 2) { const d = P; void d; } } else if (i) { g[0] = V[v[i - 1] * 9 + col]; g[1] = V[v[i - 1] * 9 + col + 1]; } else g[0] = g[1] = 0; };
          if (M.tex) { guess(4); const d = num(C, UV + (kind * 2 + cut) * 2 * NUM, D ? D.V[s + 4] - g[0] : 0); V[o + 4] = g[0] + d; V[o + 5] = g[1] + num(C, UV + ((kind * 2 + cut) * 2 + 1) * NUM, D ? D.V[s + 5] - g[1] : 0); }
          if (lm) { guess(6); const d = num(C, LM + kind * 2 * NUM, D ? D.V[s + 6] - g[0] : 0); V[o + 6] = g[0] + d; V[o + 7] = g[1] + num(C, LM + (kind * 2 + 1) * NUM, D ? D.V[s + 7] - g[1] : 0); }
          else { const ref = i ? v[i - 1] : nb >= 0 ? nb : lastV; let same = 0, y = 0, r = 0, u = 0; if (ref >= 0 && !(V[ref * 9 + 1] & 1)) { y = V[ref * 9 + 6]; r = V[ref * 9 + 7]; u = V[ref * 9 + 8]; if (D) same = D.V[s + 6] === y && D.V[s + 7] === r && D.V[s + 8] === u ? 1 : 0; same = C.bit(LSAME + (cut * 2 + hit) * 3 + i, same); } const kl = ((i === 2 ? 0 : i === 1 ? 1 : nb >= 0 ? 2 : 3) * 2 + cut) * 3; if (!same) { if (i === 2 && !(V[v[0] * 9 + 1] & 1)) { y = (y + V[v[0] * 9 + 6]) >> 1; r = (r + V[v[0] * 9 + 7]) >> 1; u = (u + V[v[0] * 9 + 8]) >> 1; } y += num(C, LIGHT + kl * NUM, D ? D.V[s + 6] - y : 0); r += num(C, LIGHT + (kl + 1) * NUM, D ? D.V[s + 7] - r : 0); u += num(C, LIGHT + (kl + 2) * NUM, D ? D.V[s + 8] - u : 0); } V[o + 6] = y; V[o + 7] = r; V[o + 8] = u; }
        }
        v[i] = k; lastV = k;
      }
      I[ni++] = v[0]; I[ni++] = v[1]; I[ni++] = v[2]; lastOf.set(w, [v[0], v[1], v[2]]);
      // the edges somebody may come over next, turned round; the newest first
      const add = hit ? 2 : 3; const keep = Math.min(ne, EDGES - add); for (let i = keep * 5 - 1; i >= 0; i--) E[i + add * 5] = E[i]; ne = keep + add; for (let z = 0; z < add; z++) { const i = hit ? (z ? 2 : 1) : z, j = (i + 1) % 3, l = (i + 2) % 3, k = z * 5; E[k] = p[j]; E[k + 1] = p[i]; E[k + 2] = v[l]; E[k + 3] = v[j]; E[k + 4] = v[i]; }
      void R;
    }
  }
  return { P, V, I, np, nv };
}
