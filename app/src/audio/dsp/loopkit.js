// Tools for endless sounds: everything here repeats without a seam. Noise is crossfaded onto itself, tones get a whole number of periods,
// single events wrap around the end.
import { SR, band, white, pink, buf, jitter, loopify, fit, gain } from './core.js';
import { bubble } from './parts.js';

const TAU = Math.PI * 2;
export const XF = 0.4;
/** Noise of len seconds that repeats without a seam. make(n) returns n samples. */
export const wrap = (len, make) => { const x = loopify(make(Math.round((len + XF) * SR)), XF); return x; };
/** Adds src with wrap-around. */
export const put = (o, src, at, g = 1) => { const n = o.length; let k = Math.round(at * SR) % n; for (let i = 0; i < src.length; i++) { o[k] += src[i] * g; if (++k === n) k = 0; } };
/** Slow random level that repeats after len seconds, 0..1. */
export const wander = (r, len, rate) => { const p = Array.from({ length: Math.max(2, Math.round(len * rate)) }, () => r()); return (t) => { const u = ((t / len) % 1) * p.length, i = u | 0, f = u - i, s = f * f * (3 - 2 * f); return p[i % p.length] + (p[(i + 1) % p.length] - p[i % p.length]) * s; }; };
/** Harmonic tone: list of [Hz, level], phases random, whole periods. mod(t) multiplies. */
export const hum = (o, r, list, mod = null) => { const len = o.length / SR; for (const [f, g] of list) { const w = (TAU * fit(f, len)) / SR, p = r() * TAU; for (let i = 0; i < o.length; i++) o[i] += g * Math.sin(w * i + p) * (mod ? mod(i / SR) : 1); } return o; };
export const mix = (o, x, g = 1) => { for (let i = 0; i < o.length; i++) o[i] += x[i] * g; return o; };
/** Bubbles: rate per second, radius range in metres (small ones are more common). */
export const bubbles = (o, r, rate, lo, hi, g, rise = 0.08) => { const len = o.length / SR, t = new Float32Array(Math.round(0.4 * SR)); for (let k = 0; k < rate * len; k++) { const rad = lo * (hi / lo) ** (r() ** 1.6); t.fill(0); bubble(t, r, 0, rad, (rad / hi) ** 0.7 * (0.3 + 0.7 * r()), rise); put(o, t, r() * len, g); } return o; };
/** Series motor or fan: rotation Hz, blades, harmonics and air noise. */
export const motor = (r, len, { rev, blades = 0, harm = 8, tone = 0.3, slot = 0, air = [200, 5000], hiss = 0.5, wobble = 0.1 }) => {
  const o = wrap(len, (n) => band(white(n, r), air[0], air[1])); gain(o, hiss * 1.6); const l = [], w = wander(r, len, 5);
  for (let k = 1; k <= harm; k++) l.push([rev * k, (tone * jitter(r, 0.5)) / k]); if (blades) for (let k = 1; k <= 3; k++) l.push([rev * blades * k, (tone * 0.9) / k]); if (slot) for (let k = 1; k <= 3; k++) { l.push([rev * slot * k, (tone * 0.7) / k], [rev * (slot * k + 1), (tone * 0.3) / k], [rev * (slot * k - 1), (tone * 0.3) / k]); }
  return hum(o, r, l, (t) => 1 - wobble * w(t));
};
