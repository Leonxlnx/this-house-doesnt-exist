// Belt swing and trapeze of the set in the yard: a hinge with gravity on every one. A click sits down; the feet keep it going a little, Shift (lean into it) pumps it higher. Without a seat (trapeze) E gives it a push.
//   {"joint": "hinge", "axis": "x", "min": -58, "max": 58, "gravity": true, "behavior": "swing"}, seat: child Empty with {"seat": true, "eye"}
// The view moves with the seat and tips with it by a third, less with calm motion. Sound: the hooks creak while they turn.
import * as THREE from 'three';
import { Hum, clamp, play } from './kitchen_util.js';

const IDLE = 7, HIGH = 46;                                         // degrees the feet keep up, and what pumping reaches
const LENGTH = 1.62, SETTLE = 0.9, TIP = 0.33;                      // metres from hook to seat, seconds until the view follows, share of the angle by which it tips
const FEET = 9, PUMP = 13, SHOVE = 34;                             // newtons at the seat
const OWN = 2.47;                                                  // rad/s of a pendulum of that length
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _f = new THREE.Vector3(), _q = new THREE.Quaternion(), RAD = Math.PI / 180;

export default {
  name: 'swing',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.joint = null; this.seat = null; this.seats = []; this.eye = 0.72; this.time = 0; this.rest = new THREE.Vector3(); this.axis = new THREE.Vector3(1, 0, 0); this.shove = 0; this.way = 1; this.creak = new Hum(sys, 'hinge_creak', node); this.told = false; this.word = String(hs.name ?? 'swing'); this.side = 0;
    node.traverse((n) => { const h = sys.hs(n); if (n !== node && h.seat) { this.seats.push(n); this.eye = h.eye ?? this.eye; } });
  },
  dispose() { this.creak.stop(); },
  eyeOf(seat, out) { return seat.localToWorld(out.set(0, this.eye, 0)); },
  /** How far it would swing with the energy it has now, degrees. */
  reach(j) { return Math.hypot(j.value, j.velocity / OWN); },

  update(dt) {
    const { sys } = this, j = (this.joint ??= sys.joints?.of?.(this.node) ?? null); if (!j) return; const v = j.velocity ?? 0, big = this.reach(j);
    this.creak.set(Math.abs(v) > 6 ? clamp((Math.abs(j.value) - 4) / 60) * clamp(Math.abs(v) / 70) * 0.5 : 0, 0.8 + 0.2 * clamp(Math.abs(v) / 90)); const side = Math.sign(j.value); if (side && side !== this.side) { this.side = side; if (big > 14) play(sys, 'metal_tick', this.node, 0.05 + 0.002 * big, 0.75); }
    if (this.shove > 0) { this.shove -= dt; this.push(j, SHOVE * this.way); }
    const sitting = sys.player?.seated; if (!sitting || !this.seats.includes(sitting)) { this.seat = null; return; }
    if (this.seat !== sitting) {                                      // just sat down: where the eye would be with the swing at rest
      this.seat = sitting; this.time = 0; this.node.updateWorldMatrix(true, true); this.axis.set(1, 0, 0).transformDirection(this.node.matrixWorld); this.eyeOf(sitting, _a); this.node.getWorldPosition(_b); this.rest.copy(_a).sub(_b).applyAxisAngle(this.axis, -j.value * RAD).add(_b);
      if (!this.told) { this.told = true; sys.ui?.note?.('Hold Shift to swing higher', 4); }
    }
    this.time += dt; const k = Math.min(1, this.time / SETTLE), e = k * k * (3 - 2 * k); this.node.updateWorldMatrix(true, true); this.eyeOf(sitting, _a); if (sys.camera) { sys.camera.position.addScaledVector(_b.copy(_a).sub(this.rest), e); if (!sys.calmMotion) sys.camera.quaternion.premultiply(_q.setFromAxisAngle(this.axis, j.value * RAD * TIP * e)); }
    if (k < 1) return; const pump = !!(sys.input?.down?.('ShiftLeft') || sys.input?.down?.('ShiftRight')), goal = pump ? HIGH : IDLE, lack = clamp((goal - big) / 6); if (lack > 0) this.push(j, (pump ? PUMP : FEET) * lack * (v >= 0 ? 1 : -1));
  },
  /** Newtons along the way of the seat. */
  push(j, newton) { if (!j.touched || !j.tangentAt) return; this.node.localToWorld(_a.set(0, -LENGTH, 0)); j.tangentAt(_a, _f); j.touched(_f.normalize().multiplyScalar(newton), _a); },

  interact(kind, ev) {
    if (kind !== 'use' || ev?.held) return false; if (!this.seats.length) { if (!this.joint) return false; this.way = this.sys.camera ? this.from() : 1; this.shove = 0.16; return true; }
    const now = this.sys.player?.seated; if (this.seats.includes(now)) return false; return this.sys.player?.seat?.(this.seats[0]) !== false;
  },
  /** Which way a push from here goes. */
  from() { this.node.localToWorld(_a.set(0, -LENGTH * 0.4, 0)); this.joint.tangentAt?.(_a, _f); return _b.copy(_a).sub(this.sys.camera.position).setY(0).dot(_f) >= 0 ? 1 : -1; },
  prompt(ev) { if (ev?.held) return null; if (!this.seats.length) return 'Push'; return this.seats.includes(this.sys.player?.seated) ? null : 'Sit down'; },
};
