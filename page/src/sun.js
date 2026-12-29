// How deep the sun gets: one square picture of depths, 0 = nothing. A point is guessed from its three neighbours, as if the surface went on. Used in both directions (coder.js).
import { num, NUM } from './coder.js';
export const PLACES = 4 * 3 * 3 + NUM * 6 * 2 + 8;
const HOLE = 0, D = 40;
/** Gives the depths in steps (Uint16Array N x N), 0 = nothing. */
export function* depths(C, N, src = null, slack = 0, H = N) {      // slack (writing): so many steps deeper is as good
  const a = new Uint16Array(N * H), er = new Uint8Array(N * H);
  for (let y = 0, i = 0; y < H; y++) { if (y % 8 === 7) yield; for (let x = 0; x < N; x++, i++) {
    const l = x ? a[i - 1] : 0, u = y ? a[i - N] : 0, c = x && y ? a[i - N - 1] : 0, r = y && x < N - 1 ? a[i - N + 1] : 0, k = (l ? 1 : 0) + (u ? 1 : 0) + (c ? 1 : 0) * 1, z = C.bit(HOLE + (l ? 1 : 0) + (u ? 2 : 0) + (r ? 4 : 0) + (c ? 8 : 0), src ? src[i] === 0 : 0); void k; if (z) continue;
    let g; if (l && u && c) { g = l + u - c; const ll = x > 1 ? a[i - 2] : 0, uu = y > 1 ? a[i - 2 * N] : 0; if (r && er[i - N + 1] < 2 && er[i - 1] > 3) g = u + (u - c); else if (ll && er[i - 1] === 0 && er[i - N] > 3) g = 2 * l - ll; void uu; } else g = l || u || r || c || 0;
    const e = (x ? er[i - 1] : 0) + (y ? er[i - N] : 0) + (y && x < N - 1 ? er[i - N + 1] : 0), q = e === 0 ? 0 : e < 3 ? 1 : e < 7 ? 2 : e < 16 ? 3 : e < 60 ? 4 : 5, both = l && u && c ? 0 : 6;
    let w = 0; if (src) { w = src[i] - g; if (w >= 0 && w <= slack) w = 0; else if (slack) w -= Math.min(slack >> 1, src[i] - 1); if (g + w < 1) w = 1 - g; } const d = num(C, D + (q + both) * NUM, w); a[i] = g + d; er[i] = Math.min(255, Math.abs(d));
  } } return a;
}
