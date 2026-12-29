// Shared by the garage behaviours (bike, mower). No default export: the registry skips this file.
import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const DEG = 180 / Math.PI, G = 9.81, _p = new THREE.Vector3(), _s = new THREE.Vector3(), _f = new THREE.Vector3(), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _r = new THREE.Vector3(), _q = new THREE.Quaternion(), DOWN = new THREE.Vector3(0, -1, 0);
export const play = (sys, name, at, gain = 1, rate = 1) => { try { sys.audio?.play?.(name, { at, gain, rate }); } catch { /* sound is never worth a stop */ } };
/** First node below `root` for every part name. */
export function parts(sys, root) { const m = new Map(); root.traverse((n) => { const h = n === root ? null : sys.hs(n); if (h?.part && !m.has(h.part)) m.set(h.part, n); }); return m; }
/** Every collider of a thing with this shape number (Rapier: 0 ball, 10 cylinder). */
export function shapes(rec, type) { const l = []; for (const c of rec?.colliders ?? []) if (c.shapeType?.() === type) l.push(c); return l; }
export const BALL = 0, CYLINDER = 10;

/**
 * Wheels of a loose thing. The thing stands on one cylinder collider per wheel, and Rapier would drag those like sledge runners. Here they slide freely along their own
 * direction and hold sideways, as far as friction allows; the drawn wheel turns with the way it went. A wheel with a brake, or a thing that stands still, holds in every direction.
 *   wheel: {node (its joint part), R, brake: 0..1, joint, collider, grounded, w (radians per second)}
 * The direction comes from the drawn wheel, so a turned handlebar steers.
 */
export class Wheels {
  constructor(sys, node, list, { drag = 0.12, grip = 0.75 } = {}) { this.sys = sys; this.node = node; this.list = list; this.drag = drag; this.grip = grip; this.rec = null; this.tick = 0; this.speed = 0; this.moving = false; this.not = { exclude: [node, ...parts(sys, node).values()] };          // its own moving parts are no ground
    for (const w of list) { w.brake = 0; w.joint = null; w.collider = null; w.grounded = false; w.w = 0; w.low = null; } }
  /** Finds body and colliders as soon as physics has them. */
  ready() {
    if (this.rec?.body) return true; const r = this.sys.physics?.recOf?.(this.node); if (!r?.body || r.kind !== 'prop') return false; this.rec = r; const free = new Set(shapes(r, CYLINDER)); this.node.updateWorldMatrix(true, true);
    for (const w of this.list) { w.joint = this.sys.joints?.of?.(w.node) ?? null; let best = 0.05; w.node.getWorldPosition(_p); for (const c of free) { const t = c.translation(), d = Math.hypot(t.x - _p.x, t.y - _p.y, t.z - _p.z); if (d < best) { best = d; w.collider = c; } } if (w.collider) free.delete(w.collider); }
    return true;
  }
  slip(w, low) {
    if (w.low === low || !w.collider) return; w.low = low; const R = this.sys.RAPIER.CoefficientCombineRule, c = w.collider; c.setFriction(low ? 0.02 : 0.9); c.setFrictionCombineRule(low ? R.Min : R.Average); c.setEnabled(false); c.setEnabled(true);          // off and on again: Rapier keeps the friction of contacts that exist
  }
  fixed(h) {
    if (!this.ready()) return; const b = this.rec.body; if (!b.isValid?.() || b.isSleeping()) { this.speed = 0; for (const w of this.list) w.w = 0; return; }
    const lv = b.linvel(), av = b.angvel(), com = b.worldCom(), m = b.mass(), n = this.list.length; _v.set(lv.x, lv.y, lv.z); _w.set(av.x, av.y, av.z); this.speed = Math.hypot(lv.x, lv.z);
    if (this.speed > 0.045) this.moving = true; else if (this.speed < 0.018) this.moving = false; const look = this.tick++ % 6 === 0;
    for (const w of this.list) {
      const e = w.node.matrixWorld.elements; _s.set(e[0], e[1], e[2]); const l = Math.hypot(_s.x, _s.z); w.node.getWorldPosition(_p);
      if (look) w.grounded = l > 0.55 && !!this.sys.physics.raycast(_p, DOWN, w.R + 0.02, this.not);
      this.slip(w, w.grounded && this.moving && w.brake < 0.25); if (!w.grounded) { continue; }
      _s.set(_s.x / l, 0, _s.z / l); _f.set(-_s.z, 0, _s.x);                                               // axle to the left, up: the way ahead is left x up
      _r.set(_p.x - com.x, _p.y - w.R - com.y, _p.z - com.z); _r.crossVectors(_w, _r).add(_v); const side = _r.dot(_s), ahead = _r.dot(_f); w.w = ahead / w.R;
      if (!w.low) continue; const most = this.grip * m * G * h / n; let J = -clamp((side * m) / n * 0.5, -most, most); const back = -clamp((ahead * m) / n, -this.drag * m * h / n, this.drag * m * h / n);
      _r.copy(_s).multiplyScalar(J).addScaledVector(_f, back); _p.y -= w.R * 0.6; b.applyImpulseAtPoint(_r, _p, true);
    }
  }
  /** Turns the drawn wheels. A wheel in the air keeps its swing and is braked by its brake. */
  update(dt) {
    for (const w of this.list) {
      const j = (w.joint ??= this.sys.joints?.of?.(w.node) ?? null); if (!j) continue;
      if (w.grounded && this.rec?.body && !this.rec.body.isSleeping()) { if (Math.abs(w.w) > 0.02 && !j.hand) { const a = w.w * dt * DEG; j.set(j.value + a); w.rolled = a; w.was = w.w; } else { w.rolled = 0; w.was = 0; } }
      else { if (w.was) { j.v = w.was; j.wake?.(); w.was = 0; } w.rolled = 0; if (w.brake > 0.05 && j.v) j.v *= Math.exp(-dt * 14 * w.brake); }
    }
  }
}
