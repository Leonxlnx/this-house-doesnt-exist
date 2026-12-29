// Footsteps in soft-soled shoes: heel, the roll of the sole, ball of the foot, and what the floor adds (boards, joists, grit, pile, blades).
import { SR, rng, hash, ring, burst, band, white, env, ahr, add, finish, buf, pick, jitter, drift } from './core.js';

/** heel / toe: contact time and level. body: modes of the floor [Hz, t60, level]. grit: [low, high, level], brush: rubbing of the sole [low, high, level], grains per second */
export const FLOORS = {
  wood:     { tau: 0.0045, body: [[88, 0.1, 1], [142, 0.08, 0.7], [236, 0.055, 0.5], [390, 0.04, 0.28], [720, 0.025, 0.12]], grit: [700, 4500, 0.16], brush: [500, 5000, 0.07], creak: 0.12 },
  stone:    { tau: 0.0022, body: [[120, 0.045, 0.7], [310, 0.03, 0.4], [900, 0.018, 0.22], [2100, 0.012, 0.12]], grit: [1500, 9000, 0.34], brush: [1200, 9000, 0.1], creak: 0 },
  concrete: { tau: 0.0026, body: [[95, 0.05, 0.7], [240, 0.03, 0.35], [820, 0.016, 0.16]], grit: [1300, 9000, 0.42], brush: [1000, 9000, 0.2], creak: 0 },
  carpet:   { tau: 0.009, body: [[62, 0.09, 1], [105, 0.07, 0.6], [180, 0.045, 0.22]], grit: [250, 2200, 0.12], brush: [350, 4200, 0.13], creak: 0.05 },
  grass:    { tau: 0.012, body: [[58, 0.06, 0.6], [110, 0.04, 0.3]], grit: [900, 7000, 0.14], brush: [1300, 9500, 0.5], creak: 0 },
  gravel:   { tau: 0.004, body: [[90, 0.04, 0.4]], grit: [900, 9000, 0.7], brush: [900, 9000, 0.35], creak: 0, stones: 26 },
  // floors that are a mixture of the ones above (engine/body.js decides which one is under the shoe). Creaks belong to places, not to chance: engine/body.js plays board_creak and stair_creak there, so hardly any are left in the steps themselves
  tile:     { tau: 0.0019, body: [[135, 0.04, 0.6], [340, 0.03, 0.42], [980, 0.02, 0.3], [2350, 0.013, 0.2]], grit: [1700, 10000, 0.3], brush: [1400, 9500, 0.12], creak: 0 },          // ceramic on mortar: harder and brighter than the honed stone
  rug:      { tau: 0.0068, body: [[80, 0.1, 1], [132, 0.075, 0.6], [215, 0.045, 0.28], [380, 0.03, 0.08]], grit: [300, 2600, 0.12], brush: [350, 4200, 0.12], creak: 0.1 },              // 10 mm of wool on boards: the boards still answer, the click is gone
  deck:     { tau: 0.0038, body: [[74, 0.12, 1], [118, 0.11, 0.9], [205, 0.08, 0.6], [345, 0.05, 0.3], [640, 0.03, 0.14]], grit: [900, 6000, 0.24], brush: [700, 6500, 0.12], creak: 0.05 },   // open boards on joists over air
  stair:    { tau: 0.0042, body: [[104, 0.11, 1], [168, 0.09, 0.8], [282, 0.06, 0.55], [455, 0.04, 0.3], [820, 0.025, 0.13]], grit: [700, 4500, 0.15], brush: [500, 5000, 0.06], creak: 0.05 },   // a tread is a short stiff board over a hollow box
  soil:     { tau: 0.014, body: [[52, 0.06, 0.8], [92, 0.04, 0.4]], grit: [500, 5000, 0.16], brush: [600, 6500, 0.3], creak: 0, stones: 7 },
  metal:    { tau: 0.003, body: [[110, 0.2, 0.8], [205, 0.22, 0.7], [390, 0.18, 0.5], [760, 0.12, 0.3], [1500, 0.08, 0.15]], grit: [1500, 9000, 0.3], brush: [1200, 8000, 0.08], creak: 0 },
};
export const STEP_VARIANTS = 6;
export function step(floor, variant = 0) {
  const s = FLOORS[floor] ?? FLOORS.wood, r = rng(hash('step' + floor) + variant * 977), out = buf(0.75), toe = pick(r, 0.095, 0.14), k = jitter(r, 0.06);
  for (const [at, g, soft] of [[0.004, 1, 1], [toe, pick(r, 0.35, 0.6), 1.5]]) {
    ring(out, s.body.map(([f, t60, a]) => ({ f: f * k * jitter(r, 0.05), t60: t60 * jitter(r, 0.15), a: a * jitter(r, 0.25) })), { at, tau: s.tau * soft, g });
    add(out, burst(r, { lo: s.grit[0], hi: s.grit[1], a: s.tau * 0.4 * soft, t60: 0.022 + s.tau, g: s.grit[2] * g * 1.6 }), at);
  }
  const d = drift(r, 55, 1), n = Math.round((toe + 0.17) * SR); add(out, env(band(white(n, r), s.brush[0], s.brush[1]), (t) => ahr(0.05, toe, 0.11)(t) * (0.2 + d(t) ** 2 * 1.4)), 0.006, s.brush[2] * 1.6);
  for (let i = 0; i < (s.stones ?? 0); i++) add(out, burst(r, { lo: 1200 + 2000 * r(), hi: 9000, a: 0.0002, t60: 0.007, g: 0.6 * r() ** 2 }), 0.004 + r() ** 1.4 * 0.24);
  if (r() < s.creak * 2) { const f = pick(r, 260, 420); for (let t = 0.05; t < 0.05 + pick(r, 0.05, 0.12); t += pick(r, 0.006, 0.013)) ring(out, [{ f, t60: 0.012, a: 0.09 }, { f: f * 2.3, t60: 0.008, a: 0.05 }], { at: t, tau: 0.0008 }); }
  return finish(out, { hpf: 32, fadeIn: 0.001, trim: -60 });
}
