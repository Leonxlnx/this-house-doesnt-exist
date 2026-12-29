// Shared pieces of the one-shot sounds: small bodies that are struck, things that scrape, bubbles, creaks, and showers of tiny events.
import { SR, ring, burst, band, white, ad, ahr, env, add, finish, buf, pick, jitter, drift } from './core.js';

/** f: modes, t: decay of the lowest mode (higher ones are shorter), nz: contact noise [lo, hi, t60, level] */
export const PARTS = {
  tongue:   { f: [2100, 3350, 5200, 7600], t: 0.028, nz: [2500, 12000, 0.006, 0.5] },          // small steel bolt
  strike:   { f: [1450, 2750, 4400, 6900, 9800], t: 0.045, nz: [2000, 13000, 0.005, 0.4] },    // brass plate in the frame
  door:     { f: [92, 148, 215, 318, 460, 640, 900], t: 0.085, nz: [200, 2500, 0.02, 0.18] },
  heavy:    { f: [62, 104, 156, 238, 350, 520], t: 0.12, nz: [120, 1800, 0.025, 0.2] },
  frame:    { f: [180, 270, 410, 620], t: 0.05, nz: [300, 3000, 0.012, 0.2] },
  cabinet:  { f: [165, 240, 330, 470, 690, 1020, 1500], t: 0.055, nz: [300, 4500, 0.012, 0.25] },
  drawer:   { f: [120, 185, 260, 390, 560, 840], t: 0.055, nz: [250, 3500, 0.014, 0.25] },
  bumper:   { f: [210, 420, 700], t: 0.022, nz: [300, 1800, 0.01, 0.5] },                      // rubber dot
  plastic:  { f: [780, 1240, 1900, 2850, 4200], t: 0.016, nz: [1200, 8000, 0.006, 0.5] },
  shell:    { f: [240, 390, 610, 930, 1500], t: 0.032, nz: [500, 5000, 0.012, 0.35] },         // housing of an appliance
  snap:     { f: [2600, 3900, 5600, 8300], t: 0.007, nz: [2500, 14000, 0.003, 0.8] },          // metal dome or leaf that snaps over
  sheet:    { f: [115, 190, 310, 480, 730, 1090, 1700, 2600], t: 0.13, nz: [400, 7000, 0.02, 0.25] },
  steel:    { f: [650, 1150, 1900, 3100, 4800], t: 0.06, nz: [1500, 9000, 0.008, 0.35] },
  spring:   { f: [410, 1130, 2210, 3650, 5400], t: 0.11, nz: [1500, 9000, 0.004, 0.2] },
  glass:    { f: [210, 380, 640, 1100, 1900, 3000], t: 0.08, nz: [800, 8000, 0.01, 0.2] },
  wallbox:  { f: [240, 390, 640], t: 0.03, nz: [500, 4000, 0.008, 0.3] },
  gasket:   { f: [74, 118, 170], t: 0.055, nz: [90, 900, 0.045, 0.8] },
  key:      { f: [3600, 5150, 7350, 9900], t: 0.07, nz: [4000, 15000, 0.004, 0.4] },
  pin:      { f: [4200, 6100, 9000], t: 0.012, nz: [3500, 15000, 0.003, 0.6] },
  thud:     { f: [48, 71, 102], t: 0.12, nz: [40, 400, 0.05, 0.4] },
};
export const strike = (out, r, part, at, g, tau) => {
  const p = PARTS[part]; if (!p) throw new Error('part ' + part);
  ring(out, p.f.map((f, i) => ({ f: f * jitter(r, 0.03), t60: (p.t * jitter(r, 0.15)) / (1 + i * 0.22), a: (0.45 + 0.55 * r()) / Math.sqrt(1 + i * 0.4) })), { at, tau, g });
  add(out, burst(r, { lo: p.nz[0], hi: Math.min(p.nz[1], Math.max(p.nz[0] * 2, 2.5 / tau)), a: tau * 0.6, t60: p.nz[2] + tau, g: g * p.nz[3] * 1.5 }), at);
};
/** Scrape: band noise with grains, level shape rise-hold-fall. */
export const scrape = (out, r, at, dur, lo, hi, g, rough = 60) => {
  const x = band(white(Math.round(dur * SR), r), lo, hi), d = drift(r, rough, dur + 0.1), e = ahr(dur * 0.25, dur * 0.35, dur * 0.4); add(out, env(x, (t) => e(t) * (0.35 + d(t) * d(t) * 1.6)), at, g * 1.8);
};

PARTS.ball = { f: [5900, 9200, 12600], t: 0.007, nz: [2200, 9000, 0.004, 0.9] };        // phenolic pool balls, 57 mm

// ------------------------------------------------------------------ water drops (Minnaert bubbles)
/**
 * A drop or a stirred surface sounds because of the air bubbles it traps: each one is a sine of 3.26 / radius Hz that rises as the
 * bubble comes up. radius in metres.
 */
export function bubble(out, r, at, radius, g = 1, rise = 0.1) {
  const f0 = 3.26 / radius, d = 0.13 / radius + 0.0072 * radius ** -1.5, n = Math.min(out.length - Math.round(at * SR), Math.round((6.9 / d) * SR)), o = Math.max(0, Math.round(at * SR)); let p = 0;
  for (let i = 0; i < n; i++) { const t = i / SR, e = Math.exp(-d * t) * Math.min(1, t * f0 * 0.7); out[o + i] += g * e * Math.sin(p); p += (6.28319 * f0 * (1 + rise * d * t)) / SR; }
}

/** Stick-slip of dry wood or a hinge: a train of small clicks whose rate wanders, ringing in the part. */
export function creak(out, r, at, dur, f, g) {
  const d = drift(r, 7, dur + 1), m = [1, 1.63, 2.55, 3.9].map((k, i) => ({ f: f * k * 2.1 * jitter(r, 0.05), t60: 0.018 / (1 + i * 0.3), a: 1 / (1 + i * 0.6) }));
  for (let t = 0; t < dur; ) { const x = Math.sin((Math.PI * t) / dur); ring(out, m, { at: at + t, tau: 0.0005, g: g * x * (0.6 + 0.4 * r()) }); t += 1 / (f * (0.35 + 0.5 * d(t))) + r() * 0.0012; }
}
/** Tones of an appliance: [at, length, Hz, level]; `soft` adds a decaying, rounder tone instead of a flat piezo beep. */
export function tones(list, ramp = 0.003, soft = 0) {
  const o = buf(Math.max(...list.map((x) => x[0] + x[1])) + 0.05 + soft);
  for (const [at, len, f, g] of list) { const n = Math.round((len + soft) * SR), s = Math.round(at * SR); for (let i = 0; i < n; i++) { const t = i / SR, e = Math.min(1, t / ramp) * (soft ? Math.exp((-3 * t) / (len + soft)) * Math.min(1, (len + soft - t) / 0.02) : Math.min(1, Math.max(0, (len - t) / ramp))), w = 6.28319 * f * t; o[s + i] += g * e * (Math.sin(w) + (soft ? 0.12 : 0.3) * Math.sin(2 * w) + (soft ? 0.05 : 0.22) * Math.sin(3 * w)); } }
  return finish(o, { hpf: 60 });
}
// ------------------------------------------------------------------ showers of tiny events
/** Loudness of one event of a crackling thing. Paper, foil and glass follow a power law: P(E) ~ E^-1.3..1.6 (Houle and Sethna 1996 for
 *  crumpled paper), many faint ones and a few loud ones. Returns an amplitude in lo..1; alpha belongs to the amplitude. */
export const power = (r, lo = 0.03, alpha = 1.6) => { const k = 1 - alpha; return (lo ** k + r() * (1 - lo ** k)) ** (1 / k); };
/** Random moments in 0..dur with density shape(0..1); shape has to stay within 0..1. */
export const moments = (r, n, dur, shape = () => 1) => { const out = []; for (let i = 0, tries = 0; i < n && tries < n * 40; tries++) { const u = r(); if (r() <= shape(u)) { out.push(u * dur); i++; } } return out.sort((a, b) => a - b); };
/**
 * n little snaps over dur seconds. lo, hi band of the snaps [Hz], t60 of one, alpha of the power law, shape density over the time 0..1.
 * Eight different snaps are filtered once and reused at random level: a thousand of them cost less than one filter per event.
 */
export function crackle(out, r, { at = 0, dur = 0.5, n = 200, lo = 1000, hi = 10000, t60 = 0.004, alpha = 1.6, least = 0.04, g = 1, shape } = {}) {
  const kinds = Array.from({ length: 10 }, () => { const l = lo * (0.7 + 1.1 * r()); return burst(r, { lo: l, hi: Math.max(l * 1.8, Math.min(20000, hi * (0.6 + 0.5 * r()))), a: 0.00008, t60: t60 * (0.6 + 0.9 * r()) }); });
  for (const t of moments(r, n, dur, shape)) add(out, kinds[(r() * kinds.length) | 0], at + t, g * power(r, least, alpha) * (r() < 0.5 ? -1 : 1));
  return out;
}
/** Many small hard bodies that fall on something or on each other: bodies = ready impacts, times in seconds, level(t). */
export function rain(out, r, bodies, times, level = () => 1, least = 0.08, alpha = 1.5) { for (const t of times) add(out, bodies[(r() * bodies.length) | 0], t, level(t) * power(r, least, alpha) * (r() < 0.5 ? -1 : 1)); return out; }
/** Noise that is rubbed in jerks: band lo..hi, envelope e(t), rough = jerks per second, deep 0..1 = how much the level falls between them. */
export const rub = (r, dur, lo, hi, e, rough = 50, deep = 0.8) => { const d = drift(r, rough, dur + 0.2); return env(band(white(Math.round(dur * SR), r), lo, hi), (t) => e(t) * (1 - deep + deep * d(t) ** 2 * 2.2)); };
/** Stick-slip in regular jerks (tape from the roll, a cap on its thread, a damp finger on glass): rate(t) jerks per second, each one a short knock with modes f. */
export function slips(out, r, { at = 0, dur = 0.4, rate = () => 200, f = [900, 2300, 4100], t60 = 0.004, g = 1, shape = () => 1, loose = 0.25, lo = 1200, hi = 9000, noise = 0.5 }) {
  const kinds = Array.from({ length: 6 }, () => { const x = buf(t60 * 3 + 0.004); ring(x, f.map((v, i) => ({ f: v * jitter(r, 0.08), t60: t60 / (1 + i * 0.25), a: (0.5 + 0.5 * r()) / (1 + i * 0.4) })), { at: 0, tau: 0.0002 }); add(x, burst(r, { lo, hi, a: 0.0001, t60: t60 * 0.7, g: noise }), 0); return x; });
  for (let t = 0; t < dur; t += jitter(r, loose) / Math.max(5, rate(t / dur))) add(out, kinds[(r() * 6) | 0], at + t, g * shape(t / dur) * (0.55 + 0.45 * r()));
  return out;
}
/** Rounds off the first peak the way a small microphone does: more body for the same headroom. k = how many times over. */
export const soften = (x, k) => { let p = 0; for (let i = 0; i < x.length; i++) p = Math.max(p, Math.abs(x[i])); if (p > 0) for (let i = 0; i < x.length; i++) x[i] = Math.tanh((x[i] * k) / p); return x; };
Object.assign(PARTS, {
  abs:    { f: [2650, 4100, 6300, 9200], t: 0.011, nz: [2200, 11000, 0.004, 0.55] },                 // small hard plastic: brick, pen, cap (ABS, wall 1.2 mm)
  coin:   { f: [12300, 14600, 9300, 17800], t: 0.32, nz: [5000, 16000, 0.003, 0.25] },               // quarter, 24.3 x 1.75 mm cupronickel: free disc, f(2,0) = 5.36 h sqrt(E / 12 rho (1 - v2)) / (2 pi a2) = 12.3 kHz; 9.3 = the rocking on its rim
  nail:   { f: [2850, 5400, 8300, 11900], t: 0.05, nz: [2500, 12000, 0.005, 0.4] },
  tape:   { f: [1900, 3600, 5900], t: 0.03, nz: [2500, 12000, 0.006, 0.5] },                          // end hook of a tape measure on its housing
  card:   { f: [620, 1240, 2300], t: 0.006, nz: [1500, 9000, 0.0035, 0.9] },
  board:  { f: [130, 210, 340, 560, 900], t: 0.035, nz: [250, 4000, 0.02, 0.6] },                     // carton, book cover
  palm:   { f: [190, 420, 900], t: 0.014, nz: [400, 3800, 0.012, 0.9] },
  mat:    { f: [58, 84, 131, 190], t: 0.22, nz: [60, 700, 0.06, 0.4] },                               // trampoline: the woven mat pushes air
  coil:   { f: [330, 545, 880, 1420, 2350], t: 0.16, nz: [800, 5000, 0.006, 0.12] },                  // steel spring of a bed or trampoline
});
