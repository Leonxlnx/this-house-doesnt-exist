// Pictures of light (light maps, what a room mirrors, the sky): logarithm of the brightness and two colours at half the size, squares of 8 x 8 as cosines. Only the errors one could see are left:
// a step is a share of the brightness and not an amount. Used in both directions (coder.js).
import { num, plus, NUM } from './coder.js';
const ZIG = (() => { const o = []; for (let s = 0; s < 15; s++) for (let i = 0; i <= s; i++) { const y = s & 1 ? i : s - i, x = s - y; if (x < 8 && y < 8) o.push(y * 8 + x); } return Uint8Array.from(o); })();
// cosines of n * pi / 16, written down so that every machine has the same
const COS = [1, 0.9807852804032304, 0.9238795325112867, 0.8314696123025452, 0.7071067811865476, 0.5555702330196022, 0.3826834323650898, 0.19509032201612825, 0], cos = (n) => { n %= 32; if (n > 16) n = 32 - n; return n > 8 ? -COS[16 - n] : COS[n]; };
const T = (() => { const t = new Float32Array(64); for (let u = 0; u < 8; u++) for (let x = 0; x < 8; x++) t[u * 8 + x] = (u ? 0.5 : 0.35355339059327373) * cos((2 * x + 1) * u); return t; })();
let top = 0; const take = (n) => { const k = top; top += n; return k; };
const DC = take(NUM * 3 * 3), MORE = take(3 * 3 * 65), SIG = take(3 * 3 * 65 * 3), SIGN = take(3 * 65), MAG = take(3 * 3 * NUM);
export const PLACES = top;
const inverse = (c, o) => { const t = new Float32Array(64); for (let v = 0; v < 8; v++) for (let x = 0; x < 8; x++) { let s = 0; for (let u = 0; u < 8; u++) { const k = c[v * 8 + u]; if (k) s += k * T[u * 8 + x]; } t[v * 8 + x] = s; } for (let x = 0; x < 8; x++) for (let y = 0; y < 8; y++) { let s = 0; for (let v = 0; v < 8; v++) s += t[v * 8 + x] * T[v * 8 + y]; o[y * 8 + x] = s; } };
const forward = (p, o) => { const t = new Float32Array(64); for (let y = 0; y < 8; y++) for (let u = 0; u < 8; u++) { let s = 0; for (let x = 0; x < 8; x++) s += p[y * 8 + x] * T[u * 8 + x]; t[y * 8 + u] = s; } for (let u = 0; u < 8; u++) for (let v = 0; v < 8; v++) { let s = 0; for (let y = 0; y < 8; y++) s += t[y * 8 + u] * T[v * 8 + y]; o[v * 8 + u] = s; } };
/** Step of coefficient k: finer for the slow changes, which one sees as bands. */
const stepOf = (q, k, grow) => q * (1 + grow * ((k & 7) + (k >> 3)));
/** One plane of W x H. q: step. Gives Float32Array. */
export function* plane(C, W, H, ch, q, grow, src = null, every = 256) {
  const bw = Math.ceil(W / 8), bh = Math.ceil(H / 8), out = new Float32Array(W * H), dc = new Int32Array(bw * bh), act = new Uint8Array(bw * bh), co = new Float32Array(64), px = new Float32Array(64), lv = new Int32Array(64), S = new Float32Array(64); for (let k = 0; k < 64; k++) S[k] = stepOf(q, k, grow);
  for (let by = 0, i = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++, i++) {
    if (i % every === every - 1) yield; if (src) { for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) px[y * 8 + x] = src[Math.min(H - 1, by * 8 + y) * W + Math.min(W - 1, bx * 8 + x)]; forward(px, co); for (let k = 0; k < 64; k++) { const v = co[k] / S[k]; lv[k] = k ? Math.sign(v) * Math.floor(Math.abs(v) + 0.38) : Math.round(v); } }
    const l = bx ? dc[i - 1] : 0, u = by ? dc[i - bw] : 0, d = bx && by ? dc[i - bw - 1] : 0, guess = !by ? l : !bx ? u : l + u - d > Math.max(l, u) ? Math.max(l, u) : l + u - d < Math.min(l, u) ? Math.min(l, u) : l + u - d; const n = (bx ? act[i - 1] : 0) + (by ? act[i - bw] : 0), z = n === 0 ? 0 : n < 6 ? 1 : 2;
    const e = num(C, DC + (ch * 3 + z) * NUM, src ? lv[0] - guess : 0); dc[i] = guess + e; co.fill(0); co[0] = dc[i] * S[0]; let last = 0; if (src) for (let k = 63; k > 0; k--) if (lv[ZIG[k]]) { last = k; break; }
    let k = 0, some = 0, prev = 0; while (k < 63) { if (!C.bit(MORE + (ch * 3 + z) * 65 + k, last > k)) break; for (;;) { k++; const j = ZIG[k], v = src ? lv[j] : 0; if (k === 63 ? 1 : C.bit(SIG + ((ch * 3 + z) * 65 + k) * 3 + prev, v !== 0)) { const s = C.bit(SIGN + ch * 65 + (k < 3 ? k : 0), v < 0), m = plus(C, MAG + (ch * 3 + (k < 3 ? 0 : k < 10 ? 1 : 2)) * NUM, Math.abs(v) - 1) + 1; co[j] = (s ? -m : m) * S[j]; some += m; prev = m > 1 ? 2 : 1; break; } prev = 0; } }
    act[i] = Math.min(255, some); if (some) inverse(co, px); else px.fill(co[0] / 8);
    for (let y = 0; y < 8 && by * 8 + y < H; y++) for (let x = 0; x < 8 && bx * 8 + x < W; x++) out[(by * 8 + y) * W + bx * 8 + x] = px[y * 8 + x];
  }
  return out;
}
const EXP = (() => { const t = new Float32Array(4097); for (let i = 0; i <= 4096; i++) t[i] = Math.pow(2, i / 4096); return t; })(), POW = Float32Array.from({ length: 64 }, (_, i) => Math.pow(2, i - 40));
const p2 = (x) => { if (x < -39) x = -39; else if (x > 22) x = 22; const f = Math.floor(x); return POW[f + 40] * EXP[((x - f) * 4096) | 0]; };
/** One word: 9 bits a colour, 5 bits for all three together. */
export function word(r, g, b) { const m = r > g ? (r > b ? r : b) : g > b ? g : b; if (!(m > 1e-9)) return 0; let x = 31 - Math.clz32(m * 65536); if (x < 0) x = 0; let d = POW[x - 24 + 40]; if (Math.floor(m / d + 0.5) >= 512) { if (x < 31) x++; d = POW[x - 24 + 40]; } const R = Math.min(511, (r / d + 0.5) | 0), G = Math.min(511, (g / d + 0.5) | 0), B = Math.min(511, (b / d + 0.5) | 0); return (R | (G << 9) | (B << 18) | (x << 27)) >>> 0; }
/** src (writing): {y, r, b} planes, colours at half the size. Gives W x H words. */
export function* light(C, W, H, q, src = null) {
  const w2 = (W + 1) >> 1, h2 = (H + 1) >> 1, Y = yield* plane(C, W, H, 0, q.y, q.grow, src?.y), A = yield* plane(C, w2, h2, 1, q.c, q.grow, src?.r), B = yield* plane(C, w2, h2, 2, q.c, q.grow, src?.b), out = new Uint32Array(W * H);
  for (let y = 0, i = 0; y < H; y++) { if (y % 24 === 23) yield; const ya = Math.max(0, (y - 1) >> 1), yb = Math.min(h2 - 1, (y + 1) >> 1), ty = y & 1 ? 0.25 : 0.75; for (let x = 0; x < W; x++, i++) { const xa = Math.max(0, (x - 1) >> 1), xb = Math.min(w2 - 1, (x + 1) >> 1), tx = x & 1 ? 0.25 : 0.75, a = ya * w2, b = yb * w2, r = (A[a + xa] * (1 - tx) + A[a + xb] * tx) * (1 - ty) + (A[b + xa] * (1 - tx) + A[b + xb] * tx) * ty, u = (B[a + xa] * (1 - tx) + B[a + xb] * tx) * (1 - ty) + (B[b + xa] * (1 - tx) + B[b + xb] * tx) * ty, g = Y[i]; out[i] = word(p2(g + r), p2(g), p2(g + u)); } }
  return out;
}
