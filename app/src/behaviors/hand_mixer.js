// Cordless hand mixer. In the hand the right button runs it, the slide on the handle sets the speed and leaves it on. The beaters stir what they are dipped into.
// Switched on and put down it walks about on the counter. "eject" lets the beaters fall out; click with one on the mixer and it is in again.
// Parts: knob_speed (slide), btn_eject, beater_1, beater_2 (driven). hs beater_tip: end of the beaters in the frame of the mixer (Blender axes).
import { Hum, THREE, Wires, clamp, ease, partsOf, play } from './kitchen_util.js';
import { turnBy } from './appliance_util.js';

const tip = new THREE.Vector3(), at = new THREE.Vector3(), q = new THREE.Quaternion(), AXIS = new THREE.Vector3(0, 0, 1), ONE = new THREE.Vector3();

export default {
  name: 'hand_mixer',
  setup(node, hs, sys) {
    this.sys = sys; const p = (this.parts = partsOf(sys, node)); this.g = (n) => p.get(n) ?? null; this.wires = new Wires(sys); this.rate = 0; this.trigger = false; this.noise = new Hum(sys, 'mixer', node); this.splash = 0; this.walk = 0; const t = hs.beater_tip ?? [0, -0.203, 0.142]; this.tip = new THREE.Vector3(t[0], t[2], -t[1]);
    this.beaters = ['beater_1', 'beater_2'].map((n, i) => ({ node: this.g(n), dir: i ? -1 : 1, loose: null, manual: false, angle: 0, parent: null, p0: null, q0: null })).filter((k) => k.node); this.wires.on(this.g('btn_eject'), 'press', () => this.eject());
  },
  dispose() { this.wires.dispose(); this.noise.stop(); },
  get slide() { const j = this.wires.joint(this.g('knob_speed')); return j ? clamp(j.value / (j.max || 1)) : 0; },
  get held() { return this.sys.grab?.held === this.node; },

  update(dt) {
    this.wires.link(); const { sys } = this, held = this.held, s = this.slide; if (!held) this.trigger = false; const want = s > 0.1 ? 0.25 + 0.75 * s : this.trigger ? 0.55 : 0; this.rate = ease(this.rate, want, dt, want > this.rate ? 0.12 : 0.2); const r = this.rate;
    this.noise.set(r > 0.03 ? 0.14 + 0.36 * r : 0, 0.95 + 0.8 * r); if (r < 0.02) return; for (const k of this.beaters) if (!k.loose) this.spin(k, k.dir * 360 * 11 * r * dt); if (!held) this.rattle(dt, r); this.dip(dt, r);
  },
  spin(k, degrees) {
    const j = k.manual ? null : this.wires.joint(k.node); if (j) { turnBy(j, degrees); return; } k.q0 ??= k.node.quaternion.clone(); k.angle = (k.angle + degrees) % 360; k.node.quaternion.copy(k.q0).multiply(q.setFromAxisAngle(AXIS, (k.angle * Math.PI) / 180)); k.node.updateMatrix(); k.node.matrixWorldNeedsUpdate = true; this.sys.world?.touch?.(k.node);
  },
  /** Stirs the liquid the beaters stand in; at the surface it splashes. */
  dip(dt, r) {
    const { sys, node } = this, all = sys.fx?.receivers; if (!all || this.beaters.every((k) => k.loose)) return; node.updateWorldMatrix(true, false); node.localToWorld(tip.copy(this.tip));
    for (const l of all) {
      if (l.kind !== 'liquid' || l.lid) continue; const y = l.surfaceY; if (!(tip.y < y + 0.004) || tip.y < y - 0.2) continue; at.copy(tip).setY(y); if (!l.catches?.(at)) continue; l.stir = Math.max(l.stir ?? 0, 0.35 + 0.9 * r);
      if (y - tip.y < 0.03 && (this.splash -= dt) <= 0) { this.splash = 0.07 + 0.1 * Math.random(); sys.fx.splash?.({ at, speed: 0.5 + 1.1 * r, strength: 0.5, count: 4, liquid: l.liquid, spread: 1.3 }); l.add(-0.0004); } return;
    }
  },
  /** Running on the counter: small pushes, it creeps and turns. */
  rattle(dt, r) { if ((this.walk -= dt) > 0) return; this.walk = 0.05 + 0.05 * Math.random(); const b = this.sys.physics?.byNode?.get(this.node); if (!b?.body) return; this.node.getWorldPosition(at); at.x += (Math.random() - 0.5) * 0.06; at.z += (Math.random() - 0.5) * 0.06; const k = b.mass * 0.11 * r; this.sys.physics.impulse(this.node, { x: (Math.random() - 0.5) * k, y: k * 0.5, z: (Math.random() - 0.5) * k }, at); },

  eject() {
    const { sys, node } = this, phys = sys.physics; if (this.rate > 0.15 || !phys?.adopt) return; play(sys, 'button_down', node, 0.4, 0.9);
    for (const k of this.beaters) {
      if (k.loose || !k.node.parent) continue; const n = k.node; k.parent = n.parent; k.p0 = n.position.clone(); k.q0 = n.quaternion.clone(); k.manual = true; n.updateWorldMatrix(true, false); phys.remove(n, { keepNode: true }); if (!n.parent) k.parent.add(n);
      const g = new THREE.Group(); g.name = 'mixer_beater'; g.userData = { id: `${node.userData?.id ?? 'hand_mixer'}_${n.name}_out`, hs: JSON.stringify({ prop: true, mass: 0.036, mat: 'metal_thin', name: 'beater' }) }; n.matrixWorld.decompose(g.position, g.quaternion, ONE); sys.scene.add(g); g.updateMatrixWorld(true); g.attach(n); k.loose = g; phys.adopt(g);
      const out = AXIS.clone().applyQuaternion(g.quaternion).multiplyScalar(0.036 * 0.5); phys.impulse(g, { x: out.x, y: out.y, z: out.z }); play(sys, 'metal_tick', node, 0.4, 0.9 + 0.2 * Math.random());
    }
  },
  /** The beater in the hand goes back into its hole. */
  insert(g) { const k = this.beaters.find((b) => b.loose === g), { sys } = this; if (!k) return false; sys.physics.remove(g, { keepNode: true }); k.parent.attach(k.node); k.node.position.copy(k.p0); k.node.quaternion.copy(k.q0); k.node.updateMatrix(); k.node.matrixWorldNeedsUpdate = true; g.removeFromParent(); k.loose = null; sys.world?.touch?.(k.node); play(sys, 'button_up', this.node, 0.5, 0.8); return true; },

  interact(kind, ev) {
    if (ev.tool) { if (kind === 'press') { this.trigger = true; return true; } if (kind === 'release') { this.trigger = false; return true; } return kind === 'drag' && this.trigger; }
    return kind === 'use' && !!ev.held && ev.held !== this.node && this.insert(ev.held);
  },
  prompt(ev) { return ev.held && this.beaters.some((k) => k.loose === ev.held) ? 'Put the beater in' : null; },
};
