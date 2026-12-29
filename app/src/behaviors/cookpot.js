// Pots and pans: they hold water (from the tap, a jug), get hot on a burner, bubble, steam, boil dry, and are poured out with the right button.
// A lid ("lid_for" on the lid) keeps the steam in and rattles when it boils. Metadata: container {capacity, inner: [r bottom, r top, depth], base, content, level, profile: [[r, z], ...] of the inside, bottom to top}.
import { THREE, Wires, clamp, hsOf, myTurn, play, thermalOf } from './kitchen_util.js';

const half = new THREE.Vector3(), at = new THREE.Vector3();

export default {
  name: 'cookpot',
  setup(node, hs, sys) {
    this.sys = sys; this.wires = new Wires(sys); const c = (this.c = hs.container ?? {}), i = c.inner ?? [0.09, 0.1, 0.08], b = c.base ?? 0.004; this.profile = c.profile?.length > 1 ? c.profile : [[i[0] * 0.94, b], [i[0], b + Math.min(0.006, i[2] * 0.15)], [i[1], b + i[2]]]; this.rim = b + i[2]; this.wide = i[1]; this.liquid = null; this.lid = null; this.look = Math.random(); this.angle = 0; this.pour = false; this.rattle = 0;
    this.due = c.level > 0; if (this.due && myTurn(sys, node, true)) this.fill();
  },
  /** The liquid is made when it is needed for the first time: empty pots in a cupboard cost nothing. */
  fill() { const c = this.c; this.liquid ??= this.sys.fx?.liquid?.(this.node, { profile: this.profile, capacity: c.capacity, level: c.level ?? 0, color: c.content ?? 'water' }) ?? null; return this.liquid; },
  get held() { return this.sys.grab?.held === this.node; },
  update(dt) {
    if (!this.liquid && (this.held || (this.due && myTurn(this.sys, this.node)))) this.fill();
    const tilt = this.pour && this.held ? clamp(this.angle + 62 * dt, 0, 118) : 0; if (tilt !== this.angle) { this.angle = tilt; this.sys.grab?.tilt?.(tilt); }
    if ((this.look -= dt) <= 0) { this.look = 0.5; this.findLid(); }
    const T = this.T ?? 0; if (this.lid && T > 98 && (this.boil ?? 0) > 0.35 && (this.rattle -= dt) <= 0) { this.rattle = 0.09 + 0.25 * Math.random(); const r = this.sys.physics?.byNode?.get?.(this.lid); if (r && !r.held) { const a = Math.random() * 6.28, k = 0.045 * r.mass; this.lid.getWorldPosition(at); at.x += Math.cos(a) * this.wide * 0.8; at.z += Math.sin(a) * this.wide * 0.8; this.sys.physics.impulse(this.lid, { x: 0, y: k, z: 0 }, at); play(this.sys, 'lid_rattle', this.lid, 0.2 + 0.2 * Math.random(), 0.9 + 0.2 * Math.random()); } }
  },
  /** From the heat service, every frame while it is warm. */
  heated(T) { this.T = T; const h = thermalOf(this.sys).hot.get(this.node); if (h) { h.lid = !!this.lid; this.boil = h.boiling; } },
  findLid() {
    this.lid = null; const ph = this.sys.physics; if (!ph?.inside || !this.liquid || this.held) return; this.node.updateWorldMatrix(true, false); at.set(0, this.rim + 0.012, 0); this.node.localToWorld(at); half.set(this.wide * 0.4, 0.012, this.wide * 0.4);
    ph.inside(at, half, (rec) => { if (rec.node !== this.node && hsOf(this.sys, rec.node).lid_for) this.lid = rec.node; }); if (this.liquid) this.liquid.lid = !!this.lid;
  },
  interact(kind, ev) {
    if (!ev.tool) return false; if (kind === 'press') { if (!this.liquid || this.liquid.level < 0.004) return false; this.pour = true; return true; } if (kind === 'release') { this.pour = false; this.angle = 0; this.sys.grab?.tilt?.(0); return true; } return kind === 'drag' && this.pour;
  },
  dispose() { this.liquid?.dispose?.(); },
};
