// Bench vise: {"behavior":"vise"} on the root, vise_handle (rotary) turns on vise_jaw (slide). One turn of the handle moves the jaw 6 mm. Whoever pushes the jaw by hand sees the handle spin.
import { parts, play } from './garage_util.js';

const PITCH = 0.006 / 360, SLACK = 0.006, SLOW = { speed: 0.12, force: 220 };                // metres per degree; so far the handle may run ahead; the jaw follows with the force of a screw
export default {
  name: 'vise',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.p = parts(sys, node); this.jaw = this.rod = null; this.off = []; this.turned = 0; this.click = 0; },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; },
  link() {
    if (this.jaw) return true; const j = this.sys.joints?.of?.(this.p.get('vise_jaw')), r = this.sys.joints?.of?.(this.p.get('vise_handle')); if (!j || !r) return false; this.jaw = j; this.rod = r; this.a = r.value; this.goal = this.x = j.value; return true;
  },
  update() {
    if (!this.link()) return; const { jaw, rod } = this, a = rod.value, x = jaw.value, da = a - this.a;
    if (Math.abs(da) > 0.05) {                                                 // the handle leads; when the jaw holds something the handle stops too
      let to = this.goal + da * PITCH, back = 0; const lo = Math.max(jaw.min, x - SLACK), hi = Math.min(jaw.max, x + SLACK); if (to < lo) { back = lo - to; to = lo; } else if (to > hi) { back = hi - to; to = hi; }
      if (back) rod.set(a + back / PITCH); this.a = rod.value; if (to !== this.goal) { this.goal = to; jaw.target(to, SLOW); } this.x = x; this.click += Math.abs(da); if (this.click > 170) { this.click = 0; play(this.sys, 'metal_tick', this.p.get('vise_handle'), 0.12, 0.8); }
    } else if (jaw.hand && Math.abs(x - this.x) > 0.0002) { rod.set(rod.value + (x - this.x) / PITCH > 8900 ? 0 : Math.max(-8900, rod.value + (x - this.x) / PITCH)); this.a = rod.value; this.goal = this.x = x; }          // the jaw leads
    else this.x = x;
  },
  prompt(ev) { const n = ev?.part; return n === 'vise_handle' ? 'Turn the vise' : n === 'vise_jaw' ? 'Slide the jaw' : null; },
};
