// The quiet of one particular room. Air at rest is not silent: what comes through the walls and the ducts is filtered by the room, whose lowest
// standing waves (f = 343 / 2 * |(i/x, j/y, k/z)|) are a few hertz wide and different in every room. That is why a bathroom, a closet and a
// loft can be told apart with closed eyes.
import { rng, hash, biquad, run, clamp, SR } from './core.js';
import { acoustics } from './rooms.js';

/** What else belongs to a room, all far below the noise: mains hum [Hz, level], air from a register, hollow (thin floor or roof above a big space), db against the average room. */
export const KINDS = {
  room: { db: 0, air: 0.25, hum: 0 }, kitchen: { db: 1, air: 0.3, hum: 0.05 }, bath: { db: -2, air: 0.12, hum: 0 }, closet: { db: -5, air: 0.02, hum: 0 }, laundry: { db: 0, air: 0.2, hum: 0.06 }, garage: { db: 1.5, air: 0, hum: 0.05, leak: 0.5 }, hall: { db: 0, air: 0.35, hum: 0 }, office: { db: 0, air: 0.25, hum: 0.05 }, loft: { db: 1, air: 0.35, hum: 0, leak: 0.3 },
};
export const kindOf = (id = '') => (/closet|pantry/.test(id) ? 'closet' : /bath|powder/.test(id) ? 'bath' : /laundry/.test(id) ? 'laundry' : /garage/.test(id) ? 'garage' : /loft|attic/.test(id) ? 'loft' : /office|study/.test(id) ? 'office' : /kitchen/.test(id) ? 'kitchen' : /hall|foyer/.test(id) ? 'hall' : 'room');

/** Frequencies of the standing waves of a box below fmax, lowest first. */
export function roomModes([x, y, z], fmax = 140) { const l = []; for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 6; k++) { if (!(i + j + k)) continue; const f = 171.5 * Math.hypot(i / x, j / y, k / z); if (f < fmax) l.push({ f, order: (i > 0) + (j > 0) + (k > 0) }); } return l.sort((a, b) => a.f - b.f); }

/** Mono, seamless, 24 kHz: nothing in it is above 9 kHz. */
export function roomTone({ size = [5, 2.7, 4], soft = 0.3, kind = 'room', seed = 1, len = 9, sr = SR / 2 } = {}) {
  const k = KINDS[kind] ?? KINDS.room, r = rng(hash('tone' + kind) + seed * 7919), xf = Math.round(0.8 * sr), n = Math.round(len * sr), N = n + xf, ac = acoustics(size, soft), out = new Float32Array(N), tmp = new Float32Array(N);
  const noise = () => { for (let i = 0; i < N; i++) tmp[i] = r() + r() - 1; return tmp; }, level = (x) => { let e = 0; for (let i = 0; i < N; i++) e += x[i] * x[i]; return Math.sqrt(e / N) || 1; }, put = (x, g) => { const s = g / level(x); for (let i = 0; i < N; i++) out[i] += x[i] * s; };
  // the noise floor: falls about 5 dB per octave from 150 Hz on, and faster in soft rooms
  let x = noise(); let b = 0, c = 0; for (let i = 0; i < N; i++) { b = 0.985 * b + 0.015 * x[i]; c = 0.86 * c + 0.14 * x[i]; x[i] = b * 1.0 + c * 0.16 + x[i] * 0.006 * (1.3 - soft); } run(x, biquad('hp', 45, 0.7, 0, sr)); run(x, biquad('lp', 5200 - 2600 * soft, 0.6, 0, sr)); put(x, 1);
  // standing waves: width = 2.2 / RT60
  const list = roomModes(size).slice(0, 9); for (const m of list) { x = noise(); run(x, biquad('bp', m.f, clamp((m.f * ac.rt[0]) / 2.2, 2, 40), 0, sr)); put(x, (0.5 / m.order) * (0.6 + 0.8 * r()) * clamp(ac.rt[0], 0.2, 1)); }
  // air from the register in the floor
  if (k.air) { x = noise(); run(x, biquad('bp', 240 + 160 * r(), 0.6, 0, sr)); run(x, biquad('lp', 1500, 0.7, 0, sr)); put(x, k.air); }
  // wind and daylight through thin boards
  if (k.leak) { x = noise(); run(x, biquad('bp', 900, 0.5, 0, sr)); const p = Array.from({ length: 9 }, () => r()); for (let i = 0; i < N; i++) { const u = ((i % n) / n) * 9, a = u | 0, f = u - a, s = f * f * (3 - 2 * f); x[i] *= 0.4 + p[a % 9] + (p[(a + 1) % 9] - p[a % 9]) * s; } put(x, k.leak * 0.35); }
  const y = out.slice(0, n); for (let i = 0; i < xf; i++) { const t = ((i + 0.5) / xf) * 1.5708; y[i] = out[i] * Math.sin(t) + out[n + i] * Math.cos(t); }
  if (k.hum) for (const [h, g] of [[1, 0.25], [2, 1], [4, 0.35], [6, 0.12]]) { const w = (6.283185 * Math.round(60 * h * len)) / len / sr, ph = r() * 6.28; for (let i = 0; i < n; i++) y[i] += k.hum * g * 1.4 * Math.sin(w * i + ph); }
  let m = 0, p = 0; for (let i = 0; i < n; i++) m += y[i]; m /= n; for (let i = 0; i < n; i++) { y[i] -= m; p = Math.max(p, Math.abs(y[i])); } for (let i = 0; i < n; i++) y[i] *= 0.7 / p; return y;
}
