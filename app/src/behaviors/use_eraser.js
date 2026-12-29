// Eraser: rubs out pencil, not ink. {"behavior": "use_eraser"}. Right button (or left button on the paper) and rub: the worn corner lies on the paper, crumbs stay behind.
import { Stroke, writable } from './use_write.js';
import { Rub, boxOf, clamp, isHeld, v3 } from './use_common.js';

const RADIUS = 0.007;                             // the edge that touches
const _uv = [0, 0];
export default {
  name: 'use_eraser',
  setup(node, hs, sys) { this.sys = sys; this.stroke = new Stroke(sys); this.rub = new Rub(sys, 'eraser'); this.box = null; this.total = 0; this.dust = 0; },
  dispose() { this.stroke.end(); this.rub.stop(); },
  can(ev) { return writable(this.sys, ev) ? 'Rub out' : null; },
  interact(kind, ev) {
    if (kind === 'drag') { if (this.stroke.on) this.stroke.drag(ev); return true; } if (kind === 'release') { this.stroke.leave(); return true; } if (kind !== 'press' || !ev.tool || !isHeld(this.sys, this.node)) return false; const t = writable(this.sys, ev); if (!t) return false; if (this.stroke.on && this.stroke.hop(t, ev)) return true; this.finish();
    // the lower edge at the worn end (+x) touches, the block leans back over the hand
    const b = (this.box ??= boxOf(this.node)), tip = v3(b.max.x - 0.001, b.min.y + 0.001, (b.min.z + b.max.z) / 2); return this.stroke.begin(this.node, tip, v3(-1, 0.55, 0).normalize(), t, ev, { lean: 0.86, press: 0.0004 });
  },
  finish() { this.stroke.end(); this.stroke.target?.ink.flush(); this.rub.to(0); },
  fixed(h) {
    if (!this.stroke.on) return; const t = this.stroke.target; if (!this.stroke.fixed(h, (p) => { const uv = t.ink.local(t.face, p, _uv), l = t.ink.erase(t.face, uv[0], uv[1], RADIUS); this.total += l; this.dust += l + this.stroke.speed * h * 0.05; if (this.dust > 0.05) { this.dust = 0; this.sys.fx?.crumbs?.({ at: p.clone(), count: 2, size: 0.0011, speed: 0.12, color: '#9a918c', area: 0.004 }); } })) this.finish();
  },
  update(dt) { const s = this.stroke; if (s.on || this.rub.h) this.rub.to(s.down ? clamp(s.speed / 0.5) : 0, s.last, dt); if (s.on) s.target.ink.flush(); },
};
