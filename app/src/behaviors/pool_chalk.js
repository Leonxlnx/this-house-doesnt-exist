// Billiard chalk. {"behavior": "pool_chalk"}. With a cue in the hand a click on the chalk rubs it on the tip; with the chalk in the hand the right button does it on a cue.
// Chalk keeps the tip from slipping off when the ball is hit away from its middle (pool_cue.js).
import * as THREE from 'three';
import { cues } from './pool_cue.js';
const _p = new THREE.Vector3(), _d = new THREE.Vector3(), _q = new THREE.Quaternion(), _t = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0);
const TIME = 1.5, ease = (t) => t * t * (3 - 2 * t);
export default {
  name: 'pool_chalk',
  setup(node, hs, sys) { this.sys = sys; this.run = null; this.half = hs.half ?? 0.011; },
  cue(node) { if (node) for (const c of cues) if (c.sys === this.sys && (c.node === node || c.owns(node))) return c; return null; },
  prompt(ev) { return ev?.held && this.cue(ev.held) ? 'Chalk the cue' : null; },
  can(ev) { return this.cue(ev?.node) ? 'Chalk the cue' : null; },
  interact(kind, ev) {
    if (kind !== 'use') return false; const c = ev.tool ? this.cue(ev.node) : this.cue(ev.held); if (!c) return false; if (this.run) return true; const r = this.sys.physics.byNode.get(this.node); if (!r?.body) return false;
    if (ev.tool) { c.chalkUp(); this.rub(); return true; }                                       // the chalk is in the hand already
    const t = r.body.translation(), q = r.body.rotation(); this.run = { cue: c, rec: r, t: 0, from: new THREE.Vector3(t.x, t.y, t.z), q: new THREE.Quaternion(q.x, q.y, q.z, q.w), rubs: 0 }; r.body.setBodyType(this.sys.RAPIER.RigidBodyType.KinematicPositionBased, true); return true;
  },
  rub() { try { this.sys.audio?.play?.('rub_pencil', { at: this.node, gain: 0.35, rate: 0.8 }); } catch { /* no sound */ } },
  /** To the tip, three turns, back to its place. */
  fixed(h) {
    const s = this.run; if (!s) return; s.t += h; const b = s.rec.body; if (!b?.isValid?.() || s.rec.held) { this.run = null; return; } const t = s.t / TIME, on = t < 0.28 ? ease(t / 0.28) : t > 0.72 ? ease(Math.max(0, 1 - t) / 0.28) : 1;
    s.cue.tip(_p, _d); _p.addScaledVector(_d, this.half); const lift = 0.06 * Math.sin(Math.PI * on); _p.sub(s.from).multiplyScalar(on).add(s.from); _p.y += lift;
    _t.setFromUnitVectors(UP, _d.negate()); _q.setFromAxisAngle(UP, Math.sin(Math.min(1, Math.max(0, (t - 0.28) / 0.44)) * Math.PI * 6) * 0.7); _t.multiply(_q); b.setNextKinematicTranslation(_p); b.setNextKinematicRotation(_q.copy(s.q).slerp(_t, on));
    const n = t < 0.3 ? 0 : Math.min(3, 1 + Math.floor((t - 0.3) / 0.14)); if (n > s.rubs) { s.rubs = n; this.rub(); if (n === 2) s.cue.chalkUp(); }
    if (t >= 1) { b.setTranslation(s.from, true); b.setRotation(s.q, true); b.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); this.run = null; }
  },
  dispose() { const s = this.run; this.run = null; if (s?.rec.body?.isValid?.()) s.rec.body.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); },
};
