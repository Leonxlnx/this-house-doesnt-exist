// More endless sounds: what a hand rubs with (use_common.js sets the level by the speed of the hand, so there are no strokes in here, only
// the grain of the two surfaces), and what is far away on a Saturday afternoon in July.
import { SR, burst, band, bp, hp, lp, white, pink, env, buf, pick, jitter, gain, ring } from './core.js';
import { wrap, put, wander, mix, bubbles } from './loopkit.js';
import { power } from './parts.js';

/** Band noise broken up by the grain: rough = jerks per second, deep = how far the level falls between them. */
const grain = (r, len, lo, hi, rough, deep = 0.7) => { const w = wander(r, len, rough); return env(wrap(len, (n) => band(white(n, r), lo, hi)), (t) => 1 - deep + deep * 2 * w(t) ** 2); };
/** n snaps with the power law of parts.js, wrapped around the end. */
const snaps = (o, r, n, { lo, hi, t60 = 0.004, alpha = 1.6, g = 1 }) => { const k = Array.from({ length: 12 }, () => burst(r, { lo: lo * (0.7 + r()), hi: hi * (0.6 + 0.5 * r()), a: 0.0001, t60: t60 * (0.6 + 0.9 * r()) })); for (let i = 0; i < n; i++) put(o, k[(r() * 12) | 0], (r() * o.length) / SR, g * power(r, 0.04, alpha)); return o; };

export const RUBBING = {
  /** Ball of a pen on paper on a table: fine hiss, the table under it hums a little. */
  rub_pen(r) { const o = grain(r, 2.6, 2300, 9500, 70, 0.6); mix(o, bodied(r, 2.6, 430, 2.2), 0.35); return snaps(o, r, 90, { lo: 2500, hi: 10000, t60: 0.002, g: 0.5 }); },
  /** Graphite catches every tooth of the paper. */
  rub_pencil(r) { const o = grain(r, 2.6, 1200, 7800, 130, 0.85); mix(o, bodied(r, 2.6, 520, 1.8), 0.5); return snaps(o, r, 260, { lo: 1500, hi: 8000, t60: 0.0025, g: 0.5 }); },
  /** Felt tip: soft, with the damp squeak of felt on a smooth sheet that comes and goes. */
  rub_marker(r) { const o = grain(r, 3, 700, 4200, 30, 0.5), w = wander(r, 3, 5), x = wrap(3, (n) => bp(white(n, r), 2350, 28)), y = wrap(3, (n) => bp(white(n, r), 4700, 30)); env(x, (t) => Math.max(0, w(t) - 0.55) * 9); env(y, (t) => Math.max(0, w(t) - 0.6) * 4); mix(o, x); return mix(o, y); },
  /** Wax: dull, sticky. */
  rub_crayon(r) { const o = grain(r, 2.6, 420, 2900, 55, 0.7); mix(o, bodied(r, 2.6, 300, 1.6), 0.6); return snaps(o, r, 120, { lo: 500, hi: 3500, t60: 0.005, g: 0.35 }); },
  /** Rubber eraser: grips and lets go about 80 times a second. */
  rub_eraser(r) { const T = 2.6, o = grain(r, T, 260, 2400, 40, 0.6), k = Array.from({ length: 6 }, () => { const x = buf(0.03); ring(x, [[240, 0.02, 1], [610, 0.014, 0.6], [1250, 0.008, 0.3]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.15), t60, a })), { tau: 0.0012 }); return x; }); for (let t = 0; t < T; t += jitter(r, 0.4) / 82) put(o, k[(r() * 6) | 0], t, 0.5 * r()); return o; },
  /** Cloth on a smooth surface. */
  rub_cloth(r) { const w = wander(r, 3, 16), o = env(wrap(3, (n) => band(pink(n, r), 420, 5200)), (t) => 0.35 + 0.9 * w(t) ** 1.5); return mix(o, bodied(r, 3, 260, 1.2), 0.3); },
  /** Tape from the roll, stick and slip a few hundred times a second. */
  rub_tape(r) { const T = 2.6, o = gain(grain(r, T, 2200, 12000, 90, 0.6), 0.5), k = Array.from({ length: 8 }, () => { const x = buf(0.018); ring(x, [[1150, 0.006, 1], [2600, 0.004, 0.8], [5200, 0.003, 0.7]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.12), t60, a })), { tau: 0.0002 }); return x; }), w = wander(r, T, 9); for (let t = 0; t < T; t += jitter(r, 0.4) / (330 + 300 * w(t))) put(o, k[(r() * 8) | 0], t, 0.8 * (0.4 + 0.6 * r())); return o; },
  /** Two blades past each other. */
  rub_scissors(r) { const o = grain(r, 2.4, 2900, 12500, 45, 0.6); mix(o, wrap(2.4, (n) => bp(white(n, r), 5300, 9)), 0.8); return mix(o, wrap(2.4, (n) => bp(white(n, r), 8100, 12)), 0.5); },
  /** Air past something that is swung (racket, umbrella, blanket). */
  rub_wind(r) { const w = wander(r, 3, 6), o = env(wrap(3, (n) => band(pink(n, r), 110, 900)), (t) => 0.6 + 0.6 * w(t)); return mix(o, wrap(3, (n) => band(white(n, r), 900, 3200)), 0.06); },
  /** Paper that keeps tearing. */
  rub_tear(r) { const o = gain(grain(r, 2.6, 1500, 12000, 80, 0.8), 0.6); return snaps(o, r, 2600, { lo: 1400, hi: 12000, t60: 0.003, alpha: 1.45, g: 1 }); },
  /** Wet sponge, wet brush. */
  rub_water(r) { const o = gain(grain(r, 3, 700, 5200, 22, 0.7), 0.6); return bubbles(o, r, 150, 0.0009, 0.0032, 0.35, 0.1); },
  /** Knife through carton, blade on glass: high and thin. */
  rub_blade(r) { const o = grain(r, 2.4, 3000, 13000, 120, 0.7); return mix(o, bodied(r, 2.4, 900, 1.5), 0.3); },
  /** Toy car with four hard wheels of 22 mm at a metre or two a second: about twenty turns a second, each with its flat spot, over the grain of the floor; the spring motor whirs above it. */
  rub_wheels(r) {
    const T = 3, o = grain(r, T, 160, 2600, 60, 0.55), w = wander(r, T, 4), k = Array.from({ length: 5 }, () => { const x = buf(0.02); ring(x, [[540, 0.012, 1], [1150, 0.008, 0.7], [2300, 0.005, 0.4]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.12), t60, a })), { tau: 0.0006 }); return x; });
    mix(o, bodied(r, T, 310, 2), 0.7); for (const f of [19, 23]) { const n = Math.round(f * T); for (let i = 0; i < n; i++) put(o, k[(r() * 5) | 0], (i * T) / n, 0.3 * (0.5 + 0.5 * r())); }
    const m = Math.round(610 * T) / T; return mix(o, wrap(T, (n) => bp(white(n, r), m, 14)), 0.5 + 0.2 * w(0));
  },
  /** Chair pushed over oak with the hand: four legs stick and slip 50 to 90 times a second, each in its own time; now and then one of them groans. */
  drag_chair(r) {
    const T = 3.2, o = gain(grain(r, T, 260, 3400, 30, 0.7), 0.5), k = Array.from({ length: 8 }, () => { const x = buf(0.05); ring(x, [[142, 0.04, 1], [318, 0.03, 0.8], [640, 0.018, 0.5], [1270, 0.01, 0.3], [2150, 0.007, 0.2]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.08), t60, a: a * jitter(r, 0.3) })), { tau: 0.0012 }); return x; });
    for (let leg = 0; leg < 3; leg++) { const w = wander(r, T, 7), l = wander(r, T, 3); for (let t = r() * 0.01; t < T; t += jitter(r, 0.3) / (46 + 48 * w(t))) put(o, k[(r() * 8) | 0], t, 0.55 * l(t) ** 1.5); }
    const g = wrap(T, (n) => bp(white(n, r), 412, 22)), w = wander(r, T, 4); env(g, (t) => Math.max(0, w(t) - 0.62) * 9); return mix(o, g);
  },
  /** Basketball or football over boards: skin on wood, the air in it, a joint of the floor every now and then. */
  roll_ball(r) {
    const T = 4, w = wander(r, T, 9), o = env(wrap(T, (n) => band(pink(n, r), 75, 620)), (t) => 0.6 + 0.6 * w(t)); mix(o, bodied(r, T, 890, 9), 0.18); const k = Array.from({ length: 4 }, () => { const x = buf(0.08); ring(x, [{ f: 118 * jitter(r, 0.1), t60: 0.05, a: 1 }, { f: 260 * jitter(r, 0.1), t60: 0.03, a: 0.5 }], { tau: 0.003 }); return x; });
    for (let t = 0.1; t < T - 0.05; t += 0.21 * jitter(r, 0.5)) put(o, k[(r() * 4) | 0], t, 0.35 * r()); return o;
  },
  /** Bottle or jar on its side: a hard hiss, the wall hums, and the seam of the mould ticks twice in every turn. */
  roll_glass(r) {
    const T = 3, o = gain(grain(r, T, 800, 6500, 38, 0.6), 0.45); mix(o, bodied(r, T, 1010, 13), 0.55); mix(o, bodied(r, T, 1760, 15), 0.35); const k = Array.from({ length: 4 }, () => { const x = buf(0.06); ring(x, [[985, 0.045, 1], [1730, 0.03, 0.6], [2920, 0.02, 0.35]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.03), t60, a })), { tau: 0.0003 }); return x; }), n = Math.round(6.3 * T);
    for (let i = 0; i < n; i++) put(o, k[(r() * 4) | 0], ((i + 0.15 * r()) * T) / n, 0.4 * (0.4 + 0.6 * r())); return o;
  },
  /** Breath on a cold glass. */
  rub_breath(r) { const o = wrap(3, (n) => band(white(n, r), 350, 1300)); return mix(o, wrap(3, (n) => band(white(n, r), 1500, 3800)), 0.35); },
};
/** The board or the table under the hand: noise through one broad resonance. */
function bodied(r, len, f, q) { return wrap(len, (n) => bp(white(n, r), f, q)); }

/** A child calls or squeals: larynx as a pulse train, two formants of a short throat. f = [start, top, end] Hz. */
function shout(r, dur, f, open) {
  const n = Math.round(dur * SR), x = new Float32Array(n); let p = 0; const vib = pick(r, 5, 7), deep = pick(r, 0.01, 0.03);
  for (let i = 0; i < n; i++) { const u = i / n, t = i / SR, c = u < 0.35 ? f[0] + (f[1] - f[0]) * Math.sin((u / 0.35) * 1.571) : f[1] + (f[2] - f[1]) * ((u - 0.35) / 0.65) ** 1.4; p += (c * (1 + deep * Math.sin(6.283 * vib * t)) * (1 + 0.012 * (r() - 0.5))) / SR; x[i] = 2 * (p % 1) - 1 + (r() - 0.5) * 0.25; }
  const a = bp(Float32Array.from(x), open ? 980 : 620, 5), b = bp(Float32Array.from(x), open ? 1650 : 2500, 7); for (let i = 0; i < n; i++) { const u = i / n; x[i] = (a[i] + 0.6 * b[i] + 0.05 * x[i]) * Math.min(1, u / 0.12) * Math.min(1, (1 - u) / 0.3); } return x;
}
export const OUTSIDE = {
  /**
   * Two girls on a trampoline three gardens away: a call, a squeal, laughter in short bursts, long pauses. At that distance only the vowels
   * arrive, smeared by fences and house walls. Meant for about 32 dB(A); it is not a recording and does not survive being close.
   */
  children(r) {
    const T = 13, dry = buf(T); const say = (t, d, f, o, g) => put(dry, shout(r, d, f, o), t, g);
    say(0.6, 0.55, [420, 640, 480], true, 0.9); say(1.35, 0.34, [520, 700, 560], false, 0.6);
    for (let i = 0; i < 5; i++) say(3.1 + i * 0.19 * jitter(r, 0.1), 0.12, [560 - i * 22, 610 - i * 26, 470 - i * 20], true, 0.65 - i * 0.08);   // laughing: ha ha ha, falling
    say(5.6, 0.8, [600, 980, 820], false, 0.8); say(6.7, 0.3, [390, 450, 330], true, 0.55); say(7.1, 0.42, [400, 520, 360], true, 0.6);
    for (let i = 0; i < 4; i++) say(9.2 + i * 0.21 * jitter(r, 0.12), 0.13, [500 - i * 18, 570 - i * 25, 430 - i * 20], true, 0.5 - i * 0.07); say(11, 0.45, [450, 600, 520], false, 0.5);
    const o = buf(T); for (const [t, g] of [[0, 1], [0.031, 0.5], [0.074, 0.42], [0.118, 0.3], [0.19, 0.22], [0.27, 0.14]]) put(o, dry, t, g); return lp(lp(hp(o, 280), 2100), 3000);
  },
  /** Dog-day cicada in one of the maples: tymbals at 5-7 kHz, buckled about 120 times a second. Whoever plays it lets it swell for five seconds, hold, and drop. */
  cicada(r) { const T = 3, w = wander(r, T, 7), o = wrap(T, (n) => bp(white(n, r), 5900, 4)); mix(o, wrap(T, (n) => bp(white(n, r), 7100, 6)), 0.6); const f = Math.round(118 * T) / T; return env(o, (t) => { const u = (t * f) % 1; return (0.25 + 0.75 * Math.exp(-3.2 * u)) * (0.8 + 0.4 * w(t)); }); },
  /** Pull-out sprayer of the kitchen tap in a steel sink: thirty fine jets, the thin bowl answers. */
  faucet_spray(r) { const w = wander(r, 4, 16), o = wrap(4, (n) => band(white(n, r), 1300, 13000)); env(o, (t) => 0.75 + 0.3 * w(t)); for (const [f, q, g] of [[410, 5, 0.5], [930, 6, 0.4], [1680, 6, 0.35]]) mix(o, wrap(4, (n) => bp(white(n, r), f, q)), g); return snaps(o, r, 900, { lo: 900, hi: 8000, t60: 0.005, alpha: 1.7, g: 0.6 }); },
};
