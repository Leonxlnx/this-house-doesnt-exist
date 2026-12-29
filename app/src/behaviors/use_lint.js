// Lint roller. {"behavior": "use_lint"}. Right button on cloth (sofa, bed, sweater, rug) and move: the roll turns as far as it is pushed, and hair and dust stay on it. On anything smooth it just rolls.
// After some metres the sheet is full: E pulls it off, a crumpled one falls down.
import { Rub, boxOf, clamp, isHeld, islands, note, pivot, recOf, sound, split, touch, v3 } from './use_common.js';
import { Stroke } from './use_write.js';
import { little } from './use_little.js';

const FULL = 5, _u = v3();                                // metres one sheet lasts
export default {
  name: 'use_lint',
  setup(node, hs, sys) { this.sys = sys; this.stroke = new Stroke(sys); this.rub = new Rub(sys, 'tape'); this.way = 0; this.turn = 0; this.box = null; },
  dispose() { this.stroke.end(); this.rub.stop(); this.parts?.undo(); this.parts = null; },
  /** The roll is the thick half of the long side; its axis is the long axis of the tool. */
  learn() { if (this.box) return; const b = (this.box = boxOf(this.node)), s = b.getSize(v3()), k = (this.k = s.x >= s.z ? 'x' : 'z'), list = (this.list = islands(this.node)); let r = null; for (const e of list) { const q = e.box.getSize(v3()); if (q[k] > 0.05 && q[k] < s[k] * 0.6 && (!r || q.y > r.box.getSize(_u).y)) r = e; } r ??= list[0]; this.roll = r; this.c = r.box.getCenter(v3()); this.R = r.box.getSize(v3()).y / 2; const handle = b.getCenter(v3())[k] < this.c[k] ? -1 : 1; this.from = v3(0, 1, 0); this.from[k] = handle * 0.5; this.from.normalize(); this.tip = this.c.clone(); this.tip.y -= this.R; },
  target(ev) { const s = this.sys.grab?.surface, rec = ev?.node ? recOf(this.sys, ev.node) ?? s?.rec : s?.rec; if (!rec || !ev.normal || !(ev.distance < 1.8) || rec.node === this.node) return null; const n = [ev.normal.x, ev.normal.y, ev.normal.z].map(Math.abs); if (Math.max(...n) < 0.6) return null; const q = _u.copy(ev.normal).transformDirection(rec.node.matrixWorld.clone().invert()), a = [Math.abs(q.x), Math.abs(q.y), Math.abs(q.z)], i = a.indexOf(Math.max(...a)); return { rec, node: rec.node, face: { u: (i + 1) % 3, v: (i + 2) % 3 } }; },
  can(ev) { const t = this.target(ev); return t && /fabric|cloth|foam|leather/.test(t.rec.mat ?? '') ? 'Roll off lint' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') { if (this.stroke.on) this.stroke.drag(ev); return true; } if (kind === 'release') { if (this.stroke.on) this.stroke.leave(); return true; } if (!ev.tool || !isHeld(sys, node)) return false; this.learn();
    if (kind === 'use') { if (sys.input?.down?.('Mouse2')) return false; if (this.way < 0.3) return false; this.way = 0; sound(sys, 'peel', node, 1.2, 0.8); little(sys, 'paper ball', node.localToWorld(this.c.clone()).add(v3(0, -0.05, 0))); return true; } if (kind !== 'press') return false; const t = this.target(ev); if (!t || !this.can(ev)) return false; if (this.way > FULL) { note(sys, 'The sheet is full'); return true; }
    this.stroke.end(); return this.stroke.begin(node, this.tip, this.from, t, ev, { lean: 0.9, press: 0.0002 });
  },
  fixed(h) { const s = this.stroke; if (!s.on) return; if (!s.fixed(h, (p, step) => { this.way += step; this.turn += step / this.R; this.bit = (this.bit ?? 0) + step; if (this.bit > 0.05) { this.bit = 0; try { this.sys.fx?.wipe?.(p.clone(), 0.05); } catch { /* nothing to wipe */ } } })) s.end(); },
  update(dt) {
    const s = this.stroke; if (s.on || this.rub.h) this.rub.to(s.down ? clamp(s.speed / 0.8) * 0.5 : 0, s.last, dt); if (!this.turn || this.shown === this.turn) return; this.shown = this.turn; if (!this.parts) { const id = `${this.roll.mesh.uuid}|${this.roll.tris[0]}`; this.parts = split(this.sys, this.node, (e) => (`${e.mesh.uuid}|${e.tris[0]}` === id ? 'roll' : null), this.list); if (this.parts.roll) pivot(this.parts.roll, this.c); } const g = this.parts.roll; if (g) { g.rotation[this.k] = this.turn; touch(this.sys, g); }
  },
};
