// A trampoline throws back what falls on it. The person bounces by herself (physics/player_ground.js, "soft"), the mat gives with behaviors/seat.js; this adds the loose things and the sound of the cords.
//   {"behavior": "trampoline"} on the root, a part "mat" with {"r": radius of the mat}. Origin of the part = middle of the mat.
import * as THREE from 'three';
import { clamp, hsOf, partsOf, play } from './kitchen_util.js';

const BACK = 0.80, LEAST = 0.55, MOST = 6.5, HEAVY = 70;          // share of the speed that comes back, slowest and fastest hit m/s, kg that only creak
const p = new THREE.Vector3();

export default {
  name: 'trampoline',
  setup(node, hs, sys) {
    this.sys = sys; this.mat = partsOf(sys, node).get('mat') ?? node; this.r = hsOf(sys, this.mat).r ?? hs.r ?? 0.4; this.off = []; this.queue = []; this.dent = 0; this.tied = false; this.event = { node: this.mat, point: new THREE.Vector3(), depth: 0, shape: 'feet', dir: null };
    const on = sys.events?.on; if (on) { const mine = (e) => { for (let n = e?.node; n; n = n.parent) if (n === node) return true; return false; }; this.off.push(on.call(sys.events, 'land', (e) => { if (mine(e)) play(sys, 'spring_stop', this.mat, clamp((e.speed ?? 1) * 0.05, 0.03, 0.25), 1.3); })); }
  },
  dispose() { for (const f of this.off) if (typeof f === 'function') f(); this.off.length = 0; this.queue.length = 0; },
  tie() { const ph = this.sys.physics; if (this.tied || !ph?.contacts) return; if (ph.recOf && !ph.recOf(this.node)) return; this.tied = true; this.off.push(ph.contacts(this.node, (e) => this.hit(e))); },
  hit(e) {
    if (!e?.other || e.broken || !(e.speed > LEAST) || !e.point) return; this.mat.getWorldPosition(p); if (Math.hypot(e.point.x - p.x, e.point.z - p.z) > this.r || Math.abs(e.point.y - p.y) > 0.06) return; const rec = this.sys.physics.recOf?.(e.other); if (!rec?.body || rec.kind !== 'prop' || rec.held || rec.mass > HEAVY) return;
    for (const w of this.queue) if (w.rec === rec) return; this.queue.push({ rec, v: Math.min(e.speed, MOST), x: e.point.x, y: p.y, z: e.point.z });
  },
  /** After the step in which it landed: the cords give the speed back. */
  fixed() {
    if (!this.queue.length) return; for (const w of this.queue) { const b = w.rec.body; if (!b || w.rec.held) continue; const l = b.linvel(), up = w.v * BACK * (1 - 0.35 * clamp(w.rec.mass / HEAVY)); b.setLinvel({ x: l.x * 0.96, y: Math.max(l.y, up), z: l.z * 0.96 }, true); play(this.sys, 'trampoline_bounce', w.rec.node, clamp(0.06 + 0.10 * w.v * Math.cbrt(w.rec.mass)), clamp(1.35 - 0.18 * Math.cbrt(w.rec.mass), 0.8, 1.3)); this.push(w); }
    this.queue.length = 0;
  },
  /** The mat shows the hit for a moment. Nobody may be standing on it, the feet have the word. */
  push(w) { const e = this.event; if (this.sys.player?.position && Math.hypot(this.sys.player.position.x - w.x, this.sys.player.position.z - w.z) < this.r + 0.1) return; e.point.set(w.x, w.y, w.z); e.depth = clamp(0.018 * w.v * Math.cbrt(w.rec.mass) + 0.01, 0, 0.11); this.dent = 0.12; this.sys.events?.emit?.('dent', e); },
  update(dt) { this.tie(); if (this.dent > 0 && (this.dent -= dt) <= 0) { this.event.depth = 0; this.sys.events?.emit?.('dent', this.event); } },
};
