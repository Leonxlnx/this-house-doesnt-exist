// The person who lives here: jumping, landing, sitting down, clothes. A landing is two steps at almost the same time with the weight behind them;
// what the floor does is taken from the footsteps (steps.js), so that a landing on tile sounds like a step on tile, only more.
import { SR, burst, band, pink, white, env, ad, ahr, add, finish, buf, pick, jitter, ring, sweep, drift } from './core.js';
import { FLOORS } from './steps.js';
import { impact } from './impact.js';
import { strike, crackle, rub, creak, bubble, soften } from './parts.js';

/** Soft cloth of trousers and shirt: d seconds, moved k times. */
export const clothes = (r, d, k = 1, lo = 700, hi = 7500) => { const m = drift(r, 30, d + 0.1); return env(band(pink(Math.round(d * SR), r), lo, hi), (t) => Math.abs(Math.sin((Math.PI * k * t) / d)) ** 1.5 * (0.2 + 1.3 * m(t) ** 2)); };

/** hard 0: a hop, knees give (0.4 m or less). hard 1: from a table or higher, the heels come down. */
export function landing(r, floor, hard) {
  const s = FLOORS[floor] ?? FLOORS.wood, o = buf(hard ? 1 : 0.75), second = pick(r, 0.006, hard ? 0.022 : 0.035), hollow = /^(wood|stair|rug|carpet|deck)$/.test(floor);
  for (const [at, g] of [[0.003, 1], [0.003 + second, pick(r, 0.6, 0.95)]]) {
    ring(o, s.body.map(([f, t60, a], i) => ({ f: f * jitter(r, 0.06), t60: t60 * (hard ? 1.35 : 1.15), a: a * (i < 2 ? 1.25 : 1) * jitter(r, 0.2) })), { at, tau: s.tau * (hard ? 0.75 : 1.25), g });
    add(o, burst(r, { lo: s.grit[0], hi: s.grit[1], a: s.tau * 0.4, t60: 0.03 + s.tau, g: s.grit[2] * g * (hard ? 2.4 : 1.6) }), at);
  }
  if (hard) { ring(o, [{ f: pick(r, 44, 56), t60: hollow ? 0.2 : 0.07, a: 1 }, { f: pick(r, 72, 90), t60: hollow ? 0.14 : 0.05, a: 0.7 }], { at: 0.004, tau: 0.007, g: hollow ? 0.36 : 0.26 }); for (const t of [0.004 + second + pick(r, 0.03, 0.05)]) add(o, burst(r, { lo: s.grit[0], hi: s.grit[1], a: 0.003, t60: 0.05, g: s.grit[2] }), t); }   // heels after the balls of the feet
  else ring(o, [{ f: pick(r, 60, 78), t60: hollow ? 0.11 : 0.05, a: 1 }], { at: 0.004, tau: 0.006, g: 0.45 });              // the weight itself: what is left of a landing on grass or a carpet
  add(o, clothes(r, 0.26), 0.01, hard ? 0.3 : 0.2);                                                              // the trousers stop later than the legs
  add(o, env(band(white(Math.round(0.2 * SR), r), s.brush[0], s.brush[1]), ahr(0.03, 0.05, 0.1)), pick(r, 0.1, 0.16), s.brush[2] * 0.7);   // one foot finds its place
  for (let i = 0; i < (s.stones ?? 0) * 1.8; i++) add(o, burst(r, { lo: 1200 + 2000 * r(), hi: 9000, a: 0.0002, t60: 0.008, g: 0.8 * r() ** 2 }), 0.004 + r() ** 1.6 * 0.4);
  if (hollow && r() < 0.35) creak(o, r, pick(r, 0.12, 0.22), pick(r, 0.08, 0.16), pick(r, 170, 260), hard ? 0.12 : 0.07);   // the joists come back
  if (hard && hollow) for (let i = 0, t = 0.03; i < 5; i++) { add(o, impact({ mat: i % 2 ? 'glass' : 'ceramic', size: 0.05, tau: 0.00014, seed: 11 + i }), t, 0.018 * (1 - i * 0.15) * r()); t += pick(r, 0.012, 0.04); }   // something small in the room rattles
  // a phone in the pocket would overload here: the first peak is rounded off, the rest stays
  if (hard) soften(o, 2.4);
  return finish(o, { hpf: 42, fadeIn: 0.001 });
}
const LAND = ['wood', 'stone', 'tile', 'concrete', 'carpet', 'rug', 'deck', 'stair', 'grass', 'soil', 'gravel', 'metal'];

export const BODY = {
  ...Object.fromEntries(LAND.flatMap((f) => [['land_' + f, (r) => landing(r, f, 0)], ['fall_' + f, (r) => landing(r, f, 1)]])),
  /** Push-off: soles press and twist, the trousers snap tight. */
  jump_off(r) { const o = buf(0.42); add(o, rub(r, 0.09, 500, 6000, ahr(0.03, 0.015, 0.04), 60, 0.7), 0.002, 0.8); ring(o, [{ f: pick(r, 85, 110), t60: 0.05, a: 0.5 }, { f: pick(r, 170, 210), t60: 0.035, a: 0.25 }], { at: 0.05, tau: 0.007 }); add(o, clothes(r, 0.24), 0.04, 0.9); return finish(o, { hpf: 45, fadeIn: 0.004 }); },
  /** Trouser legs brush past each other while walking. */
  trousers(r) { const d = pick(r, 0.16, 0.26), o = buf(d + 0.05); add(o, clothes(r, d, 1, 900, 8000), 0.004); return finish(o, { hpf: 400, fadeIn: 0.01, fadeOut: 0.04 }); },
  /** Getting up, turning over, taking something from the floor: whole body in cotton. */
  clothes_move(r) { const d = pick(r, 0.45, 0.7), o = buf(d + 0.05); add(o, clothes(r, d, 2 + ((r() * 2) | 0), 500, 6500), 0.004); return finish(o, { hpf: 220, fadeIn: 0.012, fadeOut: 0.06 }); },
  /** Air pressed out by a hard landing: a voiceless h, the throat closed at the end. */
  breath_out(r) { const d = pick(r, 0.16, 0.24), o = buf(d + 0.05), x = white(Math.round(d * SR), r), y = Float32Array.from(x); band(x, 380, 1100); band(y, 1300, 3400); const e = (t) => Math.min(1, t / 0.015) * (1 - t / d) ** 1.4; add(o, env(x, e), 0.002, 1.2); add(o, env(y, e), 0.002, 0.55); return finish(o, { hpf: 250, fadeIn: 0.004, fadeOut: 0.04 }); },
  /** Down into the sofa: foam pushes its air out, the zigzag springs answer, the frame takes the weight. */
  sofa_sit(r) { const o = buf(1.1); add(o, env(sweep(pink(Math.round(0.6 * SR), r), 'lp', (t) => 500 + 1500 * Math.exp(-t * 6), 0.7), ad(0.06, 0.42)), 0.002, 1.3); strike(o, r, 'thud', 0.05, 1, 0.007); const f = pick(r, 105, 140); ring(o, [1, 1.52, 2.31, 3.4].map((k, i) => ({ f: f * k * jitter(r, 0.03), t60: 0.22 / (1 + i * 0.5), a: 0.35 / (1 + i) })), { at: 0.06, tau: 0.004 }); if (r() < 0.6) creak(o, r, 0.09, pick(r, 0.1, 0.22), pick(r, 170, 240), 0.13); add(o, clothes(r, 0.5, 2), 0.03, 0.45); return finish(o, { hpf: 45, fadeIn: 0.008 }); },
  sofa_rise(r) { const o = buf(0.9); add(o, clothes(r, 0.55, 2), 0.004, 0.8); add(o, env(sweep(pink(Math.round(0.6 * SR), r), 'lp', (t) => 350 + 500 * t, 0.7), ahr(0.12, 0.1, 0.3)), 0.05, 0.5); if (r() < 0.5) creak(o, r, 0.16, pick(r, 0.1, 0.2), pick(r, 190, 270), 0.16); return finish(o, { hpf: 60, fadeIn: 0.01 }); },
  /** A mattress with 800 pocket springs under a duvet: soft, wide, a few coils speak. */
  bed_sit(r) { const o = buf(1.1); add(o, env(sweep(pink(Math.round(0.6 * SR), r), 'lp', (t) => 380 + 900 * Math.exp(-t * 7), 0.7), ad(0.07, 0.4)), 0.002, 1.3); strike(o, r, 'thud', 0.05, 0.8, 0.007); for (let i = 0; i < 5; i++) strike(o, r, 'coil', 0.05 + r() * 0.22, 0.05 + 0.07 * r(), 0.002); add(o, clothes(r, 0.6, 2, 400, 5000), 0.03, 0.6); if (r() < 0.5) creak(o, r, 0.12, pick(r, 0.12, 0.24), pick(r, 150, 210), 0.14); return finish(o, { hpf: 40, fadeIn: 0.008 }); },
  /** Jumping on it: the coils ring together and the slats knock. */
  bed_bounce(r) { const o = buf(1); ring(o, [{ f: pick(r, 55, 70), t60: 0.16, a: 1 }, { f: pick(r, 95, 125), t60: 0.1, a: 0.5 }], { at: 0.003, tau: 0.009 }); for (let i = 0; i < 12; i++) strike(o, r, 'coil', 0.01 + r() * 0.26, 0.06 + 0.16 * r(), 0.0015); strike(o, r, 'cabinet', pick(r, 0.05, 0.09), 0.25, 0.0022); add(o, env(band(pink(Math.round(0.35 * SR), r), 120, 2200), ad(0.03, 0.26)), 0.002, 0.9); creak(o, r, pick(r, 0.16, 0.26), pick(r, 0.14, 0.24), pick(r, 180, 250), 0.22); return finish(o, { hpf: 38, fadeIn: 0.004 }); },
  /** Garden trampoline, 3.7 m: whoomp of the mat, 72 springs jingle in their hooks. */
  trampoline_bounce(r) { const o = buf(1.3); strike(o, r, 'mat', 0.004, 1.2, 0.009); add(o, env(sweep(pink(Math.round(0.4 * SR), r), 'lp', (t) => 300 + 600 * Math.exp(-t * 9), 0.8), ad(0.05, 0.3)), 0.002, 0.7); for (let i = 0; i < 26; i++) strike(o, r, 'coil', 0.02 + r() ** 1.3 * 0.5, 0.05 + 0.12 * r(), 0.001); const c = pick(r, 0.25, 0.36); creak(o, r, c, pick(r, 0.12, 0.2), pick(r, 300, 400), 0.16); return finish(o, { hpf: 38, fadeIn: 0.005, fadeOut: 0.08 }); },
  /** Flat hand on a table, a wall, a ledge while climbing. */
  hand_pat(r) { const o = buf(0.24); strike(o, r, 'palm', 0.002, 1, 0.0025); ring(o, [{ f: pick(r, 120, 170), t60: 0.035, a: 0.5 }], { at: 0.002, tau: 0.004 }); add(o, rub(r, 0.1, 600, 5000, ad(0.01, 0.07), 50), 0.01, 0.2); return finish(o, { hpf: 70 }); },
  /** A thing thrown into a hand. */
  hand_catch(r) { const o = buf(0.24); strike(o, r, 'palm', 0.002, 1.1, 0.0014); add(o, burst(r, { lo: 500, hi: 6000, a: 0.0008, t60: 0.02, g: 0.8 }), 0.002); add(o, clothes(r, 0.16), 0.02, 0.35); return finish(o, { hpf: 110 }); },
  /** Pillow, folded towel, soft toy on something. */
  soft_drop(r) { const o = buf(0.42); add(o, env(band(pink(Math.round(0.3 * SR), r), 90, 2600), ad(0.012, 0.18)), 0.002, 1); strike(o, r, 'thud', 0.004, 0.5, 0.008); add(o, clothes(r, 0.2, 1, 500, 5000), 0.02, 0.4); return finish(o, { hpf: 50, fadeIn: 0.004 }); },
  /** Bare hand pulls a blanket or shakes a towel. */
  cloth_flap(r) { const o = buf(0.7); for (const [t, g] of [[0.004, 1], [pick(r, 0.24, 0.32), 0.7]]) { add(o, env(sweep(pink(Math.round(0.22 * SR), r), 'lp', (x) => 280 + 1500 * Math.sin(Math.min(1, x / 0.18) * 3.14), 0.8), ahr(0.05, 0.03, 0.12)), t, 0.8 * g); add(o, clothes(r, 0.24, 1, 600, 7000), t, 0.8 * g); } return finish(o, { hpf: 90, fadeIn: 0.008 }); },
  /** Stepping into a puddle or on a wet floor. */
  step_wet(r) { const o = buf(0.4); strike(o, r, 'palm', 0.002, 0.5, 0.004); add(o, env(sweep(white(Math.round(0.14 * SR), r), 'bp', (t) => 1800 + 9000 * t, 1), ad(0.012, 0.1)), 0.004, 0.8); for (let i = 0; i < 10; i++) bubble(o, r, 0.01 + r() * 0.2, pick(r, 0.0011, 0.0035), 0.25 * r(), 0.12); crackle(o, r, { at: 0.02, dur: 0.12, n: 10, lo: 1500, hi: 8000, t60: 0.004, g: 0.2 }); return finish(o, { hpf: 120, fadeIn: 0.002 }); },
};
