// Building bricks that click together. {"behavior": ["use_target", "use_brick"]}. A brick in the hand and a click on another one: it goes on the studs, square to it, where the person points.
// Joined bricks are one body. A click with a free hand on the top one takes it off, holding the button takes the whole thing.
import * as THREE from 'three';
import { give, isHeld, islands, propOf, recOf, reshape, sound, v3 } from './use_common.js';
const PITCH = 0.008, STUD = 0.0018, _v = v3(), _p = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4();
const info = new WeakMap();
/** What a brick is: up (own axis of the studs), studs across and along, body box, frame with y up and the origin at the middle of the underside. */
export function brickOf(node) {
  let b = info.get(node); if (b !== undefined) return b; const own = node.children.filter((c) => !info.get(c)), list = islands(node, [node, ...own].flatMap((c) => { if (c === node) return node.isMesh && !/^col_/.test(node.name) ? [node] : []; const l = []; c.traverse((m) => { if (m.isMesh && !/^col_/.test(m.name)) l.push(m); }); return l; })); if (!list.length) return null;
  const s = v3(), all = new THREE.Box3(), knobs = list.filter((e) => { e.box.getSize(s); const l = [s.x, s.y, s.z].sort((p, q) => p - q); return l[0] < 0.0024 && l[1] > 0.0040 && l[2] < 0.0054; }), rest = list.filter((e) => !knobs.includes(e)); for (const e of rest) all.union(e.box); if (all.isEmpty()) { info.set(node, null); return null; } const c = all.getCenter(v3()), size = all.getSize(v3());
  const up = v3(0, 1, 0); if (knobs.length) { const m = v3(); for (const e of knobs) m.add(e.box.getCenter(s)); m.divideScalar(knobs.length).sub(c); const k = [Math.abs(m.x) / size.x, Math.abs(m.y) / size.y, Math.abs(m.z) / size.z], a = k[0] > k[1] && k[0] > k[2] ? 0 : k[1] > k[2] ? 1 : 2; up.set(0, 0, 0).setComponent(a, Math.sign(m.getComponent(a)) || 1); }
  const frame = new THREE.Quaternion().setFromUnitVectors(v3(0, 1, 0), up); _q.copy(frame).invert(); const h = size.clone().applyQuaternion(_q); h.set(Math.abs(h.x), Math.abs(h.y), Math.abs(h.z)); const origin = c.clone().addScaledVector(up, -h.y / 2), m = new THREE.Matrix4().compose(origin, frame, v3(1, 1, 1)); b = { up, h: h.y, w: h.x, d: h.z, nx: Math.max(1, Math.round(h.x / PITCH)), nz: Math.max(1, Math.round(h.z / PITCH)), frame: m, inv: m.clone().invert(), box: { size: size.clone(), at: c } }; info.set(node, b); return b;
}
const isBrick = (sys, n) => /^brick/.test(sys.hs?.(n)?.name ?? '');
/** All bricks of a joined body with their matrix to its root: [[node, matrix]]. */
function family(root) { const out = []; const visit = (n, m) => { if (n !== root && !n.userData.joined) return; out.push([n, m]); for (const c of n.children) if (c.userData.joined) { c.updateMatrix(); visit(c, m.clone().multiply(c.matrix)); } }; visit(root, new THREE.Matrix4()); return out; }
export default {
  name: 'use_brick',
  setup(node, hs, sys) { this.sys = sys; this.mass0 = hs.mass ?? 0.002; },
  /** The brick of the body the person points at. */
  part(ev) { let n = ev.node; const p = ev.point; if (!p) return n; let best = this.node, d = 1e9; for (const [q, m] of family(this.node)) { const b = brickOf(q); if (!b) continue; _p.copy(p); this.node.worldToLocal(_p).applyMatrix4(_m.copy(m).invert()).sub(b.box.at); const e = Math.max(Math.abs(_p.x) - b.box.size.x / 2, Math.abs(_p.y) - b.box.size.y / 2 - 0.002, Math.abs(_p.z) - b.box.size.z / 2); if (e < d) { d = e; best = q; } } n = best; return n; },
  top(n) { return n !== this.node && !n.children.some((c) => c.userData.joined); },
  prompt(ev) { if (ev?.held) return isBrick(this.sys, ev.held) && propOf(this.sys, ev.held) ? 'Click it on' : null; if (!this.node.children.some((c) => c.userData.joined)) return null; return this.top(this.part(ev)) ? 'Take off brick' : null; },
  interact(kind, ev) {
    if (kind !== 'use' || ev.tool || isHeld(this.sys, this.node)) return false; if (ev.held) return isBrick(this.sys, ev.held) && this.join(ev.held, ev); const n = this.part(ev); return this.top(n) ? this.split(n) : false;
  },
  /** Where the held brick would sit: matrix to the brick below it, or null. */
  seat(below, node, ev) {
    const A = brickOf(below), B = brickOf(node); if (!A || !B) return null; const wa = below.matrixWorld.clone().multiply(A.frame), wb = node.matrixWorld.clone().multiply(B.frame), rel = wa.clone().invert().multiply(wb); rel.decompose(_v, _q, _p); const f = v3(1, 0, 0).applyQuaternion(_q), yaw = Math.round(Math.atan2(-f.z, f.x) / (Math.PI / 2)) * (Math.PI / 2), turned = Math.abs(Math.sin(yaw)) > 0.5, nx = turned ? B.nz : B.nx, nz = turned ? B.nx : B.nz;
    // stud raster: with an odd difference of the numbers of studs the middles are half a stud apart. At least one stud must hold
    const p = ev.point.clone().applyMatrix4(wa.clone().invert()), snap = (x, a, b) => { const o = ((a - b) % 2) * 0.5, lim = (a + b) / 2 - 1; return Math.max(-lim, Math.min(lim, Math.round(x / PITCH - o) + o)) * PITCH; }; return new THREE.Matrix4().compose(v3(snap(p.x, A.nx, nx), A.h, snap(p.z, A.nz, nz)), _q2.setFromAxisAngle(v3(0, 1, 0), yaw), v3(1, 1, 1)).premultiply(A.frame).multiply(B.inv);
  },
  join(node, ev) {
    const { sys } = this, below = this.part(ev), rec = propOf(sys, node); if (!rec) return false; below.updateWorldMatrix(true, false); node.updateWorldMatrix(true, false); const M = this.seat(below, node, ev); if (!M) return false;
    // is something there already?
    const to = family(this.node).find(([n]) => n === below)[1].clone().multiply(M), mine = family(this.node).map(([n, m]) => this.bounds(n, m)), its = family(node).map(([n, m]) => this.bounds(n, to.clone().multiply(m))); if (its.some((a) => mine.some((b) => a.min.x < b.max.x - 5e-4 && a.max.x > b.min.x + 5e-4 && a.min.y < b.max.y - 5e-4 && a.max.y > b.min.y + 5e-4 && a.min.z < b.max.z - 5e-4 && a.max.z > b.min.z + 5e-4))) { sys.ui?.note?.('No room there', 1.5); return true; }
    const mass = rec.mass; sys.physics.remove(node, { keepNode: true }); below.add(node); node.userData.joined = mass; M.decompose(node.position, node.quaternion, node.scale); node.updateMatrixWorld(true); this.shape(mass); sound(sys, 'brick_on', node.getWorldPosition(v3())); sys.events?.emit?.('brick', { node, on: below, count: family(this.node).length }); return true;
  },
  bounds(n, m) { const b = brickOf(n); return new THREE.Box3().setFromCenterAndSize(b.box.at, b.box.size).applyMatrix4(m); },
  shape(more) { const r = recOf(this.sys, this.node); if (r?.body) reshape(this.sys, r, family(this.node).map(([n, m]) => { const b = brickOf(n), q = new THREE.Quaternion(), p = v3(); m.decompose(p, q, _v); const at = b.box.at.clone().applyQuaternion(q).add(p); return { box: b.box.size.toArray(), at: at.toArray(), quat: q }; }), { mass: Math.max(0.0015, r.mass + more) }); },
  split(n) { const { sys } = this, m = n.userData.joined; n.userData.joined = 0; sys.scene.attach(n); this.shape(-m); n.position.y += STUD + 0.0004; n.updateMatrixWorld(true); const r = sys.physics.adopt(n); sound(sys, 'brick_off', n.getWorldPosition(v3())); if (r) give(sys, r, v3(0, 0.3, 0)); return true; },
};
