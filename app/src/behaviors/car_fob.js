// Remote on the car keys (blender/assets/mud/keys.py): {"behavior":"car_fob"} on the ring, its buttons btn_lock, btn_unlock, btn_trunk, btn_horn are press joints with that name as hs.part.
// A finger on a button works where the keys hang or lie, up to 30 m from the car (car.js). In the hand E does lock and unlock, that is part of car.js. Without a car in reach the button only clicks.
import { Wires, partsOf } from './kitchen_util.js';

const FAR = 30, ALARM = 25, BEAT = 0.42, LIFT = Object.freeze({ speed: 42, hold: true }), SHUT = Object.freeze({ speed: 38 });          // reach of the remote in metres; the panic alarm stops by itself; half a honk; the tailgate has a motor
export default {
  name: 'car_fob',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; this.car = null; this.alarm = 0; this.beat = 0; this.was = false; this.a = new sys.THREE.Vector3(); this.b = new sys.THREE.Vector3(); this.wires = new Wires(sys); const p = partsOf(sys, node);
    this.wires.on(p.get('btn_lock'), 'press', () => this.press('lock')).on(p.get('btn_unlock'), 'press', () => this.press('unlock')).on(p.get('btn_trunk'), 'press', () => this.press('trunk')).on(p.get('btn_horn'), 'press', () => this.press('horn'));
  },
  dispose() { this.quiet(); this.wires.dispose(); },
  /** The car when it is there, ready and near enough. */
  find() {
    const c = this.sys.byBehavior?.('car')?.[0] ?? null; if (!c?.j || !c.node) return null;
    this.node.getWorldPosition(this.a); c.node.getWorldPosition(this.b); return this.a.distanceTo(this.b) < FAR ? c : null;
  },
  press(what) {
    this.sys.audio?.play?.('button_down', { at: this.node, gain: 0.25, rate: 1.5 }); if (what === 'horn' && this.alarm > 0) return this.quiet(); const c = this.find(); if (!c) return;
    if (what === 'lock' || what === 'unlock') { if (this.alarm > 0) this.quiet(); c.lock?.(what === 'lock'); return; }
    if (what === 'trunk') { const t = c.joint?.('tailgate'); if (!t) return; if (t.open01 > 0.3) t.target?.(t.min ?? 0, SHUT); else { t.unlock?.(); t.target?.(t.max ?? 76, LIFT); c.flash = 2; c.phase = 0; } return; }
    this.car = c; this.alarm = ALARM; this.beat = 0; this.was = !!c.hazard; c.hazard = true; c.phase = 0;
  },
  quiet() { const c = this.car; this.alarm = 0; this.car = null; if (c) { c.horn = false; c.hazard = this.was; } },
  update(dt = 0) {
    this.wires.link(); if (!(this.alarm > 0)) return; const c = this.car; if (!c?.j || !c.node?.parent || (this.alarm -= dt) <= 0) { this.quiet(); return; }
    this.beat += dt; const on = this.beat % (2 * BEAT) < BEAT; if (on !== c.horn) { c.horn = on; c.hornT = 0; }
  },
};
