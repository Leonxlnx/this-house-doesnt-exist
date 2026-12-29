// Dice. {"behavior": ["use_target", "use_die"]}. The result is what lies on top, nothing is decided before. With a die in the hand a click on another one takes it as well (up to six);
// they rattle while the throw is charged and leave the hand spinning.
import * as THREE from 'three';
import { carryStuck, isHeld, meshesOf, propOf, sound, stickTo, toNode, unstick, v3 } from './use_common.js';
const STRIP = [0.001953, 1 - 0.234375, 0.142578, 1 - 0.210938];                    // "dice" on the shm_print sheet: six faces side by side
const AXES = [[1, 0, 1, 0], [6, 0, -1, 0], [2, 1, 0, 0], [5, -1, 0, 0], [3, 0, 0, -1], [4, 0, 0, 1]];     // 1 up, 2 right, 3 back when nothing better is known
const _a = v3(), _b = v3(), _c = v3(), _q = new THREE.Quaternion();
export default {
  name: 'use_die',
  setup(node, hs, sys) {
    this.sys = sys; this.faces = null; this.rolling = false; this.value = 0; this.with = []; this.rattle = 0; this.still = 0;
    this.off = [sys.events?.on?.('drop', (e) => { if (e.node === node) this.go(e.thrown); })]; this.quiet = null;
  },
  dispose() { for (const f of this.off) f?.(); this.off = []; for (const n of this.with) unstick(this.sys, n); this.with = []; },
  /** Which own direction shows how many pips: read from the picture on each side. */
  learn() {
    if (this.faces) return; const sum = Array.from({ length: 7 }, () => null); for (const m of meshesOf(this.node)) { const T = m.geometry.attributes.uv, P = m.geometry.attributes.position, ix = m.geometry.index, M = toNode(this.node, m), n = ix ? ix.count : P.count; if (!T) continue; for (let i = 0; i + 2 < n; i += 3) { const k = [0, 1, 2].map((j) => (ix ? ix.getX(i + j) : i + j)), u = (T.getX(k[0]) + T.getX(k[1]) + T.getX(k[2])) / 3, v = (T.getY(k[0]) + T.getY(k[1]) + T.getY(k[2])) / 3; if (u < STRIP[0] || u > STRIP[2] || v < STRIP[1] || v > STRIP[3]) continue; _a.fromBufferAttribute(P, k[0]).applyMatrix4(M); _b.fromBufferAttribute(P, k[1]).applyMatrix4(M).sub(_a); _c.fromBufferAttribute(P, k[2]).applyMatrix4(M).sub(_a); const f = Math.min(6, 1 + Math.floor(((u - STRIP[0]) / (STRIP[2] - STRIP[0])) * 6)); (sum[f] ??= v3()).add(_b.cross(_c)); } }
    this.faces = []; for (let f = 1; f <= 6; f++) { const d = sum[f] ?? (sum[7 - f] ? sum[7 - f].clone().negate() : null); if (d && d.lengthSq() > 1e-14) this.faces.push([f, d.clone().normalize()]); } if (this.faces.length < 6) this.faces = AXES.map(([f, x, y, z]) => [f, v3(x, y, z)]);
  },
  /** {value, sure}: sure is false when it leans against something. */
  read() { this.learn(); const r = propOf(this.sys, this.node), q = r?.q1 ?? this.node.getWorldQuaternion(_q); let best = 0, up = -2; for (const [f, d] of this.faces) { const y = _a.copy(d).applyQuaternion(q).y; if (y > up) { up = y; best = f; } } return { value: best, sure: up > 0.97 }; },
  prompt(ev) { return ev?.held && ev.held !== this.node && this.mate(ev.held) ? 'Take this one too' : null; },
  mate(node) { for (const b of this.sys.interact?.registry?.chain?.(node) ?? []) if (b.faces !== undefined && b.with) return b; return null; },
  interact(kind, ev) {
    if (kind !== 'use' || ev.tool || !ev.held) return false; const m = this.mate(ev.held); if (!m || m.with.length >= 5 || m.with.includes(this.node)) return false; const h = propOf(this.sys, ev.held), k = m.with.length, s = 0.0175; _a.set(((k % 2 ? 1 : -1) * (1 + (k >> 1)) * 0.5 + (k % 2 ? 0.5 : -0.5)) * s, (k >> 1) * 0.004, k > 1 ? s : 0.3 * s).applyQuaternion(h.q1).add(h.p1); this.sys.physics.place(this.node, _a.clone(), _q.copy(h.q1).multiply(new THREE.Quaternion(0.27, 0.13, 0.4, 0.86).normalize()).clone()); if (!stickTo(this.sys, this.node, ev.held, { quiet: true })) return false; m.with.push(this.node); sound(this.sys, 'dice', this.node); return true;
  },
  /** Out of the hand: every die gets its own spin, that is all the luck there is. */
  go(thrown) {
    const r = propOf(this.sys, this.node); if (!r?.body) return; const l = r.body.linvel(), all = [r, ...this.with.map((n) => { unstick(this.sys, n); return propOf(this.sys, n); })].filter((x) => x?.body); this.with = []; const rnd = (s) => (Math.random() - 0.5) * 2 * s; this.group = all.map((x) => x.node);
    for (const x of all) { if (thrown) { x.body.setLinvel({ x: l.x + rnd(0.18), y: l.y + rnd(0.18), z: l.z + rnd(0.18) }, true); x.body.setAngvel({ x: rnd(32), y: rnd(32), z: rnd(32) }, true); } else if (x !== r) x.body.setLinvel(l, true); } if (thrown) { this.rolling = true; this.still = 0; this.time = 0; }
  },
  fixed() { if (this.with.length) carryStuck(this.sys); },
  update(dt) {
    const { sys } = this; if (isHeld(sys, this.node)) { const c = sys.interact.hand.charge; if (c > 0.1 && (this.rattle -= dt) <= 0) { this.rattle = 0.09 + 0.05 * Math.random(); if (this.with.length) sound(sys, 'dice', this.node, 0.6 + 0.4 * c); } return; }
    if (!this.rolling) return; this.time += dt; const l = this.group.map((n) => propOf(sys, n)).filter(Boolean); if (l.some((r) => r.held)) { this.rolling = false; return; } this.still = l.every((r) => !r.awake || (r.speed < 0.02 && r.wv.length() < 0.3)) ? this.still + dt : 0; if (this.still < 0.25 && this.time < 8) return; this.rolling = false; const got = l.map((r) => { const b = this.mate(r.node); const x = b?.read() ?? { value: 0, sure: false }; if (b) b.value = x.value; return x; }); this.sum = got.reduce((s, x) => s + x.value, 0); this.all = got.map((x) => x.value); sys.events?.emit?.('dice', { nodes: this.group, values: this.all, sum: this.sum }); if (got.every((x) => x.sure)) sys.ui?.note?.(got.length > 1 ? `${this.all.join(' and ')}, that is ${this.sum}` : String(this.sum), 2.5);
  },
};
