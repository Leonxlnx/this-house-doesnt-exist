// Ceiling fan with a pull chain (blender/assets/decor/ceiling_fan.py): speeds, sound and air of life_fan.js, plus the chain. {"behavior": "ceiling_fan", "speed": 0..3} on the root;
// parts: rotor (rotary, endless: a hand can stop it or push it while it is off), chain (press joint, pulled down 2 cm), beads (hangs in the chain and swings), hub (housing, hums).
// Each pull is the next step: low, medium, high, off. The switch sits in the housing, so what counts is the click at the end of the pull, however it was pulled. The wind of the blades moves the chain.
import base from './life_fan.js';
import { rng, say } from './life_common.js';
import { partsOf } from './kitchen_util.js';

const W0 = 7.6, LOSS = 0.55;                                 // a bead chain of 17 cm swings with 7.6 rad/s and comes to rest after some seconds
export default Object.assign(Object.create(base), {
  name: 'ceiling_fan',
  setup(node, hs, sys) {
    this.node ??= node; base.setup.call(this, node, hs, sys); const p = partsOf(sys, node); this.chain = p.get('chain') ?? null; this.beads = p.get('beads') ?? null; this.jc = null; this.s = [0, 0, 0, 0]; this.pull = 0; this.gust = 0; this.rand = rng(4711); this.byHand = 0;
  },
  /** The rotor belongs to whoever holds it: a hand slows it down, and it does not start against the hand. */
  update(dt) {
    if (this.chain && !this.jc) { this.jc = this.sys.joints?.of?.(this.chain) ?? null; if (this.jc) this.off.push(this.jc.on('press', () => this.next())); }
    const j = this.rotor ? this.sys.joints?.of?.(this.rotor) : null; if (j?.hand) { this.w = Math.max(0, this.w - 40 * dt); this.voice.set(0); } else base.update.call(this, dt);
    if (this.pull > 0 && (this.pull -= dt) <= 0) this.jc?.target?.(0);
    if (!this.beads) return; const s = this.s, k = this.w / this.top; if (k > 0.05 && (this.gust -= dt) <= 0) { this.gust = 0.25 + 0.5 * this.rand(); s[1] += (this.rand() - 0.5) * 0.9 * k; s[3] += (this.rand() - 0.5) * 0.9 * k; }
    for (const i of [0, 2]) { s[i + 1] += (-W0 * W0 * s[i] - LOSS * s[i + 1]) * dt; s[i] += s[i + 1] * dt; if (Math.abs(s[i]) + Math.abs(s[i + 1]) / W0 < 4e-4) s[i] = s[i + 1] = 0; }
    this.beads.rotation.set(s[0], 0, s[2]);
  },
  next() { say(this.sys, 'pull_chain', this.chain ?? this.node, 0.4); this.set((this.speed + 1) % 4); this.s[1] += 0.5 + 0.4 * this.rand(); this.s[3] += (this.rand() - 0.5) * 0.8; },
  interact(kind, ev) {
    if (kind !== 'use' || ev?.held || ev?.tool) return false; const p = ev?.part; if (p === 'chain' && this.jc) return false;                                 // the joint takes it: a press is a pull
    if (this.jc) { if (this.pull <= 0) { this.jc.target(this.jc.max); this.pull = 0.28; } return true; }
    this.next(); return true;
  },
});
