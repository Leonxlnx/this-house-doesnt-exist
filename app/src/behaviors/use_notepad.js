// A block of paper: sticky notes, a note pad. {"behavior": "use_notepad"}; "left": how many sheets there are (default 20 to 60, most blocks are half used).
// A click with a free hand peels the top one off, holding the button takes the block. What was written on the top sheet goes along with it; the block gets thinner and in the end it is gone.
import { boxOf, give, islands, isHeld, later, loose, note, pile, propOf, reshape, seedOf, sound, touch, v3 } from './use_common.js';
import { meanUv, strip } from './use_sheet.js';
import { Ink } from './use_ink.js';

export default {
  name: 'use_notepad',
  setup(node, hs, sys) { this.sys = sys; this.all = this.left = hs.left ?? 20 + (seedOf(node) % 41); this.sticky = !/^(note ?pad|scratch pad|memo block)$/.test(hs.name ?? ''); this.kids = null; },
  prompt(ev) { return ev?.held || !this.left ? null : 'Take a note'; },
  learn() { if (this.kids) return; const b = (this.box = boxOf(this.node)), most = this.sticky ? 0.078 : 0.22, s = b.getSize(v3()); this.look = meanUv(islands(this.node)); this.w = Math.min(s.x, most); this.d = Math.min(s.z, most); this.high = s.y; this.mass = propOf(this.sys, this.node)?.mass ?? 0.03; this.kids = this.node.children.filter((c) => !/^col_/.test(c.userData?.name ?? c.name) && !c.userData?.overlay).map((c) => ({ c, y: c.position.y, s: c.scale.y })); },
  /** Height of the block now. */
  get tall() { return Math.max(0.0008, (this.high * this.left) / this.all); },
  thin() {
    const { sys, node, box: b } = this; if (!this.left) { node.visible = false; note(sys, 'That was the last one'); later(sys, 0, () => { if (node.parent) sys.physics.remove(node); }); return; }
    const k = this.tall / this.high; for (const { c, y, s } of this.kids) { c.scale.y = s * k; c.position.y = b.min.y + (y - b.min.y) * k; } touch(sys, node); const r = propOf(sys, node); if (r) reshape(sys, r, [{ box: [b.max.x - b.min.x - 0.001, this.tall, b.max.z - b.min.z - 0.001], at: [(b.min.x + b.max.x) / 2, b.min.y + this.tall / 2, (b.min.z + b.max.z) / 2] }], { mass: Math.max(0.0015, this.mass * k) });
  },
  /** The writing on the block goes with the sheet it is on. */
  move(to) { const from = Ink.of(this.sys, this.node, false), f = from?.faces.get('+y'); if (!f?.strokes.length) return; const b = this.box, c = [(b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2], ink = Ink.of(this.sys, to), g = ink.make('+y', f.a, f.s); g.strokes = f.strokes.map((s) => ({ ...s, pts: s.pts.map((v, i) => v - c[i % 2]) })); g.dirty = true; ink.faces.set('+y', g); ink.flush(); f.strokes = []; from.hide(); from.show(); },
  interact(kind, ev) {
    if (kind !== 'use' || !this.left) return false; const { sys, node } = this; if (ev.tool ? !isHeld(sys, node) : ev.held) return false; this.learn(); const b = this.box, { w, d } = this;
    const m = strip(w, d, this.look.mat, { uv: this.look.uv, nx: 5, nz: 10, curl: this.sticky ? 0.006 : 0.002, seed: seedOf(node) + this.left, jag: 0 }), at = node.localToWorld(v3((b.min.x + b.max.x) / 2, b.min.y + this.tall + 0.002, (b.min.z + b.max.z) / 2)), r = loose(sys, { name: 'note', mass: Math.max(0.0009, w * d * 0.08), mat: 'paper', meshes: [m], cols: [{ size: [w - 0.004, 0.0012, d - 0.004], at: [0, 0.0008, 0] }], pos: at, quat: node.getWorldQuaternion(new sys.THREE.Quaternion()), hs: { behavior: this.sticky ? ['use_target', 'use_sticky', 'use_paper'] : ['use_target', 'use_paper'], grip: { rot: [58, 0, 0], dist: 0.36, right: 0.05, up: -0.07 } } }); if (!r) return false;
    this.left--; this.move(r.node); if (ev.tool) sys.grab.drop({ still: true }); this.thin(); pile(sys, 'note', r.node, 24); sound(sys, this.sticky ? 'peel' : 'tear_short', at, 0.8); this.last = r; give(sys, r, { x: 0, y: 0.4, z: 0 }); return true;
  },
};
