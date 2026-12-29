// Screwdriver: right button on the head of a screw (set with use_nail) and hold: it turns in, with the rhythm of a wrist; when it is all the way in the next press turns it out again, until
// it falls into the room. {"behavior": "use_screwdriver"}. On a nail or beside the screw the blade slips.
import * as THREE from 'three';
import { Steer, boxOf, isHeld, orient, recOf, sound, v3 } from './use_common.js';
import { freePeg, headOf, normalOf, pegNear, pose } from './use_peg.js';

const PITCH = 0.0030, RATE = 2.6;                          // metres per turn, turns per second in the middle of a twist
const _p = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
export default {
  name: 'use_screwdriver',
  setup(node, hs, sys) { this.sys = sys; this.steer = new Steer(sys); this.job = null; },
  dispose() { if (this.steer.on) this.steer.stop(); },
  /** Shaft along the longest side; the tip is the thin end. */
  learn() { if (this.tip) return; const b = boxOf(this.node), s = b.getSize(v3()), k = s.x >= s.z ? 0 : 2, c = b.getCenter(v3()), sg = Math.abs(b.max.getComponent(k)) > Math.abs(b.min.getComponent(k)) ? 1 : -1; this.ax = v3().setComponent(k, sg); this.tip = c.clone().setComponent(k, sg > 0 ? b.max.getComponent(k) : b.min.getComponent(k)); },
  peg(ev) { return ev.point ? pegNear(this.sys, ev.point, 0.05, (q) => q.kind === 'screw') : null; },
  can(ev) { const q = this.peg(ev); return q ? (q.depth >= q.full - 1e-4 ? 'Unscrew' : 'Turn screw in') : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') return true; if (kind === 'release') { this.stop(); return true; } if (kind !== 'press' || !ev.tool || !isHeld(sys, node)) return false; const q = this.peg(ev); if (!q) { if (ev.distance < 1.4 && (ev.node ? recOf(sys, ev.node) : sys.grab?.surface?.rec) && pegNear(sys, ev.point, 0.05)) { sound(sys, 'slip', ev.point, 0.4); return true; } return false; }
    this.learn(); if (!this.steer.start(node, this.tip, { speed: 1.6 })) return false; this.job = { q, out: q.depth >= q.full - 1e-4, t: 0, a: 0, tick: 0 }; return true;
  },
  stop() { if (this.steer.on) this.steer.stop(); this.job = null; },
  fixed(h) {
    const j = this.job; if (!j) return; const { sys, steer } = this, { q } = j; if (!steer.on || !isHeld(sys, this.node) || !q.node.parent) { this.stop(); return; } const n = normalOf(q); orient(this.ax, _p.copy(n).negate(), null, null, _q); _q2.setFromAxisAngle(this.ax, j.a); steer.aim(headOf(q, _p), _q.multiply(_q2)); steer.fixed(h); if (steer.err > 0.010) return;
    // the wrist: turn, let go, turn
    j.t += h; const w = Math.sin(j.t * Math.PI * 1.6), rate = w > 0 ? RATE * w * (j.out ? -1 : 1) : 0, d = rate * h; j.a += (rate ? d : -RATE * 0.35 * w * w * h) * 2 * Math.PI * 0.8; if (!d) return; const was = q.depth; q.depth = Math.max(0, Math.min(q.full, q.depth + d * PITCH * (q.ground === 'dry' ? 1.5 : 1))); q.turn += d * 2 * Math.PI; q.lean.multiplyScalar(1 - h * 1.5); pose(q); if ((j.tick += Math.abs(d)) > 0.22) { j.tick = 0; sound(sys, q.ground === 'wood' && q.depth > 0.02 ? 'wood_squeak' : 'screw_turn', this.node, 0.5, 0.9 + 0.3 * (q.depth / q.len)); }
    if (!j.out && was < q.full && q.depth >= q.full) { sound(sys, 'pen_click', this.node, 1, 0.8); sys.events?.emit?.('peg', { node: q.node, kind: 'screw', full: true }); this.stop(); } else if (j.out && q.depth < 0.003) { this.stop(); freePeg(q, n.multiplyScalar(0.25)); sys.events?.emit?.('peg', { node: q.node, kind: 'screw', out: true }); }
  },
};
