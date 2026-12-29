// What hands do to small things: paper, tape, pens, cards, bricks, coins, caps, tools. Every function gets a random source and returns one finished
// take. Times are taken from doing it slowly enough to hear the parts; loudness is not decided here (catalog.js).
import { SR, burst, band, white, pink, env, ad, ahr, add, finish, buf, pick, jitter, sweep, ring, drift } from './core.js';
import { impact } from './impact.js';
import { strike, scrape, bubble, creak, crackle, rub, slips, rain, moments } from './parts.js';

/** A hit on something bigger; r picks the place, so that no two takes are alike. */
export const hit = (o, r, mat, size, tau, at, g, seed) => add(o, impact({ mat, size, tau, seed, take: 1 + ((r() * 60) | 0) }), at, g);
/** Bodies for a rain of the same small thing: k of them, not equal. */
export const kinds = (r, k, mat, lo, hi, tau = 0.00014) => Array.from({ length: k }, () => impact({ mat, size: pick(r, lo, hi), tau, seed: 1 + ((r() * 50) | 0) }));
export const hump = (u) => Math.sin(Math.PI * Math.min(1, Math.max(0, u)));

export const HANDLING = {
  // ------------------------------------------------------------------ paper
  /** A sheet of 75 g paper into a ball: two or three squeezes, each a cloud of snaps. */
  paper_crumple(r) {
    const o = buf(1.35), k = 2 + ((r() * 2) | 0); let t = 0.01;
    for (let i = 0; i < k; i++) { const d = pick(r, 0.22, 0.4) * (1 - i * 0.12); crackle(o, r, { at: t, dur: d, n: Math.round(420 * d * jitter(r, 0.3)), lo: 700, hi: 11000, t60: 0.0055, alpha: 1.55, g: 1 - i * 0.18, shape: hump }); add(o, rub(r, d, 500, 6000, ahr(d * 0.3, d * 0.3, d * 0.4), 45, 0.9), t, 0.13); t += d * pick(r, 0.75, 1.15); }
    crackle(o, r, { at: t, dur: 0.18, n: 14, lo: 900, hi: 9000, t60: 0.005, g: 0.4 }); return finish(o, { hpf: 180, fadeIn: 0.002 });   // it opens again a little
  },
  /** The sheets of a kitchen roll or a letter, moved in the hand. */
  paper_rustle(r) { const o = buf(0.7), d = pick(r, 0.3, 0.48); add(o, rub(r, d, 700, 7500, ahr(d * 0.35, d * 0.15, d * 0.5), 26, 0.95), 0.004, 0.6); crackle(o, r, { at: 0.02, dur: d, n: 46, lo: 800, hi: 9000, t60: 0.0045, alpha: 1.7, g: 0.8, shape: hump }); return finish(o, { hpf: 250, fadeIn: 0.004 }); },
  /** Fibres break one after another, about two thousand per second, faster and higher towards the end. */
  paper_tear(r) { const o = buf(0.62), d = pick(r, 0.26, 0.42); slips(o, r, { at: 0.004, dur: d, rate: (u) => 500 + 1700 * u, f: [1500, 3300, 6100], t60: 0.0022, g: 0.8, loose: 0.8, lo: 1800, hi: 13000, noise: 1.1, shape: (u) => 0.35 + 0.65 * hump(0.15 + u * 0.8) }); crackle(o, r, { at: 0.004, dur: d, n: 60, lo: 1300, hi: 11000, t60: 0.004, g: 0.8, shape: (u) => 0.4 + 0.6 * u }); add(o, rub(r, 0.12, 700, 6000, ad(0.004, 0.09), 60), d, 0.35); return finish(o, { hpf: 350, fadeIn: 0.002 }); },
  /** A finger under the flap of an envelope: three to five jerks. */
  envelope_tear(r) { const o = buf(1.1), k = 3 + ((r() * 3) | 0); let t = 0.006; for (let i = 0; i < k; i++) { const d = pick(r, 0.06, 0.13); slips(o, r, { at: t, dur: d, rate: (u) => 700 + 900 * u, f: [900, 2100, 4300], t60: 0.003, g: 0.7 + 0.3 * r(), loose: 0.9, lo: 1000, hi: 10000, noise: 1.1, shape: (u) => 0.5 + 0.5 * hump(u) }); crackle(o, r, { at: t, dur: d + 0.03, n: 22, lo: 700, hi: 8000, t60: 0.006, g: 0.9 }); t += d + pick(r, 0.03, 0.09); } return finish(o, { hpf: 220, fadeIn: 0.002 }); },
  /** One sheet pushed over a table. */
  paper_slide(r) { const d = pick(r, 0.25, 0.4), o = buf(d + 0.12); add(o, rub(r, d, 900, 8500, ahr(d * 0.2, d * 0.25, d * 0.55), 34, 0.6), 0.003); add(o, burst(r, { lo: 600, hi: 6000, a: 0.002, t60: 0.02, g: 0.5 }), d * 0.92); return finish(o, { hpf: 300, fadeIn: 0.006 }); },
  /** A poster or a sheet of wrapping paper is rolled: a long soft rustle in turns of the hand. */
  paper_roll(r) { const o = buf(0.95); for (const [t, d] of [[0.01, 0.24], [0.27, 0.2], [0.5, 0.28]]) add(o, rub(r, d * jitter(r, 0.15), 500, 5500, ahr(d * 0.3, d * 0.25, d * 0.42), 30, 0.7), t * jitter(r, 0.1), pick(r, 0.6, 1)); crackle(o, r, { at: 0.02, dur: 0.75, n: 40, lo: 500, hi: 6000, t60: 0.007, alpha: 1.8, g: 0.6 }); return finish(o, { hpf: 160, fadeIn: 0.006 }); },
  /** Newsprint, 45 g, sheets of 56 x 38 cm: the whole sheet flaps (100-400 Hz) and crackles softly. */
  newspaper(r) { const o = buf(1.5); for (const [t, g] of [[0.03, 0.8], [pick(r, 0.42, 0.55), 1]]) { add(o, env(sweep(pink(Math.round(SR * 0.3), r), 'lp', (x) => 260 + 900 * Math.sin(Math.min(1, x / 0.25) * 3.14), 0.8), ahr(0.05, 0.05, 0.18)), t, 0.8 * g); add(o, rub(r, 0.42, 600, 6000, ahr(0.09, 0.09, 0.22), 38, 0.9), t, 0.75 * g); crackle(o, r, { at: t, dur: 0.42, n: 130, lo: 600, hi: 7000, t60: 0.007, alpha: 1.6, g: 0.9 * g, shape: hump }); } crackle(o, r, { at: 0.95, dur: 0.3, n: 16, lo: 700, hi: 6000, t60: 0.006, g: 0.35 }); return finish(o, { hpf: 90, fadeIn: 0.006 }); },
  /** A tissue through the plastic slit of its box: soft rub, then the next one pops up. */
  tissue_pull(r) { const d = pick(r, 0.2, 0.3), o = buf(d + 0.22); add(o, rub(r, d, 1100, 8000, (t) => (t / d) ** 0.6 * Math.min(1, (d - t) / 0.03), 40, 0.55), 0.004); strike(o, r, 'card', d, 0.12, 0.0012); add(o, rub(r, 0.1, 500, 4000, ad(0.01, 0.08), 40), d, 0.35); return finish(o, { hpf: 300, fadeIn: 0.008 }); },
  // ------------------------------------------------------------------ tape, glue, staples, scissors
  /** Packing tape comes off its roll in jerks of a millimetre (a few hundred a second at arm speed), then the teeth cut it. */
  tape_tear(r) { const d = pick(r, 0.22, 0.38), o = buf(d + 0.3); slips(o, r, { at: 0.003, dur: d, rate: (u) => 420 + 700 * hump(u * 0.8), f: [1150, 2600, 5200], t60: 0.005, g: 0.7, loose: 0.35, lo: 1500, hi: 12000, noise: 0.9, shape: (u) => Math.min(1, u * 6 + 0.2) }); add(o, burst(r, { lo: 1300, hi: 14000, a: 0.0002, t60: 0.02, g: 1.4 }), d + 0.02); crackle(o, r, { at: d + 0.012, dur: 0.03, n: 26, lo: 2000, hi: 13000, t60: 0.003, g: 1.1 }); return finish(o, { hpf: 300 }); },
  tape_peel(r) { const d = pick(r, 0.3, 0.5), o = buf(d + 0.1); slips(o, r, { at: 0.003, dur: d, rate: (u) => 150 + 260 * hump(u), f: [900, 2100, 4600], t60: 0.005, g: 0.7, loose: 0.5, lo: 1500, hi: 11000, noise: 1, shape: (u) => 0.4 + 0.6 * hump(u) }); return finish(o, { hpf: 300 }); },
  tape_press(r) { const d = 0.26, o = buf(d + 0.12); strike(o, r, 'palm', 0.003, 0.25, 0.004); add(o, rub(r, d, 1000, 7000, ahr(0.05, 0.08, 0.12), 30, 0.5), 0.01, 0.9); return finish(o, { hpf: 200, fadeIn: 0.003 }); },
  /** Spring down, the staple goes through (crunch), the wire folds on the anvil, back up. */
  stapler(r) { const o = buf(0.5); scrape(o, r, 0.002, 0.07, 600, 4000, 0.25, 90); strike(o, r, 'steel', 0.075, 0.75, 0.0006); strike(o, r, 'shell', 0.077, 0.9, 0.0013); add(o, burst(r, { lo: 700, hi: 7000, a: 0.002, t60: 0.02, g: 0.9 }), 0.066); strike(o, r, 'snap', 0.082, 0.5, 0.0002); strike(o, r, 'spring', pick(r, 0.2, 0.26), 0.25, 0.0006); strike(o, r, 'shell', pick(r, 0.27, 0.31), 0.3, 0.0015); return finish(o); },
  /** One cut: steel on steel, getting higher as the crossing point runs to the tips, with the paper between, then the handles meet. */
  scissors_snip(r) { const d = pick(r, 0.12, 0.19), o = buf(d + 0.16); add(o, env(sweep(white(Math.round(d * SR), r), 'bp', (t) => 3200 + 5200 * (t / d), 1.1), (t) => Math.min(1, t / 0.01) * (0.5 + 0.5 * t / d) * Math.min(1, (d - t) / 0.008)), 0.003, 1); slips(o, r, { at: 0.006, dur: d - 0.01, rate: () => 700, f: [2600, 5200, 8800], t60: 0.003, g: 0.25, loose: 0.7, lo: 2500, hi: 13000 }); strike(o, r, 'steel', d, 0.4, 0.0003); strike(o, r, 'plastic', d + 0.004, 0.5, 0.0009); return finish(o, { hpf: 400 }); },
  // ------------------------------------------------------------------ pens
  /** Push button of a ballpoint: the cam goes over its tooth, then it rests: two clicks 12-25 ms apart, the spring sings a little. */
  pen_click(r) { const o = buf(0.22), g = pick(r, 0.012, 0.025); strike(o, r, 'abs', 0.002, 0.55, 0.0005); strike(o, r, 'abs', 0.002 + g, 1, 0.0003); strike(o, r, 'spring', 0.003 + g, 0.12, 0.0004); if (r() < 0.6) strike(o, r, 'abs', 0.09 + 0.04 * r(), 0.25, 0.0006); return finish(o, { hpf: 250 }); },
  pen_uncap(r) { const o = buf(0.25); scrape(o, r, 0.001, 0.05, 1200, 7000, 0.3, 120); strike(o, r, 'abs', 0.05, 0.8, 0.0005); ring(o, [{ f: pick(r, 1050, 1400), t60: 0.018, a: 0.8 }], { at: 0.052, tau: 0.0005 }); return finish(o, { hpf: 250 }); },   // the cap is a small bottle: it says pop
  pen_cap(r) { const o = buf(0.22); scrape(o, r, 0.001, 0.045, 1200, 7000, 0.35, 120); strike(o, r, 'abs', 0.047, 1, 0.0004); strike(o, r, 'plastic', 0.049, 0.45, 0.0009); return finish(o, { hpf: 250 }); },
  /** Tip of a pen on a table top. */
  pen_tap(r) { const o = buf(0.18); hit(o, r, 'wood', pick(r, 0.13, 0.2), pick(r, 0.0003, 0.0008), 0.002, 0.7, 9 + ((r() * 3) | 0)); strike(o, r, 'abs', 0.002, pick(r, 0.6, 1.1), 0.0004); if (r() < 0.5) strike(o, r, 'abs', 0.05 + 0.02 * r(), 0.25, 0.0005); return finish(o); },
  // ------------------------------------------------------------------ games
  /** Riffle: 52 cards snap off two thumbs, slower at the ends, then the bridge lets them fall together. */
  cards_shuffle(r) {
    const o = buf(1.6); let t = 0.01; for (let i = 0; i < 52; i++) { const u = i / 51; strike(o, r, 'card', t, 0.45 + 0.4 * r() + 0.15 * u, 0.0005); t += (0.015 - 0.0075 * hump(u)) * jitter(r, 0.45); }
    const b = t + pick(r, 0.12, 0.2); for (let i = 0, x = b; i < 52; i++) { strike(o, r, 'card', x, 0.22 + 0.25 * hump(i / 51), 0.0008); x += 0.0058 * jitter(r, 0.5); }
    strike(o, r, 'card', b + 0.42, 0.5, 0.001); strike(o, r, 'cabinet', b + 0.43, 0.2, 0.002); return finish(o, { hpf: 250 });
  },
  card_flick(r) { const o = buf(0.24); strike(o, r, 'card', 0.002, 1, 0.0003); add(o, rub(r, 0.12, 1500, 9000, ahr(0.01, 0.02, 0.08), 50), 0.004, 0.45); strike(o, r, 'card', pick(r, 0.1, 0.14), 0.5, 0.0008); return finish(o, { hpf: 350 }); },
  /** Two dice in the hollow of two hands: hard clicks, damped by skin. */
  dice_shake(r) { const o = buf(0.75), k = kinds(r, 5, 'plastic', 0.008, 0.011); for (let t = 0.004; t < 0.55; t += pick(r, 0.03, 0.09)) { add(o, k[(r() * 5) | 0], t, 0.35 + 0.65 * r()); if (r() < 0.5) add(o, k[(r() * 5) | 0], t + pick(r, 0.006, 0.02), 0.4 * r()); strike(o, r, 'palm', t, 0.12, 0.003); } return finish(o, { hpf: 300 }); },
  /** Knobbed plastic brick: the studs squeeze in (friction 10-20 ms), then it sits. */
  brick_click(r) { const o = buf(0.14), d = pick(r, 0.008, 0.02); scrape(o, r, 0, d + 0.004, 2200, 9000, 0.45, 200); strike(o, r, 'abs', d, 1, 0.00025); strike(o, r, 'plastic', d + 0.001, 0.3, 0.0006); if (r() < 0.4) strike(o, r, 'abs', d + pick(r, 0.007, 0.016), 0.5, 0.0003); return finish(o, { hpf: 400, fadeOut: 0.01 }); },
  brick_off(r) { const o = buf(0.18); scrape(o, r, 0, 0.022, 1800, 8000, 0.5, 160); strike(o, r, 'abs', 0.02, 0.85, 0.0004); ring(o, [{ f: pick(r, 1500, 1900), t60: 0.012, a: 0.5 }], { at: 0.021, tau: 0.0004 }); return finish(o, { hpf: 350, fadeOut: 0.01 }); },
  brick_drop(r) { const o = buf(0.3), k = kinds(r, 3, 'plastic', 0.012, 0.02); add(o, k[0], 0.001, 1); strike(o, r, 'abs', 0.001, 0.6, 0.0002); let t = pick(r, 0.03, 0.05); for (let g = 0.4; g > 0.08; g *= 0.5) { add(o, k[(r() * 3) | 0], t, g); t += 0.03 * (0.4 + g) + 0.006 * r(); } return finish(o, { hpf: 250 }); },   // it lands on an edge and tips over: the tipping is one hit for physics, three for the ear
  // ------------------------------------------------------------------ coins, pills, buckles, glasses
  /** Quarter flicked by a thumbnail: rings freely, heard brighter and duller as it turns (25-35 turns per second). */
  coin_flip(r) { const o = buf(0.8), x = buf(0.75), w = pick(r, 24, 34); strike(x, r, 'coin', 0.002, 1, 0.00012); ring(x, [{ f: 6150 * jitter(r, 0.02), t60: 0.3, a: 0.25 }], { at: 0.002, tau: 0.0001 }); env(x, (t) => 0.45 + 0.55 * Math.abs(Math.cos(Math.PI * w * t))); add(o, x, 0); strike(o, r, 'abs', 0.001, 0.35, 0.0004); return finish(o, { hpf: 700 }); },
  /** A coin lands on a hard floor: one ring that the floor stops at once, and the table or floor under it. */
  coin_drop(r) { const o = buf(0.5); strike(o, r, 'coin', 0.001, 1, 0.00006); ring(o, [{ f: 5200 * jitter(r, 0.08), t60: 0.05, a: 0.5 }, { f: 7600 * jitter(r, 0.08), t60: 0.07, a: 0.5 }], { at: 0.001, tau: 0.00008 }); hit(o, r, 'wood', 0.12, 0.00014, 0.001, 0.35, 3); if (r() < 0.6) strike(o, r, 'coin', 0.001 + pick(r, 0.014, 0.03), 0.35, 0.00008); return finish(o, { hpf: 300 }); },
  /** The end of a spinning coin: it wobbles faster and faster (Euler's disc), then stops dead. */
  coin_settle(r) { const o = buf(1.1), T = pick(r, 0.6, 0.85); for (let t = 0.002; t < T;) { const left = T - t; strike(o, r, 'coin', t, 0.12 + 0.5 * (left / T) ** 0.6 * jitter(r, 0.2), 0.0001); t += 1 / (16 + 9 * (1 / Math.max(0.012, left)) ** 0.85); } return finish(o, { hpf: 500, fadeOut: 0.006 }); },
  /** Thirty tablets in a small polypropylene bottle. */
  pill_rattle(r) { const o = buf(0.75), k = kinds(r, 6, 'plastic', 0.007, 0.013); for (const [at, n] of [[0.004, 22], [pick(r, 0.2, 0.27), 26]]) rain(o, r, k, moments(r, n, 0.13, (u) => 1 - 0.8 * u).map((t) => at + t), () => 1, 0.15, 1.4); for (let i = 0; i < 6; i++) strike(o, r, 'plastic', 0.01 + r() * 0.42, 0.25 * r(), 0.0006); return finish(o, { hpf: 350 }); },
  /** Dry cereal, rice or crackers in their carton: hundreds of light things against the board. */
  cereal_rattle(r) { const o = buf(0.8), k = kinds(r, 5, 'cardboard', 0.02, 0.035, 0.0005); rain(o, r, k, moments(r, 70, 0.4, (u) => Math.exp(-3 * u)).map((t) => t + 0.003), () => 0.7, 0.1, 1.6); crackle(o, r, { at: 0.003, dur: 0.42, n: 200, lo: 1200, hi: 9000, t60: 0.004, alpha: 1.7, g: 0.7, shape: (u) => Math.exp(-3 * u) }); return finish(o, { hpf: 200 }); },
  buckle(r) { const o = buf(0.25); scrape(o, r, 0, 0.05, 1500, 8000, 0.25, 120); strike(o, r, 'abs', 0.05, 0.9, 0.0003); strike(o, r, 'plastic', 0.052, 0.7, 0.0007); strike(o, r, 'abs', 0.052 + pick(r, 0.004, 0.012), 0.6, 0.0003); return finish(o, { hpf: 250 }); },
  glasses_fold(r) { const o = buf(0.5), g = pick(r, 0.2, 0.32); for (const [t, a] of [[0.002, 0.8], [g, 1]]) { scrape(o, r, t, 0.05, 1200, 6000, 0.12, 100); strike(o, r, 'abs', t + 0.05, a, 0.0006); strike(o, r, 'card', t + 0.052, 0.3 * a, 0.001); } return finish(o, { hpf: 250 }); },
  headband(r) { const o = buf(0.5); creak(o, r, 0.01, pick(r, 0.12, 0.2), pick(r, 420, 560), 0.35); add(o, rub(r, 0.3, 500, 4500, ahr(0.08, 0.06, 0.15), 30), 0.03, 0.4); strike(o, r, 'plastic', 0.24, 0.25, 0.0012); return finish(o, { hpf: 200, fadeIn: 0.003 }); },
  // ------------------------------------------------------------------ bottles, jars, sprays
  /** Screw cap: ridges of the thread and of the finger, 6-9 ticks. */
  cap_turn(r) { const d = pick(r, 0.22, 0.34), o = buf(d + 0.12), k = 6 + ((r() * 4) | 0); add(o, rub(r, d, 900, 6500, ahr(d * 0.25, d * 0.3, d * 0.4), 60, 0.6), 0.002, 0.5); for (let i = 0; i < k; i++) strike(o, r, 'abs', 0.01 + ((i + 0.4 * r()) * d) / k, 0.25 + 0.4 * r(), 0.0005); return finish(o, { hpf: 250, fadeIn: 0.002 }); },
  /** Lid of a jam jar: the thread, then the safety button snaps up as the air gets in. */
  jar_open(r) { const o = buf(0.55), t = pick(r, 0.12, 0.18); scrape(o, r, 0.002, t, 900, 7000, 0.5, 80); ring(o, [[1320, 0.03, 1], [2480, 0.022, 0.7], [4100, 0.015, 0.4], [6900, 0.01, 0.25]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.05), t60, a })), { at: t, tau: 0.0003 }); add(o, burst(r, { lo: 900, hi: 6000, a: 0.002, t60: 0.05, g: 0.35 }), t); scrape(o, r, t + 0.06, 0.2, 900, 6000, 0.35, 70); return finish(o, { hpf: 200 }); },
  /** Trigger sprayer: piston, 0.15 s of mist, spring back with a gulp of air. */
  spray_bottle(r) { const o = buf(0.62), d = pick(r, 0.12, 0.17); strike(o, r, 'plastic', 0.002, 0.35, 0.0009); add(o, env(band(white(Math.round(d * SR), r), 1800, 15000), (t) => Math.min(1, t / 0.012) * (1 - 0.5 * t / d) * Math.min(1, (d - t) / 0.03)), 0.02, 0.9); strike(o, r, 'plastic', d + 0.03, 0.3, 0.001); add(o, env(band(white(Math.round(0.12 * SR), r), 500, 3500), ahr(0.03, 0.03, 0.05)), d + 0.09, 0.22); bubble(o, r, d + 0.12, 0.0032, 0.12); strike(o, r, 'plastic', d + 0.24, 0.35, 0.0009); return finish(o, { hpf: 200 }); },
  /** Wheel over the flint, then the small gas flame puffs. */
  lighter_flint(r) { const o = buf(0.4), d = pick(r, 0.028, 0.045); slips(o, r, { at: 0.002, dur: d, rate: () => 900, f: [2900, 5600, 9100], t60: 0.003, g: 0.8, loose: 0.4, lo: 2500, hi: 14000, noise: 0.8 }); strike(o, r, 'abs', d + 0.004, 0.5, 0.0004); add(o, env(sweep(pink(Math.round(0.28 * SR), r), 'lp', (t) => 500 + 2200 * Math.exp(-t * 14), 0.7), ad(0.02, 0.2)), d + 0.01, 0.7); return finish(o, { hpf: 120 }); },
  // ------------------------------------------------------------------ umbrella
  /** Runner up the shaft, ribs, then the cloth is suddenly tight, and the catch. */
  umbrella_open(r) { const o = buf(0.95), t = pick(r, 0.16, 0.22); scrape(o, r, 0.002, t, 900, 6500, 0.5, 60); add(o, env(sweep(pink(Math.round(0.3 * SR), r), 'lp', (x) => 200 + 2600 * Math.exp(-x * 16), 0.9), ad(0.012, 0.22)), t, 1.6); ring(o, [{ f: 96, t60: 0.1, a: 1 }, { f: 171, t60: 0.07, a: 0.6 }], { at: t + 0.004, tau: 0.004, g: 0.8 }); for (let i = 0; i < 8; i++) strike(o, r, 'pin', t + r() * 0.02, 0.2 + 0.25 * r(), 0.0004); strike(o, r, 'steel', t + 0.03, 0.4, 0.0005); add(o, rub(r, 0.35, 700, 6000, ad(0.01, 0.3), 40), t + 0.02, 0.3); return finish(o, { hpf: 60 }); },
  umbrella_close(r) { const o = buf(0.9); strike(o, r, 'abs', 0.002, 0.6, 0.0004); scrape(o, r, 0.02, 0.3, 900, 6000, 0.45, 50); add(o, rub(r, 0.5, 500, 5500, ahr(0.12, 0.1, 0.28), 34), 0.04, 0.9); for (let i = 0; i < 6; i++) strike(o, r, 'pin', 0.08 + r() * 0.3, 0.2 * r(), 0.0005); strike(o, r, 'steel', 0.36, 0.45, 0.0006); return finish(o, { hpf: 120 }); },
  // ------------------------------------------------------------------ phone, batteries, bulbs
  /** Linear motor at 175 Hz, twice 0.28 s. The phone lies on wood: it lifts off for a moment in every period and knocks back. */
  phone_buzz(r) {
    const o = buf(0.86), f = pick(r, 170, 180); for (const at of [0.01, 0.41]) { const n = Math.round(0.3 * SR), x = new Float32Array(n), e = (t) => Math.min(1, t / 0.035) * Math.min(1, Math.max(0, (0.3 - t) / 0.05)); for (let i = 0; i < n; i++) { const t = i / SR, w = 6.28319 * f * t; x[i] = e(t) * (Math.sin(w) + 0.35 * Math.sin(2 * w + 1) + 0.18 * Math.sin(3 * w + 2)); } add(o, x, at, 0.5); for (let k = 0; k < 0.3 * f; k++) { const t = k / f; add(o, burst(r, { lo: 500, hi: 5500, a: 0.0004, t60: 0.004, g: 0.42 * e(t) * (0.4 + 0.6 * r()) }), at + t + 0.0004 * r()); } } return finish(o, { hpf: 90, fadeIn: 0.004 });
  },
  battery_door(r) { const o = buf(0.3), t = pick(r, 0.05, 0.08); scrape(o, r, 0.001, t, 900, 6000, 0.45, 100); strike(o, r, 'abs', t, 0.9, 0.0004); strike(o, r, 'plastic', t + 0.002, 0.8, 0.0008); strike(o, r, 'plastic', t + pick(r, 0.05, 0.09), 0.25, 0.001); return finish(o, { hpf: 220 }); },
  battery_in(r) { const o = buf(0.35); scrape(o, r, 0.001, 0.06, 1400, 7000, 0.3, 90); strike(o, r, 'spring', 0.05, 0.35, 0.0005); strike(o, r, 'steel', 0.085, 0.55, 0.0005); strike(o, r, 'plastic', 0.087, 0.7, 0.0008); return finish(o, { hpf: 220 }); },
  /** Aluminium thread in a brass shell: dry, slightly singing. */
  bulb_turn(r) { const d = pick(r, 0.24, 0.36), o = buf(d + 0.1); add(o, rub(r, d, 1300, 7500, ahr(d * 0.3, d * 0.2, d * 0.45), 24, 0.75), 0.002, 0.7); const x = band(white(Math.round(d * SR), r), 2300, 2900); add(o, env(x, ahr(d * 0.35, d * 0.1, d * 0.5)), 0.002, 0.8); for (let i = 0; i < 3; i++) strike(o, r, 'pin', 0.02 + r() * d * 0.8, 0.2 + 0.2 * r(), 0.0005); return finish(o, { hpf: 350, fadeIn: 0.003 }); },
  // ------------------------------------------------------------------ tools
  /** Half a turn of a wood screw: the thread presses the fibres, short low creak, the bit rattles in the slot. */
  screw_turn(r) { const d = pick(r, 0.22, 0.34), o = buf(d + 0.16); creak(o, r, 0.004, d, pick(r, 95, 150), 0.7); add(o, rub(r, d, 350, 3500, ahr(d * 0.3, d * 0.25, d * 0.4), 30, 0.8), 0.002, 0.5); strike(o, r, 'pin', 0.003, 0.35, 0.0004); strike(o, r, 'pin', d + 0.03, 0.25, 0.0005); return finish(o, { hpf: 130, fadeIn: 0.002 }); },
  /** Hammer on a nail in a stud: steel ring that the wood damps, the stud and the wall behind it. */
  hammer_nail(r) { const o = buf(0.5); strike(o, r, 'nail', 0.001, 1, 0.00015); hit(o, r, 'wood', 0.28, 0.0005, 0.001, 0.9, 5); strike(o, r, 'steel', 0.001, 0.4, 0.0003); strike(o, r, 'frame', 0.002, 0.7, 0.001); if (r() < 0.35) strike(o, r, 'nail', pick(r, 0.045, 0.08), 0.2, 0.0003); return finish(o); },
  /** Steel tape out of its case: paint on felt, and the curved blade ticks. */
  measure_pull(r) { const d = pick(r, 0.4, 0.55), o = buf(d + 0.1); add(o, rub(r, d, 1700, 9500, ahr(d * 0.2, d * 0.4, d * 0.35), 22, 0.45), 0.002, 0.8); slips(o, r, { at: 0.01, dur: d - 0.02, rate: (u) => 25 + 45 * hump(u), f: [2300, 4700, 7900], t60: 0.012, g: 0.22, loose: 0.6, noise: 0.3 }); return finish(o, { hpf: 400, fadeIn: 0.004 }); },
  /** It runs back in, faster and higher, and the hook hits the case. */
  measure_snap(r) { const d = pick(r, 0.28, 0.42), o = buf(d + 0.3); add(o, env(sweep(white(Math.round(d * SR), r), 'bp', (t) => 2200 + 4200 * (t / d) ** 1.4, 0.7), (t) => 0.3 + 0.7 * (t / d)), 0.002, 1); slips(o, r, { at: 0.004, dur: d - 0.01, rate: (u) => 60 + 240 * u * u, f: [2300, 4700, 7900], t60: 0.008, g: 0.35, loose: 0.3, noise: 0.4 }); strike(o, r, 'tape', d, 1.3, 0.0002); strike(o, r, 'shell', d + 0.001, 1, 0.0008); strike(o, r, 'tape', d + pick(r, 0.02, 0.035), 0.4, 0.0003); return finish(o, { hpf: 250, fadeIn: 0.003 }); },
  measure_lock(r) { const o = buf(0.2); strike(o, r, 'abs', 0.002, 0.7, 0.0005); strike(o, r, 'plastic', 0.004, 0.9, 0.0007); strike(o, r, 'tape', 0.008, 0.25, 0.0005); return finish(o, { hpf: 250 }); },
  // ------------------------------------------------------------------ bags, cartons, books, shoes: how loose things land
  /** One sheet, a letter or a photo on the floor. */
  paper_drop(r) { const o = buf(0.3); strike(o, r, 'card', 0.002, 0.5, 0.0012); add(o, rub(r, 0.16, 700, 7000, ad(0.004, 0.13), 60), 0.001, 0.8); crackle(o, r, { at: 0.002, dur: 0.12, n: 9, lo: 900, hi: 8000, t60: 0.005, g: 0.5 }); return finish(o, { hpf: 200, fadeIn: 0.001 }); },
  /** A book of 0.4 kg flat on the boards: slap of the cover, body of the block, the pages breathe out. */
  book_drop(r) { const o = buf(0.5); strike(o, r, 'board', 0.001, 1, 0.0011); hit(o, r, 'wood', 0.3, 0.0018, 0.001, 0.8, 7); strike(o, r, 'thud', 0.002, 0.4, 0.004); add(o, env(band(white(Math.round(0.12 * SR), r), 300, 3500), ad(0.003, 0.08)), 0.001, 0.35); if (r() < 0.6) strike(o, r, 'board', pick(r, 0.045, 0.09), 0.3, 0.0016); return finish(o); },
  /** Empty or half full carton. */
  box_drop(r) { const o = buf(0.45); strike(o, r, 'board', 0.001, 1, 0.0014); hit(o, r, 'cardboard', 0.16, 0.0018, 0.001, 0.8, 2); ring(o, [{ f: pick(r, 150, 210), t60: 0.05, a: 0.9 }], { at: 0.001, tau: 0.002 }); add(o, rub(r, 0.12, 500, 4500, ad(0.006, 0.09), 60), 0.004, 0.35); strike(o, r, 'board', pick(r, 0.05, 0.09), 0.35, 0.0018); return finish(o); },
  /** Dent in a carton: the board buckles with a dull tock and a few creases. */
  box_dent(r) { const o = buf(0.4); ring(o, [[210, 0.04, 1], [430, 0.03, 0.7], [860, 0.02, 0.4]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.12), t60, a })), { at: 0.004, tau: 0.0012 }); crackle(o, r, { at: 0.001, dur: 0.16, n: 34, lo: 500, hi: 5000, t60: 0.008, alpha: 1.5, g: 0.9, shape: (u) => 1 - 0.7 * u }); return finish(o); },
  /** Crisps bag, metallised film: sharp loud snaps, many. */
  bag_rustle(r) { const o = buf(0.85), d = pick(r, 0.35, 0.55); crackle(o, r, { at: 0.004, dur: d, n: Math.round(520 * d), lo: 1600, hi: 14000, t60: 0.0035, alpha: 1.45, g: 1, shape: (u) => 0.25 + 0.75 * hump(u) }); return finish(o, { hpf: 500, fadeIn: 0.001 }); },
  bag_drop(r) { const o = buf(0.5); crackle(o, r, { at: 0.001, dur: 0.22, n: 120, lo: 1400, hi: 13000, t60: 0.004, alpha: 1.45, g: 1, shape: (u) => Math.exp(-4 * u) }); add(o, env(band(white(Math.round(0.08 * SR), r), 200, 1800), ad(0.003, 0.06)), 0.001, 0.4); return finish(o, { hpf: 180 }); },
  /** Air in a closed bag, then the seam gives: 0.5 ms front, the hollow bag rings low. */
  bag_pop(r) { const o = buf(0.7); ring(o, [{ f: pick(r, 260, 340), t60: 0.03, a: 1 }, { f: pick(r, 620, 800), t60: 0.02, a: 0.5 }], { at: 0.001, tau: 0.0006 }); add(o, burst(r, { lo: 350, hi: 12000, a: 0.0002, t60: 0.02, g: 1.6 }), 0.001); crackle(o, r, { at: 0.01, dur: 0.4, n: 150, lo: 1500, hi: 13000, t60: 0.004, g: 0.35, shape: (u) => Math.exp(-3 * u) }); return finish(o); },
  /** Dry crisps break: many small brittle snaps, lower than the bag. */
  crisps_crunch(r) { const o = buf(0.4), d = pick(r, 0.12, 0.22); crackle(o, r, { at: 0.002, dur: d, n: 70, lo: 900, hi: 7500, t60: 0.007, alpha: 1.35, g: 1, shape: (u) => 1 - 0.6 * u }); return finish(o, { hpf: 250 }); },
  /** Thin polyethylene shopping bag: softer, higher, dense. */
  plastic_bag(r) { const o = buf(0.8), d = pick(r, 0.32, 0.5); crackle(o, r, { at: 0.004, dur: d, n: Math.round(620 * d), lo: 2300, hi: 15000, t60: 0.0028, alpha: 1.8, g: 0.9, shape: (u) => 0.2 + 0.8 * hump(u) }); add(o, rub(r, d, 1800, 12000, ahr(d * 0.3, d * 0.2, d * 0.5), 40, 0.9), 0.004, 0.25); return finish(o, { hpf: 700, fadeIn: 0.002 }); },
  /** Kraft paper bag. */
  paper_bag(r) { const o = buf(0.8), d = pick(r, 0.28, 0.45); crackle(o, r, { at: 0.004, dur: d, n: Math.round(360 * d), lo: 550, hi: 8000, t60: 0.0075, alpha: 1.5, g: 1, shape: hump }); ring(o, [{ f: pick(r, 240, 330), t60: 0.03, a: 0.25 }], { at: 0.02, tau: 0.002 }); return finish(o, { hpf: 160, fadeIn: 0.002 }); },
  /** Knives, forks and spoons, two or three at once. */
  cutlery_drop(r) { const o = buf(1.1), k = 1 + ((r() * 2) | 0); for (let i = 0; i <= k; i++) { const s = pick(r, 0.085, 0.105), seed = 1 + ((r() * 20) | 0); let t = 0.001 + i * pick(r, 0.012, 0.05); for (let g = 1 - 0.25 * i; g > 0.12; g *= 0.45) { hit(o, r, 'metal', s, 0.00014, t, g, seed); t += 0.07 * g + 0.012 * r(); } } return finish(o, { hpf: 250 }); },
  /** Rubber sole and a soft upper on the boards. */
  shoe_drop(r) { const o = buf(0.4); hit(o, r, 'rubber', 0.1, 0.0018, 0.001, 1, 3); hit(o, r, 'wood', 0.25, 0.0018, 0.001, 0.8, 8); add(o, env(band(white(Math.round(0.07 * SR), r), 300, 3500), ad(0.002, 0.05)), 0.001, 0.3); if (r() < 0.7) hit(o, r, 'rubber', 0.1, 0.0018, pick(r, 0.06, 0.11), 0.4, 5); return finish(o); },
  /** Shot, sand, rice in a cloth bag. */
  beans_drop(r) { const o = buf(0.4); add(o, env(band(white(Math.round(0.2 * SR), r), 300, 5000), ad(0.002, 0.11)), 0.001, 0.9); strike(o, r, 'thud', 0.002, 0.6, 0.005); crackle(o, r, { at: 0.004, dur: 0.16, n: 90, lo: 1200, hi: 7000, t60: 0.004, g: 0.35, shape: (u) => Math.exp(-4 * u) }); return finish(o); },
  /** Empty drink can: thin aluminium, it rings and knocks hollow. */
  can_drop(r) { const o = buf(0.6); let t = 0.001; const s = 1 + ((r() * 9) | 0); for (let g = 1; g > 0.15; g *= 0.5) { hit(o, r, 'metal_thin', 0.055, 0.0005, t, g, s); t += 0.06 * g + 0.02 * r(); } return finish(o); },
  /** The wall of a can gives way and stays in: a click with a hollow ring. */
  can_dent(r) { const o = buf(0.4); ring(o, [[780, 0.03, 0.8], [1460, 0.028, 1], [2650, 0.02, 0.7], [4300, 0.014, 0.5]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.12), t60, a })), { at: 0.002, tau: 0.0003 }); add(o, burst(r, { lo: 1200, hi: 10000, a: 0.0002, t60: 0.01, g: 0.7 }), 0.002); for (let i = 0; i < 3; i++) strike(o, r, 'snap', 0.012 + r() * 0.09, 0.4 * r(), 0.0003); return finish(o, { hpf: 250 }); },
  // ------------------------------------------------------------------ things that break and are not glass
  /** Half-inch gypsum board gives way: dull knock, chalky crunch, crumbs fall inside the wall. */
  drywall_crunch(r) { const o = buf(1); hit(o, r, 'cardboard', 0.35, 0.0018, 0.001, 1, 4); strike(o, r, 'thud', 0.001, 0.45, 0.003); crackle(o, r, { at: 0.002, dur: 0.11, n: 60, lo: 500, hi: 5500, t60: 0.009, alpha: 1.35, g: 1.5, shape: (u) => 1 - 0.7 * u }); crackle(o, r, { at: 0.12, dur: 0.65, n: 80, lo: 1200, hi: 8000, t60: 0.004, alpha: 1.8, g: 0.3, shape: (u) => Math.exp(-2.5 * u) }); return finish(o); },
  /** Plaster or tile dust and crumbs trickle down. */
  crumbs_fall(r) { const o = buf(1); crackle(o, r, { at: 0.01, dur: 0.8, n: 130, lo: 1300, hi: 9000, t60: 0.0045, alpha: 1.8, g: 1, shape: (u) => Math.exp(-2.6 * u) * Math.min(1, u * 14 + 0.1) }); return finish(o, { hpf: 400 }); },
  /** Wall tile on mortar: a sharp click without ringing, one or two splinters. */
  tile_crack(r) { const o = buf(0.6); hit(o, r, 'stone', 0.15, 0.00014, 0.001, 1, 2); add(o, burst(r, { lo: 1400, hi: 13000, a: 0.0001, t60: 0.012, g: 1.1 }), 0.001); crackle(o, r, { at: 0.003, dur: 0.05, n: 16, lo: 2000, hi: 12000, t60: 0.004, g: 0.8 }); const k = kinds(r, 3, 'ceramic', 0.008, 0.014); for (let i = 0; i < 4; i++) add(o, k[i % 3], 0.12 + r() * 0.3, 0.22 * r()); return finish(o); },
  /** Fibres of a board or a chair leg go one after the other, then all. */
  wood_snap(r) { const o = buf(0.7), t = pick(r, 0.05, 0.12); crackle(o, r, { at: 0.002, dur: t, n: 14, lo: 700, hi: 6000, t60: 0.008, alpha: 1.3, g: 0.6, shape: (u) => 0.2 + 0.8 * u }); hit(o, r, 'wood', 0.13, 0.00014, t, 1, 1 + ((r() * 9) | 0)); add(o, burst(r, { lo: 500, hi: 9000, a: 0.0002, t60: 0.02, g: 1.3 }), t); crackle(o, r, { at: t, dur: 0.16, n: 26, lo: 700, hi: 7000, t60: 0.007, g: 0.7, shape: (u) => Math.exp(-4 * u) }); return finish(o); },
  /** A seam or a shirt tears: threads, slower and lower than paper. */
  cloth_rip(r) { const d = pick(r, 0.28, 0.45), o = buf(d + 0.15); slips(o, r, { at: 0.004, dur: d, rate: (u) => 260 + 420 * hump(u), f: [700, 1700, 3400], t60: 0.004, g: 0.8, loose: 0.6, lo: 800, hi: 8500, noise: 1.2, shape: (u) => 0.4 + 0.6 * hump(u) }); add(o, rub(r, d, 500, 5000, ahr(d * 0.3, d * 0.3, d * 0.4), 40), 0.004, 0.25); return finish(o, { hpf: 220, fadeIn: 0.002 }); },
  /** Glue and thread of a spine. */
  spine_crack(r) { const o = buf(0.3); crackle(o, r, { at: 0.002, dur: 0.09, n: 20, lo: 600, hi: 6000, t60: 0.007, alpha: 1.3, g: 1, shape: (u) => 1 - 0.7 * u }); strike(o, r, 'board', 0.004, 0.5, 0.0012); return finish(o); },
  /** Ripe tomato, soft fruit: wet and short. */
  fruit_squash(r) { const o = buf(0.5); add(o, env(sweep(white(Math.round(0.16 * SR), r), 'bp', (t) => 1500 - 5500 * t, 0.8), ad(0.004, 0.11)), 0.002, 1); strike(o, r, 'thud', 0.002, 0.7, 0.005); for (let i = 0; i < 12; i++) bubble(o, r, 0.01 + r() ** 2 * 0.22, pick(r, 0.0015, 0.005), 0.35 * r(), 0.15); return finish(o); },
  // ------------------------------------------------------------------ the little things of the desk drawer
  /** A rubber band is pulled between two fingers: latex sticks on the skin and lets go, higher the tighter it is (the caller raises the rate). */
  band_stretch(r) { const d = pick(r, 0.09, 0.14), o = buf(d + 0.08), f = pick(r, 0.9, 1.15); slips(o, r, { at: 0.003, dur: d, rate: (u) => 150 + 150 * u, f: [620 * f, 1380 * f, 2700 * f], t60: 0.0045, g: 0.7, loose: 0.5, lo: 700, hi: 5000, noise: 0.5, shape: hump }); add(o, rub(r, d, 500, 4200, ahr(d * 0.3, d * 0.2, d * 0.5), 40), 0.003, 0.35); return finish(o, { hpf: 250, fadeIn: 0.003 }); },
  /** It lets go: the ends meet with a slap, the strip twangs for a tenth of a second and drops as the pull is gone, then it flutters away. */
  band_snap(r) {
    const o = buf(0.42), f0 = pick(r, 300, 430), n = Math.round(0.14 * SR), s = Math.round(0.0035 * SR); let p = 0; add(o, burst(r, { lo: 700, hi: 9500, a: 0.00012, t60: 0.009, g: 1.2 }), 0.002); strike(o, r, 'palm', 0.0025, 0.55, 0.0004);
    for (let i = 0; i < n; i++) { const t = i / SR; p += (6.28319 * f0 * (0.72 + 0.28 * Math.exp(-t * 26))) / SR; o[s + i] += 0.42 * Math.exp(-t * 34) * Math.min(1, t / 0.0006) * (Math.sin(p) + 0.55 * Math.sin(2.02 * p) + 0.3 * Math.sin(3.05 * p)); }
    const w = pick(r, 34, 48); add(o, env(band(white(Math.round(0.24 * SR), r), 300, 2600), (t) => Math.exp(-t * 12) * (0.5 + 0.5 * Math.sin(6.283 * w * t)) ** 3), 0.03, 0.14); return finish(o, { hpf: 160 });
  },
  /** Steel point into cork: a tick on the paper, 6 mm of grains that give way, the plastic head arrives. */
  pin_in(r) { const o = buf(0.24), d = pick(r, 0.045, 0.08); strike(o, r, 'pin', 0.002, 0.22, 0.0003); crackle(o, r, { at: 0.004, dur: d, n: 34, lo: 450, hi: 3800, t60: 0.005, alpha: 1.5, g: 0.8, shape: (u) => 0.4 + 0.6 * u }); strike(o, r, 'palm', d + 0.006, 0.8, 0.0014); strike(o, r, 'abs', d + 0.006, 0.18, 0.0007); return finish(o, { hpf: 180 }); },
  /** Clip of steel wire or spring sheet: it opens over the edge, scrapes 10 mm of paper and closes. */
  clip_on(r) { const o = buf(0.26), d = pick(r, 0.05, 0.085); strike(o, r, 'pin', 0.002, 0.3, 0.0005); add(o, rub(r, d, 1600, 9000, ahr(d * 0.3, d * 0.4, d * 0.3), 90), 0.004, 0.35); strike(o, r, 'snap', d + 0.006, 0.9, 0.00025); strike(o, r, 'card', d + 0.0065, 0.7, 0.0004); strike(o, r, 'spring', d + 0.007, 0.09, 0.0004); if (r() < 0.5) strike(o, r, 'pin', d + 0.02 + 0.02 * r(), 0.2, 0.0004); return finish(o, { hpf: 350 }); },
  /** Half a turn in a small sharpener: the blade peels cedar, the lead grates in between, the shaving curls off. */
  pencil_sharpen(r) { const d = pick(r, 0.2, 0.3), o = buf(d + 0.14); add(o, rub(r, d, 900, 6800, ahr(d * 0.25, d * 0.4, d * 0.35), 55, 0.85), 0.003, 0.8); slips(o, r, { at: 0.01, dur: d - 0.02, rate: () => 230, f: [760, 1750, 3600], t60: 0.004, g: 0.35, loose: 0.7, lo: 1200, hi: 7000, shape: hump }); crackle(o, r, { at: 0.01, dur: d, n: 70, lo: 1300, hi: 9000, t60: 0.003, alpha: 1.6, g: 0.7, shape: hump }); if (r() < 0.6) strike(o, r, 'abs', d + 0.03, 0.12, 0.0008); return finish(o, { hpf: 260, fadeIn: 0.004 }); },
  /** Bubble wrap, 10 mm: the film bursts within a tenth of a millisecond, a fifth of a millilitre of air leaves through a hole of 3 mm (Helmholtz, a good 5 kHz with a soft wall), the finger lands. */
  bubble_pop(r) { const o = buf(0.16), f = pick(r, 0.8, 1.2); add(o, burst(r, { lo: 900, hi: 14000, a: 0.00006, t60: 0.0035, g: 1.1 }), 0.002); ring(o, [{ f: 2050 * f, t60: 0.007, a: 0.8 }, { f: 5100 * f, t60: 0.004, a: 1 }], { at: 0.002, tau: 0.00008 }); strike(o, r, 'palm', 0.004, 0.28, 0.001); crackle(o, r, { at: 0.006, dur: 0.07, n: 8, lo: 1500, hi: 8000, t60: 0.004, g: 0.3, shape: (u) => 1 - 0.8 * u }); return finish(o, { hpf: 250 }); },
  /** Spring motor of a toy car: a few teeth of nylon gears pass the pawl, the body of the car is the box they sit in. */
  wind_up(r) { const n = 4 + ((r() * 3) | 0), gap = pick(r, 0.009, 0.013), o = buf(n * gap + 0.09); for (let i = 0; i < n; i++) { const t = 0.002 + i * gap * jitter(r, 0.06); strike(o, r, 'abs', t, 0.55 + 0.3 * r(), 0.0004); strike(o, r, 'plastic', t + 0.0008, 0.4, 0.0009); } return finish(o, { hpf: 300 }); },
  /** Slider of a utility knife: the leaf spring drops from notch to notch, the blade slides in its channel, the last notch holds. */
  blade_slide(r) { const n = 4 + ((r() * 2) | 0), d = pick(r, 0.09, 0.13), o = buf(d + 0.13); scrape(o, r, 0.002, d, 3200, 13000, 0.16, 90); for (let i = 0; i < n; i++) { const t = 0.003 + (d * i) / n + 0.004 * r(); strike(o, r, 'snap', t, 0.32 + 0.15 * r(), 0.0003); strike(o, r, 'abs', t, 0.25, 0.0005); } strike(o, r, 'snap', d, 0.9, 0.00025); strike(o, r, 'plastic', d + 0.001, 0.7, 0.0006); return finish(o, { hpf: 350 }); },
  // what is loose in a box that is shaken: one jerk each, use_rattle.js strings them together
  /** Rice, beans, coffee, sugar: hundreds of grains run into the wall within a tenth of a second, a hiss with a front. */
  grain_rattle(r) { const o = buf(0.42), k = kinds(r, 5, 'food_hard', 0.004, 0.008); crackle(o, r, { at: 0.003, dur: 0.2, n: 380, lo: 1700, hi: 11000, t60: 0.0028, alpha: 1.9, g: 0.9, shape: (u) => Math.min(1, u * 9 + 0.15) * Math.exp(-3.4 * u) }); rain(o, r, k, moments(r, 60, 0.16, (u) => Math.exp(-3 * u)).map((t) => t + 0.003), () => 0.5, 0.1, 1.7); strike(o, r, 'card', 0.012, 0.3, 0.003); return finish(o, { hpf: 220 }); },
  /** Screws, nails, staples, coins in a small plastic box. */
  screws_rattle(r) { const o = buf(0.5), k = kinds(r, 6, 'metal', 0.012, 0.028, 0.00007), T = moments(r, 22, 0.19, (u) => Math.min(1, u * 8 + 0.2) * Math.exp(-2.6 * u)).map((t) => t + 0.003); rain(o, r, k, T, () => 0.55, 0.12, 1.5); for (const t of T) if (r() < 0.5) strike(o, r, 'plastic', t, 0.5 * r(), 0.0005); return finish(o, { hpf: 320 }); },
  /** Puzzle pieces, wooden blocks, dominoes in their carton: few, dull, and the lid answers. */
  wood_rattle(r) { const o = buf(0.5), k = kinds(r, 5, 'wood', 0.018, 0.034, 0.0002), T = moments(r, 13, 0.2, (u) => Math.min(1, u * 8 + 0.2) * Math.exp(-2.2 * u)).map((t) => t + 0.003); rain(o, r, k, T, () => 0.9, 0.18, 1.3); for (const t of T) if (r() < 0.45) strike(o, r, 'board', t, 0.4 * r(), 0.0012); return finish(o, { hpf: 110 }); },
  /** Seeds in a paper packet, mints in a tin no longer than a finger. */
  seeds_rattle(r) { const o = buf(0.3), k = kinds(r, 5, 'food_hard', 0.003, 0.006, 0.0001); rain(o, r, k, moments(r, 34, 0.13, (u) => Math.min(1, u * 8 + 0.2) * Math.exp(-2.6 * u)).map((t) => t + 0.003), () => 0.9, 0.12, 1.5); crackle(o, r, { at: 0.003, dur: 0.15, n: 40, lo: 1800, hi: 9500, t60: 0.003, alpha: 1.6, g: 0.45, shape: (u) => Math.exp(-2.5 * u) }); return finish(o, { hpf: 400 }); },
  // ------------------------------------------------------------------ dog toy
  /** Squeaker in a rubber toy: air through a small plastic reed. The pitch follows the pressure: up quickly, and down as the hand stays closed. */
  squeak_toy(r) {
    const d = pick(r, 0.16, 0.3), n = Math.round(d * SR), x = new Float32Array(n), f1 = pick(r, 1150, 1450), wob = drift(r, 28, d + 0.1), nz = band(white(n, r), 1500, 9000); let p = 0;
    for (let i = 0; i < n; i++) { const t = i / SR, u = t / d, press = Math.min(1, t / 0.022) * (1 - 0.45 * u); p += (6.28319 * f1 * (0.62 + 0.62 * press + 0.05 * (wob(t) - 0.5))) / SR; const s = Math.sin(p); x[i] = (Math.tanh(2.6 * s + 0.6) - 0.45 + nz[i] * 0.22) * press ** 1.5 * Math.min(1, (d - t) / 0.02); }
    const o = buf(d + 0.35); add(o, band(x, 700, 11000), 0.004); add(o, env(band(white(Math.round(0.2 * SR), r), 900, 5000), ahr(0.05, 0.04, 0.1)), d + 0.05, 0.12); return finish(o, { hpf: 300, fadeIn: 0.002 });   // and the toy breathes in again
  },
};

