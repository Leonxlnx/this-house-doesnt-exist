// A slice of bread gets brown wherever it is hot: on a pan, under the broiler, on the grill (the toaster does it by itself, toaster.js). Too long and it smokes.
// Called by the heat service of the kitchen (kitchen_util.js): heated(temperature in C, seconds).
import { clamp } from './kitchen_util.js';
import { toast, toasted } from './appliance_util.js';

/** Bread browns from about 130 C on; at 190 C it is golden after some 20 s of the quick time of this house. */
const FROM = 130, GOLD = 190, SECONDS = 20;

export default {
  name: 'toastable',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.k = 0; this.wait = 0; this.smoke = null; },
  dispose() { this.smoke?.dispose?.(); this.smoke = null; },
  heated(T, dt) {
    if (T < FROM) { if (this.smoke) this.smoke.rate = 0; return; } this.k = clamp(Math.max(this.k, toasted(this.node)) + (0.5 * dt * (T - FROM)) / (GOLD - FROM) / SECONDS); if ((this.wait -= dt) <= 0) { this.wait = 0.25; toast(this.sys, this.node, this.k); }
    if (this.k > 0.86) { this.smoke ??= this.sys.fx?.smoke?.({ at: (o) => this.node.getWorldPosition(o), size: 0.05, rate: 0, height: 0.7 }) ?? null; if (this.smoke) this.smoke.rate = (this.k - 0.86) * 5; }
  },
};
