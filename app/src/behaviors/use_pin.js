// Push pins and thumb tacks. {"behavior": "use_pin"}. In the hand, right button on a wall, a board, a box or wood: it goes in. Over a sheet that lies or hangs there it holds the sheet.
// A sheet in the hand, click on a pin that sits in a wall: it hangs on this pin. When the pin is pulled out, what it held falls.
import * as THREE from 'three';
import { boxOf, carryStuck, hostOf, isHeld, isPaper, meshesOf, note, orient, propOf, recOf, sound, stickTo, tapped, toNode, unstick, v3 } from './use_common.js';
import { groundOf } from './use_peg.js';
import { stickOn } from './use_sticky.js';

const _a = v3(), _n = v3(), _q = new THREE.Quaternion();
const thin = (r) => isPaper(r) && r.kind === 'prop' && r.mass < 0.06 && Math.min(r.bh.x, r.bh.y, r.bh.z) < 0.004;
export default {
  name: 'use_pin',
  setup(node, hs, sys) { this.sys = sys; this.ready = false; this.holds = []; this.off = sys.events?.on?.('grab', (e) => { if (e.node === node) this.free(); else this.holds = this.holds.filter((n) => n !== e.node); }); },
  dispose() { this.off?.(); this.free(); unstick(this.sys, this.node, false); },
  free() { const l = this.holds.splice(0); if (l.length) sound(this.sys, 'pin_in', this.node, 0.6, 1.3); for (const n of l) unstick(this.sys, n); },
  /** Head and point: along the axis whose two ends differ most in thickness (a tack stands on its head, a pin lies on its side). */
  learn() {
    if (this.ready) return; this.ready = true; const pts = []; for (const m of meshesOf(this.node)) { const M = toNode(this.node, m), P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) pts.push(v3().fromBufferAttribute(P, i).applyMatrix4(M)); } const b = new THREE.Box3().setFromPoints(pts), s = b.getSize(v3()); let best = null;
    for (const k of ['x', 'y', 'z']) { const end = [[], []]; for (const p of pts) { const t = (p[k] - b.min[k]) / s[k]; if (t < 0.12) end[0].push(p); else if (t > 0.88) end[1].push(p); } const mid = end.map((l) => l.reduce((q, p) => q.add(p), v3()).divideScalar(l.length || 1)), r = end.map((l, i) => Math.max(0, ...l.map((p) => p.distanceTo(mid[i])))), d = Math.abs(r[0] - r[1]); if (!best || d > best.d) best = { d, head: mid[r[0] > r[1] ? 0 : 1], tip: mid[r[0] > r[1] ? 1 : 0] }; }
    this.tip = best.tip; this.head = best.head; this.ax = best.tip.clone().sub(best.head); this.len = this.ax.length(); this.ax.normalize(); this.deep = Math.min(0.0075, this.len * 0.72);
  },
  spot(ev) { if (!ev?.point || !(ev.distance < 1.7) || !ev.normal) return null; const s = this.sys.grab?.surface, rec = ev.node ? recOf(this.sys, ev.node) ?? s?.rec : s?.rec; return !rec || rec.node === this.node || (rec.kind === 'prop' && rec.mass < 0.0005) ? null : rec; },
  can(ev) { const r = this.spot(ev); if (!r) return null; return thin(r) ? 'Pin down' : groundOf(r, ev.normal) === 'hard' ? null : 'Pin'; },
  prompt(ev) { const r = ev?.held ? propOf(this.sys, ev.held) : null; return r && thin(r) && hostOf(this.node) ? 'Hang on the pin' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') return true; if (kind === 'release') { const w = this.wait; this.wait = null; if (w && tapped(ev)) this.push(w); return true; }
    if (kind === 'use' && !ev.tool && ev.held) { const r = propOf(sys, ev.held); if (!r || !thin(r) || !hostOf(node)) return false; return this.hang(r); }
    if (!ev.tool || !isHeld(sys, node)) return false; if (kind === 'press') { if (!this.spot(ev)) return false; this.wait = ev; return true; } return kind === 'use' && !sys.input?.down?.('Mouse2') ? this.push(ev) : false;
  },
  push(ev) {
    const { sys, node } = this; let host = this.spot(ev), sheet = null; if (!host) return false; const d = _a.copy(ev.normal).negate().clone();
    if (thin(host)) { sheet = host; const on = hostOf(sheet.node), hit = on ? null : sys.physics.raycast(ev.point.clone().addScaledVector(ev.normal, 0.004), d, 0.06, { exclude: [node, sheet.node] }); host = on ? recOf(sys, on) ?? hit?.rec : hit?.rec; if (!host) return false; } if (groundOf(host, ev.normal) === 'hard') { note(sys, 'Too hard for a pin'); sound(sys, 'slip', ev.point, 0.5, 1.4); return true; }
    this.learn(); if (isHeld(sys, node)) sys.grab.drop(); const lean = v3((Math.random() - 0.5) * 0.16, (Math.random() - 0.5) * 0.16, (Math.random() - 0.5) * 0.16), dir = _n.copy(d).add(lean).normalize(), q = orient(this.ax, dir, null, null, _q).clone(), p = ev.point.clone().addScaledVector(d, this.deep).sub(this.tip.clone().applyQuaternion(q)); sys.physics.place(node, p, q);
    if (sheet && !hostOf(sheet.node)) stickTo(sys, sheet.node, host.node, { quiet: true }); if (sheet) this.holds.push(sheet.node); stickTo(sys, node, host.node, { quiet: true }); sound(sys, 'pin_in', ev.point); this.normal = ev.normal.clone(); return true;
  },
  /** The sheet hangs from its upper edge, never quite straight. */
  hang(r) {
    const { sys, node } = this, host = hostOf(node), pin = propOf(sys, node), n = this.normal ?? v3(0, 0, 1), b = boxOf(r.node), high = b.max.z - b.min.z, turn = (Math.random() - 0.5) * 0.14, wall = Math.abs(n.y) < 0.6; const top = pin.p1.clone().add(_a.copy(this.tip).applyQuaternion(pin.q1)).addScaledVector(n, this.deep), down = wall ? v3(0, -1, 0) : v3(0, 0, 1); down.addScaledVector(n, -down.dot(n)).normalize().applyAxisAngle(n, turn);
    if (!stickOn(sys, r.node, top.addScaledVector(down, high / 2 - 0.012), n, host, { turn, up: wall ? null : down.clone().negate() })) return false; this.holds.push(r.node); return true;
  },
  fixed() { carryStuck(this.sys); },
};
