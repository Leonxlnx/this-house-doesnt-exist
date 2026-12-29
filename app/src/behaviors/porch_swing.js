// Porch swing: a hinge with gravity below two ceiling hooks. A click sits down, dragging pushes it like any hinged part.
//   {"joint":"hinge","axis":"x",...,"gravity":true,"behavior":"porch_swing"}, seats: child Empties with {"seat":true}
// While somebody sits on it the feet keep it going a little and the view moves with the seat.
import * as THREE from 'three';

const AMPLITUDE = 4.2;                     // degrees the feet keep up
const FEET = 26;                           // newtons at the seat, only while it is slower than that
const SETTLE = 1.0;                        // seconds after sitting down before the view follows completely

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _f = new THREE.Vector3();

export default {
  name: 'porch_swing',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.joint = null; this.time = 0; this.seat = null; this.rest = new THREE.Vector3(); this.eye = hs.eye ?? 0.74; this.seats = [];
    node.traverse((n) => { if (n !== node && sys.hs(n).seat) this.seats.push(n); });
  },

  /** Eye point of a seat in the world, for the swing as it hangs now. */
  eyeOf(seat, out) { return seat.localToWorld(out.set(0, this.eye, 0)); },

  update(dt) {
    const { sys } = this, j = (this.joint ??= sys.joints.of(this.node)), sitting = sys.player?.seated;
    if (!j) return;
    if (!sitting || !this.seats.includes(sitting)) { this.seat = null; return; }
    if (this.seat !== sitting) {           // just sat down: remember where the eye would be on the swing at rest
      this.seat = sitting; this.time = 0; const angle = (j.value * Math.PI) / 180; this.node.updateWorldMatrix(true, true);
      this.eyeOf(sitting, _a); this.node.getWorldPosition(_b); _f.set(1, 0, 0).transformDirection(this.node.matrixWorld); this.rest.copy(_a).sub(_b).applyAxisAngle(_f, -angle).add(_b);
    }
    this.time += dt; const k = Math.min(1, this.time / SETTLE);
    this.node.updateWorldMatrix(true, true); this.eyeOf(sitting, _a); sys.camera.position.addScaledVector(_b.copy(_a).sub(this.rest), k * k * (3 - 2 * k));
    // the feet push in the direction it already moves; from a standstill they push it backwards first
    const v = j.velocity, slow = Math.abs(j.value) < AMPLITUDE && Math.abs(v) < AMPLITUDE * 2.1;
    if (k === 1 && slow && j.touched) { j.tangentAt(_a, _f); j.touched(_f.multiplyScalar(FEET * (v >= 0 ? 1 : -1)), _a); }
  },

  interact(kind, ev) {
    if (kind !== 'use' || !this.seats.length || this.seats.includes(this.sys.player?.seated)) return false;
    let best = this.seats[0], d = Infinity;
    if (ev?.point) for (const s of this.seats) { const e = s.getWorldPosition(_a).distanceTo(ev.point); if (e < d) { d = e; best = s; } }
    return this.sys.player?.seat?.(best) !== false;
  },
  prompt() { return this.seats.includes(this.sys.player?.seated) ? null : 'Sit down'; },
};
