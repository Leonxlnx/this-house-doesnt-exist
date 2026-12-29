// A well-kept upright piano, one key at a time. Physically informed: stiff strings (partials are stretched), three strings per key that
// are a few tenths of a cent apart (the sound beats and decays in two stages), a felt hammer whose spectrum opens with the force of the
// blow, the strike point at 1/8 of the string, the resonances of the soundboard, the knock of key and frame, and with the pedal down the
// other strings answering. Used when the recorded piano (samples.json) is missing, and for the pedal resonance.
import { SR, rng, clamp, biquad, run, buf, band, white, env, ad, add, finish } from './core.js';

export const LOW = 21, HIGH = 108;                       // midi numbers of the 88 keys
export const LAYERS = [0.28, 0.6, 1];                    // key speed of the three computed layers, 0..1
/** Every third key is rendered, the others are played a semitone up or down. */
export const ANCHORS = Array.from({ length: 30 }, (_, i) => Math.min(HIGH, LOW + i * 3));
export const freq = (midi) => 440 * 2 ** ((midi - 69) / 12);
/** Stretched tuning of an upright (Railsback curve), cents. */
export const stretch = (midi) => { const x = (midi - 60) / 48; return x > 0 ? 24 * x ** 2.6 : -22 * (-x * 48 / 39) ** 2.4; };
/** Inharmonicity coefficient B of the string: lowest in the tenor, rising to both ends. */
export const inharmonicity = (midi) => Math.exp(-0.0925 * (midi - LOW) - 7.6) + Math.exp(0.0915 * (midi - LOW) - 13.0);
// Decay, measured on a recorded upright (VCSL "Knight", tools/piano_measure.mjs): a fast first stage while the three strings move
// together and push the soundboard, then a slow one. Seconds to -60 dB of the fundamental, and how much of the tone is slow.
export const decay = (midi) => clamp(24 * 2 ** (-(midi - LOW) / 60), 8, 24);
export const firstDecay = (midi) => clamp(8 * 2 ** (-(midi - 45) / 11), 1.3, 8);
const slowShare = (midi) => clamp(0.42 - (midi - 45) * 0.011, 0.16, 0.42);
/** Length of the buffer. */
export const seconds = (midi) => clamp(8 * 2 ** (-(midi - LOW) / 40), 1.8, 7.5);

export function note(midi, force = 0.6, { sr = SR, len = seconds(midi) } = {}) {
  const r = rng(midi * 131 + 7), n = Math.round(len * sr), out = new Float32Array(n), f0 = freq(midi) * 2 ** (stretch(midi) / 1200), B = inharmonicity(midi), strings = midi < 32 ? 1 : midi < 45 ? 2 : 3;
  // the felt gets harder when it is squeezed: contact 4 ms soft in the bass to 0.6 ms hard in the treble
  const tau = (0.0042 * 2 ** (-(midi - LOW) / 34)) * (1.45 - 0.72 * force) * (midi > 44 && midi < 80 ? 0.78 : 0.9), pos = midi < 90 ? 1 / 7.8 : 1 / 12, partials = Math.min(90, Math.floor((sr * 0.45) / f0)), T = decay(midi), T1 = firstDecay(midi), share = slowShare(midi);
  const cents = strings === 1 ? [0] : strings === 2 ? [-0.35, 0.4] : [-0.5, 0.08, 0.55];
  for (let k = 1; k <= partials; k++) {
    const f = f0 * k * Math.sqrt(1 + B * k * k); if (f > Math.min(sr * 0.45, 13000)) break;
    const x = 2 * f * tau, hammer = x < 1 ? Math.max(0.7, Math.cos((Math.PI * x) / 2) / (1 - x * x || 1e-6)) : 0.7 / x ** (2.7 - 0.7 * force);
    const a = (Math.abs(Math.sin(Math.PI * k * pos)) + 0.03) * hammer * k ** -0.35 * board(f) * (0.8 + 0.4 * r()); if (a < 2e-5) continue;
    const lossy = 1 + 0.2 * (k - 1) ** 0.85 + (f / 6500) ** 2, slow = T / lossy, fast = T1 / lossy;
    for (let s = 0; s < strings; s++) {
      const w = (6.283185307 * f * 2 ** ((cents[s] * (1 + 0.15 * r())) / 1200)) / sr, ph = s ? 0.35 * r() : 0, ds = Math.exp(-6.9078 / (slow * sr)), df = Math.exp(-6.9078 / (fast * sr)), c = Math.cos(w), q = Math.sin(w);
      let re = Math.cos(ph), im = Math.sin(ph), es = (a * share) / strings, ef = (a * (1 - share)) / strings; const stop = Math.min(n, Math.ceil((Math.log(a / 1e-5) / 6.9078) * slow * sr));
      for (let i = 0; i < stop; i++) { out[i] += im * (es + ef); const t = re * c - im * q; im = re * q + im * c; re = t; es *= ds; ef *= df; }
    }
  }
  const up = Math.max(8, Math.round(tau * 0.6 * sr)); for (let i = 0; i < up && i < n; i++) out[i] *= 0.5 - 0.5 * Math.cos((Math.PI * i) / up);
  // knock of the hammer in the wood, louder against the string towards the treble
  let p = 0; for (let i = 0; i < Math.min(n, sr * 0.2); i++) p = Math.max(p, Math.abs(out[i])); const kn = new Float32Array(Math.min(n, Math.round(0.14 * sr))), g = p * (0.05 + 0.16 * ((midi - LOW) / 87) ** 1.5) * (0.5 + 0.8 * force);
  for (const [f, t60, a] of [[104, 0.1, 0.8], [188, 0.08, 1], [342, 0.06, 0.8], [610, 0.045, 0.6], [1130, 0.03, 0.35 * force]]) { const w = (6.2832 * f) / sr, d = Math.exp(-6.9078 / (t60 * sr)); let e = 1; for (let i = 0; i < kn.length; i++) { kn[i] += a * e * Math.sin(w * i) * Math.min(1, i / (0.0015 * sr)); e *= d; } }
  for (let i = 0; i < kn.length; i++) out[i] += kn[i] * g * 0.5;
  run(out, biquad('hp', 32, 0.7, 0, sr)); const f = Math.round(Math.min(1.2, len * 0.4) * sr); for (let i = 0; i < f; i++) out[n - 1 - i] *= 0.5 - 0.5 * Math.cos((Math.PI * i) / f);
  let m = 0; for (let i = 0; i < n; i++) m = Math.max(m, Math.abs(out[i])); for (let i = 0; i < n; i++) out[i] *= 0.89 / m; return out;
}
/** Radiation of an upright soundboard: weak below its first resonance, uneven to 1 kHz, falling above 3 kHz. */
export function board(f) { return (1 / (1 + (78 / f) ** 3)) * (1 + 0.22 * Math.sin(f / 61) * Math.exp(-f / 1500) + 0.25 * Math.exp(-(((f - 210) / 90) ** 2))) / Math.sqrt(1 + (f / 3100) ** 2.4); }

/** The key falls back and the damper lands on the strings. */
export function release(midi) { const r = rng(midi + 900), o = buf(0.22), v = clamp((midi - LOW) / 87, 0, 1); add(o, env(band(white(Math.round(SR * 0.1), r), 120, 1400 + 1200 * v), ad(0.008, 0.07)), 0.004, 0.6); for (const [f, a] of [[140, 1], [260, 0.7], [520, 0.3]]) { const x = buf(0.1); for (let i = 0; i < x.length; i++) x[i] = Math.sin((6.2832 * f * i) / SR) * Math.exp((-70 * i) / SR) * a; add(o, x, 0.002, 0.5); } return finish(o, { fadeIn: 0.002 }); }
/** Damper pedal: felt leaves all strings at once. */
export function pedal(down) { const r = rng(down ? 41 : 42), o = buf(0.7); add(o, env(band(white(Math.round(SR * 0.5), r), 110, 1600), ad(0.03, down ? 0.4 : 0.2)), 0.01, 0.5); add(o, release(40), 0.02, down ? 0.5 : 0.8); for (let i = 0; i < 14; i++) { const f = 55 * 2 ** (i / 3.1), x = buf(0.65); for (let k = 0; k < x.length; k++) x[k] = Math.sin((6.2832 * f * k) / SR) * Math.exp((-4 * k) / SR) * Math.min(1, k / 900); add(o, x, 0.02, down ? 0.05 : 0.02); } return finish(o, { fadeIn: 0.004, fadeOut: 0.1 }); }
/** Loudness of a blow at 1 m, dB(A): pianissimo about 58, fortissimo about 92, the extreme ends are quieter. */
export const level = (midi, force) => 58 + 34 * clamp(force, 0, 1) ** 0.8 - 5 * Math.max(0, (midi - 84) / 24) - 3 * Math.max(0, (33 - midi) / 12);

/** What the undamped strings answer when the pedal is down: a long quiet cloud around the played note, for any key of an octave. */
export function resonance(pitch, { sr = SR } = {}) {
  const r = rng(pitch + 5), n = Math.round(5 * sr), o = new Float32Array(n), f0 = freq(36 + pitch);
  for (const [k, a] of [[1, 0.6], [2, 1], [3, 0.7], [4, 0.8], [5, 0.35], [6, 0.4], [8, 0.35], [10, 0.12], [12, 0.12]]) for (let s = 0; s < 4; s++) { const f = f0 * k * 2 ** ((r() - 0.5) * 5 / 1200), w = (6.2832 * f) / sr, ph = r() * 6.28, d = Math.exp(-6.9078 / ((8 / (1 + f / 900)) * sr)); let e = (a * board(f)) / 4; for (let i = 0; i < n; i++) { o[i] += e * Math.sin(w * i + ph) * Math.min(1, i / (0.05 * sr)); e *= d; } }
  const f = Math.round(0.6 * sr); for (let i = 0; i < f; i++) o[n - 1 - i] *= i / f; let m = 0; for (const v of o) m = Math.max(m, Math.abs(v)); for (let i = 0; i < n; i++) o[i] *= 0.7 / m; return o;
}
