// The house as it is lived in: things that are full, hollow, loose or wobbly when they land, floors that creak at their own places, soles,
// chairs, and what rings along when something else is shut. Every function gets a random source and returns one finished take. Loudness is not
// decided here (catalog.js); which thing makes which sound is in engine/things.js, what rings along in engine/jolts.js.
import { SR, burst, band, white, pink, env, ad, ahr, add, finish, buf, pick, jitter, sweep, ring } from './core.js';
import { hit, kinds, hump } from './handling.js';
import { PARTS, strike, scrape, bubble, creak, crackle, rub, slips, rain, moments, soften } from './parts.js';
import { clothes } from './body.js';

// Lowest modes and decay from the size and the wall of real things; what lies on a floor or is full rings much shorter than a thing that hangs free.
Object.assign(PARTS, {
  plate:   { f: [1120, 2050, 3380, 5100, 7300], t: 0.075, nz: [2500, 12000, 0.004, 0.3] },       // stoneware, 27 cm, on its foot ring
  lid:     { f: [610, 1370, 2420, 3700, 5300, 7000], t: 0.26, nz: [2500, 13000, 0.004, 0.2] },   // steel, 24 cm, 0.7 mm: also mixing bowls and trays
  pan:     { f: [265, 612, 1120, 1840, 2700, 3900], t: 0.38, nz: [900, 8000, 0.01, 0.3] },       // 28 cm with a 5 mm base
  tin:     { f: [760, 1480, 2600, 4300], t: 0.018, nz: [1200, 9000, 0.005, 0.5] },               // steel can, full: the food stops the wall
  cap:     { f: [4300, 7100, 10400], t: 0.03, nz: [3500, 14000, 0.003, 0.4] },                   // crown cap, tea light, lid of a small jar
  pet:     { f: [520, 930, 1650, 2900], t: 0.018, nz: [900, 8000, 0.007, 0.8] },                 // drink bottle, wall 0.3 mm
  hollow:  { f: [175, 290, 440, 680, 1050, 1600], t: 0.07, nz: [250, 3500, 0.02, 0.45] },              // bucket, basket, box of polypropylene
  alu:     { f: [390, 640, 1080, 1700, 2650, 4100], t: 0.26, nz: [900, 8000, 0.012, 0.3] }, // rails and rungs of a ladder
  grille:  { f: [720, 1310, 2240, 3600, 5400], t: 0.06, nz: [1200, 9000, 0.008, 0.4] },          // stamped steel cover, 30 x 14 cm, loose in its hole
  gadget:  { f: [640, 1080, 1750, 2800, 4300], t: 0.014, nz: [900, 8000, 0.007, 0.6] },          // two half shells of ABS with something in them
  jar:     { f: [1350, 2450, 3900, 5800], t: 0.03, nz: [2500, 13000, 0.004, 0.25] },             // half a litre, wall 3 mm, full
  bottle:  { f: [980, 1720, 2900, 4600], t: 0.05, nz: [2000, 12000, 0.005, 0.25] },              // 0.75 l
  stem:    { f: [690, 1560, 2720, 4150], t: 0.8, nz: [3000, 12000, 0.003, 0.08] },               // wine glass on its foot: the bowl is free and sings
  bulb:    { f: [3900, 6200, 8800], t: 0.045, nz: [3500, 14000, 0.003, 0.3] },                   // 0.6 mm of glass
  hook:    { f: [1850, 3300, 5600, 8200], t: 0.045, nz: [2000, 11000, 0.004, 0.3] },             // wire hook on a rod
});
/** Spun down like a coin (Euler's disc): the contact point runs around faster and faster while the wobble gets smaller, then it lies still. first = turns per second at the start. */
export function settle(o, r, part, at, T, { first = 12, g = 0.6, tau = 0.0003 } = {}) { for (let t = 0; t < T;) { const left = T - t; strike(o, r, part, at + t, g * (0.12 + 0.88 * (left / T) ** 0.8) * jitter(r, 0.25), tau); t += 1 / (first * (0.6 + 0.35 * (T / Math.max(0.02, left)) ** 0.7)); } return o; }
/** A dull push: mass on a floor. */
const push = (o, r, at, f, t60, g, tau = 0.004) => ring(o, [{ f: f * jitter(r, 0.1), t60, a: 1 }, { f: f * 1.7 * jitter(r, 0.1), t60: t60 * 0.7, a: 0.5 }], { at, tau, g });

export const LIVING = {
  // ------------------------------------------------------------------ kitchen
  /** A plate that is put down on its edge or dropped a hand high: knock, then it settles on its foot ring. */
  plate_wobble(r) { const o = buf(1.2); hit(o, r, 'ceramic', pick(r, 0.1, 0.13), 0.0005, 0.001, 0.8, 1 + ((r() * 5) | 0)); push(o, r, 0.001, 190, 0.05, 0.5, 0.0018); settle(o, r, 'plate', pick(r, 0.035, 0.06), pick(r, 0.3, 0.6), { first: pick(r, 9, 13), g: 0.45 }); return finish(o, { hpf: 110 }); },
  /** Plates or bowls in a stack: each one jumps a millimetre and lands on the next. */
  dishes_clink(r) { const o = buf(0.7), n = 4 + ((r() * 4) | 0); strike(o, r, 'plate', 0.001, 1, 0.0004); push(o, r, 0.001, 150, 0.06, 0.7, 0.002); for (const t of moments(r, n, 0.2, (u) => 1 - 0.8 * u)) strike(o, r, 'plate', 0.012 + t, 0.5 * (1 - 3 * t) * (0.4 + 0.6 * r()), 0.0003); return finish(o, { hpf: 90 }); },
  /** Pot lid, steel bowl, baking sheet: it rings, rocks from side to side and comes to rest. */
  lid_wobble(r) { const o = buf(1.7); strike(o, r, 'lid', 0.001, 1, 0.00025); push(o, r, 0.001, 210, 0.05, 0.3, 0.002); settle(o, r, 'lid', pick(r, 0.05, 0.09), pick(r, 0.5, 0.95), { first: pick(r, 7, 11), g: 0.5, tau: 0.0003 }); return finish(o, { hpf: 150, fadeOut: 0.06 }); },
  cap_spin(r) { const o = buf(1); strike(o, r, 'cap', 0.001, 1, 0.00015); settle(o, r, 'cap', pick(r, 0.03, 0.06), pick(r, 0.3, 0.65), { first: pick(r, 15, 22), g: 0.45, tau: 0.00018 }); return finish(o, { hpf: 900, fadeOut: 0.01 }); },
  /** A pan of a kilo: the base, then the handle comes down. */
  pan_drop(r) { const o = buf(1.4), t = pick(r, 0.06, 0.12); strike(o, r, 'pan', 0.001, 1, 0.0005); strike(o, r, 'thud', 0.001, 0.3, 0.003); hit(o, r, 'wood', 0.28, 0.0018, 0.001, 0.5, 4); strike(o, r, 'pan', t, 0.4, 0.0007); strike(o, r, 'steel', t, 0.25, 0.0005); settle(o, r, 'pan', t + 0.05, pick(r, 0.15, 0.3), { first: 12, g: 0.16, tau: 0.0007 }); return finish(o, { fadeOut: 0.08 }); },
  /** A full can of beans: heavy, no ring at all. */
  tin_drop(r) { const o = buf(0.4); strike(o, r, 'tin', 0.001, 1, 0.0004); push(o, r, 0.001, 195, 0.045, 0.6, 0.0016); if (r() < 0.75) { const t = pick(r, 0.05, 0.1); strike(o, r, 'tin', t, 0.35, 0.0005); push(o, r, t, 185, 0.04, 0.3, 0.002); } return finish(o); },
  /** Two or five pounds of flour, a bag of dog food: the powder gives, the paper sighs. */
  sack_drop(r) { const o = buf(0.55); add(o, env(band(pink(Math.round(0.3 * SR), r), 70, 1300), ad(0.005, 0.14)), 0.001, 1.2); strike(o, r, 'thud', 0.002, 1, 0.006); crackle(o, r, { at: 0.002, dur: 0.14, n: 26, lo: 600, hi: 5500, t60: 0.007, g: 0.4, shape: (u) => 1 - 0.7 * u }); add(o, env(band(white(Math.round(0.16 * SR), r), 500, 3200), ahr(0.02, 0.03, 0.1)), 0.02, 0.16); return finish(o, { hpf: 40, fadeIn: 0.002 }); },
  /** Half a gallon that is half full: the wave runs to one end and comes back. The bubbles it folds in are 3 to 9 mm across the radius (Minnaert, 1090 to 360 Hz). */
  slosh(r) {
    const o = buf(1.25), n = 2 + (r() < 0.5 ? 1 : 0); let t = 0.004;
    for (let i = 0; i < n; i++) { const g = 1 - 0.3 * i, d = pick(r, 0.24, 0.34); add(o, env(sweep(pink(Math.round(d * SR), r), 'lp', (x) => 260 + 750 * hump(x / d), 0.8), ahr(d * 0.3, d * 0.15, d * 0.5)), t, g); for (let k = 0; k < 9; k++) bubble(o, r, t + d * (0.3 + 0.6 * r()), pick(r, 0.003, 0.009), 0.32 * g * r(), 0.1); t += d * pick(r, 0.9, 1.25); }
    return finish(o, { hpf: 110, fadeIn: 0.01 });
  },
  /** Half a litre in thick glass: tock, and what is in it moves on. */
  jar_drop(r) { const o = buf(0.4); strike(o, r, 'jar', 0.001, 1, 0.00035); push(o, r, 0.001, 270, 0.035, 0.6, 0.0014); crackle(o, r, { at: 0.006, dur: 0.13, n: 20, lo: 1300, hi: 6000, t60: 0.004, g: 0.2, shape: (u) => 1 - 0.8 * u }); if (r() < 0.5) strike(o, r, 'jar', pick(r, 0.04, 0.08), 0.3, 0.0004); return finish(o, { hpf: 90 }); },
  bottle_drop(r) { const o = buf(0.6); strike(o, r, 'bottle', 0.001, 1, 0.0003); push(o, r, 0.001, 165, 0.05, 0.6, 0.0016); if (r() < 0.6) strike(o, r, 'bottle', pick(r, 0.05, 0.09), 0.35, 0.0004); for (let k = 0; k < 5; k++) bubble(o, r, 0.05 + 0.28 * r(), pick(r, 0.002, 0.005), 0.09 * r()); return finish(o, { hpf: 80 }); },
  /** A wine glass is put down: tick of the foot, the bowl sings for the better part of a second. */
  wineglass_ting(r) { const o = buf(1.3), x = buf(1.3), k = jitter(r, 0.12); ring(x, PARTS.stem.f.map((f, i) => ({ f: f * k * jitter(r, 0.012), t60: (0.85 * jitter(r, 0.1)) / (1 + 0.35 * i), a: [1, 0.55, 0.3, 0.16][i] })), { at: 0.001, tau: 0.0004 }); add(o, x, 0, 0.7); hit(o, r, 'glass', 0.04, 0.00014, 0.001, 0.5, 2); push(o, r, 0.001, 310, 0.03, 0.25, 0.0014); return finish(o, { hpf: 200, fadeOut: 0.08 }); },
  /** The edge of a plate chips, a handle comes off: one tick, the splinter lands. */
  ceramic_chip(r) { const o = buf(0.7), k = kinds(r, 3, 'ceramic', 0.007, 0.013); hit(o, r, 'ceramic', 0.06, 0.00014, 0.001, 0.9, 3); add(o, burst(r, { lo: 2200, hi: 14000, a: 0.0001, t60: 0.009, g: 1 }), 0.001); let t = pick(r, 0.14, 0.3); for (let g = 0.28; g > 0.05; g *= 0.55) { add(o, k[(r() * 3) | 0], t, g); t += 0.035 * (0.5 + g) + 0.015 * r(); } return finish(o, { hpf: 250 }); },
  // ------------------------------------------------------------------ small hardware and gadgets
  /** Remote control, alarm clock, game controller: two half shells, the batteries shift. */
  gadget_drop(r) { const o = buf(0.35), t = pick(r, 0.035, 0.08); strike(o, r, 'gadget', 0.001, 1, 0.0005); strike(o, r, 'pin', pick(r, 0.004, 0.012), 0.35, 0.0004); strike(o, r, 'gadget', t, 0.42, 0.0006); if (r() < 0.6) strike(o, r, 'pin', t + pick(r, 0.004, 0.02), 0.22, 0.0004); return finish(o, { hpf: 180 }); },
  /** Toy car, excavator, train: a hard little body on loose axles. */
  toy_drop(r) { const o = buf(0.4); strike(o, r, 'abs', 0.001, 0.8, 0.0003); strike(o, r, 'gadget', 0.001, 0.7, 0.0005); for (const t of moments(r, 5, 0.17, (u) => 1 - 0.7 * u)) { strike(o, r, 'abs', 0.012 + t, 0.4 * (1 - 4 * t) * (0.4 + 0.6 * r()), 0.0004); if (r() < 0.4) strike(o, r, 'pin', 0.014 + t, 0.15, 0.0004); } return finish(o, { hpf: 220 }); },
  /** Picture in a wooden frame: corner first, the glass buzzes in its groove. */
  frame_drop(r) { const o = buf(0.55), t = pick(r, 0.06, 0.12); strike(o, r, 'cabinet', 0.001, 1, 0.0009); hit(o, r, 'wood', 0.15, 0.0005, 0.001, 0.6, 6); slips(o, r, { at: 0.004, dur: 0.12, rate: (u) => 75 - 35 * u, f: [1750, 3200, 5400], t60: 0.012, g: 0.42, loose: 0.3, noise: 0.25, shape: (u) => 1 - u }); strike(o, r, 'cabinet', t, 0.45, 0.0012); return finish(o); },
  /** A drawer, a tool box or a bin of odds and ends is moved: twenty different things find another place. */
  clutter_shift(r) { const o = buf(0.85), k = [...kinds(r, 4, 'plastic', 0.012, 0.03, 0.0005), ...kinds(r, 3, 'wood', 0.014, 0.03, 0.0005), ...kinds(r, 2, 'metal', 0.02, 0.035), ...kinds(r, 2, 'cardboard', 0.03, 0.05, 0.0005)]; rain(o, r, k, moments(r, 22 + ((r() * 10) | 0), 0.42, (u) => Math.exp(-2.6 * u)).map((t) => t + 0.004), () => 0.8, 0.12, 1.5); add(o, rub(r, 0.3, 300, 3600, ahr(0.04, 0.06, 0.18), 45), 0.003, 0.35); return finish(o, { hpf: 160 }); },
  /** Willow or seagrass gives and creaks in a hundred places. */
  wicker_creak(r) { const o = buf(0.75), d = pick(r, 0.3, 0.5); crackle(o, r, { at: 0.004, dur: d, n: 70, lo: 650, hi: 5000, t60: 0.007, alpha: 1.5, g: 0.8, shape: hump }); for (let i = 0; i < 3; i++) creak(o, r, 0.02 + r() * d * 0.6, pick(r, 0.05, 0.12), pick(r, 380, 640), 0.22); return finish(o, { hpf: 220, fadeIn: 0.003 }); },
  hanger_tick(r) { const o = buf(0.4), n = 2 + (r() < 0.5 ? 1 : 0); let t = 0.001; for (let i = 0; i < n; i++) { strike(o, r, 'hook', t, i ? 0.55 * r() + 0.15 : 1, 0.0004); if (r() < 0.6) scrape(o, r, t + 0.002, 0.04, 1800, 7000, 0.16, 90); t += pick(r, 0.045, 0.11); } push(o, r, 0.001, 340, 0.03, 0.25, 0.0015); return finish(o, { hpf: 250 }); },
  /** A coil of cable: rubber slaps down turn by turn, the plug last. */
  cord_drop(r) { const o = buf(0.5); for (const t of moments(r, 7, 0.17, () => 1)) add(o, burst(r, { lo: 160, hi: 2100, a: 0.001, t60: 0.02, g: 0.4 + 0.5 * r() }), 0.001 + t); push(o, r, 0.002, 95, 0.05, 0.5); strike(o, r, 'gadget', pick(r, 0.06, 0.2), 0.6, 0.0006); strike(o, r, 'pin', pick(r, 0.07, 0.2), 0.25, 0.0004); return finish(o); },
  /** A string of wooden beads runs down on itself. */
  beads_drop(r) { const o = buf(0.85), k = kinds(r, 6, 'wood', 0.011, 0.017); rain(o, r, k, moments(r, 24, 0.5, (u) => Math.exp(-2.2 * u)).map((t) => t + 0.002), () => 0.9, 0.2, 1.3); return finish(o, { hpf: 300 }); },
  /** Toy xylophone falls: some of its bars answer, the frame knocks. */
  xylo_drop(r) { const o = buf(1), bars = [1047, 1175, 1319, 1397, 1568, 1760, 1976, 2093]; strike(o, r, 'cabinet', 0.001, 0.8, 0.0008); const n = 3 + ((r() * 3) | 0); for (let i = 0; i < n; i++) { const f = bars[(r() * 8) | 0] * 1.006, a = pick(r, 0.25, 0.8), at = 0.001 + (i ? r() * 0.14 : 0); ring(o, [{ f, t60: 0.45, a }, { f: f * 2.756, t60: 0.16, a: 0.4 * a }, { f: f * 5.4, t60: 0.05, a: 0.2 * a }], { at, tau: 0.0003 }); } return finish(o, { hpf: 150, fadeOut: 0.05 }); },
  /** An egg-shaped bulb rolls off the table and stays whole: thin glass, the wire in it trembles. */
  bulb_drop(r) { const o = buf(0.35); strike(o, r, 'bulb', 0.001, 1, 0.00016); strike(o, r, 'cap', 0.002, 0.3, 0.0003); let t = pick(r, 0.05, 0.08); for (let g = 0.45; g > 0.1; g *= 0.5) { strike(o, r, 'bulb', t, g, 0.0002); t += 0.05 * g + 0.02; } return finish(o, { hpf: 700 }); },
  // ------------------------------------------------------------------ garage, garden, big and hollow
  /** Wrench, pliers, hammer: hardened steel, the loose jaw a moment later, then the other end. */
  tool_drop(r) { const o = buf(0.9), s = pick(r, 0.085, 0.14), seed = 1 + ((r() * 20) | 0); hit(o, r, 'metal', s, 0.00014, 0.001, 1, seed); strike(o, r, 'steel', 0.004, 0.45, 0.0003); push(o, r, 0.001, 140, 0.04, 0.4, 0.002); hit(o, r, 'metal', s, 0.0005, pick(r, 0.05, 0.1), 0.45, seed); return finish(o, { hpf: 120, fadeOut: 0.05 }); },
  hollow_drop(r) { const o = buf(0.6), k = jitter(r, 0.12); let t = 0.001; for (const g of [1, 0.45, 0.2]) { strike(o, r, 'hollow', t, g, 0.0018 * k); strike(o, r, 'plastic', t, 0.3 * g, 0.0009); t += pick(r, 0.055, 0.11); } return finish(o); },
  /** Wheeled bin of 240 litres: a drum, and its lid claps after it. */
  bin_drop(r) { const o = buf(0.9), body = [72, 118, 175, 262, 390, 610, 950]; for (const [at, g] of [[0.001, 1], [pick(r, 0.09, 0.16), 0.45]]) { ring(o, body.map((f, i) => ({ f: f * jitter(r, 0.05), t60: 0.14 / (1 + i * 0.25), a: [0.33, 0.62, 0.88, 1, 0.78, 0.55, 0.36][i] })), { at, tau: 0.0018, g }); strike(o, r, 'hollow', at, 0.6 * g, 0.0016); } strike(o, r, 'hollow', pick(r, 0.2, 0.3), 0.6, 0.0009); return finish(soften(o, 2), { hpf: 55 }); },
  /** Empty or nearly empty drink bottle: it crackles when it lands. */
  bottle_plastic(r) { const o = buf(0.4); let t = 0.001; for (const g of [1, 0.45, 0.18]) { strike(o, r, 'pet', t, g, 0.0006); crackle(o, r, { at: t, dur: 0.04, n: 7, lo: 1000, hi: 7500, t60: 0.004, g: 0.4 * g }); t += pick(r, 0.05, 0.09); } return finish(o, { hpf: 180 }); },
  /** A bicycle falls over: bar and pedal, the chain and the cables, spokes, sometimes the bell. */
  bike_drop(r) { const o = buf(1.6), k = kinds(r, 5, 'metal', 0.02, 0.035); hit(o, r, 'metal', 0.16, 0.0005, 0.001, 0.8, 3); strike(o, r, 'thud', 0.002, 0.8, 0.006); push(o, r, 0.002, 115, 0.07, 0.8); const t = pick(r, 0.1, 0.2); strike(o, r, 'steel', t, 0.7, 0.0006); hit(o, r, 'rubber', 0.2, 0.007, t, 0.6, 2); rain(o, r, k, moments(r, 34, 0.5, (u) => Math.exp(-2.5 * u)), () => 0.35, 0.15, 1.4); ring(o, [1450, 2210, 3050, 4700].map((f) => ({ f: f * jitter(r, 0.04), t60: 0.3, a: 0.16 })), { at: 0.004, tau: 0.0004 }); if (r() < 0.75) ring(o, [2380, 2392, 4960, 7600].map((f, i) => ({ f: f * jitter(r, 0.004), t60: 0.9 / (1 + 0.4 * i), a: 0.12 })), { at: pick(r, 0.01, 0.16), tau: 0.0002 }); return finish(soften(o, 1.8), { hpf: 45, fadeOut: 0.08 }); },
  /** Aluminium step ladder: one rail, the other, and everything that has play in it. */
  ladder_drop(r) { const o = buf(1.2), t = pick(r, 0.07, 0.15); strike(o, r, 'alu', 0.001, 1, 0.0003); push(o, r, 0.001, 120, 0.06, 0.16); strike(o, r, 'alu', t, 0.6, 0.0006); for (const x of moments(r, 6, 0.4, (u) => 1 - 0.8 * u)) strike(o, r, 'steel', t + x, 0.2 * r(), 0.0005); return finish(o, { hpf: 90, fadeOut: 0.06 }); },
  /** Broom, rake, shovel, skis: a long rod that lands along its length, the head rattles. */
  pole_drop(r) { const o = buf(0.5), k = jitter(r, 0.15); ring(o, [170, 465, 910, 1500, 2250].map((f, i) => ({ f: f * k * jitter(r, 0.03), t60: 0.06 / (1 + i * 0.3), a: [0.45, 1, 0.8, 0.5, 0.3][i] })), { at: 0.001, tau: 0.0006 }); strike(o, r, 'board', 0.001, 0.4, 0.001); for (let i = 0; i < 3; i++) strike(o, r, 'cabinet', 0.03 + 0.11 * r(), 0.22 * r(), 0.001); return finish(o, { hpf: 70 }); },
  umbrella_drop(r) { const o = buf(0.5); strike(o, r, 'cabinet', 0.001, 0.8, 0.0009); strike(o, r, 'steel', 0.002, 0.3, 0.0005); for (let i = 0; i < 7; i++) strike(o, r, 'pin', 0.005 + 0.12 * r(), 0.25 * r(), 0.0005); add(o, clothes(r, 0.24, 1, 600, 6500), 0.002, 0.5); return finish(o, { hpf: 110 }); },
  // ------------------------------------------------------------------ balls
  /** Felt on a hollow rubber core of 6.7 cm, 4 ms on the floor: a soft pock. */
  tennis_bounce(r) { const o = buf(0.25), k = jitter(r, 0.06); ring(o, [[350, 0.032, 1], [790, 0.016, 0.5], [1480, 0.01, 0.3]].map(([f, t60, a]) => ({ f: f * k, t60, a })), { at: 0.001, tau: 0.002 }); add(o, burst(r, { lo: 300, hi: 3200, a: 0.001, t60: 0.02, g: 0.5 }), 0.001); push(o, r, 0.001, 105, 0.05, 0.35); return finish(o); },
  /** Baseball, bouncy ball: hard, one short knock and the board under it. */
  ball_hard(r) { const o = buf(0.3); hit(o, r, 'wood', 0.25, 0.0005, 0.001, 0.8, 2 + ((r() * 4) | 0)); ring(o, [{ f: pick(r, 460, 540), t60: 0.02, a: 1 }, { f: pick(r, 1050, 1250), t60: 0.012, a: 0.5 }], { at: 0.001, tau: 0.0009 }); add(o, burst(r, { lo: 700, hi: 6000, a: 0.0003, t60: 0.008, g: 0.5 }), 0.001); return finish(o); },
  // ------------------------------------------------------------------ spilt
  /** Flour, sugar, rice run out of a bag that has burst: a soft hiss that dies away. */
  powder_fall(r) { const d = pick(r, 0.6, 0.95), o = buf(d + 0.15); add(o, rub(r, d, 900, 8500, ahr(0.05, d * 0.25, d * 0.62), 40, 0.5), 0.003, 0.8); crackle(o, r, { at: 0.01, dur: d, n: 150, lo: 1500, hi: 9000, t60: 0.003, alpha: 1.8, g: 0.35, shape: (u) => Math.exp(-2 * u) }); return finish(o, { hpf: 350, fadeIn: 0.006, fadeOut: 0.06 }); },
  // ------------------------------------------------------------------ floors, soles
  /** A floor board that has come loose from its joist. The pitch belongs to the board (engine/body.js bends it by the place), only the rhythm differs from step to step: down, and often once more when the foot leaves. */
  board_creak(r) { const o = buf(0.85), d = pick(r, 0.12, 0.26); creak(o, r, 0.004, d, 205 * jitter(r, 0.02), 0.8); ring(o, [{ f: 96 * jitter(r, 0.03), t60: 0.06, a: 0.35 }, { f: 163, t60: 0.05, a: 0.2 }], { at: 0.004, tau: 0.004 }); if (r() < 0.65) creak(o, r, 0.02 + d + pick(r, 0.14, 0.3), pick(r, 0.06, 0.14), 228 * jitter(r, 0.02), 0.42); return finish(o, { hpf: 80, fadeIn: 0.002 }); },
  /** A tread rubs on its riser: lower, shorter, with the hollow box under it. */
  stair_creak(r) { const o = buf(0.8), d = pick(r, 0.12, 0.24); creak(o, r, 0.004, d, 158 * jitter(r, 0.02), 0.8); strike(o, r, 'frame', 0.004, 0.18, 0.0025); if (r() < 0.5) creak(o, r, d + pick(r, 0.16, 0.28), pick(r, 0.05, 0.1), 176 * jitter(r, 0.02), 0.45); return finish(o, { hpf: 80, fadeIn: 0.002 }); },
  /** Rubber sole twists on a smooth floor: it sticks and lets go a thousand times a second, the pitch bends as the foot turns. */
  shoe_squeak(r) { const d = pick(r, 0.05, 0.12), o = buf(d + 0.06), f0 = pick(r, 880, 1350), bend = pick(r, -0.18, 0.3), n = Math.round(d * SR), x = new Float32Array(n), amps = [1, 0.7, 0.45, 0.3, 0.16]; let p = 0; for (let i = 0; i < n; i++) { const u = i / n; p += (f0 * (1 + bend * Math.sin(1.571 * u)) * (1 + 0.02 * (r() - 0.5))) / SR; let v = 0; for (let k = 0; k < 5; k++) v += amps[k] * Math.sin(6.28319 * (k + 1) * p + k); x[i] = v * Math.min(1, u / 0.15) * Math.min(1, (1 - u) / 0.35) * (0.8 + 0.2 * r()); } add(o, x, 0.002, 0.4); add(o, rub(r, d, 800, 7000, ahr(d * 0.2, d * 0.3, d * 0.4), 60), 0.002, 0.5); return finish(o, { hpf: 300, fadeIn: 0.003 }); },
  shoe_scuff(r) { const d = pick(r, 0.12, 0.2), o = buf(d + 0.06); add(o, rub(r, d, 450, 6500, ahr(d * 0.25, d * 0.2, d * 0.5), 70, 0.85), 0.003); return finish(o, { hpf: 200, fadeIn: 0.006 }); },
  /** The floor register under heel and toe: thin stamped steel, loose in its hole. */
  vent_step(r) { const o = buf(0.45), t = pick(r, 0.08, 0.14); strike(o, r, 'grille', 0.001, 0.9, 0.0008); strike(o, r, 'pin', 0.004, 0.2, 0.0005); strike(o, r, 'grille', t, 0.5, 0.001); if (r() < 0.6) strike(o, r, 'grille', t + pick(r, 0.1, 0.17), 0.3, 0.0006); return finish(o, { hpf: 220 }); },
  step_paper(r) { const o = buf(0.5); for (const [t, g] of [[0.002, 1], [pick(r, 0.1, 0.15), 0.6]]) { crackle(o, r, { at: t, dur: 0.1, n: 24, lo: 700, hi: 7500, t60: 0.006, g, shape: (u) => 1 - 0.7 * u }); add(o, rub(r, 0.12, 600, 5500, ad(0.008, 0.09), 50), t, 0.5 * g); } return finish(o, { hpf: 180, fadeIn: 0.002 }); },
  /** Sugar, soil, crumbs of glass-hard rice under the sole. */
  step_grit(r) { const o = buf(0.4); crackle(o, r, { at: 0.002, dur: pick(r, 0.13, 0.2), n: 44, lo: 1700, hi: 11000, t60: 0.0035, alpha: 1.4, g: 1, shape: (u) => 0.3 + 0.7 * hump(u) }); add(o, rub(r, 0.16, 1200, 8000, ahr(0.03, 0.05, 0.07), 80), 0.004, 0.3); return finish(o, { hpf: 500, fadeIn: 0.002 }); },
  // ------------------------------------------------------------------ sitting, the body
  /** Down on a wooden chair: weight on the seat, the glue joints take it, one leg knocks. */
  chair_sit(r) { const o = buf(0.8); push(o, r, 0.004, 112, 0.08, 1, 0.006); ring(o, [{ f: pick(r, 230, 290), t60: 0.05, a: 0.25 }], { at: 0.004, tau: 0.003 }); creak(o, r, pick(r, 0.03, 0.07), pick(r, 0.07, 0.14), pick(r, 235, 300), 0.2); strike(o, r, 'cabinet', pick(r, 0.03, 0.09), 0.3, 0.0016); add(o, clothes(r, 0.35, 1, 500, 5000), 0.01, 0.12); return finish(o, { hpf: 50, fadeIn: 0.004 }); },
  chair_creak(r) { const o = buf(0.7), d = pick(r, 0.14, 0.3); creak(o, r, 0.004, d, pick(r, 215, 290), 0.7); if (r() < 0.5) creak(o, r, 0.03 + d, pick(r, 0.05, 0.1), pick(r, 260, 330), 0.35); strike(o, r, 'cabinet', d * 0.8, 0.12, 0.0018); return finish(o, { hpf: 110, fadeIn: 0.003 }); },
  /** One leg is short: the chair tips over to it and back. */
  chair_wobble(r) { const o = buf(0.6), t = pick(r, 0.2, 0.32); for (const [at, g] of [[0.002, 1], [t, 0.6]]) { strike(o, r, 'cabinet', at, g, 0.0008); push(o, r, at, 170, 0.04, 0.2 * g, 0.003); } return finish(o); },
  /** Desk chair: the gas spring gives two centimetres, foam, the plastic of the base, a castor ticks. */
  office_sit(r) { const o = buf(0.95); add(o, env(sweep(pink(Math.round(0.45 * SR), r), 'lp', (t) => 450 + 1300 * Math.exp(-t * 7), 0.7), ad(0.05, 0.3)), 0.002, 1); push(o, r, 0.03, 88, 0.08, 0.7, 0.006); strike(o, r, 'shell', pick(r, 0.04, 0.08), 0.3, 0.0015); strike(o, r, 'plastic', pick(r, 0.1, 0.2), 0.22, 0.0009); creak(o, r, 0.1, pick(r, 0.08, 0.16), pick(r, 300, 380), 0.12); add(o, clothes(r, 0.4, 2), 0.02, 0.35); return finish(o, { hpf: 50, fadeIn: 0.006 }); },
  /** Somebody of forty gets up from a crouch. A gas bubble in the joint collapses: one or two dull snaps. */
  knee_crack(r) { const o = buf(0.3), n = r() < 0.4 ? 2 : 1; for (let i = 0, t = 0.002; i < n; i++, t += pick(r, 0.04, 0.12)) { ring(o, [[430, 0.02, 1], [980, 0.012, 0.7], [1900, 0.007, 0.4]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.12), t60, a })), { at: t, tau: 0.0006, g: i ? 0.5 : 1 }); add(o, burst(r, { lo: 350, hi: 3500, a: 0.0002, t60: 0.005, g: i ? 0.3 : 0.6 }), t); } return finish(o, { hpf: 150 }); },
  // ------------------------------------------------------------------ what rings along (engine/jolts.js)
  /** Plates, cups and glasses on a shelf after a knock: three or four of them dance for a moment, each in its own time. */
  dishes_rattle(r) { const o = buf(0.95), n = 3 + ((r() * 2) | 0); for (let i = 0; i < n; i++) { const k = kinds(r, 2, r() < 0.55 ? 'ceramic' : 'glass', 0.03, 0.055, 0.0005); let gap = pick(r, 0.035, 0.07); for (let t = 0.002 + 0.03 * r(), g = pick(r, 0.4, 1); g > 0.05 && t < 0.7; g *= pick(r, 0.7, 0.86)) { add(o, k[(r() * 2) | 0], t, g * (0.6 + 0.4 * r())); t += gap; gap *= pick(r, 0.86, 0.97); } } return finish(o, { hpf: 300 }); },
  /** The door of the fridge is shut: ketchup against mustard against the milk. */
  bottles_clink(r) { const o = buf(0.7), n = 3 + ((r() * 4) | 0); moments(r, n, 0.26, (u) => 1 - 0.75 * u).forEach((t, i) => { if (r() < 0.65) strike(o, r, r() < 0.5 ? 'bottle' : 'jar', 0.002 + t, (i ? 0.7 : 1) * pick(r, 0.35, 1), 0.0003); else strike(o, r, 'hollow', 0.002 + t, 0.35 * r(), 0.0012); }); push(o, r, 0.002, 130, 0.05, 0.35); return finish(o, { hpf: 100 }); },
  /** The cutlery drawer. */
  cutlery_shift(r) { const o = buf(0.95), k = kinds(r, 6, 'metal', 0.038, 0.07); rain(o, r, k, moments(r, 16 + ((r() * 8) | 0), 0.32, (u) => Math.exp(-2.4 * u)).map((t) => t + 0.003), () => 0.6, 0.12, 1.4); add(o, rub(r, 0.2, 2200, 9500, ahr(0.03, 0.04, 0.11), 60), 0.002, 0.14); strike(o, r, 'plastic', pick(r, 0.01, 0.05), 0.3, 0.001); return finish(o, { hpf: 300, fadeOut: 0.05 }); },
  tins_knock(r) { const o = buf(0.5); moments(r, 2 + ((r() * 3) | 0), 0.2, (u) => 1 - 0.7 * u).forEach((t, i) => { const g = (i ? 0.6 : 1) * pick(r, 0.5, 1); strike(o, r, 'tin', 0.002 + t, g, 0.0005); push(o, r, 0.002 + t, 210, 0.035, 0.5 * g, 0.0018); }); return finish(o, { hpf: 90 }); },
  /** An old pane or a door light in its putty after a slam. */
  pane_buzz(r) { const d = pick(r, 0.25, 0.42), o = buf(d + 0.2); slips(o, r, { at: 0.002, dur: d, rate: (u) => 52 - 22 * u, f: [235, 610, 1320, 2900], t60: 0.02, g: 0.8, loose: 0.18, lo: 900, hi: 6000, noise: 0.25, shape: (u) => Math.exp(-3 * u) }); return finish(o, { hpf: 90 }); },
};
