// Chew toy of the dog: it squeaks when it is squeezed (right button or E in the hand), and a little when it hits something. {"behavior": "use_squeak"}; "pitch" (Hz).
// Event 'squeak' {node, at, loud} tells the dog.
import { boxOf, clamp, isHeld, meshesOf, propOf, seedOf, touch, v3 } from './use_common.js';

export default {
  name: 'use_squeak',
  setup(node, hs, sys) { this.sys = sys; this.f = hs.pitch ?? 980 + (seedOf(node) % 9) * 45; this.s = 0; this.to = 0; this.mute = 0; this.lv = v3(); this.k = null; },
  dispose() { this.squash(0); },
  /** Air out: up and down again in a tenth of a second. Air in: shorter, higher, softer. */
  squeak(loud, out = true) {
    if (this.mute > 0) return; this.mute = 0.07; const f = (this.f / 1160) * (out ? 1 : 1.22) * (0.97 + 0.06 * Math.random()); try { this.sys.audio?.play?.('squeak_toy', { at: this.node, gain: (0.3 + 0.4 * clamp(loud, 0.1, 1)) * (out ? 1 : 0.45), rate: f }); } catch { /* silent */ }
    this.sys.events?.emit?.('squeak', { node: this.node, at: propOf(this.sys, this.node)?.p1.clone() ?? null, loud });
  },
  squash(s) { if (s === this.shown || (s === 0 && !this.k)) return; this.k ??= (() => { const b = boxOf(this.node), z = b.getSize(v3()), l = [z.x, z.y, z.z], i = l.indexOf(Math.min(...l)); return { i, c: b.getCenter(v3()).getComponent(i), list: meshesOf(this.node).map((m) => ({ m, p: m.position.clone(), s: m.scale.clone() })) }; })(); this.shown = s; const f = 1 - 0.28 * s, w = 1 + 0.06 * s; for (const { m, p, s: o } of this.k.list) { m.scale.copy(o).multiplyScalar(w); m.scale.setComponent(this.k.i, o.getComponent(this.k.i) * f); m.position.copy(p); m.position.setComponent(this.k.i, p.getComponent(this.k.i) + this.k.c * (1 - f)); m.updateMatrix(); touch(this.sys, m); } },
  interact(kind, ev) { if (kind === 'drag') return true; if (kind === 'release') { if (this.to) { this.to = 0; this.squeak(0.45, false); } return true; } if (!ev.tool || !isHeld(this.sys, this.node)) return false; if (kind === 'press') { this.to = 1; this.squeak(1); return true; } if (kind === 'use') { this.to = 1; this.auto = 0.14; this.squeak(1); return true; } return false; },
  fixed(h) { const b = propOf(this.sys, this.node)?.body; if (!b) return; this.mute -= h; const l = b.linvel(), j = Math.hypot(l.x - this.lv.x, l.y - this.lv.y, l.z - this.lv.z); this.lv.set(l.x, l.y, l.z); if (j > 1.1 && !isHeld(this.sys, this.node)) { this.s = clamp(j / 5); this.squeak(j / 6, false); } },
  update(dt) { if (this.auto > 0 && (this.auto -= dt) <= 0) this.to = 0; if (!isHeld(this.sys, this.node) && this.to) this.to = 0; if (this.s === this.to) return; this.s = this.to > this.s ? Math.min(this.to, this.s + dt / 0.05) : Math.max(this.to, this.s - dt / 0.11); this.squash(this.s); },
};
