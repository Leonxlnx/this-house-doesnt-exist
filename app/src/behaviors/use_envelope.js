// A closed letter. {"behavior": "use_envelope"}; "letter": which one is in it (LETTERS in use_pages.js; without it the picture on the envelope decides, a bill holds a bill).
// Right button (hold half a second) or E with the letter in the hand: it is torn open along the top, a strip of paper falls off, and the letter itself is in the hand. The empty envelope stays a
// piece of paper. One that was opened already only gives its letter. A small parcel is torn open in the same way: the buttons that were ordered fall out.
import { boxOf, isHeld, islands, loose, propOf, seedOf, sound, split, touch, v3, tapped } from './use_common.js';
import { cutSheet, meshOfSoup } from './use_sheet.js';
import { LETTERS, coverOf, letterOf } from './use_pages.js';
import { little } from './use_little.js';

const TIME = 0.45, SIZE = { print: [0.2159, 0.2794], hand: [0.148, 0.21], card: [0.152, 0.0855] };
/** Paper with print on one side. Letter paper was folded in three: the outer thirds stand up a little. A card is flat. */
export function letterMesh(mat, back, [W, H] = SIZE.print) {
  const fold = H > 0.25 ? 0.012 : H > 0.15 ? 0.007 : 0, nx = 4, nz = 12, z = (v) => (v - 0.5) * H, y = (v) => 0.0006 + fold * Math.max(0, Math.abs(v - 0.5) - 1 / 6) ** 1.1 * 3 + 0.0004 * Math.sin(v * 9), out = []; for (const [side, m] of [[1, mat], [-1, back]]) { const p = [], t = []; for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const q = (a, b) => [(a / nx - 0.5) * W, y(b / nz) + (side > 0 ? 0.0001 : 0), z(b / nz), a / nx, b / nz], A = q(i, j), B = q(i + 1, j), C = q(i + 1, j + 1), D = q(i, j + 1); for (const tri of side > 0 ? [[A, D, C], [A, C, B]] : [[A, C, D], [A, B, C]]) for (const v of tri) { p.push(v[0], v[1], v[2]); t.push(v[3], v[4]); } } out.push(meshOfSoup({ p, t, mat: m }, side > 0 ? 'letter' : 'letter_back')); } return out;
}
export default {
  name: 'use_envelope',
  setup(node, hs, sys) { this.sys = sys; this.n = hs.letter ?? null; this.torn = !!hs.torn; this.t = 0; this.busy = false; this.done = false; },
  /** What is in it: the metadata, else the address side of the drawing, else the same one every time. -1 = a parcel. */
  learn() {
    if (this.n !== null) return this.n; if (/parcel/.test(this.hs.name ?? '')) return (this.n = -1);
    // what looks up: a good part of it must lie in one of the pictures (in a torn one the back and the page look up too)
    const up = new Map(); let all = 0; for (const e of islands(this.node)) { const T = e.mesh.geometry.attributes.uv; if (!T) continue; const x = e.xyz; for (let i = 0; i < e.tris.length; i += 3) { const [a, b, c] = [e.tris[i], e.tris[i + 1], e.tris[i + 2]], A = (x[b * 3 + 2] - x[a * 3 + 2]) * (x[c * 3] - x[a * 3]) - (x[b * 3] - x[a * 3]) * (x[c * 3 + 2] - x[a * 3 + 2]); if (A <= 0) continue; all += A; const got = coverOf((T.getX(a) + T.getX(b) + T.getX(c)) / 3, (T.getY(a) + T.getY(b) + T.getY(c)) / 3); if (got) up.set(got.letter, [(up.get(got.letter)?.[0] ?? 0) + A, got]); } }
    const at = [...up.values()].sort((p, q) => q[0] - p[0]).find(([A]) => A > all * 0.3)?.[1];
    if (at) { this.torn ||= at.open; return (this.n = at.letter); } return (this.n = /card/.test(this.hs.name ?? '') ? 6 : seedOf(this.node) % 4);
  },
  interact(kind, ev) { if (kind === 'drag') return true; if (kind === 'release') { const click = this.busy && tapped(ev); this.busy = false; if (!this.done) this.t = 0; if (click && !this.done && isHeld(this.sys, this.node)) this.sys.grab.toss(0.15); return true; } if (!ev.tool || !isHeld(this.sys, this.node) || this.done) return false; if (kind === 'press') { this.busy = true; this.t = 0; return true; } if (kind === 'use' && !this.sys.input?.down?.('Mouse2')) { this.open(); return true; } return false; },
  update(dt) { if (this.busy && !this.done && isHeld(this.sys, this.node) && (this.t += dt) > TIME) this.open(); },
  open() {
    if (this.done) return; const { sys, node } = this, r = propOf(sys, node); if (!r) return; this.done = true; this.learn(); const b = boxOf(node), pos = r.p1.clone(), quat = r.q1.clone(); let got = null;
    if (this.torn) { sound(sys, 'paper_soft', node); const e = islands(node).find((q) => { const s = q.box.getSize(v3()); return Math.abs(s.x - 0.215) < 0.005 && Math.abs(s.z - 0.094) < 0.006; }); if (e) { const p = split(sys, node, (q) => (q.tris[0] === e.tris[0] && q.mesh.uuid === e.mesh.uuid ? 'page' : null)); if (p.page) { p.page.visible = false; touch(sys, p.page); } } }          // the page that looked out is the one in the hand now
    else { sound(sys, 'envelope', node); const z = b.min.z + 0.007, n = 14, path = []; for (let i = 0; i <= n; i++) path.push([b.min.x - 0.004 + ((b.max.x - b.min.x + 0.008) * i) / n, z + 0.0016 * Math.sin(i * 2.3) + 0.0009 * Math.sin(i * 5.1)]); try { got = cutSheet(sys, r, path); } catch (e) { sys.report?.('use_envelope', e); } }
    // the envelope goes to the table, what was in it is read
    if (sys.grab.held) sys.grab.drop(); if (got?.[0]) for (const c of got) c.body.setLinvel({ x: 0, y: -0.2, z: 0 }, true);
    if (this.n < 0) { this.fell = []; for (let i = 0; i < 7; i++) { const p = pos.clone().add(v3(((i % 3) - 1) * 0.024 + 0.004 * Math.sin(i * 7), 0.02 + 0.007 * i, (((i * 2) % 3) - 1) * 0.022)), q = little(sys, 'button', p, { seed: 71 + i * 13 }); if (q) this.fell.push(q); } sys.events?.emit?.('letter', { node, n: -1 }); return; }
    const size = SIZE[LETTERS[this.n % LETTERS.length][0]] ?? SIZE.print, paper = letterMesh(letterOf(this.n), letterOf(this.n), size); const back = paper[1]; back.geometry.attributes.uv.array.fill(0.012); const l = loose(sys, { name: 'letter', mass: 0.0045, mat: 'paper', meshes: paper, cols: [{ size: [size[0] - 0.012, 0.0012, size[1] - 0.012], at: [0, 0.0008, 0] }], pos: pos.add(v3(0, 0.02, 0)), quat, hs: { behavior: ['use_target', 'use_paper'], grip: { rot: [68, 0, 0], dist: size[1] > 0.25 ? 0.42 : 0.34, right: 0.0, up: -0.05 } } }); if (!l) return; sys.grab.take(l.node); this.letter = l; sys.events?.emit?.('letter', { node: l.node, n: this.n });
  },
};
