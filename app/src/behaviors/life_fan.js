// Ceiling fan with a pull chain, on low when somebody comes in. Stand-in for the behaviour `ceiling_fan` until that file exists.
// The turning part is hs.part "rotor", "blades" or "fan"; it turns about the vertical axis. A click anywhere on the fan is a pull on the chain:
// low, medium, high, off. hs: speed (0..3 at the start, default 1).
import { Voice, clamp, say, undo } from './life_common.js';
import { partsOf } from './kitchen_util.js';

const RPM = [0, 68, 118, 172];                               // a 1.3 m fan with a DC motor: low, medium, high
const TAU_UP = 2.6, TAU_DOWN = 7.5;                          // seconds: the motor pulls it up, only air and bearings slow it down
const SAY = ['Turn fan to low', 'Turn fan to medium', 'Turn fan to high', 'Turn off fan'];

export default {
  name: 'life_fan',
  setup(node, hs, sys) {
    this.sys = sys; const p = partsOf(sys, node); this.rotor = p.get('rotor') ?? p.get('blades') ?? p.get('fan') ?? null; this.speed = clamp(Math.round(hs.speed ?? 1), 0, 3); this.w = (RPM[this.speed] / 60) * Math.PI * 2;                   // it has been running for a while
    this.top = (RPM[3] / 60) * Math.PI * 2; this.voice = new Voice(sys, 'ceiling_fan', this.rotor ?? node); this.air = null; this.off = [];
  },
  dispose() { this.voice.stop(); this.air?.dispose?.(); this.air = null; undo(this.off); },
  set(speed) { this.speed = clamp(Math.round(speed), 0, 3); },
  update(dt) {
    const want = (RPM[this.speed] / 60) * Math.PI * 2; if (want === 0 && this.w === 0) return; this.w += (want - this.w) * (1 - Math.exp(-dt / (want > this.w ? TAU_UP : TAU_DOWN))); if (want === 0 && this.w < 0.05) this.w = 0;
    const j = this.rotor ? this.sys.joints?.of?.(this.rotor) : null; if (j?.set) j.set(j.value + (this.w * dt * 180) / Math.PI); else if (this.rotor) this.rotor.rotation.y = (this.rotor.rotation.y + this.w * dt) % (Math.PI * 2);
    const k = this.w / this.top; this.voice.set(k * k * 0.55 + (k > 0.02 ? 0.05 : 0), 0.72 + 0.4 * k);
    if (!this.air && this.w > 0) this.air = this.sys.fx?.draft?.({ at: this.rotor ?? this.node, dir: [0, -1, 0], speed: 1.5, radius: 1.5, level: 0 }) ?? null;           // m/s right under the blades on high
    if (this.air) this.air.level = k;
  },
  interact(kind, ev) { if (kind !== 'use' || ev?.held) return false; say(this.sys, 'pull_chain', this.node, 0.4); this.set((this.speed + 1) % 4); return true; },
  prompt(ev) { return ev?.held ? null : SAY[this.speed]; },
};
