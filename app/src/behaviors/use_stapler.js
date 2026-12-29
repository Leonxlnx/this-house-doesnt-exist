// The stapler staples. {"behavior": ["gadget_desk", "use_stapler"]}: gadget_desk has the arm and its click, this part has the paper.
//   stapler in the hand, right button on paper: the other hand lifts the sheets a little, the mouth goes over the edge, all sheets that lie there are joined.
//   paper in the hand, click on the standing stapler: the corner of the paper goes in and gets its staple.
import * as THREE from 'three';
import { Steer, boxOf, carryStuck, isHeld, isPaper, later, loose, mesh, orient, pile, plain, propOf, recOf, sound, stickTo, v3, hostOf, note, weigh } from './use_common.js';

const MOUTH = v3(-0.062, 0.0085, 0), LIFT = 0.012, ALL = 50, REACH = 0.1;             // anvil in the frame of the stapler; staples left; how far from the edge the throat reaches
const _p = v3(), _n = v3(), _q = new THREE.Quaternion(), _d = v3(), _w = v3();
let wire = null;
/** One closed staple: 12.7 mm of flat wire on top. Along its own x. */
export function staple() { wire ??= new THREE.BoxGeometry(0.0127, 0.0005, 0.0006); const m = mesh(wire, plain('staple', '#b9bcc0', 0.3, { metalness: 0.9 }), null, 'staple'); m.userData.overlay = true; m.castShadow = false; return m; }
export default {
  name: 'use_stapler',
  setup(node, hs, sys) { this.sys = sys; this.left = hs.left ?? ALL; this.steer = new Steer(sys); this.job = null; this.arm = null; node.traverse((n) => { if (sys.hs?.(n)?.part === 'arm') this.arm = n; }); },
  dispose() { this.release(); if (this.steer.on) this.steer.stop(); },
  squeeze() { const j = this.arm && this.sys.joints?.of?.(this.arm); if (j?.finger) { j.finger(true, 0.9); later(this.sys, 0.12, () => j.finger(false)); } sound(this.sys, 'staple', this.node); },
  sheet(ev) { const r = recOf(this.sys, ev?.node); if (!r || r.kind !== 'prop' || !isPaper(r) || r.held || !(ev.distance < 1.6) || !(ev.normal?.y > 0.8) || r.bh.y > 0.006) return null; return r; },
  can(ev) { return this.left > 0 && this.sheet(ev) ? 'Staple' : null; },
  prompt(ev) { const r = ev?.held ? propOf(this.sys, ev.held) : null; return r && isPaper(r) && r.bh.y < 0.006 && this.left ? 'Staple' : null; },
  /** Sheets below a point, from the top down: at most as many as go through one staple (20). */
  stack(rec, point) { const out = [rec], seen = [this.node, rec.node]; _p.copy(point); for (let i = 0; i < 20; i++) { const hit = this.sys.physics.raycast(_p.setY(point.y + 0.004), _d.set(0, -1, 0), 0.03, { exclude: seen }), r = hit?.rec; if (!r || r.kind !== 'prop' || !isPaper(r) || r.bh.y > 0.006 || r.held) break; out.push(r); seen.push(r.node); } return out; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag' || kind === 'release') return true;
    if (kind === 'use' && !ev.tool && ev.held) { const r = propOf(sys, ev.held); if (!r || !isPaper(r) || r.bh.y > 0.006 || !this.left) return false; return this.feed(r); }
    if (!ev.tool || !isHeld(sys, node)) return false; if (kind === 'use') { if (sys.input?.down?.('Mouse2')) return false; this.squeeze(); if (this.left) { this.left--; this.spit(); } return true; } if (kind !== 'press' || this.job) return false; const r = this.sheet(ev); if (!r || !this.left) return false;
    // the nearest edge within the throat; farther in the stapler does not reach
    const b = boxOf(r.node), l = r.node.worldToLocal(ev.point.clone()), x = Math.min(l.x - b.min.x, b.max.x - l.x), z = Math.min(l.z - b.min.z, b.max.z - l.z), a = x < z ? 'x' : 'z', s = l[a] - b.min[a] < b.max[a] - l[a] ? -1 : 1, in0 = 0.008; if (Math.min(x, z) > REACH) l[a] = s < 0 ? b.min[a] + REACH : b.max[a] - REACH; if (Math.min(x, z) < in0) l[a] = s < 0 ? b.min[a] + in0 : b.max[a] - in0; const out = v3(); out[a] = s; out.transformDirection(r.node.matrixWorld); const point = r.node.localToWorld(l), list = this.stack(r, point); if (!this.steer.start(node, MOUTH, { speed: 1.2 })) return false;
    this.job = { kind: 'over', t: 0, list, base: list.map((q) => q.p1.clone()), quat: list.map((q) => q.q1.clone()), point, out, done: false }; for (const q of list) weigh(sys, q, false); return true;
  },
  /** Paper from the hand into the standing stapler. */
  feed(r) { const { sys, node } = this, b = boxOf(r.node), corner = v3(b.min.x + 0.014, (b.min.y + b.max.y) / 2, b.min.z + 0.014); const st = new Steer(sys); if (!st.start(r.node, corner, { speed: 1 })) return false; this.job = { kind: 'feed', t: 0, steer: st, rec: r, corner, done: false }; void node; return true; },
  /** The staple itself. dir: along the wire, world. */
  put(rec, point, normal, dir) { const m = staple(); rec.node.updateWorldMatrix(true, false); _q.setFromRotationMatrix(new THREE.Matrix4().makeBasis(dir, normal, _w.crossVectors(dir, normal))); m.quaternion.copy(rec.node.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(_q)); m.position.copy(rec.node.worldToLocal(_p.copy(point).addScaledVector(normal, 0.0003))); rec.node.add(m); this.sys.world?.adopt?.(m); this.left--; (rec.staples ??= []).push(m); if (!this.left) this.sys.ui?.note?.('The stapler is empty', 3); return m; },
  spit() { const r = loose(this.sys, { name: 'staple', mass: 0.0015, mat: 'metal', meshes: [staple()], cols: [{ size: [0.0127, 0.0012, 0.006], at: [0, 0, 0] }], pos: this.node.localToWorld(v3(-0.066, 0.006, 0)) }); if (r) { r.node.children[0].userData.overlay = false; pile(this.sys, 'staple', r.node, 12); } },
  release() { const j = this.job; this.job = null; if (!j) return; if (j.list) for (const q of j.list) if (q.body && !hostOf(q.node)) weigh(this.sys, q, true); j.steer?.stop(); },
  fixed(h) {
    carryStuck(this.sys); const j = this.job; if (!j) return; const { sys } = this; j.t += h;
    if (j.kind === 'feed') { if (!j.steer.on || !this.node.parent) { this.release(); return; } this.node.updateWorldMatrix(true, false); _n.set(0, 1, 0).transformDirection(this.node.matrixWorld); _d.set(-1, 0, 0).transformDirection(this.node.matrixWorld); _p.copy(MOUTH).applyMatrix4(this.node.matrixWorld); if (j.t < 0.3) _p.addScaledVector(_d, 0.05 * (1 - j.t / 0.3)); orient(v3(0, 1, 0), _n, v3(-1, 0, -1), _w.copy(_d).negate(), _q); j.steer.aim(_p, _q); j.steer.fixed(h); if (!j.done && j.t > 0.42 && j.steer.err < 0.01) { j.done = true; this.squeeze(); this.put(j.rec, _p, _n, _w.crossVectors(_d, _n).clone()); } if (j.t > 0.75) this.release(); return; }
    if (!this.steer.on) { this.release(); return; } const k = Math.min(1, j.t / 0.18), up = j.t > 0.6 ? Math.max(0, 1 - (j.t - 0.6) / 0.16) : k * k * (3 - 2 * k);
    j.list.forEach((q, i) => { if (q.body && !q.held) sys.physics.place(q.node, _p.copy(j.base[i]).setY(j.base[i].y + LIFT * up), j.quat[i]); });
    const far = j.t < 0.2 ? 0.06 : j.t < 0.34 ? 0.06 * (1 - (j.t - 0.2) / 0.14) : j.t > 0.62 ? 0.4 * (j.t - 0.62) : 0; _p.copy(j.point); _p.y += LIFT * Math.max(up, 0.05) - 0.0006 * j.list.length; _p.addScaledVector(j.out, far); orient(v3(-1, 0, 0), _d.copy(j.out).negate(), v3(0, 1, 0), v3(0, 1, 0), _q); this.steer.aim(_p, _q); this.steer.fixed(h);
    if (!j.done && j.t > 0.44) { j.done = true; this.squeeze(); const top = j.list[0], low = j.list[j.list.length - 1]; this.put(top, _p.copy(j.point).setY(j.point.y + LIFT * up), v3(0, 1, 0), _w.crossVectors(j.out, v3(0, 1, 0)).normalize().clone()); j.count = j.list.length; this.count = j.count; if (low !== top) for (const q of j.list) if (q !== low && q.body) j.join = low; }
    if (j.t > 0.8) { const low = j.join; j.list.forEach((q, i) => { if (q.body) sys.physics.place(q.node, j.base[i], j.quat[i]); }); this.steer.stop(); this.release(); if (low?.body) for (const q of j.list) if (q !== low && q.body) stickTo(sys, q.node, low.node, { quiet: true }); }
  },
};
