// Shared DSP building blocks. Pure functions on Float32Array: they run in Node (tests), in the audio worker and on the
// main thread. No WebAudio in this folder. Times are seconds, frequencies Hz, sample rate SR unless a function says otherwise.

export const SR = 48000;
const TAU = Math.PI * 2;

/** Seeded random source, 0..1. Same seed, same sound. */
export function rng(seed) {
  let a = (typeof seed === 'string' ? hash(seed) : seed) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** FNV-1a string hash, used to derive seeds from names. */
export function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

export const buf = (sec) => new Float32Array(Math.max(1, Math.round(sec * SR)));
export const db = (x) => 10 ** (x / 20);
export const toDb = (g) => 20 * Math.log10(Math.max(1e-12, g));
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
/** Random value in [a, b]. */
export const pick = (r, a, b) => a + (b - a) * r();
/** Random factor around 1: jitter(r, 0.1) is 0.9..1.1. */
export const jitter = (r, amount) => 1 + (r() * 2 - 1) * amount;

/** White noise, zero mean, about -9 dB RMS (triangular distribution, close enough to gaussian and bounded). */
export function white(n, r) {
  const x = new Float32Array(n);
  for (let i = 0; i < n; i++) x[i] = r() + r() - 1;
  return x;
}

/** Biquad coefficients (RBJ cookbook). type: lp hp bp notch peak loshelf hishelf. bp has 0 dB peak gain. */
export function biquad(type, f, q = Math.SQRT1_2, gainDb = 0, sr = SR) {
  const w = TAU * clamp(f, 1, sr * 0.49) / sr, c = Math.cos(w), s = Math.sin(w), al = s / (2 * q), A = 10 ** (gainDb / 40);
  let b0, b1, b2, a0, a1, a2;
  switch (type) {
    case 'lp': b1 = 1 - c; b0 = b2 = b1 / 2; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case 'hp': b1 = -(1 + c); b0 = b2 = (1 + c) / 2; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case 'bp': b0 = al; b1 = 0; b2 = -al; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case 'notch': b0 = b2 = 1; b1 = a1 = -2 * c; a0 = 1 + al; a2 = 1 - al; break;
    case 'peak': b0 = 1 + al * A; b1 = a1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a2 = 1 - al / A; break;
    case 'loshelf': case 'hishelf': {
      const k = 2 * Math.sqrt(A) * al, d = type === 'loshelf' ? 1 : -1;
      b0 = A * (A + 1 - d * (A - 1) * c + k); b1 = d * 2 * A * (A - 1 - d * (A + 1) * c); b2 = A * (A + 1 - d * (A - 1) * c - k);
      a0 = A + 1 + d * (A - 1) * c + k; a1 = -d * 2 * (A - 1 + d * (A + 1) * c); a2 = A + 1 + d * (A - 1) * c - k;
      break;
    }
    default: throw new Error('biquad type ' + type);
  }
  return [b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0];
}

/** Filter in place with biquad coefficients. Returns x. */
export function run(x, c) {
  const [b0, b1, b2, a1, a2] = c;
  let z1 = 0, z2 = 0;
  for (let i = 0; i < x.length; i++) {
    const v = x[i], y = b0 * v + z1;
    z1 = b1 * v - a1 * y + z2 + 1e-24;
    z2 = b2 * v - a2 * y;
    x[i] = y;
  }
  return x;
}
export const lp = (x, f, q) => run(x, biquad('lp', f, q));
export const hp = (x, f, q) => run(x, biquad('hp', f, q));
export const bp = (x, f, q = 1) => run(x, biquad('bp', f, q));
/** Band limit with 24 dB per octave edges. */
export const band = (x, lo, hi) => lp(lp(hp(hp(x, lo, 0.541), lo, 1.307), hi, 0.541), hi, 1.307);

/** Time-varying biquad in place; f(t) and q(t) may be functions of seconds. Coefficients change every 32 samples. */
export function sweep(x, type, f, q = 0.707) {
  let z1 = 0, z2 = 0, c;
  const F = typeof f === 'function' ? f : () => f, Q = typeof q === 'function' ? q : () => q;
  for (let i = 0; i < x.length; i++) {
    if ((i & 31) === 0) c = biquad(type, F(i / SR), Q(i / SR));
    const v = x[i], y = c[0] * v + z1;
    z1 = c[1] * v - c[3] * y + z2 + 1e-24;
    z2 = c[2] * v - c[4] * y;
    x[i] = y;
  }
  return x;
}

/** Tilt noise towards low frequencies: pink-ish noise with about -3 dB per octave (Kellet filter). */
export function pink(n, r) {
  const x = white(n, r);
  let b0 = 0, b1 = 0, b2 = 0;
  for (let i = 0; i < n; i++) {
    const w = x[i];
    b0 = 0.99765 * b0 + w * 0.099046; b1 = 0.963 * b1 + w * 0.2965164; b2 = 0.57 * b2 + w * 1.0526913;
    x[i] = (b0 + b1 + b2 + w * 0.1848) * 0.35;
  }
  return x;
}
/** Brown-ish noise, -6 dB per octave above 20 Hz. */
export function brown(n, r) {
  const x = white(n, r);
  let y = 0;
  for (let i = 0; i < n; i++) { y = 0.9974 * y + x[i] * 0.05; x[i] = y; }
  return x;
}

/** Slow random curve in 0..1 with roughly `rate` changes per second (smooth interpolation). Returns f(t). */
export function drift(r, rate, len = 60) {
  const p = Array.from({ length: Math.ceil(len * rate) + 3 }, () => r());
  return (t) => {
    const u = Math.max(0, t * rate) % (p.length - 2), i = u | 0, f = u - i, s = f * f * (3 - 2 * f);
    return p[i] + (p[i + 1] - p[i]) * s;
  };
}

/** Multiply by g(t). */
export function env(x, g) { for (let i = 0; i < x.length; i++) x[i] *= g(i / SR); return x; }
export function gain(x, g) { for (let i = 0; i < x.length; i++) x[i] *= g; return x; }
/** Attack / exponential decay envelope: rises in `a` seconds (half cosine), then falls 60 dB in t60. */
export const ad = (a, t60) => (t) => (t < a ? 0.5 - 0.5 * Math.cos((Math.PI * t) / a) : Math.exp((-6.9078 * (t - a)) / t60));
/** Attack, hold, release envelope with raised-cosine ramps. */
export const ahr = (a, h, rel) => (t) =>
  t < a ? 0.5 - 0.5 * Math.cos((Math.PI * t) / a) : t < a + h ? 1 : t < a + h + rel ? 0.5 + 0.5 * Math.cos((Math.PI * (t - a - h)) / rel) : 0;

/** Mix src into dst at `at` seconds. */
export function add(dst, src, at = 0, g = 1) {
  const o = Math.round(at * SR), n = Math.min(src.length, dst.length - o);
  for (let i = Math.max(0, -o); i < n; i++) dst[o + i] += src[i] * g;
  return dst;
}

/**
 * Add a set of ringing modes to `out`.
 * modes: [{ f, t60, a, ph }], a = linear amplitude, ph = start phase in radians (0 starts at zero: no click).
 * tau = contact time in seconds: every mode is weighted with the spectrum of a half-sine force pulse and the onset is
 * smoothed over tau, which is what makes a soft or slow hit dull and a hard hit bright.
 */
export function ring(out, modes, { at = 0, tau = 0, g = 1, sr = SR } = {}) {
  const o = Math.max(0, Math.round(at * sr)), ramp = Math.max(1, Math.round(tau * 0.5 * sr));
  for (const m of modes) {
    if (m.f >= sr * 0.48 || m.f <= 0) continue;
    let a = m.a * g;
    if (tau > 0) a *= pulseGain(m.f, tau);
    if (Math.abs(a) < 1e-6) continue;
    const w = (TAU * m.f) / sr, d = Math.exp(-6.9078 / (m.t60 * sr)), c = Math.cos(w) * d, s = Math.sin(w) * d;
    let re = Math.cos(m.ph || 0), im = Math.sin(m.ph || 0);
    const n = Math.min(out.length - o, Math.ceil((m.t60 * sr * Math.max(6, toDb(Math.abs(a)) + 100)) / 60));
    for (let i = 0; i < n; i++) {
      out[o + i] += im * a * (i < ramp ? i / ramp : 1);
      const t = re * c - im * s;
      im = re * s + im * c;
      re = t;
    }
  }
  return out;
}

/** Magnitude of a half-sine pulse spectrum of length tau, 1 at DC, with the lobes smoothed into their envelope. */
export function pulseGain(f, tau) {
  const x = 2 * f * tau;
  return x < 1 ? Math.max(0.785 - 0.02, Math.cos((Math.PI * x) / 2) / (1 - x * x || 1e-6)) : 0.785 / (x * x);
}

/** Short noise burst: the scrape and crush of the contact itself. */
export function burst(r, { lo = 500, hi = 8000, a = 0.0005, t60 = 0.02, g = 1 } = {}) {
  const x = white(Math.ceil((a + t60 * 1.4) * SR), r);
  band(x, lo, hi);
  env(x, ad(a, t60));
  return gain(fade(x, 0, t60 * 0.2), g);
}

/** Raised-cosine fade in and out, in place. */
export function fade(x, i = 0.002, o = 0.01) {
  const a = Math.min(x.length, Math.round(i * SR)), b = Math.min(x.length, Math.round(o * SR));
  for (let k = 0; k < a; k++) x[k] *= 0.5 - 0.5 * Math.cos((Math.PI * k) / a);
  for (let k = 0; k < b; k++) x[x.length - 1 - k] *= 0.5 - 0.5 * Math.cos((Math.PI * k) / b);
  return x;
}

export function peak(x) { let p = 0; for (let i = 0; i < x.length; i++) { const v = Math.abs(x[i]); if (v > p) p = v; } return p; }
export function rms(x, a = 0, b = x.length) { let s = 0; for (let i = a; i < b; i++) s += x[i] * x[i]; return Math.sqrt(s / Math.max(1, b - a)); }
export function mean(x) { let s = 0; for (let i = 0; i < x.length; i++) s += x[i]; return s / x.length; }
export function normalise(x, p = 0.89) { const k = peak(x); return k > 1e-9 ? gain(x, p / k) : x; }

/** Finish a one-shot: remove DC and rumble, trim silence at the end, fade both ends, normalise to -1 dBFS. */
export function finish(x, { hpf = 25, fadeIn = 0.0005, fadeOut = 0.02, trim = -72, p = 0.89 } = {}) {
  hp(x, hpf);
  const lim = peak(x) * db(trim);
  let n = x.length;
  while (n > 256 && Math.abs(x[n - 1]) < lim) n--;
  const y = x.slice(0, Math.min(x.length, n + 64));
  return normalise(fade(y, fadeIn, Math.min(fadeOut, y.length / SR / 3)), p);
}

/**
 * Turn a recording or a render into a seamless loop: the last `xf` seconds are crossfaded into the start.
 * power=true for noise-like material (equal power), false for tonal, phase-locked material (linear).
 */
export function loopify(x, xf = 0.25, power = true) {
  const f = Math.min(Math.round(xf * SR), x.length >> 1), n = x.length - f, y = x.slice(0, n);
  for (let i = 0; i < f; i++) {
    const t = (i + 0.5) / f, a = power ? Math.sin((t * Math.PI) / 2) : t, b = power ? Math.cos((t * Math.PI) / 2) : 1 - t;
    y[i] = x[i] * a + x[n + i] * b;
  }
  return y;
}
/** Finish a loop: no DC, normalised, still seamless (the high-pass is run over the loop twice so its state wraps). */
export function finishLoop(x, { hpf = 20, p = 0.7 } = {}) {
  const two = new Float32Array(x.length * 2);
  two.set(x); two.set(x, x.length);
  hp(two, hpf);
  const y = two.slice(x.length), m = mean(y);
  for (let i = 0; i < y.length; i++) y[i] -= m;
  return normalise(y, p);
}
/** Round a frequency so that a whole number of cycles fits into a loop of `len` seconds (tonal loops without a crossfade). */
export const fit = (f, len) => Math.max(1, Math.round(f * len)) / len;

/** Linear-interpolated resampling: ratio 2 plays twice as fast. */
export function resample(x, ratio) {
  const n = Math.max(1, Math.floor(x.length / ratio)), y = new Float32Array(n);
  for (let i = 0; i < n; i++) { const p = i * ratio, k = p | 0, f = p - k; y[i] = x[k] * (1 - f) + (x[k + 1] ?? 0) * f; }
  return y;
}

/** A-weighting (IEC 61672) by cascaded one-pole sections; returns a new array. */
export function aWeight(x, sr = SR) {
  const y = Float64Array.from(x);
  const one = (f, high) => {
    const k = Math.tan((Math.PI * Math.min(f, sr * 0.45)) / sr), a = (1 - k) / (1 + k), b = high ? 1 / (1 + k) : k / (1 + k);
    let xp = 0, yp = 0;
    for (let i = 0; i < y.length; i++) { const v = y[i]; yp = b * (high ? v - xp : v + xp) + a * yp; xp = v; y[i] = yp; }
  };
  one(20.6, true); one(20.6, true); one(107.7, true); one(737.9, true); one(12194, false); one(12194, false);
  for (let i = 0; i < y.length; i++) y[i] *= 1.2589;
  return y;
}
/** Highest A-weighted level with the "fast" 125 ms time constant, in dBFS. This is what a sound level meter shows as LAFmax. */
export function lafMax(x, sr = SR) {
  const y = aWeight(x, sr), k = 1 - Math.exp(-1 / (0.125 * sr));
  let e = 0, m = 0;
  for (let i = 0; i < y.length; i++) { e += (y[i] * y[i] - e) * k; if (e > m) m = e; }
  return 10 * Math.log10(Math.max(1e-14, m));
}
/** Average A-weighted level in dBFS, for loops. */
export function laEq(x, sr = SR) { const y = aWeight(x, sr); let s = 0; for (let i = 0; i < y.length; i++) s += y[i] * y[i]; return 10 * Math.log10(Math.max(1e-14, s / y.length)); }
