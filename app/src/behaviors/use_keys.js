// Keys on a ring: taken up by the ring, every key hangs from it and swings, they jingle. {"behavior": "use_keys"}. Right button or E without a lock in front: once around the finger.
// Locks are not done here: they look for hs.key of the thing in the hand.
import * as THREE from 'three';
import { clamp, holdAs, isHeld, islands, orient, pivot, propOf, smooth, sound, split, touch, v3 } from './use_common.js';

const G = 9.81, LEN = 0.034, DAMP = 3.2, SPIN = 0.55;            // half the length of a key as pendulum, 1/s, seconds of one turn
const _a = v3(), _b = v3(), _q = new THREE.Quaternion(), _t = new THREE.Quaternion();
export default {
  name: 'use_keys',
  setup(node, hs, sys) { this.sys = sys; this.ready = false; this.keys = []; this.v0 = v3(); this.acc = v3(); this.jerk = 0; this.mute = 0; this.spin = 0; this.off = [sys.events.on('grab', (e) => { if (e.node === node) this.up(); })]; },
  dispose() { for (const f of this.off) f(); this.parts?.undo(); this.parts = null; },
  /** The ring, its middle and its plane; everything else is sorted by its angle around the ring. */
  learn() {
    if (this.ready) return !!this.parts; this.ready = true; const list = islands(this.node), s = v3(); const round = list.filter((e) => { const q = e.box.getSize(s).toArray().sort((a, b) => b - a); return q[0] > 0.024 && q[0] < 0.045 && q[1] / q[0] > 0.86 && q[2] < 0.35 * q[0]; }).sort((a, b) => b.tris.length - a.tris.length); if (!round.length || list.length < 2) return false; const ring = round[0]; ring.box.getSize(s); const k = [0, 1, 2].sort((a, b) => s.getComponent(a) - s.getComponent(b))[0]; this.n = v3().setComponent(k, 1); this.c = ring.box.getCenter(v3()); this.u = v3().setComponent((k + 1) % 3, 1); this.w = v3().crossVectors(this.n, this.u);
    const ang = (e) => { e.box.getCenter(_a).sub(this.c); return Math.atan2(_a.dot(this.w), _a.dot(this.u)); }, rest = list.filter((e) => e !== ring && e.box.getCenter(_a).distanceTo(this.c) > 0.004).map((e) => ({ e, a: ang(e), far: e.box.getCenter(_a).distanceTo(this.c) })).sort((x, y) => y.far - x.far), groups = []; for (const x of rest) { const g = groups.find((q) => Math.abs(Math.atan2(Math.sin(q.a - x.a), Math.cos(q.a - x.a))) < 0.24); if (g) g.l.push(x.e); else groups.push({ a: x.a, l: [x.e] }); } if (!groups.length || groups.length > 9) return false;
    const tag = new Map(); groups.forEach((g, i) => { for (const e of g.l) tag.set(`${e.mesh.uuid}|${e.tris[0]}`, `key_${i}`); }); this.parts = split(this.sys, this.node, (e) => tag.get(`${e.mesh.uuid}|${e.tris[0]}`) ?? null, list); this.keys = groups.map((g, i) => ({ g: pivot(this.parts[`key_${i}`], this.c), a: g.a, x: 0, v: 0, spread: (i - (groups.length - 1) / 2) * 0.13 })); return true;
  },
  up() { this.lying = false; if (!this.learn()) return; const r = propOf(this.sys, this.node); this.v0.set(0, 0, 0); holdAs(this.sys, this.node, { rel: orient(this.n, _a.set(-0.35, 0.1, 0.93)), anchor: this.c }); sound(this.sys, 'keys', r?.p1 ?? this.node, 0.8); },
  interact(kind, ev) { if (kind !== 'use' || !ev.tool || !isHeld(this.sys, this.node) || this.spin > 0 || !this.parts) return false; if (this.sys.input?.down?.('Mouse2')) return false; this.spin = SPIN; this.rel = this.sys.interact.hand.rel.clone(); this.sys.interact.after?.(0.05, () => sound(this.sys, 'keys', this.node, 1, 1.05)); return true; },
  fixed(h) { const r = propOf(this.sys, this.node); if (!r?.body || (r.body.isSleeping() && !r.held)) { this.acc.set(0, 0, 0); return; } const l = r.body.linvel(); _a.set(l.x, l.y, l.z); _b.copy(_a).sub(this.v0).divideScalar(h); this.v0.copy(_a); this.acc.lerp(_b, 0.25); this.jerk = Math.max(this.jerk * Math.exp(-h * 14), _b.length()); },
  update(dt) {
    const r = propOf(this.sys, this.node); if (!r || !this.parts) return; const held = isHeld(this.sys, this.node); this.mute -= dt;
    if (held && this.jerk > 14 && this.mute <= 0) { this.mute = 0.16; sound(this.sys, 'key_one', r.p1, clamp(this.jerk / 70, 0.15, 1)); this.jerk *= 0.5; }
    if (this.spin > 0) { this.spin = Math.max(0, this.spin - dt); if (held) { const k = smooth(1 - this.spin / SPIN); _q.setFromAxisAngle(_a.copy(this.n), k * 2 * Math.PI); this.sys.interact.hand.rel.copy(this.rel).multiply(_q); } }
    if (!held) { if (this.lying) return; let calm = true; for (const k of this.keys) { k.x += -k.x * Math.min(1, dt * 12); k.v = 0; if (Math.abs(k.x) > 0.002) calm = false; else k.x = 0; k.g.quaternion.setFromAxisAngle(this.n, k.x); touch(this.sys, k.g); } this.lying = calm; return; }
    // the pull of the earth and of the moving hand, in the plane of the ring
    _t.copy(r.q1).invert(); _b.copy(this.acc).multiplyScalar(-1); _b.y -= G; _b.applyQuaternion(_t); const gx = _b.dot(this.u), gy = _b.dot(this.w), g = Math.hypot(gx, gy), down = Math.atan2(gy, gx); if (g > 1.2) for (const k of this.keys) { const to = down + k.spread, n = Math.max(1, Math.ceil(dt / 0.008)); for (let i = 0; i < n; i++) { const e = Math.atan2(Math.sin(to - k.a - k.x), Math.cos(to - k.a - k.x)); k.v += ((g / LEN) * 0.55 * Math.sin(clamp(e, -1.5, 1.5)) - DAMP * k.v) * (dt / n); k.x += k.v * (dt / n); } k.g.quaternion.setFromAxisAngle(this.n, k.x); touch(this.sys, k.g); }
  },
};
