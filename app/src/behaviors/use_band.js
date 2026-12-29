// A rubber band (or a hair tie) between two fingers: hold the right button to pull it, let go to shoot it. {"behavior": "use_band"}. A short click only flicks it a little.
import { boxOf, clamp, isHeld, propOf, sound, touch, v3 } from './use_common.js';

const FULL = 0.55, LONG = 1.5, NARROW = 0.5, SLOW = 1.6, QUICK = 11;         // seconds to the end of its stretch, how much longer and narrower, metres a second
const _d = v3();
export default {
  name: 'use_band',
  setup(node, hs, sys) { this.sys = sys; this.t = 0; this.busy = false; this.ring = 0; this.kids = null; },
  learn() { if (this.kids) return; const b = boxOf(this.node), s = b.getSize(v3()); this.axis = s.x >= s.z ? 'x' : 'z'; this.kids = this.node.children.filter((c) => !/^col_/.test(c.userData?.name ?? c.name) && !c.userData?.overlay).map((c) => ({ c, s: c.scale.clone() })); },
  /** k: 0 at rest, 1 pulled as far as it goes; below 0 while it swings back. */
  shape(k) { const o = this.axis === 'x' ? 'z' : 'x'; for (const { c, s } of this.kids) { c.scale.copy(s); const turned = Math.abs(_d.set(1, 0, 0).applyQuaternion(c.quaternion).x) < 0.7; c.scale[turned ? o : this.axis] *= 1 + LONG * k; c.scale[turned ? this.axis : o] *= 1 - NARROW * k; } touch(this.sys, this.node); },
  interact(kind, ev) {
    if (!isHeld(this.sys, this.node)) return kind !== 'use'; if (kind === 'drag') return true; if (kind === 'press') { if (!ev.tool) return false; this.learn(); this.busy = true; this.t = 0; return true; }
    if (kind === 'release') { if (!this.busy) return false; this.busy = false; this.shoot(clamp(this.t / FULL)); return true; } return false;
  },
  shoot(k) { const { sys, node } = this, r = propOf(sys, node); if (!r?.body) return; sys.camera.getWorldDirection(_d); sys.grab.drop(); const v = SLOW + (QUICK - SLOW) * k; r.body.setLinvel({ x: _d.x * v, y: _d.y * v + 0.5, z: _d.z * v }, true); r.body.setAngvel({ x: (Math.random() - 0.5) * 30, y: (Math.random() - 0.5) * 30, z: 0 }, true); r.body.setLinearDamping(0.9); sound(sys, 'band_snap', node, 0.4 + 0.6 * k, 1.2 - 0.3 * k); this.ring = 0.3; this.from = k; },
  update(dt) {
    if (this.busy) { if (!isHeld(this.sys, this.node)) { this.busy = false; this.ring = 0.2; this.from = this.t / FULL; return; } const was = this.t; this.t = Math.min(FULL, this.t + dt); if (Math.floor(was / 0.14) !== Math.floor(this.t / 0.14)) sound(this.sys, 'band_pull', this.node, 0.5, 1 + this.t); this.shape(clamp(this.t / FULL)); return; }
    if (this.ring > 0) { this.ring = Math.max(0, this.ring - dt); const e = this.ring / 0.3; this.shape(this.ring ? (this.from ?? 0) * e * e * Math.cos((1 - e) * 26) * 0.4 : 0); }
  },
};
