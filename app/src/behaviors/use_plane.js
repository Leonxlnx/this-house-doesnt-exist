// A paper plane flies: {"behavior": ["use_target", "use_plane"]}. It is held by its keel with the nose to the front; thrown (right button, longer = harder) it glides, a little to one side,
// always to the same one, noses up when it is too fast and comes down in the grass. Too soft a throw and it just falls.
import { boxOf, clamp, holdAs, isHeld, meshesOf, orient, propOf, rng, seedOf, toNode, v3 } from './use_common.js';

const G = 9.81, FAST = 3.4, MAXG = 1.7;          // the speed at which the wings carry it (m/s), the most lift in g; the drag below gives a glide of about 1 : 6, as a folded dart has
const _v = v3(), _f = v3(), _u = v3(), _s = v3(), _w = v3(), _a = v3();
export default {
  name: 'use_plane',
  setup(node, hs, sys) { this.sys = sys; this.nose = null; this.held = false; this.fly = 0; const r = rng(seedOf(node) + 11); this.rudder = (r() - 0.5) * 0.7; this.trim = 0.02 + 0.05 * r(); },
  /** The nose is where the folded sheet gets narrow. */
  learn() {
    if (this.nose) return; const b = boxOf(this.node), s = b.getSize(v3()), k = s.x > s.z ? 'x' : 'z', o = k === 'x' ? 'z' : 'x', c = b.getCenter(v3()), wide = [0, 0]; for (const m of meshesOf(this.node)) { const M = toNode(this.node, m), P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(M); const t = (_a[k] - b.min[k]) / s[k], e = t < 0.12 ? 0 : t > 0.88 ? 1 : -1; if (e >= 0) wide[e] = Math.max(wide[e], Math.abs(_a[o] - c[o])); } } this.nose = v3(); this.nose[k] = wide[0] <= wide[1] ? -1 : 1;
  },
  update() { const h = isHeld(this.sys, this.node); if (h === this.held) return; this.held = h; if (!h) { this.fly = 6; this.wings(true); return; } this.fly = 0; this.wings(false); this.learn(); holdAs(this.sys, this.node, { rel: orient(this.nose, v3(0, 0.10, -1), v3(0, 1, 0), v3(0, 1, 0)) }); },
  /** The air of the house (behaviors/tumble.js) takes everything for a box and would stop the plane: while it flies its own wings count. A body without a face has no drag there; afterwards it is measured anew. */
  wings(on) { const r = propOf(this.sys, this.node), air = this.sys.tumble?.air; if (!r || !air?.set || on === !!this.own) return; this.own = on; if (on) air.set(r, { A: v3(), thin: 'y', face: 0, side: 0, sheet: false, areal: 1, light: true, soft: false }); else air.delete(r); },
  dispose() { this.wings(false); },
  /** Wings, tail and air. A thin wing at a small angle: lift goes with the square of the speed, the tail turns the nose into the wind. */
  fixed(h) {
    if (this.fly <= 0) { if (this.own) this.wings(false); return; } const r = propOf(this.sys, this.node), b = r?.body; if (!b || r.held || !this.nose) return; this.fly -= h; const l = b.linvel(), q = r.q1; _v.set(l.x, l.y, l.z); const v = _v.length(); if (v < 1.1) { if ((this.slow = (this.slow ?? 0) + h) > 0.35) { this.fly = 0; this.slow = 0; } return; } this.slow = 0;
    _f.copy(this.nose).applyQuaternion(q); _u.set(0, 1, 0).applyQuaternion(q); _s.crossVectors(_f, _u); const ahead = _v.dot(_f), along = ahead / v; const lift = Math.max(0, along) * Math.min(MAXG, (v / FAST) ** 2) * G; _w.copy(_v).divideScalar(v); _a.copy(_u).addScaledVector(_w, -_u.dot(_w)); if (_a.lengthSq() > 1e-6) _a.normalize();
    const drag = 0.20 + 0.075 * v, side = _v.dot(_s), sink = _v.dot(_u); b.setLinvel({ x: l.x + h * (_a.x * lift - _v.x * drag) - _s.x * side * 3 * h - _u.x * sink * 4 * h, y: l.y + h * (_a.y * lift - _v.y * drag) - _s.y * side * 3 * h - _u.y * sink * 4 * h, z: l.z + h * (_a.z * lift - _v.z * drag) - _s.z * side * 3 * h - _u.z * sink * 4 * h }, true);
    // nose into the wind and a little above it, wings level, a slow turn to its own side
    _w.y += this.trim * clamp(v / FAST, 0, 1.4); _w.normalize(); const w = _f.clone().cross(_w).multiplyScalar(7); _s.set(0, 1, 0).addScaledVector(_f, -_f.y); if (_s.lengthSq() > 1e-4) w.addScaledVector(_u.clone().cross(_s.normalize()), 3.2); w.y += this.rudder; const o = b.angvel(), k = 1 - Math.exp(-h * 14); b.setAngvel({ x: o.x + (w.x - o.x) * k, y: o.y + (w.y - o.y) * k, z: o.z + (w.z - o.z) * k }, true);
  },
};
