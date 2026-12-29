// Coins. {"behavior": "use_coin"}. E with a coin in the hand: it is flipped into the air, spins, and is caught again; heads or tails is the side that lies up. The right button throws it like everything.
import { isHeld, propOf, sound, v3 } from './use_common.js';
const UP = 2.35, SPIN = 34, _a = v3(), _u = v3();
export default {
  name: 'use_coin',
  setup(node, hs, sys) { this.sys = sys; this.air = null; },
  interact(kind, ev) {
    if (kind !== 'use' || !ev.tool || !isHeld(this.sys, this.node) || this.sys.input?.down?.('Mouse2')) return false; const { sys, node } = this, r = propOf(sys, node), e = sys.camera.matrixWorld.elements; sys.grab.drop(); const k = 0.93 + Math.random() * 0.14; r.body.setLinvel({ x: 0, y: UP * k, z: 0 }, true); _a.set(e[0], 0, e[2]).normalize().multiplyScalar(SPIN * (0.8 + Math.random() * 0.4)); r.body.setAngvel({ x: _a.x, y: _a.y, z: _a.z }, true); r.body.setAngularDamping(0); this.air = { y: r.p1.y, t: 0, r }; sound(sys, 'coin', node); return true;
  },
  /** Tails are up in the asset (own +y). */
  side(r) { return _u.set(0, 1, 0).applyQuaternion(r.q1).y > 0 ? 'Tails' : 'Heads'; },
  update(dt) {
    const j = this.air; if (!j) return; j.t += dt; const { sys } = this, r = j.r; if (!r.body || r.held) { this.air = null; return; } if (j.t > 0.15 && r.lv.y < 0 && r.p1.y < j.y + 0.03) { this.air = null; r.body.setAngularDamping(0.25); if (sys.grab.held || r.p1.distanceTo(sys.camera.position) > 1.1) return; this.result = this.side(r); r.body.setAngvel({ x: 0, y: 0, z: 0 }, true); if (sys.grab.take(this.node)) { sound(sys, 'catch', this.node, 0.6, 1.5); sys.ui?.note?.(this.result, 2); sys.events?.emit?.('coin', { node: this.node, side: this.result }); } } else if (j.t > 2) this.air = null;
  },
};
