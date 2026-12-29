// Toilet paper and kitchen paper. {"behavior": "use_roll"}; "sheet": length of one sheet (m). Pull at the roll (left button on one that hangs or stands, right button with the roll in the
// hand) and move the mouse: it turns, the paper hangs down; letting go tears it at the next perforation and the piece is in the hand (wipe with it, crumple it). A click takes two sheets.
import * as THREE from 'three';
import { adopt, alive, clamp, isHeld, islands, loose, mesh, pile, pivot, plain, propOf, recOf, release, sound, split, touch, v3, tapped } from './use_common.js';
import { meanUv, strip } from './use_sheet.js';

const N = 18, SPEED = 1.1, MAX = 1.3;                 // points of the hanging paper, metres per second, longest piece
const _p = v3(), _d = v3(), _g = v3(), _n = v3();
export default {
  name: 'use_roll',
  setup(node, hs, sys) { this.sys = sys; this.towel = /towel|kitchen/.test(hs.name ?? ''); this.sheet = hs.sheet ?? (this.towel ? 0.28 : 0.10); this.len = 0; this.goal = 0; this.job = false; this.angle = 0; this.left = hs.left ?? 14; this.ready = false; },
  dispose() { this.clear(); this.parts?.undo(); this.parts = null; },
  /** Axis of the roll: the side that differs from the two equal ones. The paper leaves at the front, where the person stands. */
  learn() {
    if (this.ready) return; this.ready = true; const list = islands(this.node); let big = list[0]; const s = v3(); for (const e of list) if (e.box.getSize(s).length() > big.box.getSize(_p).length()) big = e; const paper = list.filter((e) => { const q = e.box.getSize(s).toArray().sort((a, b) => b - a); return q[1] > 0.06 && q[2] > 0.05; }); const b = new THREE.Box3(); for (const e of paper.length ? paper : [big]) b.union(e.box); this.box = b; b.getSize(s); const d = [Math.abs(s.y - s.z), Math.abs(s.x - s.z), Math.abs(s.x - s.y)]; this.k = d.indexOf(Math.min(...d)); this.axis = v3().setComponent(this.k, 1); this.w = s.getComponent(this.k); this.R = (s.x + s.y + s.z - this.w) / 4; this.c = b.getCenter(v3()); this.look = meanUv(paper.length ? paper : [big]); this.look.mat ??= plain('paper_white', '#f1efe9', 0.95); this.list = list; this.keys = new Set((paper.length ? list.filter((e) => b.containsBox(e.box) || b.intersectsBox(e.box)) : [big]).map((e) => `${e.mesh.uuid}|${e.tris[0]}`));
  },
  build() { if (this.show) return; const { sys, node } = this; if (!this.parts) { this.parts = split(sys, node, (e) => (this.keys.has(`${e.mesh.uuid}|${e.tris[0]}`) ? 'roll' : null), this.list); pivot(this.parts.roll, this.c); } const g = strip(this.w * 0.985, 1, this.look.mat, { uv: this.look.uv, nx: 1, nz: N - 1 }).geometry; this.show = alive(mesh(g, this.look.mat, null, 'hanging_paper')); this.base = Float32Array.from(g.attributes.position.array); g.boundingSphere = new THREE.Sphere(v3(), 3); this.show.frustumCulled = false; sys.scene.add(this.show); adopt(sys, this.show); },
  clear() { if (!this.show) return; release(this.sys, this.show); this.show.removeFromParent(); this.show.geometry.dispose(); this.show = null; },
  prompt(ev) { return ev?.held || ev?.tool || this.left <= 0 ? null : this.towel ? 'Pull off a towel' : 'Pull off paper'; },
  interact(kind, ev) {
    if (kind === 'drag') { if (this.job) this.goal = clamp(this.goal + Math.max(0, -ev.dy) * 1.6 + Math.abs(ev.dx) * 0.6 - Math.max(0, ev.dy) * 0.3, 0, Math.min(MAX, this.left)); return true; } if (kind === 'release') { if (this.job) { if (tapped(ev) && this.goal < this.sheet) this.goal = Math.min(this.left, this.sheet * (this.towel ? 1 : 2)); this.job = false; this.tear = true; } return true; }
    if (this.left <= 0 || this.tear) return false; const tool = !!ev.tool && isHeld(this.sys, this.node); if (kind === 'use' && !ev.tool && !ev.held && propOf(this.sys, this.node)) { this.begin(); this.goal = Math.min(this.left, this.sheet * (this.towel ? 1 : 2)); this.tear = true; return true; }
    if (kind !== 'press' || !(tool || (!ev.tool && !ev.held && !propOf(this.sys, this.node)))) return false; this.begin(); this.job = true; return true;
  },
  begin() { this.learn(); this.build(); this.len = 0.012; this.goal = 0.03; this.old = 0; },
  /** The paper: leaves the roll as a tangent, then gravity bends it down. World points along the middle line. */
  draw() {
    const { node } = this; node.updateWorldMatrix(true, false); const M = node.matrixWorld, axis = _n.copy(this.axis).transformDirection(M).clone(), c = _p.copy(this.c).applyMatrix4(M).clone(), eye = _d.copy(this.sys.camera.position).sub(c); eye.addScaledVector(axis, -eye.dot(axis)); if (Math.abs(axis.y) > 0.75) eye.setY(0); if (eye.lengthSq() < 1e-6) eye.set(0, 0, 1); eye.normalize(); const tan = v3().crossVectors(axis, eye).normalize(); if (tan.y > 0.05) tan.negate(); this.spin = tan.dot(_g.crossVectors(axis, eye)) > 0 ? 1 : -1; const pts = this.pts ?? (this.pts = Array.from({ length: N }, () => [v3(), v3()])), step = this.len / (N - 1), dir = tan.clone(), at = c.addScaledVector(eye, this.R + 0.0006), stand = Math.abs(axis.y) > 0.75;
    for (let i = 0; i < N; i++) { pts[i][0].copy(at); pts[i][1].copy(eye).addScaledVector(dir, -eye.dot(dir)).normalize(); const s = (i + 1) * step; if (stand) dir.copy(tan).lerp(eye, 0.75 * clamp(s / 0.12)).normalize(); else dir.copy(tan).lerp(_g.set(0, -1, 0), clamp(s / 0.05)).normalize(); at.addScaledVector(dir, step); if (this.floor === undefined) { const f = this.sys.physics.raycast(at, _g.set(0, -1, 0), 3, { exclude: node }); this.floor = f ? f.point.y : -9; } if (at.y < this.floor + 0.004) at.y = this.floor + 0.004; }
    const P = this.show.geometry.attributes.position, B = this.base; for (let i = 0; i < P.count; i++) { const f = clamp(B[i * 3 + 2] + 0.5) * (N - 1), k = Math.min(N - 2, Math.floor(f)), t = f - k, a = pts[k], b = pts[k + 1]; _d.copy(a[0]).lerp(b[0], t).addScaledVector(axis, B[i * 3]).addScaledVector(a[1], B[i * 3 + 1]); P.setXYZ(i, _d.x, _d.y, _d.z); } P.needsUpdate = true; this.show.geometry.computeVertexNormals(); touch(this.sys, this.show); this.end = pts[N - 1][0]; this.mid = pts[N >> 1][0];
  },
  update(dt) {
    if (!this.show) return; if (!recOf(this.sys, this.node) && !this.node.parent) { this.clear(); return; } if (this.tear && !this.job) this.goal = Math.min(this.left, MAX, Math.max(1, Math.round(this.goal / this.sheet)) * this.sheet); const was = this.len; this.len = Math.min(this.goal, this.len + SPEED * dt); this.angle += (this.len - was) / this.R; this.draw(); this.parts.roll.quaternion.setFromAxisAngle(this.axis, -this.angle * this.spin); touch(this.sys, this.parts.roll); if (Math.floor(this.len / 0.035) !== Math.floor(was / 0.035)) sound(this.sys, 'roll', this.node, 0.6);
    if (this.tear && this.len >= this.goal - 1e-4) this.off();
  },
  off() {
    const { sys } = this, L = this.len, at = this.mid.clone(), towel = this.towel; this.tear = this.job = false; this.left -= L; this.floor = undefined; this.clear(); this.len = 0; sound(sys, 'tear', at, 0.8); if (this.left < 0.05 && this.parts?.roll) { this.parts.roll.scale.setScalar(0.42); this.parts.roll.scale.setComponent(this.k, 1); touch(sys, this.parts.roll); }
    const m = strip(this.w * 0.985, L, this.look.mat, { uv: this.look.uv, nx: 6, nz: Math.max(6, Math.round(L / 0.02)), curl: 0.018 }), r = loose(sys, { name: towel ? 'paper towel' : 'toilet paper sheets', mass: Math.max(0.0015, this.w * L * 0.045), mat: 'paper', meshes: [m], cols: [{ size: [this.w * 0.96, 0.0014, L * 0.97] }], pos: at, hs: { behavior: ['use_wipe', 'use_paper'], thin: true, air: 1.5, grip: { rot: [62, 0, 0], dist: 0.40 } } }); if (!r) return; pile(sys, 'towel', r.node, 12); if (!sys.grab.held) sys.grab.take(r.node); sys.events?.emit?.('sheet', { node: r.node, length: L });
  },
};
