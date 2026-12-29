// Bubble wand, by its name through use_table.js (asset small/out_toys, kind bubble_wand). Dip it in the open bottle ("bubble bottle"), hold the right button and blow. One dip is good for
// about ten bubbles, sometimes the film breaks before. Waving the wet wand through the air makes some too. The bubbles themselves: fx/soap.js.
import * as THREE from 'three';
import { Rub, isHeld, propOf, rng, seedOf, sound, v3 } from './use_common.js';

const RING = [0, 0.0028, -0.05], BOTTLE = /^bubble bottle$/i, _r = v3(), _f = v3(), _n = v3(), _u = v3(), _q = new THREE.Quaternion();
export default {
  name: 'use_soap',
  setup(node, hs, sys) { this.sys = sys; this.r = rng(seedOf(node) + 3); this.soap = 0; this.on = false; this.short = 0; this.wait = 0; this.t = 0; this.air = new Rub(sys, 'breath'); this.last = v3(); this.known = false; },
  dispose() { this.air.stop(); },
  /** The open bottle one points at. When it has fallen over nothing is left in it to dip into. */
  bottle(ev) { const r = ev?.node ? propOf(this.sys, ev.node) : null; if (!r || !BOTTLE.test(r.hs.name ?? '')) return null; return _u.set(0, 1, 0).applyQuaternion(r.q1).y > 0.7 ? r : null; },
  can(ev) { return this.bottle(ev) ? 'Dip it in the bubbles' : null; },
  inHand(ev) { return this.bottle(ev) ? { right: 'Dip it in the bubbles' } : this.soap > 0 ? { rightHold: 'Blow bubbles' } : { right: 'It needs soap' }; },
  dip(r) { this.soap = 7 + Math.floor(this.r() * 8); this.on = false; this.sys.fx?.soap?.(); sound(this.sys, 'water_hit', r.p1.clone(), 0.8, 1.2); return true; },
  interact(kind, ev) {
    if (kind === 'drag') return this.on; if (kind === 'release') { const was = this.on; this.on = false; return was; } if (!ev.tool || !isHeld(this.sys, this.node)) return false;
    const b = this.bottle(ev); if (b) return this.dip(b); if (this.soap <= 0) return true; if (kind === 'use') this.short = 0.7; else if (kind === 'press') this.on = true; else return false; this.wait = 0.12; this.t = 0; return true;
  },
  /** One bubble leaves the ring. */
  leave(dir, speed) {
    const small = this.r() < 0.3; this.sys.fx?.soap?.().blow({ at: _r, dir, speed, radius: small ? 0.005 + 0.005 * this.r() : 0.011 + 0.010 * this.r() });
    if (--this.soap > 0 && this.r() < 0.05) this.soap = 0;          // the film broke
  },
  update(dt) {
    const held = isHeld(this.sys, this.node), blows = held && this.soap > 0 && (this.on || this.short > 0); this.short = Math.max(0, this.short - dt); this.air.to(blows ? 0.55 : 0, this.sys.camera?.position, dt); if (!held || this.soap <= 0) { this.on = false; this.known = false; return; }
    this.node.updateWorldMatrix(true, false); _r.set(...RING).applyMatrix4(this.node.matrixWorld);
    if (blows) {
      this.t += dt; if ((this.wait -= dt) > 0) return; this.sys.camera.getWorldDirection(_f); _f.x += 0.16 * (this.r() - 0.5); _f.y += 0.05 + 0.14 * (this.r() - 0.5); _f.z += 0.16 * (this.r() - 0.5); _f.normalize();
      this.leave(_f, 0.7 + 0.6 * this.r()); this.wait = this.r() < 0.35 ? 0.05 + 0.06 * this.r() : 0.14 + 0.3 * this.r(); this.known = false; return;
    }
    // waved through the air: only when the hand really moves, 1.9 m/s and more, faster than somebody who runs with it
    if (this.known && dt > 0) { _f.subVectors(_r, this.last).divideScalar(dt); const v = _f.length(), n = Math.abs(_n.set(0, 1, 0).applyQuaternion(this.node.getWorldQuaternion(_q)).dot(_f)) / Math.max(v, 1e-6); if (v > 1.9 && v < 9 && (this.wait -= dt * (0.4 + n)) <= 0) { this.wait = 0.09 + 0.2 * this.r(); this.leave(_f.divideScalar(v), Math.min(v * 0.35, 1.4)); } }
    this.last.copy(_r); this.known = true;
  },
};
