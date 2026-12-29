// Pull back car. {"behavior": "use_pullback"}. On the floor or a table: hold it with the left button, pull it back, let go, and it drives off until its spring is empty or something is in the way.
// A click takes it into the hand.
import { Rub, boxOf, clamp, give, meshesOf, propOf, rng, seedOf, sound, tapped, v3 } from './use_common.js';

const FAR = 0.14, TOP = 2.4, EMPTY = 1.25;                    // metres it can be pulled back, metres a second at the start, seconds until the speed is a third
const _f = v3(), _u = v3(), _v = v3();
export default {
  name: 'use_pullback',
  setup(node, hs, sys) { this.sys = sys; this.rub = new Rub(sys, 'wheels'); this.pull = null; this.run = null; this.drift = (rng(seedOf(node) + 5)() - 0.5) * 0.5; },
  dispose() { this.rub.stop(); },
  get long() { if (!this.k) { const s = boxOf(this.node, meshesOf(this.node)).getSize(v3()); this.k = s.x > s.z ? 'x' : 'z'; } return this.k; },
  /** Forward of the car in the world when it drives away from the person. */
  ahead(r, out) { out.set(0, 0, 0); out[this.long] = this.sign ?? 1; return out.applyQuaternion(r.q1); },
  prompt(ev) { return ev?.held ? null : 'Pull back'; },
  interact(kind, ev) {
    const { sys, node } = this, r = propOf(sys, node); if (kind === 'drag') { const p = this.pull; if (p && r?.body) { const was = p.d; p.d = clamp(p.d + Math.max(0, -ev.dy) + Math.abs(ev.dx) * 0.3 - Math.max(0, ev.dy) * 0.7, 0, FAR); p.way += Math.hypot(ev.dx, ev.dy); if (Math.floor(was / 0.012) < Math.floor(p.d / 0.012)) sound(sys, 'wind', node, 0.6 + 2 * p.d, 0.9 + 1.5 * p.d); } return true; }
    if (kind === 'release') { const p = this.pull; this.pull = null; if (!p || !r?.body) return true; if (p.d < 0.012) { if (tapped(ev) || p.way < 0.01) give(sys, r); return true; } this.run = { v: TOP * Math.sqrt(p.d / FAR), t: 0, stuck: 0 }; r.body.wakeUp(); sound(sys, 'wind', node, 0.8, 1.6); return true; }
    if (kind !== 'press' || ev.tool || ev.held || !r?.body) return false; _u.set(0, 1, 0).applyQuaternion(r.q1); if (_u.y < 0.85) return false; this.sign = 1; sys.camera.getWorldDirection(_v); if (this.ahead(r, _f).dot(_v) < 0) this.sign = -1; this.run = null; this.pull = { d: 0, way: 0, last: 0 }; return true;
  },
  fixed(h) {
    const r = propOf(this.sys, this.node); if (!r?.body) return; if (this.pull) { this.ahead(r, _f); const d = this.pull.d - this.pull.last, v = clamp(d / h, -0.8, 0.8); this.pull.last += v * h; const l = r.body.linvel(); r.body.setLinvel({ x: -_f.x * v, y: l.y, z: -_f.z * v }, true); return; }
    const g = this.run; if (!g) return; if (r.held) { this.run = null; return; } g.t += h; const l = r.body.linvel(); this.ahead(r, _f); _u.set(0, 1, 0).applyQuaternion(r.q1); const real = l.x * _f.x + l.z * _f.z; g.v *= Math.exp(-h / EMPTY);
    // on its back, in the air or against a wall the spring runs out for nothing
    const grip = _u.y > 0.8 && Math.abs(l.y) < 0.5; if (grip && g.t > 0.08 && real < g.v * 0.35) g.stuck += h; else g.stuck = 0; if (g.stuck > 0.25 || g.v < 0.12) { this.run = null; return; } if (!grip) return; const f = Math.min(1, h * 30); r.body.setLinvel({ x: l.x + (_f.x * g.v - l.x) * f, y: l.y, z: l.z + (_f.z * g.v - l.z) * f }, true); const w = r.body.angvel(); r.body.setAngvel({ x: w.x, y: w.y + (this.drift - w.y) * f, z: w.z }, true); this.speed = real;
  },
  update(dt) { const g = this.run; if (g || this.rub.h) this.rub.to(g ? clamp(g.v / TOP) : 0, this.node.position, dt); },
};
