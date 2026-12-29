// Headphones: right button or E in the hand starts and stops the music. {"behavior": "use_headphones"}. In the room it is only the thin sound that leaks out; hold them close to the head
// (hold the right button) and it is full. The cups turn a little on their arms when they are taken.
import * as THREE from 'three';
import { clamp, holdAs, isHeld, islands, pivot, sound, split, touch, v3, tapped } from './use_common.js';

const BEAT = 0.27, hz = (m) => 440 * 2 ** ((m - 69) / 12);
const TUNE = [[57, 64, 69, 72], [53, 60, 69, 72], [48, 60, 67, 76], [55, 62, 67, 71]], LEAD = [76, 0, 74, 72, 0, 69, 72, 0, 74, 0, 72, 69, 0, 67, 69, 0, 72, 74, 76, 0, 79, 0, 76, 74, 0, 71, 74, 0, 72, 0, 0, 0];
const _q = new THREE.Quaternion(), _a = v3();
export default {
  name: 'use_headphones',
  setup(node, hs, sys) { this.sys = sys; this.on = false; this.i = 0; this.wait = 0; this.near = 0; this.ear = false; this.w = 0; this.v = 0; this.cups = null; this.ready = false; this.off = [sys.events.on('grab', (e) => { if (e.node === node) { this.learn(); this.v = 5; } })]; },
  dispose() { for (const f of this.off) f(); this.parts?.undo(); this.parts = null; },
  /** Two cups: islands low at the sides, wide in all directions. */
  learn() {
    if (this.ready) return; this.ready = true; const list = islands(this.node), s = v3(), box = new THREE.Box3(); for (const e of list) box.union(e.box); const c = box.getCenter(v3()), S = box.getSize(v3()), k = S.y > S.z ? [0, 1, 2] : [0, 2, 1], side = (e) => { e.box.getSize(s); return s.x < 0.05 && s.y > 0.05 && s.z > 0.05 && Math.abs(e.box.getCenter(_a).x - c.x) > 0.03 ? (_a.x > c.x ? 1 : -1) : 0; }; if (!list.some((e) => side(e) > 0) || !list.some((e) => side(e) < 0)) return;
    this.parts = split(this.sys, this.node, (e) => (side(e) > 0 ? 'right' : side(e) < 0 ? 'left' : null), list); this.cups = [['left', -1], ['right', 1]].map(([n, sg]) => { const b = new THREE.Box3(); for (const e of list) if (side(e) === sg) b.union(e.box); const p = b.getCenter(v3()); p.x = sg > 0 ? b.max.x - 0.006 : b.min.x + 0.006; p.setComponent(k[1], b.max.getComponent(k[1]) - 0.008); return { g: pivot(this.parts[n], p), sg }; }); this.up = v3().setComponent(k[1], 1);
  },
  interact(kind, ev) {
    if (kind === 'drag') return true; if (kind === 'release') { if (tapped(ev)) this.play(!this.on); else if (this.ear) this.listen(false); this.down = 0; return true; } if (!ev.tool || !isHeld(this.sys, this.node)) return false; if (kind === 'press') { this.down = 1e-4; return true; } if (kind === 'use') { this.play(!this.on); return true; } return false;
  },
  play(on) { this.on = on; this.i = 0; this.wait = 0.25; for (const [j, m] of (on ? [72, 79] : [79, 72]).entries()) this.tone(m, 0.05, 0.05 + 0.06 * j, 0.12); sound(this.sys, 'pen_click', this.node, 0.5); },
  /** To the ear and back. */
  listen(on) { const h = this.sys.interact.hand; this.ear = on; if (on) { this.kept = { rel: h.rel.clone(), at: h.offsetTo.toArray(), mid: true }; holdAs(this.sys, this.node, { at: [0.10, -0.06, 0.24] }); } else if (this.kept) { holdAs(this.sys, this.node, this.kept); this.kept = null; } },
  tone(m, gain, hold, decay, partials = [1, 0.3, 0.12]) { const f = this.near; try { this.sys.audio?.tone?.({ at: this.node, freq: hz(m), attack: 0.01, hold, decay, partials, gain: gain * (0.35 + 0.65 * f), db: 38 + 14 * f }); } catch { /* silent */ } },
  update(dt) {
    if (this.down > 0 && (this.down += dt) > 0.22 && !this.ear && isHeld(this.sys, this.node)) this.listen(true); if (!isHeld(this.sys, this.node)) { this.ear = false; this.kept = null; this.down = 0; } this.near += ((this.ear ? 1 : 0) - this.near) * Math.min(1, dt * 7);
    if (this.cups && (Math.abs(this.v) > 0.02 || Math.abs(this.w) > 0.001)) { this.v += (-90 * this.w - 7 * this.v) * Math.min(dt, 0.02); this.w = clamp(this.w + this.v * Math.min(dt, 0.02), -0.3, 0.3); if (Math.abs(this.v) < 0.02 && Math.abs(this.w) < 0.001) this.w = this.v = 0; for (const c of this.cups) { c.g.quaternion.copy(_q.setFromAxisAngle(this.up, this.w * c.sg)); touch(this.sys, c.g); } }
    if (!this.on || (this.wait -= dt) > 0) return; this.wait += BEAT * (this.i & 1 ? 1.1 : 0.9); const i = this.i++ % 32, bar = TUNE[i >> 3], b = i & 7; if (b === 0) this.tone(bar[0] + 12, 0.35, BEAT * 3, 0.4); if (b === 2 || b === 5) for (const m of bar.slice(1)) this.tone(m, 0.14, 0.05, 0.3); if (LEAD[i]) this.tone(LEAD[i], 0.22, 0.08, 0.28, [1, 0.5, 0.25, 0.1]); if (i & 1) try { this.sys.audio?.noise && b % 4 === 3 && this.tone(96, 0.05, 0.01, 0.03, [1, 0.9, 0.8]); } catch { /* silent */ }
  },
};
