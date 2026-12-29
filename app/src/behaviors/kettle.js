// Cordless electric kettle: water from the tap, on its base, switch down. It sings, roars, bubbles, steams out of the spout and switches itself off.
// Heat, evaporation and the bubbles come from the heat service of the kitchen, pouring from "pour": "behavior": ["kettle", "pour"].
// The base ("kettle_base": true, same file) takes the kettle back from the hand. Parts: lid, switch, lamp, spout, level (red float: travel, lean).
import { ApplianceLamp, COOK_SPEED, Hum, THREE, Wires, clamp, ease, hsOf, partsOf, play, smooth, thermalOf } from './kitchen_util.js';
import { pourer, Berth, powered, standing } from './appliance_util.js';

/** Watts of the plate, seconds at the boil until the steam switch clicks (with the lid open the steam misses it, then it takes longer). */
const WATTS = 1500, CLICK = 1.8, OPEN = 9;
const at = new THREE.Vector3(), isBase = (h) => !!h.kettle_base, isKettle = (h) => [].concat(h.behavior ?? '').includes('kettle') && !h.kettle_base;

export default {
  name: 'kettle',
  setup(node, hs, sys) {
    this.sys = sys; this.base = !!hs.kettle_base; if (this.base) { this.berth = new Berth(sys); return; } const p = (this.parts = partsOf(sys, node)), g = (n) => p.get(n) ?? null; this.g = g; this.wires = new Wires(sys); this.jug = null; this.on = false; this.seat = null; this.look = 0; this.boil = 0; this.T = 22; this.was = -1; this.plume = null; this.dry = 0;
    const l = g('level'), h = l ? hsOf(sys, l) : {}; this.ball = l; this.travel = h.travel ?? 0.1; this.lean = h.lean ?? 0; this.p0 = l ? l.position.clone() : null; this.shown = -1; this.lamp = new ApplianceLamp(sys, g('lamp') ? hsOf(sys, g('lamp')).group ?? 'kettle_led' : null); this.noise = new Hum(sys, 'kettle', node);
    this.floor = hs.container?.base ?? 0.029; this.wires.on(g('switch'), 'open', () => this.flip(true)); this.wires.on(g('switch'), 'close', () => this.flip(false));
  },
  dispose() { if (this.base) { this.berth.stop(); return; } this.wires.dispose(); this.noise.stop(); this.plume?.dispose?.(); },
  get live() { return !!this.seat && powered(this.sys, this.seat.node); },
  get litres() { return this.jug?.litres ?? 0; },
  flip(on) { this.on = on; this.boil = this.dry = 0; },
  off() { const j = this.wires.joint(this.g('switch')); this.on = false; if (j && j.open01 > 0.5) { j.target(j.min); play(this.sys, 'switch_flip', this.node, 0.35, 0.9); } },
  /** Every frame from the heat service while it is warm. */
  heated(T) { if (this.base) return; this.T = T; const h = thermalOf(this.sys).hot.get(this.node); if (h) h.lid = !this.lidOpen; },
  get lidOpen() { return (this.wires.joint(this.g('lid'))?.open01 ?? 0) > 0.3; },

  fixed(h) { this.berth?.fixed(h); },
  update(dt) {
    if (this.base) { this.berth.update(dt); return; } this.wires.link(); const { sys, node } = this, jug = (this.jug ??= pourer(sys, node, true)), th = thermalOf(sys); th.update(); const held = sys.grab?.held === node, l = jug?.liquid ?? null;
    if ((this.look -= dt) <= 0) { this.look = 0.2; node.getWorldPosition(at); at.y -= 0.0185; this.seat = held ? null : standing(sys, at, 0.03, isBase, node); }
    // somebody fills it: the lid goes up by itself, as with a thumb on it
    const now = this.litres; if (this.was >= 0 && now > this.was + 2e-5 && !this.lidOpen) { const j = this.wires.joint(this.g('lid')); if (j && !j.motor) j.target(j.farValue); } this.was = now;
    if (this.on && !this.live) this.off(); const hot = this.on, r = sys.physics?.byNode?.get(node);
    if (hot && r?.body) { th.add(r, WATTS * dt * COOK_SPEED, now > 0.02 ? 104 : 135); this.boil = this.T > 99 ? this.boil + dt : 0; if (now < 0.02) this.dry += dt; if (this.boil > (this.lidOpen ? OPEN : CLICK) || this.dry > 3) this.off(); }
    this.lamp.set(hot, 0.08); this.lamp.update(); if (!(this.T > 23) && !hot) this.T = 22;
    // it sings from 45 degrees on, is loudest shortly before the boil and gets softer when it really bubbles
    const T = this.T, loud = hot ? smooth(40, 88, T) * (1 - 0.4 * smooth(96, 100, T)) : 0; this.noise.set(loud * 0.55, 0.85 + 0.25 * smooth(50, 98, T)); const steam = now > 0.01 ? smooth(88, 100, T) * (hot ? 1 : 0.35) : 0, s = this.g('spout');
    if (steam > 0.02 && s) { this.plume ??= sys.fx?.steam?.({ at: s, size: 0.016, rate: 0, height: 0.42, wisps: 0.6 }) ?? null; if (this.plume) this.plume.rate = steam; } else if (this.plume) this.plume.rate = 0;
    if (l && hot) l.stir = Math.max(l.stir ?? 0, 0.5 * smooth(70, 98, T)); this.float(dt, l);
  },
  /** The red float in the window: as high as the water really stands. */
  float(dt, l) {
    const b = this.ball; if (!b) return; const h = l ? this.floor + (l.height ?? (l.level ?? 0) * 0.12) - 0.046 : 0, f = clamp(h / this.travel); this.shown = this.shown < 0 ? f : ease(this.shown, f, dt, 0.35); const y = this.p0.y + this.travel * this.shown; if (Math.abs(b.position.y - y) < 0.0002) return;
    b.position.y = y; b.position.z = this.p0.z - this.lean * this.shown; b.updateMatrix(); b.matrixWorldNeedsUpdate = true; this.sys.world?.touch?.(b);
  },

  interact(kind, ev) {
    if (!this.base || ev.tool || kind !== 'use' || !ev.held || !isKettle(hsOf(this.sys, ev.held))) return false; this.node.getWorldPosition(at); at.y += 0.0185; return this.berth.go(at);
  },
  prompt(ev) {
    if (this.base) return ev.held && isKettle(hsOf(this.sys, ev.held)) ? 'Put the kettle back' : null; if (ev.part !== 'switch' || ev.held) return null;
    return this.on ? 'Switch the kettle off' : !this.seat ? 'It has to stand on its base' : !this.live ? 'The kettle is not plugged in' : this.litres < 0.05 ? 'The kettle is empty' : null;
  },
};
