// Impacts. Two things that hit each other both ring: every material has a set of modes (from its shape family, size, stiffness)
// and losses, the contact time of the hit (Hertz) decides how bright both of them sound, and the radiated level comes from the
// energy of the hit. Physics hands over impulse and masses, nothing here is tuned per object.
import { rng, hash, ring, burst, band, white, add, finish, pulseGain, clamp, jitter, pick, SR } from './core.js';

/**
 * E    effective Young's modulus at the contact, Pa
 * eta  loss factor of the material, k extra loss per second by whatever touches it: t60 = 1 / (eta f / 2.2 + k)
 * c    lowest mode = c / size (size = radius of the bounding sphere in metres)
 * fam  mode family: bar, plate, shell, lump
 * eff  share of the impact energy that leaves as sound
 * nz   contact noise [low Hz, high Hz, t60 s, level against the modes]
 */
export const SOUND = {
  wood:        { E: 1.2e9, eta: 0.022,  k: 10, c: 70,  fam: 'plate', n: 14, eff: 5e-5,  m: 0.6,  nz: [400, 5000, 0.012, 0.35] },
  metal:       { E: 1.9e11, eta: 0.0009, k: 1.8, c: 42, fam: 'bar',  n: 12, eff: 2e-4,  m: 0.25, nz: [3000, 14000, 0.006, 0.25] },
  metal_thin:  { E: 6e10,  eta: 0.0018, k: 2.8, c: 52,  fam: 'shell', n: 18, eff: 4e-4,  m: 0.4,  nz: [1500, 11000, 0.01, 0.25] },
  glass:       { E: 6.5e10, eta: 0.0022, k: 2.4, c: 100, fam: 'shell', n: 10, eff: 2e-4, m: 0.25, nz: [4000, 15000, 0.004, 0.22] },
  ceramic:     { E: 6e10,  eta: 0.0042, k: 3.2, c: 95,  fam: 'shell', n: 12, eff: 1.6e-4, m: 0.4, nz: [2500, 12000, 0.006, 0.3] },
  plastic:     { E: 1.6e9, eta: 0.05,   k: 14, c: 46,  fam: 'shell', n: 12, eff: 5e-5,  m: 0.15, nz: [900, 7000, 0.012, 0.45] },
  rubber:      { E: 6e6,   eta: 0.2,    k: 22, c: 9,   fam: 'lump',  n: 4,  eff: 6e-6,  m: 0.15, nz: [120, 1400, 0.02, 0.35] },
  fabric:      { E: 1.2e6, eta: 0.4,    k: 30, c: 14,  fam: 'lump',  n: 3,  eff: 6e-7,  m: 0.3,  nz: [250, 4200, 0.06, 0.9] },
  paper:       { E: 5e7,   eta: 0.12,   k: 30, c: 24,  fam: 'plate', n: 8,  eff: 6e-6,  m: 0.2,  nz: [900, 9000, 0.03, 1.1] },
  cardboard:   { E: 4e7,   eta: 0.09,   k: 20, c: 28,  fam: 'plate', n: 10, eff: 1.4e-5, m: 0.3, nz: [300, 4500, 0.025, 0.6] },
  stone:       { E: 5e10,  eta: 0.006,  k: 26, c: 380, fam: 'plate', n: 8,  eff: 1.6e-5, m: 2,   nz: [1800, 10000, 0.006, 0.7] },
  food_soft:   { E: 4e5,   eta: 0.5,    k: 40, c: 8,   fam: 'lump',  n: 3,  eff: 1.2e-6, m: 0.15, nz: [250, 3000, 0.035, 0.9] },
  food_hard:   { E: 8e6,   eta: 0.12,   k: 26, c: 13,  fam: 'lump',  n: 5,  eff: 1e-5,  m: 0.18, nz: [400, 3500, 0.015, 0.4] },
  leather:     { E: 2e7,   eta: 0.25,   k: 28, c: 14,  fam: 'lump',  n: 4,  eff: 2.5e-6, m: 0.6, nz: [300, 3500, 0.03, 0.7] },
  foam:        { E: 1e5,   eta: 0.5,    k: 36, c: 10,  fam: 'lump',  n: 3,  eff: 3e-7,  m: 0.3,  nz: [200, 2200, 0.05, 0.9] },
  liquid_full: { E: 5e10,  eta: 0.018,  k: 9,  c: 62,  fam: 'shell', n: 9,  eff: 8e-5,  m: 0.6,  nz: [2000, 9000, 0.006, 0.3] },
};
export const soundOf = (mat) => (SOUND[mat] ? mat : mat === 'food' ? 'food_soft' : 'wood');

/** Sizes and contact times that are rendered in advance; playback picks the nearest one. */
export const SIZES = [0.028, 0.065, 0.15, 0.4];
export const TAUS = [0.00014, 0.0005, 0.0018, 0.007];
const nearest = (list, x) => { let b = 0, d = Infinity; list.forEach((v, i) => { const e = Math.abs(Math.log(v / x)); if (e < d) { d = e; b = i; } }); return b; };
export const sizeClass = (r) => nearest(SIZES, clamp(r, 0.01, 1.5));
export const tauClass = (t) => nearest(TAUS, clamp(t, 5e-5, 0.03));

/** Mode ratios of a shape family. */
function ratios(fam, n, r) {
  const out = [];
  if (fam === 'bar') for (let k = 1; out.length < n; k++) { const x = (2 * k + 1) ** 2 / 9; out.push(x); if (k > 1) out.push(x * pick(r, 1.1, 1.45)); }           // free bar, plus sideways and twisting modes between
  else if (fam === 'shell') for (let k = 2; out.length < n; k++) { const x = (k * (k * k - 1)) / Math.sqrt(k * k + 1) / 2.683; out.push(x, x * pick(r, 1.002, 1.012)); if (k > 2) out.push(x * pick(r, 1.15, 1.6)); }   // rim modes come in pairs that beat
  else if (fam === 'plate') { const a = pick(r, 1.15, 1.7), l = []; for (let i = 0; i < 7; i++) for (let j = 0; j < 7; j++) if (i + j > 1) l.push((i * i + a * j * j) * (i && j ? 1 : 1.03)); l.sort((x, y) => x - y); for (let i = 0; i < n && i < l.length; i++) out.push(l[i] / l[0]); }
  else for (let k = 0; k < n; k++) out.push(1 + k * pick(r, 0.7, 1.1));
  return out.slice(0, n);
}

/** The modes of a thing. Same seed, same thing. */
export function modes(mat, size, seed = 1) {
  const m = SOUND[soundOf(mat)], r = rng((hash(mat) ^ Math.imul(seed, 2654435761)) >>> 0), f1 = (m.c / size) * jitter(r, 0.14);
  return ratios(m.fam, m.n, r).map((x, i) => {
    const f = f1 * x * jitter(r, 0.012), t60 = 1 / ((m.eta * f) / 2.2 + m.k), node = 0.25 + 0.75 * Math.abs(Math.cos(r() * Math.PI));   // node: where it was hit
    const ka = (6.2832 * f * size) / 343, radiates = m.fam === 'bar' ? (ka * ka) / (1 + ka * ka) : ka / Math.sqrt(1 + ka * ka);         // things small against the wavelength push little air: a fork is bright, not low
    return { f, t60, a: (node * radiates) / Math.sqrt(1 + i * (m.fam === 'bar' ? 0.12 : 0.35)) };
  });
}

/** How much of the modal energy a hit of contact time tau still excites, 0..1. */
export function excited(mat, size, tau) {
  let a = 0, b = 0; for (const x of modes(mat, size)) { const e = x.a * x.a * x.t60; a += e; b += e * pulseGain(x.f, tau) ** 2; }
  return b / a;
}

/** One body after one hit, normalised. mat, size in metres, tau = contact time in seconds, seed = which thing, take = the same thing hit in another place: same modes, other levels, other contact noise. */
export function impact({ mat = 'wood', size = 0.1, tau = 0.0005, seed = 1, take = 0 }) {
  const m = SOUND[soundOf(mat)], list = modes(mat, size, seed), r = rng(hash(mat) + seed * 7919 + Math.round(size * 1e4) * 31 + take * 104729);
  if (take) for (const x of list) x.a *= 0.45 + 1.1 * Math.abs(Math.cos(r() * Math.PI));
  const longest = Math.min(2.4, Math.max(0.05, ...list.map((x) => x.t60))), out = new Float32Array(Math.ceil((longest * 1.15 + 0.03 + tau * 4) * SR));
  ring(out, list, { tau });
  let e = 0; for (const x of list) e = Math.max(e, x.a * pulseGain(x.f, tau));
  const [lo, hi, t, g] = m.nz, top = clamp(1.4 / tau, lo * 1.6, hi), low = Math.min(lo, top / 3);
  add(out, burst(r, { lo: low, hi: top, a: tau * 0.5, t60: t + tau * 2, g: 1 }), 0, g * e * 1.6);
  // the push of the whole body against the air: a dull thump for heavy and soft things
  const thump = clamp(0.35 / tau, 55, 260), heavy = clamp(size / 0.2, 0.1, 1.2);
  ring(out, [{ f: thump, t60: 0.05 + 0.05 * heavy, a: 1 }], { tau: Math.min(tau, 0.002), g: e * 0.5 * heavy });
  return finish(out, { hpf: 30, fadeIn: Math.min(0.0005, tau), trim: -66 });
}

/** Contact time of a hit after Hertz, seconds. mass kg (the lighter one), v m/s. */
export function contactTime(matA, matB, mass, v) {
  const a = SOUND[soundOf(matA)], b = SOUND[soundOf(matB)], E = 1 / (0.91 / a.E + 0.91 / b.E), R = 0.006 + 0.02 * Math.cbrt(mass);
  return clamp(2.87 * ((mass * mass) / (R * E * E * Math.max(0.02, v))) ** 0.2, 5e-5, 0.03);
}

/**
 * What a contact between two bodies sounds like. info per body: {mat, mass (kg, Infinity = part of the house), size (m)}.
 * Returns [{mat, s: size class, t: tau class, db: LAFmax at 1 m, tau}], loudest first.
 */
export function hit(a, b, impulse) {
  const ma = a.mass ?? SOUND[soundOf(a.mat)].m, mb = b.mass ?? Infinity, light = Math.min(ma, mb, 80), v = impulse / light, energy = 0.5 * impulse * v, tau = contactTime(a.mat, b.mat, light, v), out = [];
  for (const x of [a, b]) {
    const fixed = !((x.mass ?? 1) < Infinity), size = x.size ?? (fixed ? 0.4 : 0.03 + 0.07 * Math.cbrt((x.mass ?? 0.3) / 0.3)), m = SOUND[soundOf(x.mat)];
    // a floor or a counter is heavy and held everywhere: it takes little of the energy
    const share = fixed ? 0.25 : 0.5, sound = m.eff * share * energy * (0.004 + 0.996 * excited(x.mat, size, tau));
    out.push({ mat: soundOf(x.mat), s: sizeClass(size), t: tauClass(tau), tau, db: 129 + 10 * Math.log10(Math.max(1e-15, sound / 6.283)) });
  }
  return out.sort((x, y) => y.db - x.db);
}

// ------------------------------------------------------------------ friction
/** Sound classes of a sliding pair, from the two materials. */
export function frictionClass(a, b) {
  const soft = (m) => m === 'fabric' || m === 'foam' || m === 'leather' || m === 'food_soft', hard = (m) => m === 'ceramic' || m === 'stone' || m === 'glass' || m === 'liquid_full', metal = (m) => m === 'metal' || m === 'metal_thin';
  if (soft(a) || soft(b)) return 'fabric'; if (a === 'paper' || b === 'paper' || a === 'cardboard' || b === 'cardboard') return 'paper';
  if (a === 'rubber' || b === 'rubber') return 'rubber'; if (metal(a) || metal(b)) return hard(a) || hard(b) || (metal(a) && metal(b)) ? 'metal' : 'wood'; if (hard(a) && hard(b)) return 'ceramic'; if (hard(a) || hard(b)) return 'hard'; return 'wood';
}
const SLIDE = {   // noise band, tilt, resonances of the two parts, roughness (grains per second at 0.3 m/s)
  wood: { lo: 180, hi: 4200, f: [310, 720, 1450], q: 5, grain: 170 }, hard: { lo: 500, hi: 7000, f: [900, 2100, 3600], q: 7, grain: 260 }, ceramic: { lo: 1100, hi: 11000, f: [1900, 3900, 6500], q: 9, grain: 380 },
  metal: { lo: 1300, hi: 13000, f: [2300, 4700, 7600], q: 14, grain: 420 }, paper: { lo: 900, hi: 9500, f: [1800, 3300], q: 1.5, grain: 300 }, fabric: { lo: 350, hi: 4800, f: [900], q: 1, grain: 500 }, rubber: { lo: 200, hi: 2600, f: [520, 1100], q: 4, grain: 90 },
};
/** Raw sliding noise at about 0.3 m/s, `len` seconds; the caller makes the loop seamless. */
export function slide(kind, len, seed = 1) {
  const s = SLIDE[kind] ?? SLIDE.wood, r = rng('slide' + kind + seed), n = Math.round(len * SR), out = new Float32Array(n), base = band(white(n, r), s.lo, s.hi);
  for (let i = 0; i < n; i++) out[i] = base[i] * 0.4;
  for (const f of s.f) { const x = band(white(n, r), f / (1 + 0.5 / s.q), f * (1 + 0.5 / s.q)); for (let i = 0; i < n; i++) out[i] += x[i] * 1.6; }
  // roughness: random grains, not a steady hiss
  const g = new Float32Array(n), step = SR / s.grain; for (let p = r() * step; p < n; p += step * (0.3 + 1.4 * r())) { const a = 0.35 + r() * r() * 1.3, w = step * (0.6 + r()); for (let i = 0; i < w && p + i < n; i++) g[(p + i) | 0] += a * Math.sin((Math.PI * i) / w); }
  for (let i = 0; i < n; i++) out[i] *= 0.25 + g[i];
  return out;
}
/** Rolling: a rumble with one uneven turn after the other. */
export function roll(kind, len, turn = 1 / 3, seed = 1) {
  const hard = kind !== 'wood', r = rng('roll' + kind + seed), n = Math.round(len * SR), x = band(white(n, r), hard ? 160 : 90, hard ? 2600 : 900), y = band(white(n, r), 60, 240), turns = Math.max(1, Math.round(len / turn));
  for (let i = 0; i < n; i++) { const p = (6.28319 * turns * i) / n; x[i] = (x[i] * (hard ? 0.7 : 0.4) + y[i] * 1.6) * (0.65 + 0.25 * Math.sin(p) + 0.1 * Math.sin(3 * p + 1)); }
  for (let k = 0; k < len * (hard ? 26 : 14); k++) add(x, burst(r, { lo: hard ? 900 : 300, hi: hard ? 7000 : 2500, a: 0.0004, t60: 0.008, g: 0.25 * r() }), r() * (len - 0.05));
  return x;
}
