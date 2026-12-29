// One block of the page -> what the card wants. Works in a worker made out of this very text, or in the page itself, a few milliseconds at a time (everything here is a generator).
import { Reader, Writer, pick } from './coder.js';
import { mesh, PLACES as MESH } from './mesh.js';
import { light, plane, word, PLACES as LIGHT } from './light.js';
import { depths, PLACES as SUN } from './sun.js';
// Numbers as text: 13 bits in two signs out of 92 (no space, no < and &). Line ends do not count.
const SIGN = (() => { const a = new Int16Array(128).fill(-1); let n = 0; for (let c = 33; c < 127; c++) if (c !== 60 && c !== 38) a[c] = n++; return a; })();
export function* bytes(s, every = 1 << 19) {
  const L = s.length, out = new Uint8Array(Math.floor((L * 13) / 16) + 2); let o = 0, buf = 0, n = 0, hi = -1; for (let i = 0; i < L; i++) { if (i % every === every - 1) yield; const v = SIGN[s.charCodeAt(i) & 127]; if (v < 0) continue; if (hi < 0) { hi = v; continue; } buf |= (hi + v * 92) << n; n += 13; hi = -1; while (n > 7) { out[o++] = buf & 255; buf >>>= 8; n -= 8; } } return out.subarray(0, o);
}
/** Text, every sign after the one before it. */
export const TEXT = 128 * 128;
export function words(C, n, src = null) { let s = '', last = 0; for (let i = 0; i < n; i++) { last = pick(C, last * 128, 7, src ? src.charCodeAt(i) : 0); s += String.fromCharCode(last); } return s; }
const part = (b, at, n) => b.subarray(at, at + n);
/** Block: number of parts, their sizes (all uint32), the parts. The first is the description. */
export function parts(b) { const v = new DataView(b.buffer, b.byteOffset, b.byteLength), n = v.getUint32(0, true), l = []; let at = 8 + n * 4; for (let i = 0; i < n; i++) { const z = v.getUint32(8 + i * 4, true); l.push(part(b, at, z)); at += z; } return { l, f: JSON.parse(words(new Reader(l[0], TEXT), v.getUint32(4, true))) }; }
const clamp = (x) => (x < 0 ? 0 : x > 65535 ? 65535 : x);
export function* room(b) {
  const { l, f } = parts(b); f.mesh.mats = f.uvk.map((_, m) => ({ tex: f.table[m * 12 + 7] >= 0 })); const M = yield* mesh(new Reader(l[1], MESH), f.mesh), { V, P, I } = M, n = M.nv, out = new Uint16Array(n * 10), S = new Int16Array(out.buffer), [lw, lh, k] = f.mesh.lm;
  const pieces = [], Q = new Uint8Array(n).fill(127); { let at = 0; for (const p of f.mesh.pieces) { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = at; i < at + p.n * 3; i++) { const v = I[i]; Q[v] = p.q; const o = V[v * 9] * 3; for (let q = 0; q < 3; q++) { const x = P[o + q]; if (x < lo[q]) lo[q] = x; if (x > hi[q]) hi[q] = x; } } pieces.push([at, p.n * 3, ...lo.map((x, q) => f.min[q] + x * f.mesh.step[q]), ...hi.map((x, q) => f.min[q] + x * f.mesh.step[q])]); at += p.n * 3; } } yield;
  for (let i = 0; i < n; i++) {
    if (i % 20000 === 19999) yield; const a = i * 9, o = i * 10, p = V[a] * 3, w = V[a + 1]; for (let q = 0; q < 3; q++) out[o + q] = clamp(P[p + q] * f.fine[q]); out[o + 3] = (w >> 1) | (w & 1 ? 0 : 32768); S[o + 4] = Math.round((V[a + 2] / Q[i]) * 32704); S[o + 5] = Math.round((V[a + 3] / Q[i]) * 32704);
    const u = f.uvk[w >> 1]; S[o + 6] = Math.max(-32767, Math.min(32767, V[a + 4] * u)); S[o + 7] = Math.max(-32767, Math.min(32767, V[a + 5] * u));
    if (w & 1) { out[o + 8] = clamp(Math.round((V[a + 6] / k / lw) * 65535)); out[o + 9] = clamp(Math.round((V[a + 7] / k / lh) * 65535)); } else { const g = V[a + 6] / f.ly, x = word(Math.pow(2, g + V[a + 7] / f.lc), Math.pow(2, g), Math.pow(2, g + V[a + 8] / f.lc)); out[o + 8] = x & 65535; out[o + 9] = x >>> 16; }
  }
  yield; const L = f.light ? { w: f.light.w, h: f.light.h, data: yield* light(new Reader(l[2], LIGHT), f.light.w, f.light.h, f.light.q) } : null, pics = f.pics.map((p, i) => ({ size: p[0], nr: p[1], data: l[3 + i].slice() }));
  return { min: f.min, span: f.span, solid: f.mesh.pieces.reduce((s, p) => s + (p.cut ? 0 : p.n * 3), 0), cut: f.mesh.pieces.reduce((s, p) => s + (p.cut ? p.n * 3 : 0), 0), pieces, vertices: out, index: n > 65535 ? I : Uint16Array.from(I), table: Float32Array.from(f.table), materials: f.table.length / 12, light: L, pics };
}
/** How deep the sun gets, for the house and for the site. */
export function* sun(b) { const { l, f } = parts(b), out = []; for (let i = 0; i < f.size.length; i++) { const a = yield* depths(new Reader(l[1 + i], SUN), f.size[i]), s = f.step[i]; for (let k = 0; k < a.length; k++) a[k] *= s; out.push(a); yield; } return out; }
/** How far it is to the next point nobody can stand on, in tenths of a point, 60 at most. */
function* edge(a, w, h) { const R = 6, n = new Uint8Array(w * h).fill(R * 10); for (let y = 0; y < h; y++) { if (y % 64 === 63) yield; for (let x = 0; x < w; x++) { const i = y * w + x; if (a[i]) continue; n[i] = 0; if (!((x && a[i - 1]) || (x < w - 1 && a[i + 1]) || (y && a[i - w]) || (y < h - 1 && a[i + w]))) continue; for (let v = Math.max(0, y - R); v <= Math.min(h - 1, y + R); v++) for (let u = Math.max(0, x - R); u <= Math.min(w - 1, x + R); u++) { const d = Math.round(Math.sqrt((u - x) * (u - x) + (v - y) * (v - y)) * 10), k = v * w + u; if (d < n[k]) n[k] = d; } } } return n; }
/** What the rooms mirror and the sky, one word a point, in the order of world/instant.js; and where one can walk. */
export function* air(b) {
  const { l, f } = parts(b), N = f.size, sizes = Array.from({ length: f.levels }, (_, k) => N >> k), one = sizes.reduce((s, x) => s + x * x * 6, 0), [w, h] = f.sky, out = new Uint32Array(one * f.many + w * h); let at = 1, base = 0;
  for (const S of sizes) { const W = S * 6, H = S * f.many, pl = []; for (let c = 0; c < 3; c++) pl.push(yield* plane(new Reader(l[at++], LIGHT), W, H, c, c ? f.q.c : f.q.y, f.q.grow)); for (let m = 0; m < f.many; m++) for (let k = 0; k < 6; k++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const i = (m * S + y) * W + k * S + x, g = pl[0][i]; out[m * one + base + k * S * S + y * S + x] = word(Math.pow(2, g + pl[1][i]), Math.pow(2, g), Math.pow(2, g + pl[2][i])); } base += S * S * 6; yield; }
  out.set(yield* light(new Reader(l[at++], LIGHT), w, h, f.qs), one * f.many); const floors = []; for (const g of f.floors) { const data = yield* depths(new Reader(l[at++], SUN), g.w, null, 0, g.h); floors.push({ ...g, data, near: yield* edge(data, g.w, g.h) }); } return { words: out, floors };
}
export const KIND = { room, sun, air };
export function* open(kind, s) { return yield* KIND[kind](yield* bytes(s)); }
/** Everything that may be handed over instead of copied. */
export function hand(x, l = []) { if (!x || typeof x !== 'object') return l; if (ArrayBuffer.isView(x)) { if (!l.includes(x.buffer)) l.push(x.buffer); return l; } for (const v of Object.values(x)) if (v && typeof v === 'object') hand(v, l); return l; }
if (typeof document === 'undefined' && typeof postMessage === 'function' && typeof process === 'undefined') { globalThis.onmessage = ({ data: { nr, kind, s } }) => { try { const g = open(kind, s); let r; do r = g.next(); while (!r.done); postMessage({ nr, r: r.value }, hand(r.value)); } catch (e) { postMessage({ nr, error: String(e?.stack ?? e) }); } }; postMessage({ nr: 0 }); }
export { Reader, Writer };
