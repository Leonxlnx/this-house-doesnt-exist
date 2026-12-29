// The water of a bathtub, beside sink_basin on the same node (started by tubs.js): what rises over the overflow plate runs off through it and not over
// the rim, the tub fills four times faster than life (two minutes instead of eight) and drains three times faster, and somebody who sits down in it
// makes the water rise: what stood at the plate is gone when he gets up again.
import { Hum, THREE, clamp, play } from './kitchen_util.js';

const FASTER = 4, DRAIN = 3, PLATE = 0.45, ABOVE = 60, BODY = 46, DEEP = 0.30;                       // litres per second through the plate, litres between plate and rim, litres of a sitting person under water
const a = new THREE.Vector3();

export default {
  name: 'tub_water',
  setup(node, hs, sys) {
    this.sys = sys; this.main = null; this.last = -1; this.pool = 0; this.rim = 0; this.runs = 0; this.body = 0; this.hum = new Hum(sys, 'drain', node); this.off = []; const on = (e, f) => { const o = sys.events?.on?.(e, f); if (typeof o === 'function') this.off.push(o); };
    on('seat', (e) => { if (this.within(e?.node)) this.sit(e.node); }); on('stand', (e) => { if (this.body > 0 && this.within(e?.node)) this.rise(); });
  },
  within(n) { for (; n; n = n.parent) if (n === this.node) return true; return false; },
  basin() { if (!this.main) { const l = this.sys.interact?.registry?.byNode?.get?.(this.node); this.main = l?.find((i) => i.behavior === 'sink_basin') ?? null; if (this.main) { this.rate = this.main.full; this.main.full = this.rate * DRAIN; this.main.plated = true; } } return this.main; },
  update(dt) {
    const m = this.basin(), w = m?.basin; if (!w) return; if (this.last >= 0) { const d = w.litres - this.last; if (d > 0 && d < 0.8) w.add(d * (FASTER - 1)); } this.last = w.litres;
    if (!this.plate(m) && this.pool <= 0) this.runs -= dt; if (this.pool > 0) { this.pool = Math.max(0, this.pool - PLATE * FASTER * dt); if (this.pool > ABOVE) { this.rim += this.pool - ABOVE; this.pool = ABOVE; } if (this.rim > 0.05) { m.over = this.rim; this.rim = 0; m.spill(); } } const k = this.runs > 0; if (k || this.hum.gain) { this.g = Math.max(0, (this.g ?? 0) + (k ? dt * 2 : -dt)); this.hum.set(0.3 * clamp(this.g), 1.15); if (!k && !this.g) this.hum.set(0); }
  },
  /** What came over the height of the plate stays in the tub instead of going over the rim: sink_basin.js leaves it to us (`plated`). */
  plate(m) { if (!(m.over > 0)) return false; this.pool += m.over; m.over = 0; this.runs = 0.4; return true; },
  sit(seat) { const w = this.basin()?.basin; if (!w || w.litres < 3 || this.body > 0) return; this.body = BODY * clamp((w.height ?? w.h ?? 0) / DEEP); w.add(this.body); this.plate(this.main); this.last = w.litres; seat.getWorldPosition(a); a.y = w.surfaceY; w.disturb?.(a, 1.1, 0.16); play(this.sys, 'splash', a.clone(), 0.5, 0.8); },
  rise() { const w = this.basin()?.basin; if (w) { w.add(-this.body); this.last = w.litres; } this.body = 0; },
  dispose() { for (const f of this.off) f(); this.hum.stop(); if (this.main) { this.main.full = this.rate; this.main.plated = false; } },
};
