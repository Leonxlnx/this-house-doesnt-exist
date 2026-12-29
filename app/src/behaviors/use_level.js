// Spirit level: three bubbles that follow the real tilt. {"behavior": "use_level"}. Hold the right button on something: it is laid on it (on top of a picture frame, along a shelf, on the
// floor) and says how far off it is. The glass tubes sit where blender/assets/small/hand_tools.py level() puts them: along, upright and at 45 degrees.
import * as THREE from 'three';
import { RAD, Steer, adopt, boxOf, clamp, handFrame, isHeld, mesh, note, orient, plain, propOf, sound, touch, v3 } from './use_common.js';

const SPAN = 3 * RAD, VIALS = [[0, [1, 0, 0], 0.0115], [-0.078, [0, 1, 0], 0.0060], [0.078, [0.7071, 0.7071, 0], 0.0060]];          // place along, axis, how far the bubble runs to each side
const _a = v3(), _b = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
export default {
  name: 'use_level',
  setup(node, hs, sys) { this.sys = sys; this.steer = new Steer(sys); this.v = null; this.on = null; this.tilt = 0; this.still = 0; this.said = null; },
  dispose() { if (this.steer.on) this.steer.stop(); },
  build() {
    const b = boxOf(this.node), c = b.getCenter(v3()), m = plain('bubble', '#edf3c4', 0.12); this.low = v3(c.x, b.min.y, c.z); this.v = VIALS.map(([x, ax, run]) => { const g = mesh(new THREE.SphereGeometry(1, 14, 10).scale(0.0046, x ? 0.0052 : 0.0039, 0.0052), m, null, 'bubble'), axis = v3(...ax), at = v3(c.x + x, b.min.y + 0.0200, c.z); g.castShadow = false; if (x) g.quaternion.setFromUnitVectors(v3(1, 0, 0), axis); this.node.add(g); return { g, axis, at, run, x: 0, up: x ? 0 : 0.0013 }; }); adopt(this.sys, this.node);
  },
  can(ev) { return ev.node && ev.distance < 1.6 ? 'Lay level on it' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') return true; if (kind === 'release') { this.on = null; if (this.steer.on) this.steer.stop(); return true; } if (kind !== 'press' || !ev.tool || !isHeld(sys, node) || !(ev.distance < 1.6) || !ev.normal) return false; if (!this.v) this.build();
    const n = ev.normal, p = ev.point.clone(), host = propOf(sys, ev.node), along = v3(); if (n.y > 0.7) handFrame(sys, n, along); else if (host && host.bh.x > 0.05) {                                                         // something on a wall: along its upper edge, which may be crooked
      _q.copy(host.q1); let best = -1; for (const e of [v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)]) { const w = e.clone().applyQuaternion(_q), k = Math.hypot(w.x, w.z) - Math.abs(w.dot(n)); if (k > best) { best = k; along.copy(w); } } if (along.dot(handFrame(sys, n).right) < 0) along.negate(); let top = -1; for (const e of [v3(host.bh.x, 0, 0), v3(0, host.bh.y, 0), v3(0, 0, host.bh.z)]) { const w = e.applyQuaternion(_q); if (Math.abs(w.y) > top) { top = Math.abs(w.y); _b.copy(w).multiplyScalar(Math.sign(w.y)); } } const c = _a.copy(host.bc).applyQuaternion(_q).add(host.p1); const u = p.clone().sub(c).dot(along); p.copy(c).add(_b).addScaledVector(along, u * 0.5).addScaledVector(n, 0.004);
    } else { along.crossVectors(v3(0, 1, 0), n).normalize(); }
    const up = n.y > 0.7 ? n.clone() : v3().crossVectors(n, along).normalize(); if (up.y < 0) up.negate(); if (!this.steer.start(node, this.low, { speed: 2.2 })) return false; this.on = { p: p.addScaledVector(up, 0.0008).addScaledVector(n, n.y > 0.7 ? 0 : 0.0115), q: orient(v3(1, 0, 0), along, v3(0, 1, 0), up).clone(), t: 0 }; this.said = null; return true;
  },
  fixed(h) {
    const r = propOf(this.sys, this.node); if (this.on) { this.steer.aim(this.on.p, this.on.q); this.steer.fixed(h); if (!this.steer.on) this.on = null; else if (this.steer.err < 0.004) { if (!this.on.t) sound(this.sys, 'slip', this.on.p, 0.15, 0.7); this.on.t += h; } }
    if (!r?.body || (!r.awake && !this.on && this.still > 1.5)) return; if (!this.v) this.build(); const t = r.body.rotation(); _q2.set(t.x, t.y, t.z, t.w); let go = 0;
    for (const o of this.v) { const s = Math.asin(clamp(_a.copy(o.axis).applyQuaternion(_q2).y, -1, 1)), to = clamp(s / SPAN, -1, 1) * o.run, was = o.x; o.x += (to - o.x) * (1 - Math.exp(-h * 3.2)); go += Math.abs(o.x - was); if (o === this.v[0]) this.tilt = s; } this.still = go < 2e-6 ? this.still + h : 0;
    if (this.on && this.on.t > 0.9 && this.said === null) { const d = Math.abs(this.tilt) / RAD; this.said = d; note(this.sys, d < 0.25 ? 'Level' : `${d.toFixed(1)} degrees off, ${_a.set(1, 0, 0).applyQuaternion(_q2).dot(handFrame(this.sys, _b.set(0, 1, 0)).right) * this.tilt > 0 ? 'the right side' : 'the left side'} is high`, 5); this.sys.events?.emit?.('level', { node: this.node, degrees: this.tilt / RAD }); }
  },
  update() { if (!this.v || this.still > 1.6) return; for (const o of this.v) { o.g.position.copy(o.at).addScaledVector(o.axis, o.x); o.g.position.y += o.up; o.g.updateMatrix(); } touch(this.sys, this.node); },
};
