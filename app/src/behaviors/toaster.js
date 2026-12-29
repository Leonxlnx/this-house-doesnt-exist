// Toaster: bread into a slot (a click with a slice in the hand), lever down, the wires glow, the bread gets brown, up it jumps. Dial 1 to 7, Cancel, Bagel, Defrost.
// Without power, or lifted off its plug, the lever does not stay down. A knife in the slot is a short circuit. Turned over, it loses its crumbs.
// Parts: lever (slide), slot_1, slot_2, element_1, element_2, knob_brown, btn_cancel, btn_bagel, btn_defrost, lamp, crumb_tray.
import { ApplianceLamp, THREE, Wires, clamp, hsOf, isFood, isMetal, partsOf, play, propsIn, thermalOf } from './kitchen_util.js';
import { Berth, powered, toast, toasted } from './appliance_util.js';

/** Seconds of the shortest and the longest time (six times faster than life), widest slice, half the length and height of a slot in metres, speed upwards when it pops. */
const SHORT = 9, LONG = 42, THICK = 0.031, HALF = 0.076, UP = 1.32;                    // UP: over the 62 mm of the carriage and 25 mm more, so the slice lands on the carriage when that is up
const at = new THREE.Vector3(), v = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), box = new THREE.Box3();
const breadish = (rec, hs) => (isFood(rec.mat ?? hs.mat, hs) || [].concat(hs.behavior ?? '').includes('toastable')) && Math.min(rec.bh.x, rec.bh.y, rec.bh.z) * 2 < THICK;

export default {
  name: 'toaster',
  setup(node, hs, sys) {
    this.sys = sys; const p = (this.parts = partsOf(sys, node)), g = (n) => p.get(n) ?? null; this.g = g; this.wires = new Wires(sys); this.on = false; this.t = 0; this.time = 20; this.bagel = this.defrost = false; this.wasDown = false; this.shakeT = 0; this.crumbs = 5; this.look = 0; this.list = []; this.smoke = null; this.hush = 0; this.still = 0; this.berth = new Berth(sys);
    this.slots = [g('slot_1'), g('slot_2')].filter(Boolean); this.lamp = new ApplianceLamp(sys, g('lamp') ? hsOf(sys, g('lamp')).group ?? 'toaster_led' : null); this.glow = [];
    this.wires.on(g('btn_cancel'), 'press', () => this.pop()); this.wires.on(g('btn_bagel'), 'press', () => { this.bagel = !this.bagel; play(sys, 'button_up', node, 0.15, 1.4); }); this.wires.on(g('btn_defrost'), 'press', () => { this.defrost = !this.defrost; play(sys, 'button_up', node, 0.15, 1.2); });
  },
  dispose() { this.berth.stop(); this.wires.dispose(); for (const h of this.glow) h.dispose?.(); this.smoke?.dispose?.(); },
  get lever() { return this.wires.joint(this.g('lever')); },
  get dial() { const j = this.wires.joint(this.g('knob_brown')); return j ? clamp((j.value - j.min) / (j.max - j.min)) : 0.42; },

  /** fn(record, slot) for everything that sticks in a slot. */
  each(fn) {
    this.node.updateWorldMatrix(true, false); for (const s of this.slots) { box.min.set(s.position.x - HALF, s.position.y, s.position.z - 0.021); box.max.set(s.position.x + HALF, s.position.y + 0.20, s.position.z + 0.021); box.applyMatrix4(this.node.matrixWorld); propsIn(this.sys, box, (r) => { if (r.node !== this.node && !r.held) fn(r, s); }); }
  },
  start() {
    const { sys } = this; this.on = true; this.t = 0; this.time = (SHORT + (LONG - SHORT) * this.dial) * (this.defrost ? 1.25 : 1) * (this.bagel ? 1.1 : 1); play(sys, 'relay', this.node, 0.2);
    if (!this.glow.length) for (const n of ['element_1', 'element_2']) { const e = this.g(n); if (e) this.glow.push(sys.fx?.heat?.(e, { max: 1130, rise: 3.2, uneven: 0.05, watts: 9 }) ?? {}); }
    for (const h of this.glow) h.level = 1; this.list.length = 0; this.each((r) => this.list.push(r));
    for (const r of this.list) if (isMetal(r.mat ?? hsOf(sys, r.node).mat)) { this.shock(r); return; }
  },
  /** Metal between the wires: a bang, sparks, and the lever jumps up. */
  shock(r) { const { sys } = this; r.node.getWorldPosition(at); sys.fx?.sparks?.({ at: at.clone().setY(at.y + 0.02), count: 34, speed: 1.6 }); play(sys, 'spark', this.node, 0.9); this.pop(); sys.events?.emit?.('short', { node: this.node, by: r.node }); },
  stop() { this.on = false; for (const h of this.glow) h.level = 0; },
  pop() {
    const { sys } = this, l = this.lever, was = this.on; this.stop(); if (!l || l.value < 0.004) return; play(sys, 'toaster_pop', this.node, 0.8, 0.95 + 0.1 * Math.random()); this.hush = 0.5; l.motor = null; l.target(0, { speed: 1.3, force: 60, hold: true }); this.still = 1.2;                    // held until the slices have come down again, or their fall leaves the carriage a centimetre low
    this.each((r) => { if (!r.body) return; const k = r.mass ?? 0.04; at.copy(r.body.worldCom()); at.x += (Math.random() - 0.5) * 0.005; sys.physics.impulse(r.node, { x: 0, y: k * UP * (0.97 + 0.14 * Math.random()), z: 0 }, at); }); if (was) sys.fx?.puff?.({ at: this.top(at).clone(), size: 0.05, density: 0.05 + 0.10 * this.dial, seconds: 1.4, count: 2, rise: 0.4, white: 0.9 });
  },
  top(out) { this.node.updateWorldMatrix(true, false); return this.node.localToWorld(out.set(-0.018, 0.19, 0)); },

  fixed(h) { this.berth.fixed(h); },
  update(dt) {
    this.berth.update(dt); this.wires.link(); const { sys } = this, l = this.lever, down = !!l && l.value > 0.055, live = powered(sys, this.node); this.hush = Math.max(0, this.hush - dt); if (this.still > 0 && (this.still -= dt) <= 0 && l?.motor?.hold && !this.on) l.target(0, { speed: 0.3, force: 60 });
    if (down && !this.wasDown && !this.hush) { play(sys, 'toaster_down', this.node, 0.6); if (live) { l.target(l.farValue, { hold: true, force: 30 }); this.start(); } } this.wasDown = down;
    if (this.on) { this.t += dt; if (!live || !down) { if (down) this.pop(); else this.stop(); } else { this.brown(dt); if (this.t >= this.time) this.pop(); } }
    const b = this.on && this.burnt > 0.86; if (b) { this.smoke ??= sys.fx?.smoke?.({ at: (o) => this.top(o), size: 0.04, rate: 0, height: 0.8 }) ?? null; if (this.smoke) this.smoke.rate = (this.burnt - 0.86) * 5; } else if (this.smoke) this.smoke.rate = 0;
    this.lamp.set(this.on, 0.05); this.lamp.update(); this.shake(dt);
  },
  /** Colour goes with the time over the wires: a dial of 4 makes golden brown, 7 is nearly black, and a second round goes on where the first one stopped. */
  brown(dt) {
    if ((this.look -= dt) > 0) return; const step = 0.25 - this.look; this.look = 0.25; this.burnt = 0; const th = thermalOf(this.sys), ready = clamp(this.t / 3.5);
    this.each((r) => { const hs = r.hs ?? hsOf(this.sys, r.node); if (!isFood(r.mat ?? hs.mat, hs) && ![].concat(hs.behavior ?? '').includes('toastable')) return; this.level ??= new WeakMap(); const c = (this.level.get(r.node) ?? toasted(r.node)) + (ready * step * 0.94) / LONG; this.level.set(r.node, c); toast(this.sys, r.node, c); this.burnt = Math.max(this.burnt, c); th.add(r, 450 * step, 110); });
  },
  /** Upside down the crumbs fall out, five times, then it is empty. */
  shake(dt) {
    if ((this.shakeT -= dt) > 0 || !this.crumbs) return; this.shakeT = 0.3; this.node.getWorldQuaternion(q); if (1 - 2 * (q.x * q.x + q.z * q.z) > -0.2) return; this.crumbs--; this.sys.fx?.crumbs?.({ at: this.top(at).clone(), count: 16, color: '#8a5a2c', size: 0.0024, speed: 0.25, dir: new THREE.Vector3(0, -1, 0), area: 0.05 });
  },

  /** The slice in the hand goes into the first empty slot: its thin side across, its longer side along the slot when it fits, otherwise upright. */
  insert(node) {
    const { sys } = this, r = sys.physics?.byNode?.get(node), l = this.lever; if (!r?.bh || !r.bc || !this.slots.length || this.on || (l && l.value > 0.02)) return false; const used = new Set(); this.each((_, s) => used.add(s)); const s = this.slots.find((x) => !used.has(x)); if (!s) return false;
    const h = [r.bh.x, r.bh.y, r.bh.z], i = [0, 1, 2].sort((a, b) => h[a] - h[b]), thin = i[0], mid = i[1], long = i[2]; if (h[thin] * 2 > THICK || h[mid] > HALF) return false; const along = h[long] <= HALF - 0.004 ? long : mid, high = along === long ? mid : long;
    // columns of the matrix: where the axes of the slice point in the frame of the toaster
    const axes = [X, Y, Z]; axes[along].set(1, 0, 0); axes[high].set(0, 1, 0); axes[thin].crossVectors(axes[(thin + 1) % 3], axes[(thin + 2) % 3]); m.makeBasis(X, Y, Z); q2.setFromRotationMatrix(m); this.node.updateWorldMatrix(true, false); this.node.getWorldQuaternion(q); q.multiply(q2);
    v.set(s.position.x + 0.002, 0.1115 + h[high], s.position.z + 0.001); this.node.localToWorld(v); v.sub(at.copy(r.bc).applyQuaternion(q)); at.set(0, h[high] + 0.045, 0).add(v); return this.berth.go(v, { from: at, quat: q, done: () => play(sys, 'metal_tick', this.node, 0.25, 0.9) });          // from above into the slot
  },
  interact(kind, ev) {
    if (kind === 'use' && !ev.tool && !ev.held && ev.part === 'lever') { const l = this.lever; if (!l) return false; if (this.on) this.pop(); else l.target(l.farValue, { speed: 0.35 }); return true; }
    if (kind !== 'use' || ev.tool || !ev.held || ev.held === this.node) return false; const r = this.sys.physics?.byNode?.get(ev.held), hs = r?.hs ?? hsOf(this.sys, ev.held); return !!r?.bh && breadish(r, hs) && this.insert(ev.held);
  },
  prompt(ev) {
    if (ev.held && ev.held !== this.node) { const r = this.sys.physics?.byNode?.get(ev.held), hs = r?.hs ?? hsOf(this.sys, ev.held); return r?.bh && breadish(r, hs) && !this.on ? 'Put it in the toaster' : null; }
    if (ev.part === 'lever' && !this.on && !powered(this.sys, this.node)) return 'The toaster is not plugged in'; return ev.part === 'btn_bagel' ? (this.bagel ? 'Bagel is on' : 'Bagel') : ev.part === 'btn_defrost' ? (this.defrost ? 'Defrost is on' : 'Defrost') : null;
  },
};
