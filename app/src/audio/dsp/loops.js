// Endless sounds: water, fire, motors, machines, weather. Each one is a few seconds long and seamless: noise is crossfaded onto itself,
// tones get a whole number of periods, single events wrap around the end. `loop(name)` renders one.
import { SR, rng, hash, burst, band, bp, hp, white, pink, brown, env, buf, pick, jitter, clamp, finishLoop, gain, ring } from './core.js';
import { creak, once } from './mechanisms.js';
import { slide, roll, impact } from './impact.js';
import { wrap, put, wander, hum, mix, bubbles, motor } from './loopkit.js';
import { RUBBING, OUTSIDE } from './loops_more.js';

const TAU = Math.PI * 2;
const knocks = (o, r, name, times, g = 1) => { for (const t of times) put(o, once(name, (r() * 7) | 0), t, g * jitter(r, 0.25)); return o; };

const MAKE = {
  // ---- friction and rolling of mechanisms (rate and gain follow the real speed)
  hinge_creak(r) { const o = buf(4), x = buf(4.6); for (const [t, d] of [[0.2, 0.5], [1.3, 0.35], [2.2, 0.7], [3.3, 0.4]]) creak(x, r, t, d, pick(r, 190, 300), 0.8); mix(o, x); return mix(o, wrap(4, (n) => band(white(n, r), 300, 1600)), 0.05); },
  drawer_roll(r) { const o = wrap(3, (n) => band(white(n, r), 180, 5200)), w = wander(r, 3, 24); env(o, (t) => 0.25 + 0.45 * w(t)); mix(o, wrap(3, (n) => bp(white(n, r), 1750, 5)), 1.2); mix(o, wrap(3, (n) => band(white(n, r), 90, 420)), 0.9); for (let i = 0; i < 150; i++) put(o, burst(r, { lo: 1500, hi: 8000, a: 0.0002, t60: 0.004, g: 0.5 * r() }), r() * 3); return o; },
  drawer_scrape(r) { return wrap(3, (n) => slide('wood', n / SR)); },
  roll_door(r) { const o = wrap(3, (n) => roll('wood', n / SR, 0.12)); mix(o, wrap(3, (n) => band(white(n, r), 600, 5500)), 0.35); return mix(o, wrap(3, (n) => bp(white(n, r), 640, 9)), 0.9); },
  sash_slide(r) { const o = wrap(3, (n) => slide('wood', n / SR, 4)); return mix(o, wrap(3, (n) => band(white(n, r), 1200, 6500)), 0.4); },
  window_crank(r) { const o = wrap(2, (n) => band(white(n, r), 700, 5000)); gain(o, 0.25); for (let i = 0; i < 44; i++) put(o, burst(r, { lo: 900, hi: 6500, a: 0.0004, t60: 0.012, g: 0.6 + 0.4 * r() }), (i * 2) / 44 + r() * 0.006); return hum(o, r, [[46, 0.08], [92, 0.05]]); },
  curtain_rings(r) { const o = wrap(3, (n) => band(white(n, r), 500, 5500)); gain(o, 0.35); for (let i = 0; i < 46; i++) put(o, impact({ mat: 'metal', size: 0.02, tau: 0.00014, seed: 1 + (i % 6) }), r() * 3, 0.5 * r()); return o; },
  garage_run(r) { const o = motor(r, 4, { rev: 28.75, harm: 9, tone: 0.35, slot: 6, air: [120, 2600], hiss: 0.6 }); for (let i = 0; i < 26; i++) put(o, once('garage_stop', i % 5), (i * 4) / 26 + r() * 0.03, 0.06 + 0.07 * r()); for (let i = 0; i < 64; i++) put(o, burst(r, { lo: 900, hi: 6000, a: 0.0005, t60: 0.012, g: 0.35 * r() }), (i * 4) / 64 + r() * 0.01); return o; },
  // ---- sliding and rolling of loose things
  ...Object.fromEntries(['wood', 'hard', 'ceramic', 'metal', 'paper', 'fabric', 'rubber'].map((k) => ['slide_' + k, () => wrap(2.4, (n) => slide(k, n / SR))])),
  roll_wood() { return wrap(2.4, (n) => roll('wood', n / SR)); }, roll_hard() { return wrap(2.4, (n) => roll('hard', n / SR)); },
  // ---- water
  water_stream(r) { const o = wrap(4, (n) => band(white(n, r), 700, 9000)), w = wander(r, 4, 18); env(o, (t) => 0.5 + 0.4 * w(t)); mix(o, wrap(4, (n) => band(white(n, r), 250, 1500)), 0.55); return bubbles(o, r, 260, 0.0012, 0.006, 0.32); },
  water_pipe(r) { const o = wrap(4, (n) => bp(white(n, r), 1150, 1.6)); mix(o, wrap(4, (n) => bp(white(n, r), 2900, 3)), 0.6); return hum(o, r, [[212, 0.03], [424, 0.02]]); },
  sink_fill(r) { const o = wrap(4, (n) => band(white(n, r), 500, 6000)); gain(o, 0.4); mix(o, wrap(4, (n) => bp(white(n, r), 420, 2.2)), 1); return bubbles(o, r, 220, 0.002, 0.013, 0.5); },
  pour(r) { const o = wrap(3, (n) => band(white(n, r), 900, 7000)); gain(o, 0.2); return bubbles(o, r, 210, 0.0014, 0.0075, 0.6, 0.12); },
  drain(r) { const o = wrap(4, (n) => bp(white(n, r), 380, 1.1)), w = wander(r, 4, 9); env(o, (t) => 0.3 + w(t) ** 2 * 1.2); return bubbles(o, r, 70, 0.006, 0.026, 0.8, 0.05); },
  shower(r) { const o = wrap(5, (n) => band(white(n, r), 900, 12000)), w = wander(r, 5, 7); env(o, (t) => 0.85 + 0.15 * w(t)); mix(o, wrap(5, (n) => band(white(n, r), 220, 1200)), 0.7); for (let i = 0; i < 900; i++) put(o, burst(r, { lo: 700, hi: 7000, a: 0.0003, t60: 0.007, g: 0.7 * r() ** 2 }), r() * 5); return bubbles(o, r, 60, 0.0012, 0.004, 0.25); },
  bath_fill(r) { const o = wrap(5, (n) => band(white(n, r), 160, 3800)), w = wander(r, 5, 8); env(o, (t) => 0.6 + 0.4 * w(t)); return bubbles(o, r, 190, 0.004, 0.024, 0.5); },
  sprinkler(r) { const o = wrap(4, (n) => hp(white(n, r), 2600)); gain(o, 0.35); for (let i = 0; i < 14; i++) { put(o, burst(r, { lo: 1200, hi: 9000, a: 0.004, t60: 0.09, g: 1.1 }), (i * 4) / 14 + r() * 0.01); put(o, burst(r, { lo: 1500, hi: 6000, a: 0.0004, t60: 0.01, g: 0.8 }), (i * 4) / 14); } return o; },
  toilet_refill(r) { const o = wrap(4, (n) => band(white(n, r), 1300, 7500)); mix(o, wrap(4, (n) => bp(white(n, r), 700, 2)), 0.5); return bubbles(o, r, 60, 0.003, 0.009, 0.4); },
  bubbles(r) { return bubbles(buf(4), r, 24, 0.004, 0.012, 1); },
  fizz(r) { const o = wrap(3, (n) => hp(white(n, r), 6000)); gain(o, 0.3); for (let i = 0; i < 1300; i++) put(o, burst(r, { lo: 4500, hi: 16000, a: 0.0001, t60: 0.0018, g: r() ** 3 }), r() * 3); return o; },
  // ---- fire and heat
  gas_flame(r) { const w = wander(r, 4, 14), v = wander(r, 4, 3), o = wrap(4, (n) => band(white(n, r), 180, 1500)); env(o, (t) => 0.6 + 0.3 * w(t) + 0.15 * v(t)); return mix(o, wrap(4, (n) => band(white(n, r), 2200, 9000)), 0.32); },
  gas_fire(r) { const w = wander(r, 5, 11), o = wrap(5, (n) => band(brown(n, r), 45, 520)); env(o, (t) => 0.35 + w(t) ** 2); return mix(o, wrap(5, (n) => band(white(n, r), 700, 5000)), 0.05); },
  fire(r) { const o = MAKE.gas_fire(r); gain(o, 0.8); for (let i = 0; i < 95; i++) { const g = r() ** 4; put(o, burst(r, { lo: 900 + 1500 * r(), hi: 6000 + 8000 * r(), a: 0.0001, t60: 0.003 + 0.012 * r(), g: 0.12 + 1.6 * g }), r() * 5); if (g > 0.4) put(o, impact({ mat: 'wood', size: 0.06, tau: 0.00014, seed: i }), r() * 5, 0.4 * g); } return o; },
  fry(r) { const o = wrap(4, (n) => band(white(n, r), 2800, 14000)), w = wander(r, 4, 10); env(o, (t) => 0.35 + 0.35 * w(t)); for (let i = 0; i < 700; i++) put(o, burst(r, { lo: 1500 + 2500 * r(), hi: 12000, a: 0.0001, t60: 0.002 + 0.006 * r(), g: 1.4 * r() ** 4 }), r() * 4); return bubbles(o, r, 60, 0.0008, 0.002, 0.2); },
  boil(r) { const o = wrap(5, (n) => band(pink(n, r), 110, 1300)), w = wander(r, 5, 6); env(o, (t) => 0.3 + 0.5 * w(t)); return bubbles(o, r, 120, 0.004, 0.02, 0.75, 0.05); },
  simmer(r) { const o = wrap(5, (n) => band(pink(n, r), 140, 900)); gain(o, 0.25); return bubbles(o, r, 32, 0.005, 0.016, 0.8, 0.05); },
  kettle(r) { const o = wrap(5, (n) => band(pink(n, r), 260, 2600)), w = wander(r, 5, 5); env(o, (t) => 0.55 + 0.45 * w(t)); mix(o, wrap(5, (n) => band(white(n, r), 1500, 6000)), 0.12); return bubbles(o, r, 90, 0.0016, 0.006, 0.25, 0.03); },
  kettle_whistle(r) { const o = hum(buf(3), r, [[2140, 0.6], [2680, 0.32], [4280, 0.12], [5360, 0.05]], ((w) => (t) => 0.8 + 0.2 * w(t))(wander(r, 3, 9))); return mix(o, wrap(3, (n) => bp(white(n, r), 2300, 2)), 0.5); },
  steam(r) { return wrap(3, (n) => band(white(n, r), 2200, 13000)); },
  // ---- machines. Mains 60 Hz: motors and transformers hum at 120 Hz
  fridge_hum(r) { const o = hum(buf(6), r, [[58, 0.35], [116, 0.55], [174, 0.18], [232, 0.2], [348, 0.07], [464, 0.05], [120, 0.3]], ((w) => (t) => 0.92 + 0.08 * w(t))(wander(r, 6, 2))); mix(o, wrap(6, (n) => band(white(n, r), 130, 1400)), 0.28); return bubbles(o, r, 1.6, 0.005, 0.012, 0.05); },
  microwave_hum(r) { const o = hum(buf(4), r, [[120, 0.7], [240, 0.42], [360, 0.26], [480, 0.16], [600, 0.09], [840, 0.05]]); mix(o, wrap(4, (n) => band(white(n, r), 160, 3200)), 0.75); return o; },
  oven_fan(r) { return motor(r, 4, { rev: 24, blades: 10, harm: 4, tone: 0.16, air: [120, 2600], hiss: 0.8 }); },
  dishwasher(r) { const o = motor(r, 6, { rev: 58, harm: 5, tone: 0.14, air: [140, 1500], hiss: 0.55 }); for (let i = 0; i < 9; i++) { const s = wrap(0.7, (n) => band(white(n, r), 300, 3800)); env(s, (t) => Math.sin((Math.PI * t) / 0.7) ** 2); put(o, s, (i * 6) / 9, 0.9); } return bubbles(o, r, 50, 0.003, 0.012, 0.18); },
  coffee_brew(r) { const o = MAKE.simmer(r); gain(o, 0.8); mix(o, wrap(5, (n) => band(white(n, r), 700, 5000)), 0.14); const w = wander(r, 5, 4), s = wrap(5, (n) => band(white(n, r), 900, 7000)); env(s, (t) => clamp(w(t) * 3 - 1.7, 0, 1)); mix(o, s, 0.5); return bubbles(o, r, 60, 0.0014, 0.004, 0.35); },
  coffee_grind(r) { const o = motor(r, 3, { rev: 175, harm: 12, tone: 0.35, slot: 11, air: [500, 9000], hiss: 0.9 }); for (let i = 0; i < 480; i++) put(o, burst(r, { lo: 900, hi: 8000, a: 0.0002, t60: 0.008, g: 1.3 * r() ** 2 }), r() * 3); return o; },
  espresso_pump(r) { return hum(wrap(3, (n) => gain(band(white(n, r), 300, 5000), 0.35)), r, [[60, 0.5], [120, 0.45], [180, 0.4], [240, 0.22], [300, 0.2], [420, 0.12], [660, 0.08], [900, 0.05]]); },
  mixer(r) { return motor(r, 3, { rev: 132, harm: 10, tone: 0.32, slot: 9, air: [250, 6000], hiss: 0.55 }); },
  blender(r) { const o = motor(r, 3, { rev: 285, harm: 9, tone: 0.45, slot: 12, blades: 4, air: [300, 9000], hiss: 0.9, wobble: 0.2 }); return bubbles(o, r, 90, 0.003, 0.014, 0.2); },
  disposal(r) { const o = motor(r, 3, { rev: 29, harm: 14, tone: 0.45, air: [90, 3500], hiss: 0.8 }); for (let i = 0; i < 60; i++) put(o, impact({ mat: 'metal', size: 0.06, tau: 0.0005, seed: i % 8 }), r() * 3, 0.6 * r()); return bubbles(o, r, 50, 0.005, 0.02, 0.4); },
  washer_wash(r) { const T = 8, o = buf(T); for (let k = 0; k < 4; k++) { const s = motor(r, 1.5, { rev: 11 + k * 0.2, harm: 6, tone: 0.3, slot: 24, air: [80, 900], hiss: 0.5 }); env(s, (t) => Math.min(1, t / 0.25, (1.5 - t) / 0.3)); put(o, s, k * 2, 0.8); const w = wrap(1.6, (n) => band(white(n, r), 140, 2200)); env(w, (t) => Math.sin((Math.PI * t) / 1.6) ** 2); put(o, w, k * 2 + 0.2, 0.9); put(o, once('cushion', k), k * 2 + 0.7, 0.35); } return bubbles(o, r, 60, 0.005, 0.02, 0.5); },
  washer_fill(r) { const o = MAKE.water_pipe(r); gain(o, 0.6); return bubbles(mix(o, wrap(4, (n) => band(white(n, r), 200, 3000)), 0.6), r, 80, 0.004, 0.016, 0.35); },
  washer_spin(r) { const o = motor(r, 4, { rev: 20, harm: 8, tone: 0.5, slot: 24, air: [70, 1800], hiss: 0.9, wobble: 0.25 }); return hum(o, r, [[480, 0.12], [960, 0.07]]); },
  dryer(r) { const T = 6, o = motor(r, T, { rev: 28.75, harm: 5, tone: 0.2, air: [70, 1600], hiss: 0.9 }); hum(o, r, [[120, 0.12]]); for (let k = 0; k < 5; k++) { put(o, once('cushion', k), k * 1.2 + 0.2 * r(), 0.7); put(o, once('cushion', k + 3), k * 1.2 + 0.55 + 0.1 * r(), 0.45); if (k % 2) put(o, impact({ mat: 'metal_thin', size: 0.1, tau: 0.0005, seed: k }), k * 1.2 + 0.4, 0.14); } return o; },
  hood_fan(r) { return motor(r, 4, { rev: 27, blades: 32, harm: 3, tone: 0.07, air: [110, 3600], hiss: 0.9 }); },
  bath_fan(r) { return motor(r, 4, { rev: 24, blades: 14, harm: 5, tone: 0.16, air: [90, 2600], hiss: 0.8 }); },
  ceiling_fan(r) { const o = wrap(4, (n) => band(pink(n, r), 60, 900)); env(o, (t) => 0.7 + 0.3 * Math.sin(TAU * 11.25 * t) ** 2); return hum(o, r, [[120, 0.05], [240, 0.025]]); },
  hvac(r) { return mix(wrap(6, (n) => band(pink(n, r), 60, 1100)), hum(buf(6), r, [[119, 0.03], [29, 0.05]])); },
  pc_fan(r) { return motor(r, 4, { rev: 18, blades: 7, harm: 2, tone: 0.05, air: [150, 3200], hiss: 0.8 }); },
  vacuum(r) { return motor(r, 3, { rev: 330, harm: 6, tone: 0.3, slot: 9, air: [180, 9000], hiss: 1.2 }); },
  hair_dryer(r) { return motor(r, 3, { rev: 240, harm: 5, tone: 0.16, blades: 7, air: [250, 9000], hiss: 1.2 }); },
  toothbrush(r) { return motor(r, 2, { rev: 128, harm: 9, tone: 0.4, air: [500, 7000], hiss: 0.2 }); },
  power_tool(r) { return motor(r, 3, { rev: 210, harm: 10, tone: 0.45, slot: 8, air: [400, 9000], hiss: 0.7, wobble: 0.2 }); },
  treadmill(r) { const o = motor(r, 3, { rev: 42, harm: 9, tone: 0.3, air: [100, 2500], hiss: 0.6 }); return o; },
  transformer(r) { return hum(buf(2), r, [[120, 0.7], [240, 0.35], [360, 0.12], [480, 0.08]]); },
  train_set(r) { const o = motor(r, 3.2, { rev: 92, harm: 9, tone: 0.2, air: [600, 6000], hiss: 0.35 }); for (let i = 0; i < 16; i++) put(o, once('knob_tick', i % 6), i * 0.2 + (i % 2) * 0.07, 0.8); return o; },
  car_engine(r) { const len = 4, o = wrap(len, (n) => band(pink(n, r), 60, 1800)); gain(o, 0.5); return hum(o, r, [[12.5, 0.1], [25, 0.6], [50, 0.5], [75, 0.25], [100, 0.25], [125, 0.1], [150, 0.14], [200, 0.08], [300, 0.05]], ((w) => (t) => 0.75 + 0.25 * w(t))(wander(r, len, 11))); },
  clock_tick(r) { const o = buf(4); for (let i = 0; i < 4; i++) { put(o, once('knob_tick', i % 2), i, 1); put(o, once('knob_tick', 3), i + 0.02, 0.25); } return o; },
  vinyl(r) { const o = wrap(7.2, (n) => band(pink(n, r), 60, 6000)); gain(o, 0.09); for (let i = 0; i < 300; i++) put(o, burst(r, { lo: 700, hi: 9000, a: 0.0001, t60: 0.0015 + 0.003 * r(), g: 1.4 * r() ** 5 }), r() * 7.2); for (let i = 0; i < 4; i++) put(o, burst(r, { lo: 500, hi: 6000, a: 0.0001, t60: 0.004, g: 0.35 }), i * 1.8 + 0.4); return hum(o, r, [[30, 0.05], [60, 0.03]]); },
  static(r) { return wrap(3, (n) => band(white(n, r), 200, 9000)); },
  // ---- the house and outdoors
  room_tone(r) { return mix(wrap(8, (n) => band(pink(n, r), 40, 700)), hum(buf(8), r, [[60, 0.02], [120, 0.03], [180, 0.008]])); },
  leaves(r) { const w = wander(r, 10, 0.7), v = wander(r, 10, 6), o = wrap(10, (n) => band(white(n, r), 1300, 9500)); return env(o, (t) => 0.12 + 0.7 * w(t) ** 2 + 0.18 * v(t)); },
  street(r) { const o = wrap(12, (n) => band(brown(n, r), 45, 900)), c = wrap(12, (n) => band(pink(n, r), 160, 2200)); env(c, (t) => Math.exp(-(((t - 6) / 2) ** 2))); return mix(o, c, 0.6); },
  mower(r) { const o = wrap(8, (n) => band(pink(n, r), 90, 1100)), w = wander(r, 8, 0.8); gain(o, 0.4); return hum(o, r, [[25, 0.2], [50, 0.5], [75, 0.3], [100, 0.4], [150, 0.24], [200, 0.16], [250, 0.09], [300, 0.07]], (t) => 0.65 + 0.35 * w(t)); },
  birds(r) {   // robin-like phrases, chickadee two-note calls, sparrow chirps: gliding sines with natural gaps
    const T = 16, o = buf(T), note = (at, f0, f1, d, g, vib = 0) => { const n = Math.round(d * SR), x = new Float32Array(n); let p = 0; for (let i = 0; i < n; i++) { const u = i / n, f = f0 + (f1 - f0) * u + vib * Math.sin(TAU * 26 * (i / SR)); p += (TAU * f) / SR; x[i] = Math.sin(Math.PI * u) ** 0.7 * (Math.sin(p) + 0.12 * Math.sin(2 * p)); } put(o, x, at, g); };
    for (const t0 of [0.4, 6.2, 11.4]) { let t = t0; for (let k = 0; k < 5; k++) { const f = pick(r, 2100, 3100); note(t, f, f * pick(r, 0.8, 1.35), pick(r, 0.1, 0.18), 0.5, 120); t += pick(r, 0.16, 0.24); note(t, f * 1.15, f * pick(r, 0.8, 1.1), pick(r, 0.08, 0.16), 0.42, 90); t += pick(r, 0.3, 0.45); } }
    for (const t of [3.6, 9.6]) { note(t, 3950, 3900, 0.38, 0.3); note(t + 0.46, 3350, 3300, 0.42, 0.27); }
    for (let k = 0; k < 16; k++) { const t = r() * T, f = pick(r, 3800, 5600); note(t, f, f * 0.75, 0.05, 0.16 * r()); note(t + 0.09, f * 1.05, f * 0.8, 0.045, 0.14 * r()); } return o;
  },
  crickets(r) { const T = 6, o = buf(T); for (const [f, rate, g] of [[4300, 2.5, 0.5], [4750, 2, 0.3], [5100, 3, 0.16]]) for (let k = 0; k < T * rate; k++) for (let j = 0; j < 3; j++) { const n = Math.round(0.018 * SR), x = new Float32Array(n); for (let i = 0; i < n; i++) x[i] = Math.sin((TAU * f * i) / SR) * Math.sin((Math.PI * i) / n); put(o, x, k / rate + j * 0.038 + 0.05 * g, g); } return o; },
  wind(r) { const w = wander(r, 10, 0.5), o = wrap(10, (n) => band(pink(n, r), 70, 700)); return env(o, (t) => 0.25 + 0.75 * w(t)); },
  // ---- television programmes (no speech, no real music)
  tv_coast(r) { const T = 12, o = buf(T); for (let k = 0; k < 2; k++) { const s = wrap(7, (n) => band(white(n, r), 160, 5500)); env(s, (t) => (t < 2.2 ? (t / 2.2) ** 2 : Math.exp(-(t - 2.2) * 0.75)) * Math.min(1, (7 - t) / 0.5)); put(o, s, k * 6, 1); } mix(o, wrap(T, (n) => band(brown(n, r), 60, 900)), 0.5); return o; },
  tv_match(r) { const T = 12, o = wrap(T, (n) => band(pink(n, r), 280, 2600)), w = wander(r, T, 0.6); env(o, (t) => 0.5 + 0.8 * w(t) ** 2); for (let i = 0; i < 26; i++) { const f = pick(r, 260, 620), x = buf(0.6); hum(x, r, [[f, 0.1], [f * 2, 0.07], [f * 3, 0.03]]); env(x, (t) => Math.sin((Math.PI * t) / 0.6)); put(o, x, r() * T, 0.5 * r()); } put(o, once('whistle'), 7.1, 0.25); return o; },
  tv_kitchen(r) { const T = 12, o = buf(T); const f = MAKE.fry(r); for (let k = 0; k < 3; k++) put(o, f, k * 4, 0.14); music(o, r, [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [164.8, 207.7, 246.9]], 3, 0.24, true); for (const t of [2.1, 2.5, 2.9, 3.3, 8.2, 8.55, 8.9]) put(o, once('chop', (t * 10) % 5 | 0), t, 0.3); return o; },
  tv_weather(r) { const o = buf(16); music(o, r, [[146.8, 220, 277.2, 329.6], [130.8, 196, 246.9, 329.6], [174.6, 220, 261.6, 329.6], [164.8, 196, 246.9, 293.7]], 4, 0.22, false); return o; },
  ...RUBBING, ...OUTSIDE,
};
/** Soft chords: pad (pluck = false) or a plucked pattern. bar = seconds per chord. */
function music(o, r, chords, bar, g, pluck) {
  chords.forEach((c, k) => { if (pluck) for (let s = 0; s < 6; s++) { const f = c[s % c.length] * (s > 2 ? 2 : 1), x = buf(1.6); ring(x, [1, 2, 3, 4].map((h) => ({ f: f * h, t60: 1.2 / h, a: 1 / h ** 1.6 })), { tau: 0.002 }); put(o, x, k * bar + (s * bar) / 6, g * 0.7 * jitter(r, 0.2)); } else for (const f of c) for (const e of [0.997, 1.003]) { const n = Math.round((bar + 1.6) * SR), x = new Float32Array(n), w = (TAU * f * e) / SR; for (let i = 0; i < n; i++) { const t = i / SR, a = Math.min(1, t / 1.4, (bar + 1.6 - t) / 1.6); x[i] = a * (Math.sin(w * i) + 0.25 * Math.sin(2 * w * i) + 0.08 * Math.sin(3 * w * i)); } put(o, x, k * bar, g * 0.3); } });
}

export const LOOPS = Object.keys(MAKE);
/** Renders one loop, seamless and normalised. */
export function loop(name) { const m = MAKE[name]; if (!m) throw new Error('no loop called ' + name); return finishLoop(m(rng(hash('loop ' + name)))); }
