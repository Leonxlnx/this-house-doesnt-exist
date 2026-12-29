// Walk behind mower: {"behavior":"mower"} on the root. It rolls on its four wheels. To start: hold the safety bar down (mower_bail), pull the rope with a will (mower_starter).
// Cold it takes three pulls, after three pushes on the primer (mower_primer) the first one. Let the bar go and the engine stops.
import { Wheels, clamp, parts, play } from './garage_util.js';

const FRONT = 0.1015, REAR = 0.114, WORK = 1.55;                       // radii; WORK = speed of the engine sound at 2900 turns
export default {
  name: 'mower',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; const p = (this.p = parts(sys, node)); this.wheels = new Wheels(sys, node, [['mower_wheel_fl', FRONT], ['mower_wheel_fr', FRONT], ['mower_wheel_rl', REAR], ['mower_wheel_rr', REAR]].map(([n, R]) => ({ node: p.get(n), R })).filter((w) => w.node), { drag: 0.45 });
    this.bail = this.rope = this.primer = null; this.off = []; this.fuel = 0; this.on = false; this.level = 0; this.pulled = false; this.far = 0; this.hum = null; this.cough = 0; this.at = new sys.THREE.Vector3(); this.warm = false; this.hinted = false;
  },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; this.hum?.stop?.(); this.hum = null; },
  link() {
    if (this.rope) return true; const of = (n) => { const x = this.p.get(n); return x ? this.sys.joints?.of?.(x) ?? null : null; }, rope = of('mower_starter'); if (!rope) return false;
    this.rope = rope; this.bail = of('mower_bail'); this.primer = of('mower_primer'); const keep = (q, ev, fn) => { const f = q?.on(ev, fn); if (f) this.off.push(f); };
    keep(this.primer, 'press', () => { this.fuel = Math.min(4, this.fuel + 1); play(this.sys, 'pump_soap', this.p.get('mower_primer'), 0.35, 1.3); }); return true;
  },
  get held() { return !this.bail || this.bail.value > 14; },
  /** One pull at the rope. */
  pull(speed) {
    const { sys } = this; try { sys.audio?.noise?.({ at: this.p.get('mower_starter') ?? this.node, color: 'brown', db: 64, gain: 0.5, cut: 900 + 500 * clamp(speed) })?.stop?.(0.28); } catch { /* no sound */ } play(sys, 'metal_tick', this.node, 0.4, 0.7);
    if (this.on) return; if (!this.held) { if (!this.hinted) { this.hinted = true; try { sys.ui?.note?.('Hold the bar down first', 3); } catch { /* only a hint */ } } return; }
    this.fuel += this.warm ? 3 : 0.9; if (this.fuel >= 2.7) this.start(); else { this.cough = 0.35; this.level = 0.35; this.run(); }
  },
  start() { this.on = true; this.warm = true; this.fuel = 0; this.level = 0.4; this.run(); this.puff(0.55); },
  run() { this.hum ??= this.sys.audio?.loop?.('car_engine', { at: this.node, gain: 0.05, rate: 0.7 }) ?? null; },
  /** A little blue smoke from the muffler: at (-0.18, -0.18, 0.23) in the frame of the asset. */
  puff(size) { this.at.set(-0.18, 0.23, 0.18); this.node.localToWorld(this.at); this.sys.fx?.puff?.({ at: [this.at.x, this.at.y, this.at.z], size, density: 0.05, seconds: 1.8, white: 0.75, count: 3, rise: 0.25 }); },
  fixed(h) { this.wheels.fixed(h); },
  update(dt) {
    this.wheels.update(dt); if (!this.link()) return; const { rope } = this, v = rope.value;
    if (!this.pulled && v > 0.24 && rope.velocity > 0.55) { this.pulled = true; this.pull(rope.velocity / 2); } else if (v < 0.08) this.pulled = false;
    if (this.on && !this.held) { this.on = false; play(this.sys, 'metal_tick', this.node, 0.35, 0.6); }
    if (this.cough > 0) this.cough -= dt; const goal = this.on ? 1 : this.cough > 0 ? 0.35 : 0; if (this.level !== goal) { const s = dt / (goal > this.level ? 0.9 : 0.75); this.level = goal > this.level ? Math.min(goal, this.level + s) : Math.max(goal, this.level - s); }
    if (this.hum) { this.hum.gain = 0.9 * Math.sqrt(this.level); this.hum.rate = (0.35 + 0.65 * this.level) * WORK * (this.on ? 1 + 0.012 * Math.sin(this.sys.time * 9.1) + 0.010 * Math.sin(this.sys.time * 23.7) : 1); if (this.level === 0) { this.hum.stop?.(); this.hum = null; } }
  },
  prompt(ev) { const n = ev?.part; return n === 'mower_starter' ? (this.on ? '' : 'Pull the starter rope') : n === 'mower_bail' ? (this.held ? 'Let the bar go' : 'Hold the bar down') : n === 'mower_primer' ? 'Push the primer' : null; },
};
