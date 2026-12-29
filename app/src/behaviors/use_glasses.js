// Glasses fold: right button or E with them in the hand, one temple after the other, and open again. {"behavior": "use_glasses"}. Works for both ways the asset lies there (open, folded).
import * as THREE from 'three';
import { isHeld, islands, pivot, propOf, reshape, shapeOf, smooth, sound, split, touch, v3 } from './use_common.js';

const TIME = 0.24, ANGLE = 1.52;                           // seconds and radians of one temple
const _a = v3(), _q = new THREE.Quaternion(), _d = v3();
export default {
  name: 'use_glasses',
  setup(node, hs, sys) { this.sys = sys; this.ready = false; this.t = [0, 0]; this.want = 0; },
  dispose() { this.parts?.undo(); this.parts = null; },
  learn() {
    if (this.ready) return !!this.arms; this.ready = true; const list = islands(this.node), s = v3(), front = new THREE.Box3(); const long = list.filter((e) => { const q = e.box.getSize(s).toArray().sort((a, b) => b - a); return q[0] > 0.10 && q[1] < 0.05; }).sort((a, b) => b.box.getSize(s).length() - a.box.getSize(_a).length()).slice(0, 2); if (long.length < 2) return false; const arms = new Set(long); for (const e of list) if (!arms.has(e)) front.union(e.box); front.getSize(s); const dims = [0, 1, 2].sort((a, b) => s.getComponent(b) - s.getComponent(a)), X = v3().setComponent(dims[0], 1), N = v3().setComponent(dims[2], 1), c = front.getCenter(v3()), half = s.getComponent(dims[0]) / 2;
    // hinge: the end of the temple that lies at the edge of the front
    this.arms = long.map((e) => { const q = e.box.getSize(_a).toArray(), k = q.indexOf(Math.max(...q)), lo = e.box.min.getComponent(k), hi = e.box.max.getComponent(k), ends = [v3(), v3()], n = [0, 0]; for (const i of e.tris) { const x = e.xyz[i * 3 + k], j = x - lo < 0.004 ? 0 : hi - x < 0.004 ? 1 : -1; if (j >= 0) { ends[j].add(_d.set(e.xyz[i * 3], e.xyz[i * 3 + 1], e.xyz[i * 3 + 2])); n[j]++; } } ends.forEach((p, j) => p.divideScalar(Math.max(1, n[j]))); const far = (p) => { _d.copy(p).sub(c); return Math.abs(Math.abs(_d.dot(X)) - half) + Math.max(0, Math.abs(_d.dot(N)) - 0.02); }; const h = far(ends[0]) < far(ends[1]) ? 0 : 1, at = ends[h], dir = ends[1 - h].clone().sub(at), l = dir.length(); return { e, at, dir: dir.normalize(), l, side: Math.sign(_d.copy(at).sub(c).dot(X)) || 1 }; });
    const open = this.arms.every((a) => Math.abs(a.dir.dot(N)) > 0.7); this.open0 = open; this.back = open ? N.clone().multiplyScalar(Math.sign(this.arms[0].dir.dot(N))) : N.clone().multiplyScalar(Math.sign(this.arms.reduce((q, a) => q + _d.copy(a.at).addScaledVector(a.dir, a.l / 2).sub(c).dot(N), 0)) || 1); this.X = X; this.front = front; this.rec = propOf(this.sys, this.node); this.was = shapeOf(this.sys, this.rec);
    // from the pose of the model to the other one: a turn around the upright of the front
    for (const a of this.arms) { const to = open ? X.clone().multiplyScalar(-a.side) : this.back, from = a.dir, U = v3().crossVectors(X, this.back).normalize(); a.axis = U; a.turn = Math.atan2(_d.crossVectors(from, to).dot(U), from.dot(to)); a.turn = Math.sign(a.turn) * Math.min(Math.abs(a.turn), ANGLE); }
    const tag = new Map(this.arms.map((a, i) => [`${a.e.mesh.uuid}|${a.e.tris[0]}`, `arm_${i}`])); this.parts = split(this.sys, this.node, (e) => tag.get(`${e.mesh.uuid}|${e.tris[0]}`) ?? null, list); this.arms.forEach((a, i) => { a.g = pivot(this.parts[`arm_${i}`], a.at); }); return true;
  },
  get folded() { return this.want ? this.open0 : !this.open0; },
  interact(kind, ev) { if (kind !== 'use' || !ev.tool || !isHeld(this.sys, this.node) || !this.learn()) return false; this.want = this.want ? 0 : 1; this.shaped = false; return true; },
  update(dt) {
    if (!this.arms || this.shaped !== false) return; const order = this.want ? [0, 1] : [1, 0], [a, b] = order, k = dt / TIME; if (this.t[a] !== this.want) this.step(a, k); else if (this.t[b] !== this.want) this.step(b, k); else { this.shaped = true; this.shape(); }
  },
  step(i, k) { const a = this.arms[i], t = (this.t[i] = this.want ? Math.min(1, this.t[i] + k) : Math.max(0, this.t[i] - k)); a.g.quaternion.setFromAxisAngle(a.axis, a.turn * smooth(t)); touch(this.sys, a.g); if (t === this.want) sound(this.sys, 'fold', this.node, 0.8, i ? 1.06 : 1); },
  /** The front stays, the temples are thin bars where they are now. */
  shape() { const r = this.rec; if (!r?.body?.isValid?.()) return; if (!this.want) { reshape(this.sys, r, this.was); return; } const s = this.front.getSize(v3()), c = this.front.getCenter(v3()), l = [{ box: s.toArray(), at: c.toArray() }]; for (const a of this.arms) { _q.setFromAxisAngle(a.axis, a.turn); const d = _d.copy(a.dir).applyQuaternion(_q), at = _a.copy(a.at).addScaledVector(d, a.l / 2); l.push({ box: [0.005, a.l * 0.96, 0.006], at: at.toArray(), quat: new THREE.Quaternion().setFromUnitVectors(v3(0, 1, 0), d) }); } reshape(this.sys, r, l); },
};
