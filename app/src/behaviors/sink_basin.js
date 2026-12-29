// Sink: water that collects when the strainer is down, drains with a swirl when it is up, runs over, carries things that float, and foams with soap.
// A bathroom basin has an overflow hole under its rim (hs.overflow, litres per second): what comes up to it runs off, only more than that reaches the floor.
// disposal(true) runs the grinder under it (air switch on the counter).
import { Hum, THREE, Wires, clamp, hsOf, isFood, partsOf, play } from './kitchen_util.js';

const a = new THREE.Vector3(), b = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0), half = new THREE.Vector3(), mid = new THREE.Vector3();
/** The strainer stays up by itself: its joint is locked there, so that nothing has to hold it. */
const UP_TEXT = 'Press it down to close the drain';
/** The switch turns the grinder on and off. When somebody walks away its overload protector stops it, seconds. */
const OVERLOAD = 240;
/** The hole of a basin with a small pop-up drain takes more than its faucet gives, litres per second. Kitchen and laundry sinks (3.5 inch drains) have none. */
const HOLE = 0.12, POPUP = 0.3;

export default {
  name: 'sink_basin',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.at = this.parts.get('basin') ?? null; this.plug = this.parts.get('stopper') ?? null; const h = this.at ? hsOf(sys, this.at) : {}, s = h.basin ?? { type: 'rect', size: h.shape ?? [0.5, 0.38], depth: (h.max ?? 0.18) + 0.02, center: h.offset ?? [0, 0] };
    this.shape = s; this.c = s.center ?? [0, 0]; this.deep = h.max ?? s.depth * 0.85; this.basin = null; this.open = true; this.first = true; this.over = 0; this.grinding = 0; this.grinder = new Hum(sys, 'disposal', node); this.t = 0; this.seen = new Map(); this.off = null; this.full = hs.drain ?? 0.85; this.hole = hs.overflow ?? (this.full <= POPUP ? HOLE : 0); this.runs = 0; this.plated = false; this.gurgle = this.hole ? new Hum(sys, 'drain', this.at ?? node) : null;
  },
  make() {
    const fx = this.sys.fx, n = this.at; if (this.basin || !fx?.basin || !n) return; const s = this.shape, area = s.size[0] * s.size[1] * (s.taper ?? 0.95) * (s.type === 'rect' || !s.type ? 0.985 : 0.78) * (s.type === 'bowl' ? 0.7 : 1);
    this.basin = fx.basin(n, { shape: s, max: area * this.deep * 1000, drain: { rate: this.full, at: [-this.c[0], -this.c[1]], radius: 0.036 }, open: true, onOverflow: (l) => { this.over += l; } });
    n.getWorldPosition(mid); const e = n.matrixWorld.elements, cx = this.c[0], cz = -this.c[1]; mid.set(e[0] * cx + e[8] * cz + e[12], e[13], e[2] * cx + e[10] * cz + e[14]); this.mid = mid.clone(); this.inv = n.matrixWorld.clone().invert(); this.hw = s.size[0] / 2; this.hd = s.size[1] / 2;
    this.off = this.sys.physics?.addWater?.({ contains: (x, z) => this.holds(x, z), level: () => this.basin.surfaceY, bottom: e[13], density: 1000 }) ?? null;
  },
  holds(x, z) { a.set(x, this.mid.y, z).applyMatrix4(this.inv); return Math.abs(a.x - this.c[0]) < this.hw && Math.abs(a.z + this.c[1]) < this.hd; },
  get litres() { return this.basin?.litres ?? 0; },
  update(dt) {
    this.wires.link(); this.make(); const w = this.basin, j = this.wires.joint(this.plug);
    if (j) { if (this.first) { this.first = false; j.set(j.max); j.lock(UP_TEXT); } if (j.locked) this.open = true; else if (j.motor) this.open = j.motor.to > 1e-3; else this.open = j.value > 0.004; }
    if (!w) return; const g = this.grinding > 0 && this.open; w.open = this.open; w.rate = this.full * (g ? 1.7 : 1); if (w.litres < 0.02 && w.soap) w.soap = 0; if (w.swirl !== undefined) w.swirl = g && w.litres > 0.3 ? 0.45 : 0;                  // with the strainer down no water gets to the grinder
    this.t += dt; if (this.t > 0.1) { this.stirred(this.t); if (this.over > 0 && this.hole) { this.over = Math.max(0, this.over - this.hole * this.t); this.runs = 0.5; } if (this.over > 0.02 && !this.plated) this.spill(); this.t = 0; }                  // plated: tub_water.js lets it run off through the plate of a tub
    if (this.gurgle && (this.runs > 0 || this.gurgle.gain > 0)) { this.runs -= dt; this.gurgle.set(this.runs > 0 ? 0.16 : 0, 1.5); }
    if (this.grinding > 0) { this.grinding -= dt; this.grinder.set(0.5 + (this.chew > 0 ? 0.15 : 0), this.chew > 0 ? 0.86 + 0.08 * Math.random() : 1); this.chew = Math.max(0, (this.chew ?? 0) - dt); if (this.grinding <= 0) this.grinder.set(0); }
  },
  /** Things that move in the water make waves, and the grinder takes scraps at the drain. */
  stirred(dt) {
    const w = this.basin, ph = this.sys.physics; if (!ph?.inside || (w.litres < 0.05 && this.grinding <= 0)) return; half.set(Math.max(this.hw, this.hd), 0.14, Math.max(this.hw, this.hd)); b.copy(this.mid); b.y += 0.12; const y = w.surfaceY, rises = Math.abs(y - (this.y0 ?? -9)) > 0.0015; if (rises) this.y0 = y; let gone = null;
    ph.inside(b, half, (rec) => { rec.node.getWorldPosition(a); if (rises && !rec.held) rec.body?.wakeUp?.(); const v = rec.lv?.length?.() ?? 0; if (v > 0.12 && Math.abs(a.y - y) < rec.radius + 0.03) w.disturb?.(a, clamp(v, 0, 1.2), clamp(rec.radius, 0.015, 0.1)); if (this.grinding > 0 && this.open && isFood(rec.mat, rec.hs) && rec.radius < 0.05 && !rec.held) { this.at.getWorldPosition(half); if (Math.hypot(a.x - half.x, a.z - half.z) < 0.06) gone = rec.node; } });
    if (gone) { this.chew = 0.8; play(this.sys, 'disposal_grind', this.at, 0.6); ph.remove(gone); } void dt;
  },
  /** Over the front edge, down the apron, onto the floor. */
  spill() { const n = this.at, e = n.matrixWorld.elements, d = this.hd + 0.10, side = (Math.random() - 0.5) * this.hw; b.set(this.mid.x + e[8] * d + e[0] * side, this.mid.y + 0.4, this.mid.z + e[10] * d + e[2] * side); const h = this.sys.physics?.raycast?.(b, DOWN, 3); this.sys.fx?.spill?.({ at: h?.point ?? [b.x, 0, b.z], litres: this.over, liquid: 'water' }); play(this.sys, 'water_spill', b.clone(), 0.4); this.over = 0; },
  /** Grinder on or off (undefined = change it). */
  disposal(on = this.grinding <= 0) { if (on) { this.grinding = OVERLOAD; play(this.sys, 'disposal_start', this.node, 0.5); } else { this.grinding = 0; this.grinder.set(0); play(this.sys, 'disposal_stop', this.node, 0.4); } return on; },
  /** Dish soap has fallen into the water. */
  soap(amount = 0.3) { if (this.basin) this.basin.soap = clamp((this.basin.soap ?? 0) + amount); },
  /** Catches this world point? */
  under(p) { return !!this.basin && this.holds(p.x, p.z) && p.y > this.mid.y - 0.05 && p.y < this.mid.y + 0.7; },

  interact(kind, ev) { if (kind !== 'use' || ev.part !== 'stopper') return false; const j = this.wires.joint(this.plug); if (!j) return false; if (this.open) { j.unlock(); j.motor = null; j.target(0, { speed: 0.06 }); this.open = false; } else j.target(j.max, { speed: 0.06, done: () => j.lock(UP_TEXT) }); play(this.sys, 'strainer', this.plug, 0.3); return true; },
  prompt(ev) { return ev.part === 'stopper' ? (this.open ? 'Close the drain' : 'Let the water out') : null; },
  dispose() { this.wires.dispose(); this.off?.(); this.basin?.dispose?.(); this.grinder.stop(); this.gurgle?.stop(); },
};
