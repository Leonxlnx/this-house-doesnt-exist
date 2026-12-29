// Moving jointed parts by hand: doors, drawers, lids, faucets, knobs, sprung levers. The mouse moves the hand, the hand pulls the grabbed
// point with a spring (physics/joints.js), so a door has weight, can be flung shut and stops at whatever stands in its way.
import * as THREE from 'three';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
/** The hand runs at most this far ahead of the part, metres at the grabbed point. */
const LEASH = 0.28;
/** Knobs: degrees per mouse pixel. */
const TWIST = 0.42;
/** The grabbed point is kept within this angle of the middle of the picture, radians. */
const VIEW_CONE = 0.17;
/** A quick pull goes on for a moment after the button is let go, as an arm does: seconds, and the hand speed (m/s) from which it counts. */
const FLICK = 0.17, FLICK_SPEED = 0.7;
const _t = new THREE.Vector3(), _p = new THREE.Vector3(), _r = new THREE.Vector3(), _u = new THREE.Vector3(), _f = new THREE.Vector3(), _a = new THREE.Vector3();

export class Pull {
  constructor(sys) { this.sys = sys; this.joint = null; this.kind = null; this.local = new THREE.Vector3(); this.point = new THREE.Vector3(); this.body = new THREE.Vector3(); this.q = 0; this.moved = 0; this.twist = 1; this.speed = 0; this.flick = null; }
  get active() { return !!this.joint; }

  /** Takes the part of a target. Returns false when it cannot be moved. */
  start(target) {
    const j = target.joint; if (!j || j.locked || this.joint) return false; if (this.flick) this.stopFlick();
    this.kind = target.kind; this.point.copy(target.point); this.joint = j; this.moved = 0; this.speed = 0;
    j.node.updateWorldMatrix(true, false); this.local.copy(this.point); j.node.worldToLocal(this.local);
    const knob = this.kind === 'knob', l = knob ? j.arm : Math.max(j.tangentAt(this.point, _t), 1e-3);
    this.hand = j.grab(knob ? j.arm : clamp(l, j.arm * 0.15, j.arm * 1.4)); this.q = j.q;
    if (this.kind === 'lever') { this.travel = 0; this.dir = j.hi - j.home >= j.home - j.lo ? 1 : -1; }
    // seen from the person a knob turns clockwise when the mouse goes to the right
    j.updateFrame(); this.sys.camera.getWorldDirection(_f); this.twist = j.A.dot(_f) >= 0 ? 1 : -1;
    if (this.sys.player) this.body.copy(this.sys.player.position); return true;
  }

  /** dx, dy: mouse pixels of this frame; wheel: notches. */
  update(dt, dx, dy, wheel) {
    if (this.flick) this.carryOn(dt); const j = this.joint; if (!j) return; if (j.locked || !j.hand) { this.end(); return; }
    const cam = this.sys.camera, pl = this.sys.player; j.node.updateWorldMatrix(true, false); this.point.copy(this.local); j.node.localToWorld(this.point);
    const dist = _p.copy(this.point).sub(cam.position).length(); if (dist > 3) { this.end(); return; }
    this.moved += Math.abs(dx) + Math.abs(dy) + Math.abs(wheel) * 20;
    if (this.kind === 'knob') this.q += (dx + dy * 0.6) * TWIST * (Math.PI / 180) * this.twist + wheel * 0.12;
    else {
      const l = Math.max(j.tangentAt(this.point, _t), 1e-3), s = metresPerPixel(cam, dist, this.sys);
      // mouse to the right: along the right side of the picture. Mouse up: up, and away from the person. So a drawer is pulled by moving the mouse down.
      cam.matrixWorld.extractBasis(_r, _u, _f); _f.negate(); let cx = _t.dot(_r), cy = _t.dot(_u) + _t.dot(_f); const c = Math.hypot(cx, cy); if (c > 0.15) { cx /= c; cy /= c; }
      let along = (dx * cx - dy * cy) * s + wheel * 0.05 * (cy < 0 ? -1 : 1);
      if (pl?.position) { _a.copy(pl.position).sub(this.body); this.body.copy(pl.position); if (_a.lengthSq() < 0.25) along += _a.dot(_t); }     // walking takes the hand along
      this.q += along / l; this.metres = l; if (dt > 0) this.speed += (along / dt - this.speed) * (1 - Math.exp(-dt / 0.035));
      if (this.kind === 'lever') { this.travel = Math.min(1, this.travel + dt / 0.12); this.q = Math.max(Math.abs(this.q - j.home), (j.reach ?? 0) * this.travel) * this.dir + j.home; }
      const lead = LEASH / l; this.q = clamp(this.q, j.q - lead, j.q + lead);
    }
    if (!j.endless) this.q = clamp(this.q, j.lo - 0.04 / j.arm, j.hi + 0.04 / j.arm);
    j.handTo(this.q); this.follow(dt, cam, pl);
  }

  /** The eyes follow the hand when it leaves the middle of the picture. */
  follow(dt, cam, pl) {
    if (!pl || pl.yaw === undefined || this.kind === 'knob') return; _p.copy(this.point).sub(pl.eye ?? cam.position); const h = Math.hypot(_p.x, _p.z); if (h < 0.05) return;
    const yaw = Math.atan2(-_p.x, -_p.z), pitch = Math.atan2(_p.y, h), ey = Math.atan2(Math.sin(yaw - pl.yaw), Math.cos(yaw - pl.yaw)), ep = pitch - pl.pitch, e = Math.hypot(ey * Math.cos(pitch), ep);
    if (e < VIEW_CONE) return; const k = (1 - VIEW_CONE / e) * (1 - Math.exp(-dt * 3.2)); pl.yaw += ey * k; pl.pitch = clamp(pl.pitch + ep * k, -1.5, 1.5);
  }

  /** Lets go. After a quick movement the hand follows through. */
  end() {
    const j = this.joint; if (!j) return; this.joint = null;
    if (Math.abs(this.speed) > FLICK_SPEED && this.moved > 60 && j.hand && (this.kind === 'pull' || this.kind === 'turn')) this.flick = { joint: j, t: FLICK, lead: (Math.sign(this.speed) * LEASH) / this.metres }; else j.letGo();
  }
  carryOn(dt) { const f = this.flick, j = f.joint, q = j.q + f.lead; if ((f.t -= dt) <= 0 || !j.hand || j.locked || q <= j.lo || q >= j.hi) this.stopFlick(); else j.handTo(q); }
  stopFlick() { const j = this.flick.joint; this.flick = null; j.letGo(); }
}

/** Hand travel for one mouse pixel: what is grabbed moves about as far as it would on a screen, and a little more when it is close. */
export function metresPerPixel(cam, dist, sys) {
  const h = sys.canvas?.clientHeight || 900; return Math.max((2 * dist * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2)) / h, 0.0009) * (sys.player?.sensitivity ?? 1);
}
