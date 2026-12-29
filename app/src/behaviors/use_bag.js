// Bags hold things. {"behavior": "use_bag"} on a backpack (zip over the top) or a tote (always open). "inside": [asset ids] what is in it when the house is new.
//   the bag stands: a click opens the zip; open: a click takes the last thing out, with something in the hand it goes in; empty: a click closes it.
//   the bag is in the hand: right button and move the mouse, the slider follows; a click or E runs it all the way. Turned upside down with the zip open, the things fall out.
import * as THREE from 'three';
import { Rub, UP, adopt, boxOf, clamp, isHeld, islands, mesh, note, pivot, plain, propOf, recOf, release, reshape, rng, seedOf, shapeOf, smooth, sound, split, touch, v3, tapped } from './use_common.js';
import { KINDS, little } from './use_little.js';

const TIME = 0.75, FULL = 0.010, LONGEST = 0.42;           // seconds of the slider for the whole way, cubic metres of things, longest thing (m)
/** What was never taken out since the last day of school, and what is in a bag that goes along every day. First = deepest. Names with a / are assets (only when the house has loaded them). */
const LISTS = [['stick', 'paper ball', 'small/notebook', 'wrapper', 'stone', 'pencil', 'crayon'], ['crayon', 'wrapper', 'small/drink_bottles', 'stone', 'stone', 'adhesive bandage', 'paper ball'], ['pencil', 'paper ball', 'small/notebook', 'hair tie', 'pencil', 'wrapper']], POCKET = ['hair tie', 'small/pen', 'adhesive bandage', 'small/glasses', 'wrapper', 'pencil'];
const _p = v3(), _q = new THREE.Quaternion(), _t = v3(), _n = v3(), _b = v3(), _m = new THREE.Matrix4(), _u = v3();
export default {
  name: 'use_bag',
  setup(node, hs, sys) {
    this.sys = sys; this.items = []; this.vol = 0; this.o = 0; this.want = 0; this.busy = false; this.spill = 0; this.ready = false; this.zipped = /backpack|zip|toiletry|pencil/.test(hs.name ?? ''); if (!this.zipped) this.o = this.want = 1; const r = rng(seedOf(node) + 3); this.first = [...(hs.inside ?? (this.zipped ? LISTS[seedOf(node) % LISTS.length] : POCKET.filter(() => r() < (/shopping|paper bag/.test(hs.name ?? '') ? 0.12 : 0.4))))]; this.rub = new Rub(sys, 'cloth');
  },
  dispose() { this.rub.stop(); this.clear(); },
  // ---------------------------------------------------------------- the zip
  /** The line of the main zip, as points and normals in the frame of the bag, from the slider to the far end. */
  learn() {
    if (this.ready) return; this.ready = true; const { node, sys } = this; this.box = boxOf(node); this.rec = propOf(sys, node); this.was = this.rec ? shapeOf(sys, this.rec) : null; const c = this.box.getCenter(v3()), S = this.box.getSize(v3()); this.mouth = v3(c.x, this.box.max.y - S.y * 0.06, c.z); this.top = UP.clone(); if (!this.zipped) return;
    const list = islands(node), s = v3(), cand = list.filter((e) => { e.box.getSize(s); const l = [s.x, s.y, s.z].sort((a, b) => b - a); return l[0] > 0.16 && l[1] > 0.06 && e.tris.length < 3000 && l[0] < Math.max(S.x, S.y, S.z) * 0.99 && !this.solid(e); }); if (!cand.length) { this.zipped = false; this.o = this.want = 1; return; }
    const z = cand.reduce((a, b) => (b.box.getSize(s).length() > a.box.getSize(_p).length() ? b : a)), g = v3(), P = [], seen = new Set(); for (const i of z.tris) if (!seen.has(i)) { seen.add(i); P.push(v3(z.xyz[i * 3], z.xyz[i * 3 + 1], z.xyz[i * 3 + 2])); } for (const p of P) g.add(p); g.divideScalar(P.length);
    // plane of the zip: across it the line is thin; order by the angle around the middle of the bag
    const body = list.reduce((a, b) => (b.box.getSize(s).length() > a.box.getSize(_p).length() ? b : a)).box.getCenter(v3()), way = v3().copy(g).sub(body); if (way.length() < 0.02) way.copy(UP); way.normalize(); const x = v3(1, 0, 0); x.addScaledVector(way, -x.dot(way)).normalize(); const o = body.clone().addScaledVector(way, 0.02), at = P.map((p) => { _p.copy(p).sub(o); return [Math.atan2(_p.dot(x), _p.dot(way)), p]; }).sort((a, b) => a[0] - b[0]); const lo = at[0][0], hi = at[at.length - 1][0], n = 22, pts = []; for (let i = 0; i <= n; i++) { const a = lo + ((hi - lo) * i) / n, w = ((hi - lo) / n) * 0.9, l = at.filter((q) => Math.abs(q[0] - a) < w); if (!l.length) continue; const m = v3(); for (const q of l) m.add(q[1]); pts.push(m.divideScalar(l.length)); }
    // the slider: the small piece nearest to the line
    const near = (e) => { e.box.getCenter(_u); let d = 1, k = 0; pts.forEach((p, i) => { const l = p.distanceTo(_u); if (l < d) { d = l; k = i; } }); return [d, k]; }, small = list.filter((e) => e.box.getSize(s).length() < 0.05 && !e.used).map((e) => [e, ...near(e)]).filter((q) => q[1] < 0.035).sort((a, b) => a[1] - b[1]); const from = small.length ? small[0][2] : 0; if (from > pts.length / 2) pts.reverse(); const start = from > pts.length / 2 ? pts.length - 1 - from : from; this.line = pts.slice(start); this.nrm = this.line.map((p) => p.clone().sub(o).normalize()); this.slide = small.map((q) => q[0]); this.len = this.line.reduce((l, p, i) => l + (i ? p.distanceTo(this.line[i - 1]) : 0), 0);
    this.top = way; this.mouth = this.line[Math.floor(this.line.length / 2)].clone();
  },
  solid(e) { const s = e.box.getSize(_u); return Math.min(s.x, s.y, s.z) > 0.09; },
  build() {
    if (this.show || !this.line) return; const { sys, node } = this, n = this.line.length; this.show = new THREE.Group(); this.show.name = 'zip_open'; const strip = (w, rows, mat, name) => { const g = new THREE.BufferGeometry(), ix = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * rows * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * rows * 3), 3)); for (let i = 0; i + 1 < n; i++) for (let j = 0; j + 1 < rows; j++) { const a = i * rows + j; ix.push(a, a + rows, a + 1, a + 1, a + rows, a + rows + 1, a, a + 1, a + rows, a + 1, a + rows + 1, a + rows); } g.setIndex(ix); g.boundingSphere = new THREE.Sphere(this.mouth.clone(), this.len); const m = mesh(g, mat, null, name); m.castShadow = false; m.morphTargetInfluences = [0]; this.show.add(m); return m; };
    this.hole = strip(0, 3, plain('bag_inside', '#0c0d10', 1), 'hole'); this.lips = [0, 1].map((i) => strip(0, 2, plain('zip_tape', '#17181b', 0.8), `lip_${i}`)); node.add(this.show); adopt(sys, this.show); if (this.slide.length) { const l = new Set(this.slide); this.parts = split(sys, node, (e) => (l.has(this.slide.find((q) => q.mesh === e.mesh && q.tris[0] === e.tris[0])) ? 'slider' : null)); if (this.parts.slider) { this.zero = this.line[0].clone(); pivot(this.parts.slider, this.zero); } }
  },
  clear() { if (this.show) { release(this.sys, this.show); this.show.removeFromParent(); this.show.traverse((m) => m.geometry?.dispose()); this.show = null; } this.parts?.undo(); this.parts = null; },
  /** Open as far as the slider is: the halves gape, most in the middle of the open part. */
  draw() {
    if (!this.line) return; if (this.o <= 0) { this.clear(); return; } this.build(); const n = this.line.length, H = this.hole.geometry.attributes, end = this.o * (n - 1), put = (A, k, p) => { A.array[k * 3] = p.x; A.array[k * 3 + 1] = p.y; A.array[k * 3 + 2] = p.z; }; for (let i = 0; i < n; i++) {
      const j = Math.min(i, end), a = Math.floor(j), f = j - a, p = _p.copy(this.line[a]).lerp(this.line[Math.min(n - 1, a + 1)], f), N = _n.copy(this.nrm[a]).lerp(this.nrm[Math.min(n - 1, a + 1)], f).normalize(); _t.copy(this.line[Math.min(n - 1, a + 1)]).sub(this.line[Math.max(0, a - (a === n - 1 ? 1 : 0))]).normalize(); _b.crossVectors(_t, N).normalize(); const w = 0.030 * this.o ** 0.5 * Math.sin(Math.PI * clamp(end > 0 ? i / end : 0)) ** 0.7 * (i >= end ? 0 : 1);
      for (let c = 0; c < 3; c++) { put(H.position, i * 3 + c, _u.copy(p).addScaledVector(_b, (c - 1) * w).addScaledVector(N, 0.0022 - 0.0008 * (c === 1 ? 1 : 0))); put(H.normal, i * 3 + c, N); } for (const [q, L] of this.lips.entries()) { const s = q ? 1 : -1, A = L.geometry.attributes; for (let c = 0; c < 2; c++) { put(A.position, i * 2 + c, _u.copy(p).addScaledVector(_b, s * (w + c * 0.006 * (w > 0 ? 1 : 0))).addScaledVector(N, 0.0026 + 0.0030 * (1 - c) * (w > 0 ? 1 : 0))); put(A.normal, i * 2 + c, N); } }
    }
    for (const m of [this.hole, ...this.lips]) { m.geometry.attributes.position.needsUpdate = m.geometry.attributes.normal.needsUpdate = true; touch(this.sys, m); } if (this.parts?.slider) { const a = Math.min(n - 2, Math.floor(end)), f = end - a; _p.copy(this.line[a]).lerp(this.line[a + 1], f); this.parts.slider.position.copy(_p); _n.copy(this.nrm[a]).lerp(this.nrm[a + 1], f).normalize(); this.parts.slider.quaternion.setFromUnitVectors(this.nrm[0], _n); touch(this.sys, this.parts.slider); }
  },
  // ---------------------------------------------------------------- things
  /** Why something does not go in, or null. */
  no(node) { const r = propOf(this.sys, node); if (!r || node === this.node) return 'no'; const b = [r.bh.x, r.bh.y, r.bh.z].map((x) => x * 2).sort((a, c) => c - a); if (b[0] > LONGEST || b[1] > 0.26 || b[2] > 0.14 || r.mass > 4) return 'Does not fit in'; if (r.hs.container && r.hollow && !/bottle/.test(r.hs.name ?? '')) return 'That would spill'; return this.vol + 0.55 * b[0] * b[1] * b[2] > FULL ? 'Bag is full' : null; },
  put(node) {
    this.learn(); const { sys } = this, r = propOf(sys, node), v = 0.55 * 8 * r.bh.x * r.bh.y * r.bh.z; if (sys.grab.held === node) sys.grab.drop(); this.items.push({ node, mass: r.mass, v, hs: r.hs }); this.vol += v; sys.physics.remove(node); this.weigh(); sound(sys, 'bag', this.world(), 0.8); sys.events?.emit?.('bag', { node: this.node, put: node }); return true;
  },
  weigh() { const r = recOf(this.sys, this.node); if (!r?.body || !this.was) return; const m = (this.hs.mass ?? 1) + this.items.reduce((s, i) => s + i.mass, 0); reshape(this.sys, r, this.was, { mass: m }); },
  world(out = v3()) { this.learn(); this.node.updateWorldMatrix(true, false); return out.copy(this.mouth).applyMatrix4(this.node.matrixWorld); },
  get empty() { return !this.items.length && !this.first.length; },
  /** The last thing comes back into the world above the opening. */
  out(push = null) {
    const { sys, node } = this, at = this.world(), n = _n.copy(this.top).transformDirection(node.matrixWorld).clone(); let r = null; const i = this.items.pop(); if (i) { this.vol -= i.v; at.addScaledVector(n, 0.05); i.node.position.copy(at); sys.scene.add(i.node); r = sys.physics.adopt(i.node); this.weigh(); }
    else while (this.first.length && !r) { const id = this.first.pop(), p = at.clone().addScaledVector(n, 0.05); if (KINDS.includes(id)) { r = little(sys, id, p, { seed: seedOf(node) + this.first.length * 31 }); continue; } let x = null; try { x = sys.physics.spawn?.(id, p, null) ?? null; } catch { x = null; } r = x ? recOf(sys, x) : null; if (r && r.kind !== 'prop') { r = null; } if (r && this.no(r.node) === 'Does not fit in') { sys.physics.remove(r.node); r = null; } }
    if (!r?.body) return null; sound(sys, 'bag', at, 0.6, 1.15); if (push) { r.body.setLinvel({ x: push.x, y: push.y, z: push.z }, true); return r.node; } if (!sys.grab.held) sys.grab.take(r.node); sys.events?.emit?.('bag', { node, out: r.node }); return r.node;
  },
  // ---------------------------------------------------------------- hands
  run(to) { if (!this.zipped) return; this.learn(); if (!this.zipped) return; this.want = to; this.auto = true; },
  prompt(ev) { if (ev?.tool) return null; if (ev?.held) { if (this.o < 0.5 || ev.held === this.node) return null; const no = this.no(ev.held); return no ? (no === 'no' ? null : no) : `Put in ${this.hs.name}`; } if (this.o < 0.5) return this.zipped ? `Unzip ${this.hs.name}` : null; return this.empty ? (this.zipped ? `Zip up ${this.hs.name}` : null) : 'Take something out'; },
  interact(kind, ev) {
    const held = isHeld(this.sys, this.node); if (kind === 'drag') { if (this.busy && this.line) { this.auto = false; this.want = clamp(this.want + (ev.dx + Math.abs(ev.dy) * Math.sign(ev.dx || 1) * 0.3) / this.len); } return true; } if (kind === 'release') { if (this.busy && tapped(ev) && Math.abs(this.want - this.o) < 0.08) this.run(this.o > 0.5 ? 0 : 1); this.busy = false; return true; }
    if (kind === 'press') { if (!ev.tool || !held || !this.zipped) return false; this.learn(); this.want = this.o; this.busy = true; return true; } if (kind !== 'use') return false;
    if (ev.tool) { if (!held || !this.zipped || this.sys.input?.down?.('Mouse2')) return false; this.run(this.o > 0.5 ? 0 : 1); return true; }
    if (ev.held) { if (this.o < 0.5 || ev.held === this.node) return false; const no = this.no(ev.held); if (!no) return this.put(ev.held); if (no === 'no') return false; note(this.sys, no); return true; }
    if (this.o < 0.5) { if (!this.zipped) return false; this.run(1); return true; } if (this.empty) { if (!this.zipped) return false; this.run(0); return true; } return !!this.out();
  },
  fixed(h) {
    if (this.o < 0.35 || this.empty) return; const r = recOf(this.sys, this.node); if (!r?.body || (r.body.isSleeping?.() && !r.held)) return; _n.copy(this.top ?? UP).applyQuaternion(r.q1); if (_n.y > -0.35) { this.spill = 0.15; return; } if ((this.spill -= h) > 0) return; this.spill = 0.22; const v = _n.multiplyScalar(0.5).clone(); this.out(v);
  },
  update(dt) {
    if (this.o === this.want) { if (this.rub.h) this.rub.to(0, null, dt); return; } const was = this.o, to = this.want, k = dt / TIME; this.o = this.auto ? (to > was ? Math.min(to, was + k) : Math.max(to, was - k)) : was + clamp(to - was, -k * 2.2, k * 2.2); if (Math.floor(was * 3.999) !== Math.floor(this.o * 3.999) || was === 0 || was === 1) sound(this.sys, 'zip', this.world(_u), 0.8 * smooth(1.4), this.want > was ? 1 : 0.92); this.draw();
  },
};
