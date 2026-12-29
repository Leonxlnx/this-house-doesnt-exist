// Room acoustics. Reverberation time from volume and absorption (Sabine / Eyring, three bands), early reflections from the mirror images
// of a shoebox, then a decorrelated stereo tail. Level: the reverberant field against the direct sound at one metre is 16 pi / A.
import { SR, rng, hash, clamp, biquad, run } from './core.js';

/** Average absorption of the surfaces at 125-250, 500-2000 and 4000+ Hz. soft: 0 bare tiles .. 1 full of clothes. */
export const absorption = (soft) => { const s = clamp(soft, 0, 1); return [0.09 + 0.12 * s, 0.05 + 0.36 * s, 0.07 + 0.45 * s]; };

/**
 * size [x, y, z] metres, soft 0..1 -> {volume, surface, rt: [low, mid, high] s, A: absorption area m2 (mid), wet: dB of the reverberant field relative to the direct sound at 1 m, critical: metres}
 */
export function acoustics(size, soft) {
  const [x, y, z] = size, V = x * y * z, S = 2 * (x * y + y * z + x * z), a = absorption(soft), air = [0, 0.003, 0.022];
  const rt = a.map((k, i) => clamp((0.161 * V) / (-S * Math.log(1 - k) + 4 * air[i] * V), 0.12, 6)), A = -S * Math.log(1 - a[1]);
  return { volume: V, surface: S, rt, A, wet: 10 * Math.log10((16 * Math.PI) / A), critical: Math.sqrt(A / (16 * Math.PI)) };
}

/** How soft each room of the house is. Unknown rooms: 0.3. */
export const SOFTNESS = {
  f1_study: 0.42, f1_foyer: 0.12, f1_kitchen: 0.16, f1_dining: 0.2, f1_living: 0.36, f1_mudhall: 0.26, f1_powder: 0.1, f1_laundry: 0.13, garage: 0.08,
  f2_hall: 0.24, f2_primary: 0.48, f2_primary_bath: 0.08, f2_closet: 0.85, f2_hallbath: 0.1, f2_kid: 0.45, f2_guest: 0.46, f2_office: 0.36, f3_loft: 0.42,
};

/** Outdoors: almost nothing comes back, a faint slap from the house and the trees. */
export const OUTDOOR = { volume: 1e5, surface: 1e4, rt: [0.5, 0.45, 0.3], A: 4000, wet: -19, critical: 9, open: true };

/**
 * Stereo impulse response [left, right], normalised to energy 1 per channel pair (level is set with `wet`).
 * The direct sound is not in it.
 */
export function response(size, soft, { seed = 1, open = false, sr = SR } = {}) {
  const ac = open ? OUTDOOR : acoustics(size, soft), r = rng(hash('room') + seed), len = clamp(Math.max(ac.rt[0], ac.rt[1]) * 1.05, 0.18, 3.2), n = Math.round(len * sr), L = new Float32Array(n), R = new Float32Array(n);
  // the tail starts when reflections get dense: mixing time about sqrt(V) milliseconds
  const mix = open ? 0.03 : clamp(Math.sqrt(ac.volume) / 1000, 0.004, 0.03);
  for (const [out, k] of [[L, 0], [R, 1]]) {
    const bands = [['lp', 280], ['bp', 1000], ['hp', 3400]].map(([type, f], b) => {
      const x = new Float32Array(n), d = Math.exp(-6.9078 / (ac.rt[b] * sr)), start = Math.round(mix * sr * (0.6 + 0.4 * r())); let e = 1; const ramp = Math.round(mix * sr);
      for (let i = start; i < n; i++) { x[i] = (r() + r() - 1) * e * Math.min(1, (i - start) / ramp); e *= d; }
      return run(x, biquad(type, f, type === 'bp' ? 0.42 : 0.6, 0, sr));
    });
    for (let i = 0; i < n; i++) out[i] = bands[0][i] * 0.9 + bands[1][i] + bands[2][i] * 0.8;
    // mirror images of a listener and a source at ordinary places, up to second order
    if (!open) {
      const [X, Y, Z] = size, s = [0.31 * X, 0.42 * Y, 0.4 * Z], m = [0.62 * X, 0.66 * Y, 0.52 * Z], refl = Math.sqrt(1 - absorption(soft)[1]), hot = Math.sqrt((out.reduce((q, v) => q + v * v, 0) || 1) / n) * 9;
      for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) for (let q = -1; q <= 1; q++) {
        const order = Math.abs(i) + Math.abs(j) + Math.abs(q); if (!order || order > 3) continue; const at = (v, k2, size1) => (k2 % 2 ? size1 - v : v) + k2 * size1;
        const dx = at(s[0], i, X) - m[0] + (k ? 0.09 : -0.09), dy = at(s[1], j, Y) - m[1], dz = at(s[2], q, Z) - m[2], dist = Math.hypot(dx, dy, dz), direct = Math.hypot(s[0] - m[0], s[1] - m[1], s[2] - m[2]), t = Math.max(0, (dist - direct) / 343) + 0.0012;
        const side = dx / dist, ear = 0.5 + 0.5 * (k ? side : -side), g = (hot * refl ** order * (0.45 + 0.55 * ear)) / Math.max(0.6, dist) * (r() < 0.5 ? 1 : -1), p = Math.round(t * sr); if (p + 4 >= n) continue;
        out[p] += g * 0.6; out[p + 1] += g * 0.3; out[p + 2] += g * 0.12;   // walls are not mirrors: slightly smeared
      }
    } else for (const [t, g] of [[0.021, 0.5], [0.058, 0.35], [0.094, 0.2]]) { const p = Math.round((t + k * 0.004) * sr); for (let i = 0; i < 90; i++) if (p + i < n) out[p + i] += (r() - 0.5) * g * 0.2 * Math.exp(-i / 30); }
  }
  // a small high-pass keeps rumble out, then unit energy
  for (const x of [L, R]) { run(x, biquad('hp', 70, 0.6, 0, sr)); const f = Math.round(0.012 * sr); for (let i = 0; i < f; i++) x[n - 1 - i] *= i / f; }
  let e = 0; for (let i = 0; i < n; i++) e += L[i] * L[i] + R[i] * R[i]; const g = 1 / Math.sqrt(e / 2 || 1); for (let i = 0; i < n; i++) { L[i] *= g; R[i] *= g; }
  return [L, R];
}

/** Reverberation time measured from an impulse response (Schroeder integral, -5 to -25 dB, times three). For the tests. */
export function measureRt(x, sr = SR) {
  const e = new Float64Array(x.length); let s = 0; for (let i = x.length - 1; i >= 0; i--) { s += x[i] * x[i]; e[i] = s; }
  const at = (d) => { const lim = e[0] * 10 ** (d / 10); let i = 0; while (i < e.length && e[i] > lim) i++; return i / sr; }; return (at(-25) - at(-5)) * 3;
}

// ------------------------------------------------------------------ sound through walls
/** Broadband loss in dB and the frequency above which it gets steep, for things a sound has to pass. */
export const BARRIER = {
  open: { db: 0, cut: 20000 }, door: { db: 17, cut: 900 }, door_front: { db: 24, cut: 600 }, glass: { db: 23, cut: 800 }, garage_door: { db: 16, cut: 700 },
  wall: { db: 30, cut: 320 }, wall_ext: { db: 36, cut: 220 }, floor: { db: 32, cut: 240 },
};
