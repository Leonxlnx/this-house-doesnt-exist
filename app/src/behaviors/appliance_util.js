// Shared by the small kitchen appliances (coffee machine, toaster, kettle, mixers, blender): power from the wall, putting a thing on its seat,
// turning driven parts, toast that gets brown. No default export: the registry skips this file.
import { THREE, clamp, hsOf, propsIn, setDown, smooth } from './kitchen_util.js';
import { Steer } from './use_common.js';

const NONE = [], a = new THREE.Vector3(), b = new THREE.Vector3(), q = new THREE.Quaternion(), box = new THREE.Box3();

/** All running behaviours with this name. */
export const named = (sys, name) => sys.interact?.registry?.named?.(name) ?? sys.byBehavior?.(name) ?? NONE;
/** The behaviour `name` on a node, or null. */
export const partner = (sys, node, name) => (node ? sys.interact?.registry?.byNode?.get(node)?.find((i) => i.behavior === name) ?? null : null);

/** Is the machine plugged in? One without a cord in the house always is. */
export function powered(sys, node) {
  const id = node?.userData?.id; if (!id) return true; for (const c of named(sys, 'appliance_cord')) if (c.of === id) return c.plugged; return true;
}

/** Liquid behaviour of a thing that pours ("pour"), with its liquid made. The lids of coffee pots and kettles have a gap for the water: they need not be open to pour. */
export function pourer(sys, node, lidded = false) { const p = partner(sys, node, 'pour'); if (!p) return null; if (lidded && p.jointNode) p.jointNode = null; p.fill?.(); return p; }

/** The hand puts what it holds down so that the origin of the thing arrives at `seat` (world), standing upright. */
export function seatOn(sys, seat) {
  const hand = sys.interact?.hand, r = hand?.rec; if (!r?.bc) return false; hand.rest(q); q.normalize(); a.copy(r.bc).applyQuaternion(q); b.set(seat.x + a.x, seat.y, seat.z + a.z); return setDown(sys, b);
}
/**
 * The way of a thing from the hand to its seat: first beside or above it, then in, and there the hand lets go. A pot under a brew head has to come from the front, a straight
 * way would hit the machine and spill the coffee. The behaviour that owns the seat calls update(dt) and fixed(h).
 */
export class Berth {
  constructor(sys) { this.sys = sys; this.steer = new Steer(sys); this.node = null; this.end = new THREE.Vector3(); this.from = new THREE.Vector3(); this.p0 = new THREE.Vector3(); this.p = new THREE.Vector3(); this.q0 = new THREE.Quaternion(); this.q1 = new THREE.Quaternion(); this.q = new THREE.Quaternion(); this.t = 0; this.T = 1; this.last = false; this.done = null; }
  /** end: where the origin of the thing goes (world). from: the place before it, 9 cm above when it is left out. quat: how it stands, else upright as it is held. done(node) at the end. */
  go(end, { from = null, quat = null, done = null } = {}) {
    const { sys } = this, n = sys.grab?.held, hand = sys.interact?.hand; if (this.node) return true; if (!n || !hand?.rec?.bc) return false; if (!this.steer.start(n, ZERO, { speed: 2 })) return seatOn(sys, end);
    this.node = n; this.done = done; this.end.copy(end); if (from) this.from.copy(from); else this.from.set(end.x, end.y + 0.09, end.z); if (quat) this.q1.copy(quat); else hand.rest(this.q1); this.q1.normalize(); this.steer.at(this.p0); this.q0.copy(this.steer.quat); this.t = 0; this.last = false; this.T = clamp(this.p0.distanceTo(this.from) / 0.5, 0.3, 1.2); return true;
  }
  update(dt) {
    if (!this.node) return; const { sys, steer: s } = this; if (!s.on || sys.grab?.held !== this.node) { this.node = null; s.stop(false); return; } this.t += dt; const u = Math.min(this.t / this.T, 1), k = u * u * (3 - 2 * u);
    if (!this.last) { this.p.lerpVectors(this.p0, this.from, k); this.q.slerpQuaternions(this.q0, this.q1, smooth(0, 0.8, u)); if (u >= 1 && (s.err < 0.012 || this.t > this.T + 0.6)) { this.last = true; this.t = 0; this.T = clamp(this.from.distanceTo(this.end) / 0.28, 0.25, 0.9); } }
    else { this.p.lerpVectors(this.from, this.end, k); this.q.copy(this.q1); if (u >= 1 && (s.err < 0.002 || this.t > this.T + 0.5)) { const n = this.node; this.node = null; s.stop(false); sys.grab.drop(); sys.physics.place?.(n, this.end, this.q1); this.done?.(n); return; } }
    s.aim(this.p, this.q);
  }
  fixed(h) { if (this.node) this.steer.fixed(h); }
  stop() { if (this.node) { this.node = null; this.steer.stop(true); } }
}
const ZERO = new THREE.Vector3();
/** The loose thing that stands at a place: its origin within `r` metres and 3 cm in height, upright, not in the hand. test: function of its hs. */
export function standing(sys, seat, r, test, self = null) {
  let best = null, d = r; box.min.set(seat.x - r, seat.y - 0.03, seat.z - r); box.max.set(seat.x + r, seat.y + 0.26, seat.z + r);
  propsIn(sys, box, (rec) => { if (rec.node === self || rec.held) return; const hs = rec.hs ?? hsOf(sys, rec.node); if (!test(hs, rec)) return; rec.node.getWorldPosition(a); const x = Math.hypot(a.x - seat.x, a.z - seat.z); if (Math.abs(a.y - seat.y) > 0.03 || x >= d) return; rec.node.getWorldQuaternion(q); if (1 - 2 * (q.x * q.x + q.z * q.z) < 0.94) return; d = x; best = rec; }); return best;
}

/** Turns an endless driven part by some degrees. */
export function turnBy(joint, degrees) { if (joint?.set) { let v = joint.value + degrees; if (v > 3600 || v < -3600) v %= 360; joint.set(v); } }

/** Toast: a thin brown skin over the meshes of the bread that gets stronger, b = 0 raw, 0.5 golden brown, 1 black. Made when it is needed for the first time. */
const crusts = new WeakMap(), PALE = new THREE.Color('#a8641f'), DARK = new THREE.Color('#2a1408');
export const toasted = (node) => crusts.get(node)?.b ?? 0;
export function toast(sys, node, b1) {
  b1 = clamp(b1); let k = crusts.get(node); if (!k) {
    if (b1 < 0.04) return; k = { b: 0, skins: [] }; crusts.set(node, k); const list = []; node.traverse((m) => { if (m.isMesh && m.geometry && !m.userData?.fx && !/^col_/.test(m.name)) list.push(m); });
    for (const m of list) {
      const s = new THREE.Mesh(m.geometry, new THREE.MeshStandardMaterial({ name: 'toast_crust', color: PALE, roughness: 0.95, transparent: true, opacity: 0.05, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
      s.name = 'toast_crust'; s.userData.fx = true; s.castShadow = false; s.raycast = () => {}; m.add(s); k.skins.push(s); try { sys.world?.adopt?.(s); } catch { /* drawn with its own material */ }
    }
  }
  if (Math.abs(b1 - k.b) < 0.012) return; k.b = b1; const t = clamp((b1 - 0.45) / 0.5); for (const s of k.skins) { const m = s.material; m.opacity = Math.min(0.94, 0.12 + 0.95 * b1); m.color?.copy(PALE).lerp(DARK, t * t * (3 - 2 * t)); }
}
