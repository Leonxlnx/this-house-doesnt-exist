// Cordless drill: {"behavior":"drill"} on the root (a prop), drill_trigger (press), drill_chuck (rotary), empty {"fx":"bit"} at the tip of the bit, its front (-Y in Blender) ahead.
// Hold the right button with the drill in the hand, or press the trigger with a finger. Against wood, drywall or cardboard it throws chips,
// and where the bit stays in one place it leaves a hole. A hole goes with the door or the board it is in.
import * as THREE from 'three';
import { clamp, parts, play } from './garage_util.js';
import { plain } from './use_common.js';

const TOP = 1500 / 60 * 360, REACH = 0.05, CHIPS = { wood: '#c9a26b', wood_soft: '#d9bb86', cardboard: '#a98457', drywall: '#e8e6e0' }, BIT = 0.0026, HOLES = 24;                 // degrees per second in second gear
/** A dark hole with a torn rim, on the surface: 16 corners in three rings, no two alike. */
function hole(color) {
  const P = [0, 0, 0], C = [0.012, 0.009, 0.007], I = [], rim = new THREE.Color(color).multiplyScalar(0.72), n = 16; for (const [r, wild, c] of [[BIT * 0.92, 0.05, C.slice(0, 3)], [BIT * 1.0, 0.06, [rim.r, rim.g, rim.b]], [BIT * 1.28, 0.22, [rim.r, rim.g, rim.b]]]) for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, q = r * (1 + wild * (Math.random() - 0.3)); P.push(Math.cos(a) * q, Math.sin(a) * q, 0); C.push(...c); }
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; I.push(0, 1 + i, 1 + j); for (const k of [1, 1 + n]) I.push(k + i, k + n + i, k + n + j, k + i, k + n + j, k + j); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => (i % 3 === 2 ? 1 : 0)), 3)); g.setIndex(I);
  const m = new THREE.Mesh(g, plain('hole', '#ffffff', 1, { vertexColors: true })); m.name = 'drill_hole'; m.castShadow = false; m.receiveShadow = true; m.raycast = () => {}; m.userData.castShadow = false; m.userData.overlay = true; return m;
}

export default {
  name: 'drill',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; this.p = parts(sys, node); this.chuck = this.trigger = null; this.off = []; this.finger = false; this.hand = false; this.level = 0; this.hum = null; this.chip = 0; this.tip = null; node.traverse((n) => { if (!this.tip && sys.hs(n).fx === 'bit') this.tip = n; });
    const T = sys.THREE; this.from = new T.Vector3(); this.dir = new T.Vector3(); this.q = new T.Quaternion(); this.not = { exclude: [node, ...this.p.values()] }; this.spot = new T.Vector3(1e9, 0, 0); this.deep = 0; this.holes = []; this.crumb = { at: new T.Vector3(), count: 3, size: 0.0016, speed: 0.5, color: CHIPS.wood, kind: 'wood' };
  },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; this.hum?.stop?.(); this.hum = null; for (const m of this.holes) this.fill(m); this.holes.length = 0; },
  fill(m) { try { this.sys.world?.release?.(m); } catch { /* gone */ } m.removeFromParent(); m.geometry.dispose(); },
  /** The bit turns at this place. After a quarter of a second there is a hole, unless there is one already. */
  bore(hit, color, dt) {
    if (hit.point.distanceToSquared(this.spot) > 1.6e-5) { this.spot.copy(hit.point); this.deep = 0; return; } if (this.deep > 0.25) return; if ((this.deep += dt * this.level) <= 0.25) return;
    for (const m of this.holes) if (m.getWorldPosition(this.from).distanceTo(hit.point) < BIT * 1.6) return; const m = hole(color); m.position.copy(hit.point).addScaledVector(hit.normal, 0.0004); m.quaternion.setFromUnitVectors(this.dir.set(0, 0, 1), hit.normal); this.sys.scene.add(m); if (hit.node && hit.rec?.kind !== 'static') { m.updateMatrixWorld(true); hit.node.attach(m); }
    try { this.sys.world?.adopt?.(m); } catch { /* plain material */ } this.holes.push(m); if (this.holes.length > HOLES) this.fill(this.holes.shift()); this.sys.events?.emit?.('drilled', { node: hit.node, point: hit.point });
  },
  link() {
    if (this.chuck) return true; const c = this.sys.joints?.of?.(this.p.get('drill_chuck')), t = this.sys.joints?.of?.(this.p.get('drill_trigger')); if (!c) return false; this.chuck = c; this.trigger = t ?? null;
    for (const [ev, on] of [['press', true], ['release', false]]) { const f = t?.on(ev, () => { this.finger = on; }); if (f) this.off.push(f); } return true;
  },
  interact(kind, ev) {
    if (kind === 'release') { this.hand = false; return true; } if (kind === 'drag') return this.hand;
    if (kind !== 'press' || !ev.tool || ev.held !== this.node) return false; this.hand = true; play(this.sys, 'button_down', this.node, 0.25, 1.2); return true;
  },
  update(dt) {
    if (!this.link()) return; if (this.hand && this.sys.grab?.held !== this.node) this.hand = false; const on = this.hand || this.finger, was = this.level; this.level = clamp(this.level + (on ? dt / 0.28 : -dt / 0.16)); if (this.level === 0) { if (this.hum) { this.hum.stop?.(); this.hum = null; if (was > 0) play(this.sys, 'metal_tick', this.node, 0.2, 1.3); } return; }
    this.hum ??= this.sys.audio?.loop?.('power_tool', { at: this.node, gain: 0.02, rate: 0.6 }) ?? null; let bite = 0; this.chuck.set((this.chuck.value + TOP * this.level * dt) % 36000);
    if (this.tip) { this.tip.getWorldPosition(this.from); this.tip.getWorldQuaternion(this.q); this.dir.set(0, 0, 1).applyQuaternion(this.q); this.from.addScaledVector(this.dir, -0.03); const hit = this.sys.physics.raycast(this.from, this.dir, REACH, this.not), c = hit && CHIPS[hit.rec?.mat ?? hit.mat]; if (hit) bite = 0.16; if (c && this.level > 0.5) this.bore(hit, c, dt); if (c && (this.chip -= dt) <= 0) { this.chip = 0.06; this.crumb.at.copy(hit.point); this.crumb.color = c; this.sys.fx?.crumbs?.(this.crumb); } }
    if (this.hum) { this.hum.gain = 0.22 + 0.5 * this.level; this.hum.rate = (0.55 + 0.6 * this.level) * (1 - bite); }
  },
  prompt(ev) { return ev?.tool && ev.held === this.node ? 'Hold to drill' : null; },
};
