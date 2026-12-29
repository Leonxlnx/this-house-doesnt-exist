// Utility knife. {"behavior": "use_knife"}. E pushes the blade out and pulls it in. Right button on a sheet of paper or card board and move: it cuts where the point runs; when the cut goes from edge
// to edge (or closes a ring) the pieces come apart, otherwise the slit stays. With a ruler on the paper the cut is straight, like a line with a pen.
import { Rub, boxOf, clamp, isHeld, islands, note, pivot, sound, split, touch, v3 } from './use_common.js';
import { cutSheet } from './use_sheet.js';
import { Stroke, writable } from './use_write.js';

// NEAR: a cut that ends so close to an edge was meant to go over it; at its start more, because the aim finds a sheet beside the middle of the picture and gives a point up to 1.4 cm per metre inside its edge
const OUT = 0.014, NEAR = 0.006, _uv = [0, 0], _p = v3();
export default {
  name: 'use_knife',
  setup(node, hs, sys) { this.sys = sys; this.stroke = new Stroke(sys); this.rub = new Rub(sys, 'blade'); this.o = this.want = hs.open === false ? 0 : 1; this.tip = null; this.path = []; },
  dispose() { this.stroke.end(); this.rub.stop(); this.parts?.undo(); this.parts = null; },
  /** The blade is the flat piece at one end of the handle, the slider the small one on top of it. The asset has the blade out. */
  learn() {
    if (this.tip) return; const list = (this.list = islands(this.node)), b = boxOf(this.node), s = b.getSize(v3()), k = s.x >= s.z ? 'x' : 'z', o = k === 'x' ? 'z' : 'x', big = list.reduce((p, q) => (q.box.getSize(_p)[k] > p.box.getSize(v3())[k] ? q : p)), end = Math.abs(b.min[k] - big.box.min[k]) > Math.abs(b.max[k] - big.box.max[k]) ? -1 : 1; this.k = k; this.end = end;
    this.blade = list.filter((e) => { const q = e.box.getSize(_p); return q.y < 0.003 && q[k] < 0.03 && (end < 0 ? e.box.min[k] < big.box.min[k] - 0.002 : e.box.max[k] > big.box.max[k] + 0.002); }); const box = this.blade[0]?.box ?? b; this.tip = v3(); this.tip[k] = end < 0 ? box.min[k] : box.max[k]; this.tip.y = (box.min.y + box.max.y) / 2; this.tip[o] = (box.min[o] + box.max[o]) / 2; this.from = v3(); this.from[k] = -end; this.side = v3(0, 0, 0); this.side[o] = 1;
  },
  get sharp() { return this.want === 1 && this.o > 0.9; },
  can(ev) { this.learn(); const t = this.want ? writable(this.sys, ev) : null; return t && t.rec.kind === 'prop' && t.face.a === 1 && t.rec.bh.y < 0.006 ? 'Cut' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') { if (this.stroke.on) this.stroke.drag(ev); return true; } if (kind === 'release') { if (this.stroke.on) this.stroke.leave(); return true; } if (!ev.tool || !isHeld(sys, node)) return false;
    if (kind === 'use') { if (sys.input?.down?.('Mouse2')) return false; this.learn(); this.want = this.want ? 0 : 1; sound(sys, 'blade_slide', node, 1, this.want ? 1 : 0.9); return true; } if (kind !== 'press') return false; this.learn(); if (!this.can(ev)) return false; if (!this.sharp) { note(sys, 'The blade is in'); return true; }
    this.finish(); this.path = []; this.reach = ev.distance; const t = writable(sys, ev); if (!this.stroke.begin(node, this.tip, this.from, t, ev, { lean: 0.62, side: this.side, press: 0.0001 })) return false; this.line = null; return true;
  },
  /** A cut that ends a few millimetres before an edge was meant to go over it. */
  finish() {
    if (!this.stroke.on) return; const t = this.stroke.target, p = this.path; this.stroke.end(); this.rub.to(0); if (!t || p.length < 2) return; const { rec } = t, b = boxOf(rec.node), beyond = (q, near) => { const d = [[q[0] - b.min.x, [b.min.x - 0.004, q[1]]], [b.max.x - q[0], [b.max.x + 0.004, q[1]]], [q[1] - b.min.z, [q[0], b.min.z - 0.004]], [b.max.z - q[1], [q[0], b.max.z + 0.004]]].sort((u, v) => u[0] - v[0])[0]; return d[0] < near ? d[1] : null; }; let l = 0; for (let i = 1; i < p.length; i++) l += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); if (l < 0.006) return;
    const ring = l > 0.04 && Math.hypot(p[0][0] - p.at(-1)[0], p[0][1] - p.at(-1)[1]) < NEAR, first = ring ? null : beyond(p[0], NEAR + 0.004 + 0.014 * this.reach), last = ring ? null : beyond(p.at(-1), NEAR), path = [...(first ? [first] : []), ...p, ...(last ? [last] : ring ? [p[0], p[1]] : [])]; let got = null; try { got = cutSheet(this.sys, rec, path); } catch (e) { this.sys.report?.('use_knife', e); } this.got = got; if (got) sound(this.sys, 'paper_soft', got[0].node); t.ink.flush?.();
  },
  fixed(h) {
    const s = this.stroke; if (!s.on) return; const t = s.target, ok = s.fixed(h, (p, step, dt, first) => { const uv = t.ink.local(t.face, p, _uv); if (first || !this.line) this.line = t.ink.begin(t.face, { color: '#4a453f', width: 0.0003, alpha: 1, kind: 'cut' }); t.ink.add(t.face, this.line, uv[0], uv[1]); const l = this.path.at(-1); if (!l || Math.hypot(l[0] - uv[0], l[1] - uv[1]) > 0.0015) this.path.push([uv[0], uv[1]]); }); if (!ok) this.finish();
  },
  update(dt) {
    const s = this.stroke; if (s.on || this.rub.h) this.rub.to(s.down ? clamp(s.speed / 0.4) : 0, s.last, dt); if (s.on) s.target.ink.flush(); if (this.o === this.want) return; this.o = clamp(this.o + (Math.sign(this.want - this.o) * dt) / 0.12); if (Math.abs(this.o - this.want) < 1e-6) this.o = this.want;
    if (!this.parts && this.blade.length) { const ids = new Set(this.blade.map((e) => `${e.mesh.uuid}|${e.tris[0]}`)); this.parts = split(this.sys, this.node, (e) => (ids.has(`${e.mesh.uuid}|${e.tris[0]}`) ? 'blade' : null), this.list); if (this.parts.blade) pivot(this.parts.blade, v3()); } const g = this.parts?.blade; if (g) { g.position[this.k] = -this.end * OUT * (1 - this.o); touch(this.sys, g); }
  },
};
