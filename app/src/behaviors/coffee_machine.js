// Drip coffee machine: water into the tank (lid up, pour), power, brew. The coffee runs into the pot or a mug on the plate, only while something stands
// there (drip stop), steams and gurgles at the end, the plate keeps it hot. The clock shows the time, Hour and Min set it.
// Parts: lid, tank (empty for the water), level (red ball: travel, tank, fill), btn_power, btn_brew, btn_hour, btn_min, lamp, display, outlet, cup_spot, steam.
import { ApplianceLamp, COOK_SPEED, Hum, Led, THREE, Wires, clamp, ease, hsOf, liquidIn, minutes, partsOf, play, smooth, tap, thermalOf } from './kitchen_util.js';
import { pourer, Berth, powered, standing } from './appliance_util.js';

/** Litres per second through the filter (a pot in one minute: six times life), litres the wet grounds keep, watts of the plate. */
const FLOW = 0.021, KEEP = 0.045, PLATE = 95, HOT = 80;
const at = new THREE.Vector3(), low = new THREE.Vector3(), turn = new THREE.Quaternion(), any = () => true;
/** The pot comes from so far in front of the plate, metres. */
const FRONT = 0.17;

export default {
  name: 'coffee_machine',
  setup(node, hs, sys) {
    this.sys = sys; const p = (this.parts = partsOf(sys, node)), g = (n) => p.get(n) ?? null; this.g = g; this.wires = new Wires(sys); this.on = false; this.brewing = false; this.shift = 0; this.held = 0; this.run = 0; this.look = 0; this.pot = null; this.warm = 0; this.done = 0; this.stream = null; this.vapour = null; this.water = null; this.gone = 0; this.berth = new Berth(sys);
    const l = g('level'), h = l ? hsOf(sys, l) : {}; this.ball = l; this.travel = h.travel ?? 0.084; this.size = h.tank ?? 1.8; this.fill0 = h.fill ?? 0.18; this.y0 = l?.position.y ?? 0; this.shown = -1;
    this.lamp = new ApplianceLamp(sys, g('lamp') ? hsOf(sys, g('lamp')).group ?? 'coffee_led' : null); const d = g('display'); this.led = d ? new Led(sys, d, 256, 78, { colour: '#7fd6ff' }) : null; this.brew = new Hum(sys, 'coffee_brew', node); this.gurgle = new Hum(sys, 'boil', node);
    const w = this.wires; w.on(g('btn_power'), 'press', () => this.power()); w.on(g('btn_brew'), 'press', () => this.start()); w.on(g('btn_hour'), 'press', () => this.set(60)); w.on(g('btn_min'), 'press', () => this.set(1));
  },
  dispose() { this.berth.stop(); this.wires.dispose(); this.brew.stop(); this.gurgle.stop(); this.stream?.dispose?.(); this.vapour?.dispose?.(); this.water?.dispose?.(); this.led?.dispose(); },
  /** The tank is a real vessel, so everything that pours can fill it. It is made with the first look at the machine. */
  tank() { const n = this.g('tank'); if (this.water || !n) return this.water; const k = hsOf(this.sys, n), l = this.g('lid'), w = (k.profile ?? [[0.055, 0], [0.055, 0.186]]).map((p) => [...p]), e = w[w.length - 1]; if (l?.parent === n.parent) e[1] = Math.max(e[1], l.position.y - n.position.y);                // its mouth is where the lid was, not down in the machine
    this.water = this.sys.fx?.liquid?.(n, { profile: w, capacity: this.size, level: this.fill0 / this.size, color: 'water', lid: true }) ?? null; return this.water; },
  get litres() { return this.water?.litres ?? this.fill0; },
  get lidOpen() { return (this.wires.joint(this.g('lid'))?.open01 ?? 1) > 0.35; },
  get live() { return powered(this.sys, this.node); },
  set(m) { play(this.sys, 'button_down', this.node, 0.12, 1.3); this.shift = (this.shift + m) % 1440; },
  power() { if (!this.live) return; this.on = !this.on; this.warm = 0; this.brewing = false; play(this.sys, 'relay', this.node, 0.25); },
  start() { if (!this.live) return; if (!this.on) this.power(); this.brewing = !this.brewing; if (this.brewing) { this.run = 0; this.gone = 0; play(this.sys, 'relay', this.node, 0.3); } },
  /** What stands on the plate and can take coffee: a record, or null. */
  under() { const s = this.g('cup_spot'); if (!s) return null; s.getWorldPosition(at); return standing(this.sys, at, 0.045, any, this.node); },

  fixed(h) { this.berth.fixed(h); },
  update(dt) {
    this.berth.update(dt); this.wires.link(); const { sys } = this, live = this.live; if (!live) this.on = this.brewing = false; thermalOf(sys).update(); const water = this.tank();
    if ((this.look -= dt) <= 0) { this.look = 0.25; const r = this.under(); if (r !== this.pot) { this.pot = r; this.vessel = null; } if (r && !this.vessel) { const p = pourer(sys, r.node, hsOf(sys, r.node).name === 'coffee pot'); this.vessel = p?.liquid ?? liquidIn(sys, r.node); } if (water) water.lid = !this.lidOpen; }
    this.lamp.set(this.on, 0.05); this.lamp.update(); this.float(dt);
    // the plate: warm while it is on
    this.warm = ease(this.warm, this.on ? 1 : 0, dt, this.on ? 6 : 25); if (this.warm > 0.05 && this.pot?.body) thermalOf(sys).add(this.pot, PLATE * this.warm * dt * COOK_SPEED, HOT);
    // water climbs in gulps, seeps through the grounds and leaves in a thin stream that ends in drops
    const l = this.vessel, room = !!l && (l.level ?? 0) < 0.94, left = this.litres; let q = 0; if (this.brewing) { this.run += dt; if (left < 0.004 || this.run > 180) this.finish(); else if (room) q = FLOW * smooth(2.5, 7, this.run) * (0.35 + 0.65 * smooth(0, 0.12, left)) * (0.86 + 0.14 * Math.sin(this.run * 2.3)); }
    let out = 0; if (q > 0 && water) {
      const used = Math.min(q * dt, left); water.add(-used); this.gone += used; out = this.gone > KEEP ? q : q * 0.3; const h = this.pot?.body ? thermalOf(sys).of(this.pot) : null; if (h) h.inflow = 84;
    }
    this.pourOut(out); const k = this.brewing ? smooth(1, 5, this.run) : 0, end = this.brewing ? 1 - smooth(0.02, 0.16, left) : 0; this.brew.set(q > 0 ? 0.34 * k : this.brewing ? 0.1 * k : 0, 1 + 0.05 * Math.sin(sys.time * 0.7)); this.gurgle.set(end * 0.3, 1.25);
    const s = this.g('steam'), rate = Math.max(k * 0.45 + end * 0.6, this.done > 0 ? 0.3 * smooth(0, 6, this.done) : 0); this.done = Math.max(0, this.done - dt); if (rate > 0.01 && s) { this.vapour ??= sys.fx?.steam?.({ at: s, size: 0.022, rate: 0, height: 0.26, wisps: 0.9 }) ?? null; if (this.vapour) this.vapour.rate = rate; } else if (this.vapour) this.vapour.rate = 0;
    if (this.led) this.clock(live);
  },
  /** A real stream: it falls through the opening of the lid into whatever vessel stands there, and drips when the valve closes. */
  pourOut(q) { const o = this.g('outlet'); if (q > 0 && o) this.stream ??= this.sys.fx?.water?.({ from: o, radius: 0.0016, flow: 0, liquid: 'coffee', air: 0, sound: false }) ?? null; if (this.stream) this.stream.flow = q; },
  finish() { this.brewing = false; this.done = 14; this.gone = 0; play(this.sys, 'beep', this.node, 0.3, 1.1); play(this.sys, 'relay', this.node, 0.2); this.sys.events?.emit?.('coffee', { node: this.node, pot: this.pot?.node ?? null }); },
  float(dt) { const l = this.ball; if (!l) return; const f = clamp(this.litres / this.size); this.shown = this.shown < 0 ? f : ease(this.shown, f, dt, 0.5); const y = this.y0 + this.travel * (this.shown - this.fill0 / this.size) / (1 - this.fill0 / this.size); if (Math.abs(l.position.y - y) < 0.0002) return; l.position.y = y; l.updateMatrix(); l.matrixWorldNeedsUpdate = true; this.sys.world?.touch?.(l); },
  clock(live) { if (!live) { this.led.show(''); return; } const m = (minutes(this.sys) + this.shift + 1440) % 1440, h = Math.floor(m / 60) % 12 || 12; if (m === this.minute) return; this.minute = m; this.led.show(`${h}:${String(m % 60).padStart(2, '0')}`); },

  interact(kind, ev) {
    if (ev.tool || (kind !== 'use' && kind !== 'press') || !ev.held || ev.held === this.node) return false; const { sys } = this, hs = hsOf(sys, ev.held);
    // water: the lid opens first, then "pour" goes on by itself (the tank is a vessel like any other)
    if (kind === 'use' && hs.container && ev.held !== this.pot?.node && (ev.part === 'lid' || ev.part === 'tank' || ev.point?.y > this.topY()) && /water/.test(String(hs.container.content ?? ''))) { const j = this.wires.joint(this.g('lid')); if (j && !this.lidOpen) { j.target(j.farValue); return true; } const p = pourer(sys, ev.held), t = this.g('tank'); if (!p || !t) return false; t.getWorldPosition(at); at.y += 0.19; return p.start(this.node, at, null, 9); }
    if (kind !== 'use' || this.pot || !hs.container || !this.g('cup_spot')) return false; this.g('cup_spot').getWorldPosition(at); this.node.getWorldQuaternion(turn); low.set(0, 0, 1).applyQuaternion(turn).setY(0).normalize().multiplyScalar(FRONT).add(at); low.y += 0.008;          // from the front, under the brew head; the pot turns its handle to the front
    return this.berth.go(at, { from: low, quat: hs.name === 'coffee pot' ? turn : null });
  },
  topY() { this.node.getWorldPosition(low); return low.y + 0.27; },
  prompt(ev) { if (!ev.held || ev.held === this.node) return null; const hs = hsOf(this.sys, ev.held); if (!hs.container) return null; if (ev.point?.y > this.topY()) return /water/.test(String(hs.container.content ?? '')) ? (this.lidOpen ? 'Fill the tank' : 'Open the lid') : null; return this.pot ? null : 'Put it on the plate'; },
  /** From code (life in the house, tests). */
  press(part) { return tap(this.sys, this.wires.joint(this.g(part))); },
};
