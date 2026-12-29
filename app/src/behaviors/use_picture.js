// Pictures on the wall: a click on one that hangs crooked sets it straight; taken off and let go in front of its nail it hangs again (behaviors/tumble.js does that), and in front of another
// nail or hook that somebody drove in (use_hammer) it hangs there. {"behavior": "use_picture"} together with "hang".
import * as THREE from 'three';
import { isHeld, note, orient, propOf, sound, v3 } from './use_common.js';
import { carries, headOf, normalOf, pegNear } from './use_peg.js';

const CROOKED = 0.018, _p = v3(), _q = new THREE.Quaternion();                     // radians one sees
export default {
  name: 'use_picture',
  setup(node, hs, sys) { this.sys = sys; this.fix = 0; this.off = [sys.events.on('drop', (e) => { if (e.node === node && !e.thrown) this.hangUp(); }), sys.events.on('grab', (e) => { if (e.node === node && !sys.told_hang) { sys.told_hang = true; note(sys, 'Let go in front of a nail and it hangs again', 4); } })]; },
  dispose() { for (const f of this.off) f(); },
  get hung() { return this.sys.tumble?.hung?.get(propOf(this.sys, this.node)) ?? null; },
  get lean() { const h = this.hung; return h?.joint ? h.lean : 0; },
  prompt(ev) { return ev?.held || ev?.tool || this.fix || Math.abs(this.lean) < CROOKED ? null : 'Straighten'; },
  interact(kind, ev) { if (kind !== 'use' || ev.held || ev.tool || Math.abs(this.lean) < CROOKED) return false; this.fix = 0.9; sound(this.sys, 'frame_off', this.node, 0.4, 1.3); return true; },
  /** One finger on the lower edge: slowly into the level, a hair past it is fine. */
  fixed(h) { if (this.fix <= 0) return; this.fix -= h; const g = this.hung, b = propOf(this.sys, this.node)?.body; if (!g?.joint || !b || isHeld(this.sys, this.node)) { this.fix = 0; return; } const a = g.lean, w = -a * 7; b.wakeUp(); b.setAngvel({ x: g.normal.x * w, y: g.normal.y * w, z: g.normal.z * w }, true); if (Math.abs(a) < 0.003 || this.fix <= 0) { b.setAngvel({ x: 0, y: 0, z: 0 }, true); this.fix = 0; this.sys.events?.emit?.('straight', { node: this.node }); } },
  hangUp() {
    const g = this.hung, r = propOf(this.sys, this.node); if (!g || g.joint || !r?.body) return; const hook = _p.copy(g.local).applyQuaternion(r.q1).add(r.p1), q = pegNear(this.sys, hook, 0.28, (x) => carries(x) && Math.abs(normalOf(x).y) < 0.3); if (!q) return; const n = normalOf(q).setY(0).normalize(); if (v3(0, 0, 1).applyQuaternion(r.q1).dot(n) < 0.3) return;
    const at = q.kind === 'hook' ? q.node.localToWorld(v3(0, -0.011, 0.006)) : headOf(q).addScaledVector(n, -0.004); at.addScaledVector(n, Math.max(0, r.bh.z - Math.max(0, at.clone().sub(q.host.localToWorld(q.p.clone())).dot(n)) + 0.001)); g.dispose(); g.nail.copy(at); g.normal.copy(n); g.level.copy(orient(v3(0, 0, 1), n, v3(0, 1, 0), v3(0, 1, 0))); _q.copy(g.level).multiply(new THREE.Quaternion().setFromAxisAngle(v3(0, 0, 1), (Math.random() - 0.5) * 0.05)); this.sys.physics.place(this.node, g.local.clone().applyQuaternion(_q).negate().add(at), _q.clone()); r.home = { p: r.p1.clone(), q: r.q1.clone() }; g.catchIt(); sound(this.sys, 'hook_on', at); this.sys.events?.emit?.('hung', { node: this.node, peg: q.node });
  },
};
