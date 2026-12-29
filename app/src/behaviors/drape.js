// Bedroom drapes: {"behavior":"drape"} on every panel of blender/assets/bedroom/curtain_panel.py. Moves, sounds and is used like `curtain` (living room), but the cloth falls
// differently: the even pleats of the heading run together on their way down into fewer folds of unequal width and depth, and the panel gets wider towards the hem.
// shape() is the same formula as shape() in curtain_panel.py (test: build/t/bed/drape_test.mjs); change both or neither.
//   hs: as for curtain, and hem (folds at the hem), deep (greatest depth of a fold there, half of it, metres)
import curtain from './curtain.js';
const { sin, PI, min, max, sqrt, hypot } = Math, TAU = 2 * PI;
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

/** Depth of a pleat whose cloth has the length `arc` while the pleats stand `pitch` apart. */
export function amplitude(pitch, arc) {
  let lo = 0, hi = arc;
  for (let n = 0; n < 20; n++) {
    const A = (lo + hi) / 2; let L = 0, px = 0, py = 0;
    for (let i = 1; i <= 48; i++) { const t = i / 48, x = pitch * t - 0.06 * pitch * sin(2 * TAU * t), y = A * sin(TAU * t); L += hypot(x - px, y - py); px = x; py = y; }
    if (L < arc) lo = A; else hi = A;
  }
  return lo;
}
/** What one position of the slide has in common for all points of the cloth. */
export function setting(width, { n, arc, hem, deep, stack, H, seed }) { return { n, H, seed, width, stack, hem, A0: amplitude(width / n, arc), A1: min(deep, 0.9 * amplitude(width / hem, n * arc / hem)) }; }
/** Point of the cloth: q = pleat number 0..n from the leading edge, h = height above the hem. out = [x from the leading edge outwards, y into the room, y of the lining, how free it hangs]. */
export function shape(q, h, s, out) {
  const { n, seed } = s, f = 1 - h / s.H, b = smooth(0.08, 0.85, f), t = q / n, e = clamp(min(q, n - q), 0, 1), ka = (1 - b) ** 0.8, kb = b ** 0.8;
  const w = t + 0.30 * sin(2 * TAU * t + seed) / (2 * TAU) + 0.25 * sin(3 * TAU * t + seed * 2.3) / (3 * TAU) + 0.12 * sin(5 * TAU * t + seed * 0.7) / (5 * TAU);
  const p = TAU * q, r = TAU * s.hem * w + 0.9 + 0.35 * b * sin(h * 1.3 + seed), a0 = s.A0 * (0.72 + 0.28 * clamp(f * 9, 0, 1)), a1 = s.A1 * (1 + 0.36 * sin(q * 2.1 + seed) + 0.16 * sin(q * 0.9 + seed * 1.7 + h * 0.9));
  const fold = ka * a0 * sin(p) + kb * a1 * sin(r), y = fold + b * (0.012 + 0.010 * sin(q * 0.8 + h * 2.1 + seed));
  out[0] = s.width * t - 0.06 * e * ((1 - b) * s.width / n * sin(2 * p) + b * s.width / s.hem * sin(2 * r)) + s.stack * b * (0.075 * t - 0.025);
  out[1] = y; out[2] = y - clamp(2 * min(q, n - q), 0, 1) * (0.012 + 0.65 * max(0, ka * a0 + kb * a1 + fold)); out[3] = b; return out;
}
/** Half the thickness of the cloth: two layers more in the bottom hem (90 mm) and the side hems (28 mm), pulled in at the stitches. */
export const thick = (q, h, n, arc) => { const side = min(q, n - q) * arc; return (h > 0.0885 && h < 0.0935 && side > 0.028) || (side > 0.0265 && side < 0.0295 && h > 0.09) ? 0.0001 : h < 0.0885 || side < 0.0265 ? 0.0018 : 0.0005; };

const O = [0, 0, 0, 0];
export default {
  ...curtain, name: 'drape',
  setup(node, hs, sys) { curtain.setup.call(this, node, hs, sys); this.hem = hs.hem ?? this.n * 0.7; this.deep = hs.deep ?? 0.037; },
  drape(value) {
    if (!this.cloth) { this.prepare(); if (!this.cloth) return; }
    const { k, h, nc, nr, x, z: face, lining, cell, back, pos, nrm, count, g } = this.cloth, { n, arc, H, side, swing, air, t, seed } = this; this.shown = value; this.shownSwing = swing;
    const width = this.stack + (value - this.joint.min), cl = this.cloth;
    if (cl.at !== value) {          // how it hangs without wind: only when it is pulled
      const s = setting(width, { n, arc, hem: this.hem, deep: this.deep, stack: this.stack, H, seed }), b = (cl.base ??= new Float64Array(nc * nr * 3)); cl.at = value;
      for (let r = 0, o = 0; r < nr; r++) for (let i = 0; i < nc; i++, o += 3) { shape(k[i], h[r], s, O); b[o] = side * O[0]; b[o + 1] = O[1]; b[o + 2] = O[2]; }
    }
    const base = cl.base;
    for (let r = 0, c = 0; r < nr; r++) {
      const hh = h[r], f = max(0, 1 - hh / H), free = 1 - (1 - f) ** 2.5, lag = swing * free * free, gust = air * free * (0.10 + 0.05 * sin(t * 1.1 + hh * 0.7) + 0.03 * sin(t * 2.3 + seed));
      for (let i = 0; i < nc; i++, c++) {
        const q = k[i], wind = gust * (1 + 0.5 * sin(q * 0.9 - t * 1.7 + hh * 1.2)) + air * free * 0.02 * sin(q * 2.2 + t * 3.1 - hh * 2);
        x[c] = base[c * 3] + lag; face[c] = base[c * 3 + 1] + wind; lining[c] = base[c * 3 + 2] + wind;
      }
    }
    for (let i = 0, o = 0; i < count; i++, o += 3) {
      const c = cell[i], z = back[i] ? lining : face, ci = c % nc, l = ci > 0 ? c - 1 : c, r = ci < nc - 1 ? c + 1 : c, d = c >= nc ? c - nc : c, u = c < nc * (nr - 1) ? c + nc : c, hr = h[(c / nc) | 0];
      const ax = x[r] - x[l], az = z[r] - z[l], bx = x[u] - x[d], by = h[(u / nc) | 0] - h[(d / nc) | 0], bz = z[u] - z[d], sg = side * (back[i] ? -1 : 1);
      let nx = -az * by, ny = az * bx - ax * bz, nz = ax * by; const len = sg / (sqrt(nx * nx + ny * ny + nz * nz) || 1); nx *= len; ny *= len; nz *= len;
      const w = thick(k[ci], hr, n, arc); pos[o] = x[c] + nx * w; pos[o + 1] = hr; pos[o + 2] = z[c] + nz * w; nrm[o] = nx; nrm[o + 1] = ny; nrm[o + 2] = nz;
    }
    g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; for (const [i, node] of this.rings) node.position.x = side * (i + 0.25) * width / n;
  },
};
