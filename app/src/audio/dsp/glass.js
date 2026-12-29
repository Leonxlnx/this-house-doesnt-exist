// Everything that breaks out of glass. Window glass (annealed) breaks into long blades that ring when they land; tempered glass goes all at once
// into cubes as thick as the pane, too small to ring in the audible range: it clicks and hisses; a mirror is glued to its back and stays dull;
// a bulb is thin and holds a vacuum or thin gas. Pieces fall by t = sqrt(2 h / g).
import { SR, burst, band, white, env, add, finish, buf, pick, jitter, ring } from './core.js';
import { impact } from './impact.js';
import { strike, crackle, rub, slips, rain, moments, soften } from './parts.js';

const pieces = (r, k, lo, hi, tau = 0.00014) => Array.from({ length: k }, () => impact({ mat: 'glass', size: lo * (hi / lo) ** r(), tau, seed: 1 + ((r() * 60) | 0) }));
const fall = (h) => Math.sqrt((2 * h) / 9.81);
/** The moment of breaking: the front of the crack (cracks run at 1500 m/s, a pane is through in less than a millisecond) and the last ring of the pane. */
const crack = (o, r, at, { f = 420, g = 1, t60 = 0.05, lo = 1500, hi = 16000, len = 0.03 }) => { ring(o, [1, 1.72, 2.9, 4.3, 6.4, 9.1].map((k, i) => ({ f: f * k * jitter(r, 0.08), t60: t60 / (1 + i * 0.25), a: (0.5 + 0.5 * r()) / (1 + i * 0.2) })), { at, tau: 0.00025, g: 0.8 * g }); add(o, burst(r, { lo, hi, a: 0.0001, t60: len, g: 1.5 * g }), at); };
/** Something that hits, tips and settles: k contacts, each half as strong and half as far apart. */
const settle = (o, r, set, at, g, gap = 0.09) => { let t = at; for (let a = g; a > 0.05 * g + 0.012; a *= pick(r, 0.35, 0.55)) { add(o, set[(r() * set.length) | 0], t, a); t += gap * (a / g) ** 0.7 * jitter(r, 0.3) + 0.004; } };

export const GLASS = {
  /** Window pane, 3 mm, about 0.6 x 0.9 m. Five to eight blades come down one after another, a cloud of splinters with the first. */
  pane_break(r) {
    const o = buf(2.5), big = pieces(r, 5, 0.045, 0.13, 0.0005), mid = pieces(r, 6, 0.018, 0.045), small = pieces(r, 8, 0.007, 0.016);
    crack(o, r, 0.001, { f: pick(r, 330, 460), g: 1, t60: 0.06 }); for (let i = 0; i < 3; i++) crack(o, r, 0.006 + r() * 0.05, { f: pick(r, 600, 1100), g: 0.5 * r() + 0.15, t60: 0.03, len: 0.012 });
    rain(o, r, small, moments(r, 60, 0.35, (u) => Math.exp(-3 * u)).map((t) => 0.004 + t), () => 0.35, 0.08, 1.4);
    const n = 5 + ((r() * 4) | 0); for (let i = 0; i < n; i++) { const t = fall(pick(r, 0.5, 1.9)) + i * 0.035 * r() + (i > n - 3 ? pick(r, 0.1, 0.5) : 0); settle(o, r, big, t, pick(r, 0.35, 0.8), 0.07); rain(o, r, mid, moments(r, 5, 0.12).map((x) => t + x), () => 0.45, 0.15); rain(o, r, small, moments(r, 14, 0.3, (u) => 1 - u).map((x) => t + x), () => 0.25, 0.08); }
    return finish(o, { hpf: 90, fadeIn: 0.0002, fadeOut: 0.15 });
  },
  /** A crack runs and nothing falls: two or three quick steps, bright, dry. */
  pane_crack(r) { const o = buf(0.45); let t = 0.001; const k = 2 + ((r() * 3) | 0); for (let i = 0; i < k; i++) { crack(o, r, t, { f: pick(r, 700, 1200), g: i ? 0.25 + 0.4 * r() : 1, t60: 0.045, lo: 2500, len: 0.007 }); t += pick(r, 0.012, 0.11); } return finish(o, { hpf: 250, fadeIn: 0.0002 }); },
  /** Patio door or table top, 6 mm tempered: the stored tension goes off as one dull bang, then thousands of cubes pour down for a second. */
  tempered_crumble(r) {
    const o = buf(2.4), cube = pieces(r, 9, 0.006, 0.011), lump = pieces(r, 6, 0.018, 0.05, 0.0005);
    ring(o, [[118, 0.07, 1], [236, 0.05, 0.8], [395, 0.04, 0.5]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.1), t60, a })), { at: 0.001, tau: 0.0014, g: 0.8 }); add(o, burst(r, { lo: 500, hi: 13000, a: 0.0003, t60: 0.045, g: 1.8 }), 0.001);
    crackle(o, r, { at: 0.003, dur: 0.3, n: 420, lo: 2600, hi: 15000, t60: 0.004, alpha: 1.5, g: 0.6, shape: (u) => Math.exp(-2 * u) });
    const pour = (u) => Math.min(1, u * 5) * Math.exp(-2.6 * Math.max(0, u - 0.18));                       // the lowest cubes land at once, the highest after 0.6 s, then they run apart
    rain(o, r, cube, moments(r, 900, 1.75, pour).map((t) => 0.05 + t), () => 0.28, 0.06, 1.5); rain(o, r, lump, moments(r, 34, 0.9, pour).map((t) => 0.15 + t), () => 0.35, 0.15, 1.4);
    add(o, env(band(white(Math.round(1.7 * SR), r), 3000, 14000), (t) => pour(t / 1.75) * 0.5), 0.05, 0.22); soften(o, 1.8); return finish(o, { hpf: 70, fadeIn: 0.0002, fadeOut: 0.2 });
  },
  /** The cubes that hung in the frame or on the edge of the table let go later. */
  tempered_rain(r) { const o = buf(1.5), cube = pieces(r, 9, 0.006, 0.013), d = pick(r, 0.5, 0.9); rain(o, r, cube, moments(r, Math.round(150 * d), d, (u) => Math.exp(-2.2 * u) * Math.min(1, u * 8 + 0.1)).map((t) => t + 0.003), () => 1, 0.08, 1.5); return finish(o, { hpf: 500, fadeOut: 0.08 }); },
  /** Mirror: 4 mm glass glued to a board. The crack is short, few pieces come off, no ringing. */
  mirror_break(r) { const o = buf(1.7), set = pieces(r, 5, 0.03, 0.08, 0.0005), small = pieces(r, 6, 0.007, 0.016); crack(o, r, 0.001, { f: pick(r, 260, 340), g: 1, t60: 0.028, hi: 12000, len: 0.02 }); strike(o, r, 'cabinet', 0.001, 0.7, 0.001); crackle(o, r, { at: 0.004, dur: 0.14, n: 40, lo: 1800, hi: 12000, t60: 0.004, g: 0.6, shape: (u) => 1 - 0.8 * u }); for (let i = 0; i < 3 + ((r() * 3) | 0); i++) { const t = fall(pick(r, 0.7, 1.5)) + 0.25 * r(); settle(o, r, set, t, pick(r, 0.3, 0.6), 0.06); rain(o, r, small, moments(r, 9, 0.2).map((x) => t + x), () => 0.25); } return finish(o, { hpf: 100, fadeIn: 0.0002, fadeOut: 0.1 }); },
  mirror_crack(r) { const o = buf(0.3); crack(o, r, 0.001, { f: pick(r, 420, 640), g: 1, t60: 0.02, lo: 2000, hi: 12000, len: 0.008 }); strike(o, r, 'cabinet', 0.001, 0.3, 0.0012); if (r() < 0.7) crack(o, r, pick(r, 0.02, 0.09), { f: 900, g: 0.35, t60: 0.015, lo: 2500, len: 0.005 }); return finish(o, { hpf: 180, fadeIn: 0.0002 }); },
  /** Light bulb, 60 mm: the air rushes in (a short hollow pop at the Helmholtz tone of the bowl), then paper-thin splinters. */
  bulb_pop(r) { const o = buf(1), f = pick(r, 640, 820), set = pieces(r, 7, 0.009, 0.026); ring(o, [{ f, t60: 0.022, a: 1 }, { f: f * 2.3, t60: 0.014, a: 0.6 }, { f: f * 4.1, t60: 0.01, a: 0.4 }], { at: 0.001, tau: 0.0002, g: 1.1 }); add(o, burst(r, { lo: 1500, hi: 16000, a: 0.00008, t60: 0.014, g: 1.4 }), 0.001); const base = fall(pick(r, 0.7, 1.1)); rain(o, r, set, moments(r, 16, 0.09, (u) => 1 - u).map((t) => 0.004 + t), () => 0.4, 0.1); rain(o, r, set, moments(r, 13, 0.25, (u) => 1 - 0.8 * u).map((t) => base + t), () => 0.35, 0.1); return finish(o, { hpf: 200, fadeIn: 0.0002, fadeOut: 0.06 }); },
  /** Television or phone: the glass is glued to film and plastic, so it only crunches. */
  screen_crack(r) { const o = buf(0.5); strike(o, r, 'shell', 0.001, 0.8, 0.0009); crack(o, r, 0.001, { f: 900, g: 0.7, t60: 0.012, lo: 1800, hi: 11000, len: 0.007 }); crackle(o, r, { at: 0.002, dur: 0.13, n: 36, lo: 1500, hi: 10000, t60: 0.004, alpha: 1.4, g: 0.7, shape: (u) => Math.exp(-3 * u) }); return finish(o, { hpf: 150, fadeIn: 0.0003 }); },
  /** Splinters between a rubber sole and the floor: crushed over 0.1-0.2 s as the weight comes on, a few squeal as they scratch. */
  glass_crunch(r) { const o = buf(0.5), d = pick(r, 0.12, 0.2), set = pieces(r, 5, 0.006, 0.014); crackle(o, r, { at: 0.002, dur: d, n: 46 + ((r() * 30) | 0), lo: 1800, hi: 12500, t60: 0.0045, alpha: 1.35, g: 1, shape: (u) => Math.min(1, u * 5 + 0.2) * (1 - 0.6 * u) }); rain(o, r, set, moments(r, 6, d + 0.06).map((t) => t + 0.004), () => 0.35, 0.2); if (r() < 0.45) slips(o, r, { at: 0.03, dur: 0.06, rate: () => 900, f: [3100, 6100], t60: 0.003, g: 0.18, loose: 0.3, lo: 2500, hi: 9000, noise: 0.4 }); return finish(o, { hpf: 350, fadeIn: 0.001 }); },
  /** One blade is put down or falls over. */
  glass_piece(r) { const o = buf(0.9), set = [impact({ mat: 'glass', size: pick(r, 0.03, 0.07), tau: 0.00014, seed: 1 + ((r() * 60) | 0) })]; settle(o, r, set, 0.001, 1, pick(r, 0.05, 0.1)); return finish(o, { hpf: 250, fadeIn: 0.0002 }); },
  /** A blade slides out of the putty of the frame. */
  glass_slide(r) { const d = pick(r, 0.2, 0.34), o = buf(d + 0.3); add(o, rub(r, d, 2600, 10000, (t) => Math.min(1, t / 0.05) * Math.min(1, (d - t) / 0.02), 28, 0.6), 0.002, 0.6); slips(o, r, { at: 0.004, dur: d, rate: (u) => 500 + 500 * u, f: [2700 * jitter(r, 0.1), 5300, 7900], t60: 0.004, g: 0.35, loose: 0.3, lo: 2000, hi: 11000, noise: 0.3 }); add(o, impact({ mat: 'glass', size: 0.06, tau: 0.0005, seed: 1 + ((r() * 40) | 0) }), d, 0.3); return finish(o, { hpf: 500, fadeIn: 0.004 }); },
  /** The last pieces that a broom, a hand or a shoe pushes together. */
  glass_sweep(r) { const d = pick(r, 0.3, 0.45), o = buf(d + 0.25), set = pieces(r, 7, 0.007, 0.03); rain(o, r, set, moments(r, 26, d, (u) => Math.sin(Math.PI * u)).map((t) => t + 0.003), () => 0.8, 0.1); add(o, rub(r, d, 1500, 9000, (t) => Math.sin((Math.PI * t) / d), 30), 0.003, 0.3); return finish(o, { hpf: 400, fadeIn: 0.004 }); },
};
