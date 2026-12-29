// A box of tissues: a click pulls one out, the next one comes up in the slot. {"behavior": "use_tissue"}; "count": how many are left (default by the seed, a new box has 85).
// The tissue in the hand is soft paper: wipe with it (right button on a surface), crumple it (hold), throw it away.
import * as THREE from 'three';
import { islands, loose, pile, pivot, propOf, seedOf, smooth, sound, split, touch, v3 } from './use_common.js';
import { meanUv, meshOfSoup } from './use_sheet.js';

const W = 0.205, PULL = 0.16, NEXT = 0.30;           // metres of the tissue, seconds until it is out, until the next one stands up
const _p = v3();
/** Hanging from two fingers at its middle: four soft folds. Origin at the fingers, y up. */
export function hanging(mat, uv, seed = 1, w = W) {
  const n = 14, P = [], at = (i, j) => { const u = (i / n - 0.5) * 2, v = (j / n - 0.5) * 2, r = Math.hypot(u, v), a = Math.atan2(v, u), fold = 0.24 + 0.11 * Math.cos(4 * a + seed) + 0.05 * Math.cos(7 * a - seed * 2), s = (w / 2) * r, out = s * (fold + 0.10 * r); return [out * Math.cos(a), -s * 0.90 + 0.004 * Math.sin(9 * a + seed) * r + 0.002, out * Math.sin(a)]; }; for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) P.push(at(i, j));
  return [1, -1].map((side) => { const p = [], t = []; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const a = i * (n + 1) + j, b = a + n + 1, q = [a, a + 1, b, b, a + 1, b + 1]; if (side < 0) q.reverse(); for (const k of q) { p.push(P[k][0], P[k][1] - (side < 0 ? 0.0003 : 0), P[k][2]); t.push(uv[0], uv[1]); } } return meshOfSoup({ p, t, mat }, 'tissue'); });
}
export default {
  name: 'use_tissue',
  setup(node, hs, sys) { this.sys = sys; this.left = hs.count ?? 6 + (seedOf(node) % 60); this.t = -1; this.ready = false; this.n = 0; },
  dispose() { this.parts?.undo(); this.parts = null; },
  /** The tissue in the slot: what stands higher than the box. */
  learn() { if (this.ready) return !!this.sail; this.ready = true; const list = islands(this.node), s = v3(), big = list.reduce((a, b) => (b.box.getSize(s).length() > a.box.getSize(_p).length() ? b : a)), top = big.box.max.y; this.top = top; this.sail = list.filter((e) => e.box.max.y > top + 0.015 && e.box.min.y > top - 0.05); if (!this.sail.length) { this.sail = null; this.left = 0; return false; } this.look = meanUv(this.sail); this.list = list; return true; },
  prompt(ev) { return ev?.held || ev?.tool || (this.ready && !this.sail) || this.left <= 0 ? null : 'Take tissue'; },
  interact(kind, ev) {
    if (kind !== 'use' || ev.held || ev.tool || this.t >= 0 || !this.learn() || this.left <= 0) return false; const { sys, node } = this; if (!this.parts) { const keys = new Set(this.sail.map((e) => `${e.mesh.uuid}|${e.tris[0]}`)); this.parts = split(sys, node, (e) => (keys.has(`${e.mesh.uuid}|${e.tris[0]}`) ? 'sail' : null), this.list); const c = new THREE.Box3(); for (const e of this.sail) c.union(e.box); pivot(this.parts.sail, _p.set((c.min.x + c.max.x) / 2, this.top - 0.012, (c.min.z + c.max.z) / 2)); this.rest = this.parts.sail.position.clone(); }
    this.t = 0; sound(sys, 'tissue', ev.point ?? node); const r = propOf(sys, node); r?.body?.applyImpulse({ x: 0, y: Math.min(0.10, r.mass * 0.35), z: 0 }, true); return true;             // the light box hops a little with it
  },
  update(dt) {
    if (this.t < 0) return; const { sys } = this, g = this.parts.sail, was = this.t; this.t += dt; if (this.t < PULL) { const k = smooth(this.t / PULL); g.position.copy(this.rest); g.position.y += 0.085 * k; g.scale.set(1 + 0.2 * k, 1 + 0.35 * k, 1 + 0.2 * k); touch(sys, g); return; }
    if (was < PULL) { this.left--; g.scale.setScalar(0.02); g.position.copy(this.rest); touch(sys, g); this.free(); if (this.left <= 0) { g.visible = false; touch(sys, g); this.t = -1; return; } }
    const k = smooth((this.t - PULL) / NEXT); g.scale.set(0.5 + 0.5 * k, 0.15 + (0.75 + 0.2 * ((this.n * 0.618) % 1)) * k, 0.5 + 0.5 * k); g.rotation.y = this.n * 2.1; touch(sys, g); if (k >= 1) this.t = -1;
  },
  free() {
    const { sys, node } = this; node.updateWorldMatrix(true, false); _p.copy(this.rest); _p.y += 0.13; _p.applyMatrix4(node.matrixWorld); this.n++; const r = loose(sys, { name: 'tissue', mass: 0.0015, mat: 'paper', meshes: hanging(this.look.mat, this.look.uv, this.n), cols: [{ size: [0.075, 0.085, 0.075], at: [0, -0.045, 0] }], pos: _p, hs: { behavior: ['use_wipe', 'use_paper'], thin: true, air: 2.2, grip: { rot: [0, 0, 0], dist: 0.42, right: 0.12, up: -0.10 } } }); if (!r) return; pile(sys, 'tissue', r.node, 14); if (!sys.grab.held) sys.grab.take(r.node); sys.events?.emit?.('tissue', { node: r.node, left: this.left });
  },
};
