// Lighter: hold the right button and it burns; one time in eight it only sparks. On a candle (or its fire) the hand brings the flame to the wick. {"behavior": "use_lighter"}.
// Without a target the button also makes light, so a lighter is put down with the left button, it is not thrown.
import * as THREE from 'three';
import { Steer, boxOf, isHeld, islands, orient, sound, v3, wickOf, wicksNear } from './use_common.js';

const _p = v3(), _d = v3(), _q = new THREE.Quaternion();
export default {
  name: 'use_lighter',
  setup(node, hs, sys) { this.sys = sys; this.flame = null; this.on = false; this.tip = null; this.steer = new Steer(sys); this.job = null; this.near = 0; this.gas = hs.gas ?? 240; },
  dispose() { this.off(); this.flame?.dispose?.(); this.flame = null; },
  /** The hood is where the small metal parts are. */
  learn() { if (this.tip) return; const b = boxOf(this.node), s = b.getSize(v3()), a = s.x > s.y && s.x > s.z ? 0 : s.y > s.z ? 1 : 2, c = b.getCenter(v3()); let w = 0; const list = islands(this.node); for (const e of list) { const q = e.box.getSize(_p).getComponent(a); if (q < s.getComponent(a) * 0.5) w += e.box.getCenter(_d).getComponent(a) - c.getComponent(a); } const end = w > 0 ? 1 : -1; this.up = v3().setComponent(a, end); this.top = c.clone().setComponent(a, end > 0 ? b.max.getComponent(a) : b.min.getComponent(a)); this.tip = new THREE.Object3D(); this.tip.name = 'flame'; this.tip.position.copy(this.top); this.node.add(this.tip); },
  can(ev) { const w = wickOf(this.sys, ev); return w && !w.b.lit ? 'Light candle' : null; },
  strike() { const { sys } = this; this.learn(); sound(sys, 'flint', this.node); this.tip.updateWorldMatrix(true, false); sys.fx?.sparks?.({ at: _p.setFromMatrixPosition(this.tip.matrixWorld).clone(), count: 5, speed: 0.7 }); if (this.gas <= 0 || Math.random() < 0.125) return false; this.flame ??= sys.fx?.flame?.({ at: this.tip, height: 0.024, watts: 0.13, level: 0, smoke: false }) ?? null; if (this.flame) this.flame.level = 1; this.on = true; return true; },
  off() { if (this.flame) this.flame.level = 0; if (this.on) sound(this.sys, 'cap', this.node, 0.4, 1.4); this.on = false; this.job = null; this.steer.stop(); this.again = 0; },
  interact(kind, ev) { if (kind === 'drag') return true; if (kind === 'release') { this.off(); return true; } if (kind !== 'press' || !ev.tool || !isHeld(this.sys, this.node)) return false; this.held = true; const w = wickOf(this.sys, ev); if (!this.strike()) this.again = 0.3; if (w && !w.b.lit && this.steer.start(this.node, this.top, { speed: 1.4 })) this.job = { w, t: 0 }; this.press = true; return true; },
  fixed(h) { const j = this.job; if (!j) return; if (!this.steer.on || !j.w.node.parent) { this.job = null; this.steer.stop(); return; } j.t += h; const e = j.w.wick.matrixWorld.elements; _p.set(e[12], e[13] - 0.002, e[14]); _d.set(0.8, 0.35, 0).applyQuaternion(this.sys.camera.quaternion); _d.y = -0.45; _d.normalize(); _p.addScaledVector(_d, 0.004); orient(this.up, _d.negate(), null, null, _q); this.steer.aim(_p, _q); this.steer.fixed(h); if (this.on && this.steer.err < 0.012 && (this.near += h) > 0.3) { this.near = 0; j.w.b.light(true); this.job = null; this.steer.stop(); } },
  update(dt) {
    if (this.again > 0 && (this.again -= dt) <= 0 && isHeld(this.sys, this.node) && !this.strike()) this.again = 0.3; if (!this.on) return; this.gas -= dt; if (!isHeld(this.sys, this.node) || this.gas <= 0) { this.off(); return; } if (this.job) return; this.tip.updateWorldMatrix(true, false); const w = wicksNear(this.sys, _p.setFromMatrixPosition(this.tip.matrixWorld), 0.025); this.near = w ? this.near + dt : 0; if (w && this.near > 0.35) { this.near = 0; w.light(true); }
  },
};
