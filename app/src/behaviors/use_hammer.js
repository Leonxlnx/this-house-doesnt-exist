// The hammer. {"behavior": "use_hammer"}. Right button (or left button with it in the hand) on a nail: one blow, the nail goes in deeper; who does not aim well bends it. Holding the button on
// a nail pulls it out with the claw. On everything else it is a knock with the weight of the head (0.6 kg at about 2.4 m/s): things jump away, glass breaks, drywall gets a dent.
import * as THREE from 'three';
import { RAD, Steer, boxOf, clamp, isHeld, lerp, orient, propOf, recOf, smooth, sound, v3 } from './use_common.js';
import { freePeg, headOf, normalOf, pegNear, pose } from './use_peg.js';

const BACK = 0.20, BLOW = 0.075, REST = 0.13, PULL = 0.42;         // seconds: swing back, forward, bounce, how long the button is held for the claw
const DEEP = { dry: 0.011, wood: 0.0075, hard: 0.0008 };
const _p = v3(), _n = v3(), _u = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
export default {
  name: 'use_hammer',
  setup(node, hs, sys) { this.sys = sys; this.steer = new Steer(sys); this.job = null; this.soft = /mallet/.test(hs.name ?? ''); },
  dispose() { if (this.steer.on) this.steer.stop(); },
  /** Face of the head, claw and direction of the handle, from the drawing: the head is where the box is widest across. */
  learn() { if (this.face) return; const b = boxOf(this.node), s = b.getSize(v3()), k = s.x >= s.z ? 0 : 2, o = k === 0 ? 2 : 0, c = b.getCenter(v3()), head = Math.abs(b.min.getComponent(k)) < Math.abs(b.max.getComponent(k)) ? -1 : 1; this.handle = v3().setComponent(k, -head); const x = head < 0 ? b.min.getComponent(k) + 0.017 : b.max.getComponent(k) - 0.017, hi = Math.abs(b.max.getComponent(o)) >= Math.abs(b.min.getComponent(o)) ? 1 : -1; const z = hi > 0 ? b.max.getComponent(o) : b.min.getComponent(o); this.out = v3().setComponent(o, hi); this.face = v3(0, c.y, 0).setComponent(k, x).setComponent(o, z); this.face.y = c.y; this.claw = this.face.clone().setComponent(o, hi > 0 ? b.min.getComponent(o) : b.max.getComponent(o)); },
  peg(ev) { return ev.point ? pegNear(this.sys, ev.point, 0.055, (q) => q.kind !== 'screw') : null; },
  can(ev) { const q = this.peg(ev); return q && q.depth < q.full - 1e-4 ? 'Hit nail' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') return true; if (kind === 'release') { const j = this.job; if (j && j.t < 0 ) { j.t = 0; } return true; } if (kind !== 'press' || !ev.tool || !isHeld(sys, node)) return false; if (this.job) return true; const s = sys.grab?.surface; if (!(ev.distance < 1.7) || (!ev.node && !s?.rec)) return false; this.learn();
    const peg = this.peg(ev), n = peg ? normalOf(peg) : ev.normal.clone(), at = peg ? headOf(peg) : ev.point.clone(), host = ev.node ? recOf(sys, ev.node) : s.rec; if (host?.node === node) return false; if (!this.steer.start(node, this.face, { speed: 7 })) return false; const right = v3(), e = sys.camera.matrixWorld.elements; right.set(e[0], e[1], e[2]);
    // the handle comes from the hand: down and to the right of the head
    const from = v3(e[4], e[5], e[6]).multiplyScalar(-0.75).addScaledVector(right, 0.5).addScaledVector(v3(e[8], e[9], e[10]), 0.3); this.job = { peg, n, at, host, node: ev.node, from, t: peg ? -1 : 0, held: 0, miss: peg ? ev.point.distanceTo(headOf(peg, _p)) : 0, done: false }; return true;
  },
  fixed(h) {
    const j = this.job; if (!j) return; const { sys, steer } = this; if (!steer.on || !isHeld(sys, this.node)) { this.job = null; if (steer.on) steer.stop(); return; }
    if (j.t < 0) { j.held += h; if (j.held > PULL && j.peg) { this.pull(j); return; } if (!sys.input?.down?.('Mouse2') && !sys.input?.down?.('Mouse0')) j.t = 0; }        // the blow comes when the button is let go or was only tapped
    const t = Math.max(0, j.t); if (j.t >= 0) j.t += h; let away, tilt; if (t < BACK) { const k = smooth(t / BACK); away = lerp(0.05, 0.17, k); tilt = lerp(12, 62, k); } else if (t < BACK + BLOW) { const k = ((t - BACK) / BLOW) ** 2; away = lerp(0.17, 0, k); tilt = lerp(62, 0, k); } else { const k = smooth((t - BACK - BLOW) / REST); away = 0.045 * Math.sin(Math.PI * k * 0.7); tilt = 14 * k; }
    if (t >= BACK + BLOW && !j.done) { j.done = true; this.hit(j); } orient(this.out, _u.copy(j.n).negate(), this.handle, j.from, _q); _n.crossVectors(this.out, this.handle).applyQuaternion(_q).normalize(); _q2.setFromAxisAngle(_n, -tilt * RAD); steer.aim(_p.copy(j.at).addScaledVector(j.n, away).addScaledVector(j.from, -0.10 * Math.sin(tilt * RAD)), _q2.multiply(_q)); steer.fixed(h);
    if (t > BACK + BLOW + REST) { steer.stop(); this.job = null; }
  },
  hit(j) {
    const { sys } = this, q = j.peg, r = propOf(sys, this.node); if (q?.node.parent) {
      if (q.bent > 0.5 || q.ground === 'hard') { sound(sys, 'nail_bent', j.at); if (q.ground === 'hard') { q.bent = Math.min(1.2, q.bent + 0.6); q.bendTo.set(Math.random() - 0.5, Math.random() - 0.5, 0).normalize(); pose(q); } sys.events?.emit?.('peg', { node: q.node, kind: q.kind, depth: q.depth, bent: true }); return; }
      const left = 1 - q.depth / q.len, bend = q.kind === 'nail' && Math.random() < clamp((j.miss - 0.010) / 0.05) * 0.7 * left + 0.03 * left; if (bend && q.depth > 0.006) { q.bent = 0.6 + 0.5 * Math.random(); q.bendTo.set(Math.random() - 0.5, Math.random() - 0.5, 0).normalize(); q.depth += 0.002; pose(q); sound(sys, 'nail_bent', j.at); sys.events?.emit?.('peg', { node: q.node, kind: q.kind, depth: q.depth, bent: true }); return; }
      const was = q.depth; q.depth = Math.min(q.full, q.depth + DEEP[q.ground] * (this.soft ? 0.5 : 1) * (0.85 + 0.35 * Math.random()) * (q.kind === 'hook' ? 0.7 : 1)); pose(q); const k = q.depth / q.len; sound(sys, 'hammer', j.at, 1, 0.92 + 0.35 * k); if (q.depth - was < 5e-4) sound(sys, 'hammer_dull', j.at, 0.7); if (q.ground === 'dry' && was < 0.02) sys.fx?.crumbs?.({ at: j.at, count: 3, size: 0.0009, speed: 0.15, color: '#e8e5dd', area: 0.004 }); sys.events?.emit?.('peg', { node: q.node, kind: q.kind, depth: q.depth, full: q.depth >= q.full - 1e-5 }); return;
    }
    const host = j.host, mat = host?.mat ?? 'drywall', push = _n.copy(j.n).negate(); try { sys.audio?.impact?.(this.soft ? 'rubber' : 'metal', mat, 2.4, j.at); } catch { /* silent */ } sound(sys, 'hammer_dull', j.at, 0.8);
    if (!host || !this.sys.physics) return; const unit = sys.panes?.of?.(host.node)?.[0]; if (unit && /glass/.test(mat)) { try { sys.panes.strike(unit, { at: j.at, dir: push.clone(), severity: 1.8 }); return; } catch { /* then the usual way */ } } if (host.kind === 'prop') { const J = ((0.6 * host.mass) / (0.6 + host.mass)) * 3.1 * (this.soft ? 0.7 : 1); if (host.breakable && !this.soft) { sys.physics.breakNode(host.node, j.at.clone(), 6); return; } sys.physics.impulse(host.node, push.multiplyScalar(J), j.at); } else if (host.joint) sys.physics.impulse(host.node, push.multiplyScalar(1.5), j.at); else if (r) try { sys.tumble?.marks?.hit?.({ ...r, mat: 'metal', mass: 0.6, lv: push.clone().multiplyScalar(4), body: null, round: false }, host, { normal: j.n, point: j.at }, 3.2); } catch { /* no mark */ }
  },
  /** The claw: a short lever and it is out. */
  pull(j) { const q = j.peg; this.job = null; this.steer.stop(); sound(this.sys, 'wood_squeak', j.at, 1); const n = normalOf(q); freePeg(q, n.multiplyScalar(0.9).add(v3(0, 0.4, 0))); this.sys.events?.emit?.('peg', { node: q.node, kind: q.kind, out: true }); },
};
