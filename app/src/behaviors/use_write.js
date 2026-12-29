// Everything that writes: ball pen, felt pen, marker, highlighter, pencil, coloured pencil, crayon. {"behavior": "use_write"}; optional "ink": {color, width, alpha, soft}.
// Right button on paper (or left button on it) and move: the pen comes down, its tip follows the hand, and the line is drawn where the tip really is.
// E with nothing in front: cap off and on, click of the ball pen, a pencil turns round so that its rubber end works. The cap is pulled off by itself when somebody starts to write.
import * as THREE from 'three';
import { Ink } from './use_ink.js';
import { RUB, Rub, Steer, boxOf, clamp, handFrame, isHeld, isPaper, islands, labelOf, onPlane, orient, recOf, rng, seedOf, smooth, sound, split, swatch, touch, v3 } from './use_common.js';

const X = Object.freeze(v3(1, 0, 0));
/** width m, alpha, soft: a rubber takes it away. */
const KINDS = {
  pen: { word: 'Write', width: 0.0005, rub: 'pen' }, 'felt pen': { word: 'Draw', width: 0.0021, alpha: 0.96, rub: 'marker' }, marker: { word: 'Write', width: 0.0013, rub: 'marker', color: '#17171a' }, highlighter: { word: 'Highlight', width: 0.0045, alpha: 0.42, rub: 'marker', color: '#f4e11e' },
  pencil: { word: 'Write', width: 0.0006, alpha: 0.96, soft: true, rub: 'pencil', color: '#5c5c61', kind: 'pencil' }, 'colored pencil': { word: 'Draw', width: 0.0010, alpha: 0.96, rub: 'pencil', kind: 'pencil' }, crayon: { word: 'Draw', width: 0.0034, alpha: 0.96, rub: 'crayon', kind: 'crayon' },
  chalk: { word: 'Draw', width: 0.0060, alpha: 0.85, soft: true, rub: 'crayon', color: '#eceae6', kind: 'crayon' }, 'correction tape': { word: 'Cover up', width: 0.0050, rub: 'tape', color: '#f5f4ef', kind: 'highlighter' }, 'glue stick': { word: 'Glue', width: 0.0170, alpha: 0.16, rub: 'crayon', color: '#a893cf', kind: 'highlighter' },
};
/** Pencils get blunt: after so many metres the line is twice as wide (a sharpener makes them sharp again). */
const BLUNT = 6;
const INKS = { '#2a4f94': '#213f92', '#2b2b2d': '#1b1b20', '#b83227': '#ad2620' }, CRAYON = ['#b82a20', '#db6c22', '#ebbd2c', '#2c7a45', '#28509a', '#6d4596', '#6b4831', '#232326'];
const CAPPED = /^(pen|felt pen|marker|highlighter|glue stick)$/;
/** Seconds: cap from the tip to the back, a pencil turning round. */
const CAP = 0.38, FLIP = 0.3;
const HOVER = 0.012, INKED = 0.0016, PRESS = 0.00025, FAST = 1.5;

const _p = v3(), _n = v3(), _d = v3(), _t = v3(), _r = v3(), _w = v3(), _q = new THREE.Quaternion(), _uv = [0, 0];

/** Can this be written on here? Gives the record, the face and its ink. */
export function writable(sys, ev, reach = 1.7) {
  if (!ev?.node || !ev.normal || ev.distance > reach) return null; const r = recOf(sys, ev.node); if (!r || isHeld(sys, r.node)) return null; const hs = r.hs ?? {}; if (!hs.write && !(isPaper(r) && (r.kind === 'prop' || r.kind === 'static' || r.kind === 'pick'))) return null; if (/crumpled|tissue|box of|roll/.test(hs.name ?? '')) return null;
  const ink = Ink.of(sys, r.node), face = ink.face(ev.normal); return face && !ink.hidden ? { rec: r, node: r.node, ink, face } : null;
}

/** The stroke itself, shared by pens and erasers: comes down, follows, lifts. draw(point on the paper, metres since the last step, h) is called while the tip touches.
 *  The hand leaves a way on the paper (list of points in its axes). The tip runs along that way about LAG seconds behind, so what was drawn while the cap still came off is not lost,
 *  corners stay corners, and after letting go the rest is still written. Pressing again on the same paper while it writes adds a point to which the pen hops. */
const LAG = 0.045, REST = 1.4;
export class Stroke {
  constructor(sys) { this.sys = sys; this.steer = new Steer(sys); this.steer.exact = true; this.on = false; this.down = false; this.p0 = v3(); this.n0 = v3(); this.last = v3(); this.cur = v3(); this.way = []; this.gone = []; this.prev = []; this.moved = 0; this.speed = 0; this.there = false; this.ending = 0; this.up = 0; this.target = null; }
  /** Where the person pressed. From now on drag() keeps the way, also before the pen has started. */
  prepare(target, ev) { target.node.updateWorldMatrix(true, false); this.target = target; this.p0.copy(target.node.worldToLocal(_p.copy(ev.point))); this.n0.copy(ev.normal).transformDirection(_m4.copy(target.node.matrixWorld).invert()); this.cur.copy(this.p0); this.way.length = 0; this.gone = []; this.prev = []; this.there = false; this.ending = this.up = 0; this.rulers = null; }
  /** Pressed again on the same side of the same paper. */
  hop(target, ev) { if (!this.target || target.node !== this.target.node || target.face !== this.target.face) return false; const p = target.node.worldToLocal(ev.point.clone()); p.up = true; this.way.push(p); this.ending = 0; return true; }
  /** The button is up: what is left of the way is still written. */
  leave() { this.ending ||= 1e-6; }
  /** from: own axis from the tip to the back. lean: share of the direction that is upright. */
  begin(node, tip, from, target, ev, { lean = 0.78, side = null, press = PRESS } = {}) {
    if (!this.steer.start(node, tip, { speed: FAST })) return false; if (ev) this.prepare(target, ev); this.on = true; this.down = false; this.from = from; this.lean = lean; this.side = side; this.press = press; this.moved = this.speed = 0; return true;
  }
  /** Every frame while the button is down: the spot on the paper the person points at now. */
  drag(ev) {
    const node = this.target?.node; if (!node?.parent || !ev.hand || this.way.length > 1500) return; node.updateWorldMatrix(true, false); if (!onPlane(this.sys, ev.hand, _p.copy(this.p0).applyMatrix4(node.matrixWorld), _n.copy(this.n0).transformDirection(node.matrixWorld), _t)) return;
    this.guide(_t); node.worldToLocal(_t); const w = this.way, n = w.length; if ((w[n - 1] ?? this.cur).distanceTo(_t) <= 0.0004) return;
    // the mouse gives sixty points a second: a fast curve would be a polygon. The piece before the last one gets the bend its neighbours ask for (Catmull-Rom).
    if (n > 1 && !w[n - 1].up) { const b = w[n - 2], c = w[n - 1], a = b.up ? b : w[n - 3] ?? this.cur, m = Math.min(5, Math.floor(b.distanceTo(c) / 0.0015)); const more = []; for (let i = 1; i < m; i++) { const t = i / m, t2 = t * t, t3 = t2 * t; more.push(v3().addScaledVector(a, (-t3 + 2 * t2 - t) / 2).addScaledVector(b, (3 * t3 - 5 * t2 + 2) / 2).addScaledVector(c, (-3 * t3 + 4 * t2 + t) / 2).addScaledVector(_t, (t3 - t2) / 2)); } if (more.length) w.splice(n - 1, 0, ...more); }
    w.push(_t.clone());
  }
  /** A ruler that lies on the paper: a pen that comes to its long side runs along it, on the side where it began. */
  guide(p) {
    if (!this.rulers) { this.rulers = []; for (const [n, r] of this.sys.physics?.byNode ?? []) if (r.kind === 'prop' && !r.held && /\bruler$|yardstick|straightedge/.test(r.hs?.name ?? '') && r.p1.distanceTo(p) < 0.5) this.rulers.push({ node: n, box: boxOf(n), side: 0 }); }
    for (const r of this.rulers) { if (!r.node.parent) continue; r.node.updateWorldMatrix(true, false); const l = r.node.worldToLocal(_g.copy(p)), b = r.box, k = b.max.x - b.min.x >= b.max.z - b.min.z ? 'x' : 'z', o = k === 'x' ? 'z' : 'x', c = (b.min[o] + b.max[o]) / 2, half = (b.max[o] - b.min[o]) / 2 + 0.0008, d = l[o] - c; if (Math.abs(l.y - b.min.y) > 0.02) continue; const along = l[k] > b.min[k] && l[k] < b.max[k]; if (!along) { r.side = 0; continue; } if (!r.side) r.side = d < 0 ? -1 : 1; if (d * r.side > half + 0.004) continue; const y = _g2.copy(p); l[o] = c + r.side * half; r.node.localToWorld(l); p.set(l.x, y.y, l.z); }
  }
  /** One step along the way: the farther behind, the faster, but never faster than the hand can lead a pen. */
  walk(h) {
    const { way, cur } = this; this.prev = this.gone; this.gone = []; if (this.up > 0) { this.up -= h; return; } if (!this.there || !way.length) return; let left = 0, a = cur; for (const p of way) { if (p.up) break; left += a.distanceTo(p); a = p; if (left > 0.1) break; }
    for (let s = h * clamp(left / LAG, 0.03, FAST * 0.75); way.length && s > 0; ) { const p = way[0], d = cur.distanceTo(p); if (p.up) { cur.copy(p); way.shift(); this.there = false; this.up = 0.045; return; } if (d <= s) { cur.copy(p); way.shift(); s -= d; } else { cur.lerp(p, s / d); s = 0; } this.gone.push(cur.clone()); }
  }
  /** Returns false when it ended by itself: the thing left the hand, the paper is gone. */
  fixed(h, draw) {
    if (!this.on) return false; const { sys, target, steer } = this; if (!target.rec.node.parent || !steer.on) { this.end(); return false; } const node = target.node; node.updateWorldMatrix(true, false); _n.copy(this.n0).transformDirection(node.matrixWorld); _p.copy(this.p0).applyMatrix4(node.matrixWorld);
    // the point of the way, on the plane of the paper; beyond its edge the pen lifts
    this.walk(h); let lift = this.press; const b = (target.box ??= boxOf(node)), l = _w.copy(this.cur), f = target.face; let out = 0; for (const a of [f.u, f.v]) { const x = l.getComponent(a), c = clamp(x, b.min.getComponent(a), b.max.getComponent(a)); out += Math.abs(x - c); if (Math.abs(x - c) > 0.03) l.setComponent(a, c + Math.sign(x - c) * 0.03); }
    _t.copy(node.localToWorld(l)); steer.at(_r); const side = _d.subVectors(_r, _t).addScaledVector(_n, -_d.dot(_n)).length(); if (out > 0.0005) lift = 0.006; else if (!this.there && (side > 0.002 || this.up > 0)) lift = side > 0.02 ? HOVER : 0.004; _t.addScaledVector(_n, lift);
    const { right, away } = handFrame(sys, _n, _w, _d); const s = Math.sqrt(1 - this.lean * this.lean), dir = _dir.copy(_n).multiplyScalar(this.lean).addScaledVector(right, s * 0.62).addScaledVector(away, -s * 0.785); steer.aim(_t, orient(this.from, dir, this.side, right, _q)); steer.fixed(h); if (!steer.on) { this.end(); return false; }
    const height = _w.subVectors(_r, _p).dot(_n), was = this.down; this.down = height < INKED + this.press && height > -0.012 && out <= 0.0005 && (this.there || (side < 0.002 && this.up <= 0)); if (this.down || out > 0.0005) this.there = true;
    if (this.ending && ((this.ending += h) > REST || (this.there && !this.way.length && steer.err < 0.002))) { if (this.down && !was) draw(_r, 0, h, true); return false; }
    if (!this.down) { this.speed *= 0.8; return true; } if (!was) { this.last.copy(_r); draw(_r, 0, h, true); return true; }     // the tip is one step behind the point of the way; when it is really there, every point it went over counts, not only where it stands now
    const l1 = this.prev.at(-1); if (l1 && _w.copy(l1).applyMatrix4(node.matrixWorld).sub(_r).addScaledVector(_n, -_w.dot(_n)).length() < 0.0025) { let all = 0; for (const p of this.prev) { const q = p.clone().applyMatrix4(node.matrixWorld), d = this.last.distanceTo(q); all += d; this.last.copy(q); draw(q, d, h, false); } this.moved += all; this.speed += (all / h - this.speed) * 0.2; return true; }
    const step = this.last.distanceTo(_r); this.speed += (step / h - this.speed) * 0.2; this.moved += step; this.last.copy(_r); draw(_r, step, h, false); return true;
  }
  end(back = true) { this.ending = 0; this.way.length = 0; if (!this.on) return; this.on = false; this.down = false; this.steer.stop(back); this.speed = 0; }
}
const _m4 = new THREE.Matrix4(), _dir = v3(), _g = v3(), _g2 = v3();

export default {
  name: 'use_write',
  setup(node, hs, sys) {
    this.sys = sys; this.label = labelOf(sys, node); const kind = KINDS[this.label] ?? KINDS[hs.kind] ?? KINDS.pen; this.kind = { alpha: 1, soft: false, kind: 'pen', ...kind }; this.own = hs.ink ?? null; this.stroke = new Stroke(sys); this.rub = new Rub(sys, kind.rub); this.parts = null; this.capT = 1; this.capOn = false; this.flip = 0; this.flipTo = 0; this.known = false; this.line = null; this.waiting = null;
    // a ball pen that lay in the drawer for weeks: the first centimetres come in pieces. The same pens every time.
    const r = rng(seedOf(node) ^ 0x51ed); this.r = r; this.dry = hs.dry ?? (this.label === 'pen' && r() < 0.22 ? 0.03 + 0.05 * r() : 0);
  },
  dispose() { this.stroke.end(); this.rub.stop(); this.parts?.undo(); this.parts = null; },

  /** Looks at the drawing once, when somebody wants to use it: long axis, which end writes, cap, colour. */
  learn() {
    if (this.known) return; this.known = true; const { node } = this, list = islands(node), b = boxOf(node), size = b.getSize(v3()), a = size.x >= size.y && size.x >= size.z ? 0 : size.y > size.z ? 1 : 2, L = size.getComponent(a), lo = b.min.getComponent(a), hi = b.max.getComponent(a), mid = b.getCenter(v3()); this.axis = a; this.box = b; this.len = L;
    // the end that writes: -X for everything of the pen pack, for other things the thinner end
    const radius = (end) => { let r = 0, n = 0; for (const e of list) for (let i = 0; i < e.xyz.length; i += 3) { const q = e.xyz[i + a], d = end < 0 ? q - lo : hi - q; if (d < L * 0.05) { r += Math.hypot(e.xyz[i + (a + 1) % 3] - mid.getComponent((a + 1) % 3), e.xyz[i + (a + 2) % 3] - mid.getComponent((a + 2) % 3)); n++; } } return n ? r / n : 1; };
    this.end = /small\/pen/.test(node.userData.asset ?? '') || a === 0 && KINDS[this.label] && !/crayon|correction|chalk/.test(this.label) ? -1 : radius(-1) <= radius(1) ? -1 : 1; this.color = this.own?.color ?? this.kind.color ?? this.inkOf(list);
    this.hood = []; if (CAPPED.test(this.label)) {
      const span = (e) => [e.box.min.getComponent(a), e.box.max.getComponent(a)], cap = (end) => list.find((e) => { const [p, q] = span(e), l = q - p; return l > 0.024 && l < 0.066 && Math.abs((end < 0 ? p : q) - (end < 0 ? lo : hi)) < 0.0015; }), front = cap(this.end), back = front ? null : cap(-this.end), main = front ?? back;
      if (main) { const [p, q] = span(main); this.hood = list.filter((e) => { if (e === main) return true; const [x, y] = span(e), c = e.box.getCenter(_p), k = (a + 1) % 3, j = (a + 2) % 3, m = main.box.getCenter(_d); return x > p - 0.001 && y < q + 0.001 && Math.hypot(c.getComponent(k) - m.getComponent(k), c.getComponent(j) - m.getComponent(j)) > 0.0045; }); this.capLen = q - p; this.capOn = !!front; }
    }
    const rest = list.filter((e) => !this.hood.includes(e)); this.body = new THREE.Box3(); for (const e of rest) this.body.union(e.box); if (this.body.isEmpty()) this.body.copy(b); this.tip = this.point(this.end, rest); this.back = this.point(-this.end, rest); this.from = v3().setComponent(a, -this.end); this.capT = this.capOn ? 0 : 1; this.capGoal = this.capT;
  },
  /** Middle of an end: the vertices of the last two millimetres. */
  point(end, list) { const a = this.axis, x = end < 0 ? this.body.min.getComponent(a) : this.body.max.getComponent(a), s = v3(); let n = 0; for (const e of list) for (const i of new Set(e.tris)) { const q = _p.set(e.xyz[i * 3], e.xyz[i * 3 + 1], e.xyz[i * 3 + 2]); if (Math.abs(q.getComponent(a) - x) < 0.002) { s.add(q); n++; } } if (n) s.divideScalar(n); else this.body.getCenter(s); return s.setComponent(a, x); },
  inkOf(list) {
    const seen = new Map(); for (const e of list) { const T = e.mesh.geometry.attributes.uv; if (!T) continue; for (const i of new Set(e.tris)) { const u = T.getX(i), v = T.getY(i); if (this.label === 'crayon') { const V = 1 - v; if (u > 0.354 && u < 0.402 && V > 0.4189 && V < 0.5127) return CRAYON[clamp(Math.floor(((0.512695 - V) / 0.09375) * 8), 0, 7)]; } const c = swatch(u, v); if (c) seen.set(c, (seen.get(c) ?? 0) + 1); } }
    if (this.label === 'pen') { for (const c of ['#2a4f94', '#b83227', '#2b2b2d']) if (seen.has(c)) return INKS[c]; return '#213f92'; } const l = [...seen].filter(([c]) => c !== '#2b2b2d').sort((p, q) => q[1] - p[1]); return l[0]?.[0] ?? CRAYON[seedOf(this.node) % 6];
  },
  /** The cap is a part of its own from the first time it moves. */
  cut() { if (this.parts || !this.hood.length) return !!this.parts; const set = new Set(this.hood.map((e) => `${e.mesh.uuid}:${e.tris[0]}`)); this.parts = split(this.sys, this.node, (e) => (set.has(`${e.mesh.uuid}:${e.tris[0]}`) ? 'cap' : 'body')); const c = this.parts.cap; if (!c) return false; const b = boxOf(this.node, c.children), mid = b.getCenter(v3()), main = this.body.getCenter(v3()); for (let k = 0; k < 3; k++) if (k !== this.axis) mid.setComponent(k, main.getComponent(k)); for (const m of c.children) m.geometry.translate(-mid.x, -mid.y, -mid.z); this.capHome = mid; this.capFront = this.capOn; c.position.copy(mid); return true; },
  setCap(on) { this.learn(); if (!this.hood.length || on === (this.capGoal === 0)) return false; if (!this.cut()) return false; this.capGoal = on ? 0 : 1; sound(this.sys, on ? 'cap' : 'uncap', this.node); return true; },
  /** t: 0 on the tip, 1 on the back end. */
  placeCap(t) {
    const c = this.parts.cap, a = this.axis, e = this.end, at = (end) => (end < 0 ? this.body.min : this.body.max).getComponent(a), front = this.capFront ? this.capHome.getComponent(a) : at(e) - e * this.capLen * 0.5 + e * 0.0025, back = this.capFront ? at(-e) - e * this.capLen * 0.05 : this.capHome.getComponent(a);
    const off = Math.sin(Math.PI * t), x = t < 0.3 ? front + e * this.capLen * 1.1 * smooth(t / 0.3) : t > 0.7 ? back - e * this.capLen * 1.1 * smooth((1 - t) / 0.3) : 0, mid = (t - 0.3) / 0.4; c.position.copy(this.capHome); c.position.setComponent(a, t >= 0.3 && t <= 0.7 ? front + e * this.capLen * 1.1 + (back - front - 2.2 * e * this.capLen) * smooth(mid) : x); const up = a === 1 ? 0 : 1; c.position.setComponent(up, this.capHome.getComponent(up) + (t > 0.3 && t < 0.7 ? off * 0.03 * Math.sin(Math.PI * mid) : 0)); c.quaternion.setFromAxisAngle(_d.set(+(up === 0), +(up === 1), 0), Math.PI * (this.capFront ? 0 : 1) + Math.PI * (t < 0.3 ? 0 : t > 0.7 ? 1 : smooth(mid)) ); touch(this.sys, c);
  },

  /** Pencils can be sharpened (use_sharpener.js). */
  get wood() { return this.kind.kind === 'pencil'; },
  sharpen() { this.worn = 0; },
  /** What a target may ask: is there something to do for this tool here? */
  can(ev) { this.learn(); if (this.flipTo) { const w = writable(this.sys, ev); return w ? 'Rub out' : null; } return writable(this.sys, ev) ? this.kind.word : null; },
  interact(kind, ev) {
    const { node, sys } = this; if (kind === 'drag') { if (this.waiting || this.stroke.on) this.stroke.drag(ev); return true; } if (kind === 'release') { if (this.waiting || this.stroke.on) this.stroke.leave(); else this.finish(); return true; } if (!ev.tool || !isHeld(sys, node)) return false;
    if (kind === 'press') { const t = writable(sys, ev); if (!t) return false; this.learn(); if ((this.waiting || this.stroke.on) && this.stroke.hop(t, ev)) return true; this.finish(); this.stroke.prepare(t, ev); this.waiting = t; if (this.hood.length && this.capGoal === 0 && !this.setCap(false)) { this.hood = []; this.capT = this.capGoal = 1; } if (!this.hood.length && this.label === 'pen' && !this.out) { this.out = true; sound(sys, 'pen_click', node); } this.go(); return true; }
    // a small use without a target only with E, so that the right button can still throw the pen
    if (kind === 'use' && !sys.input?.down?.('Mouse2')) { this.learn(); if (this.hood.length) return this.setCap(this.capGoal === 1); if (/pencil/.test(this.label) && this.label === 'pencil') { this.flipTo = this.flipTo ? 0 : 1; sys.interact.hand.rel.multiply(_q.setFromAxisAngle(_d.set(this.axis === 0 ? 0 : 1, this.axis === 0 ? 1 : 0, 0), Math.PI)); return true; } if (this.label !== 'pen') return false; this.out = !this.out; sound(sys, 'pen_click', node); return true; }
    return false;
  },
  go() {
    if (!this.waiting || this.capT < 1 && this.hood.length) return; const t = this.waiting, rub = this.flipTo === 1, kind = RUB[rub ? 'eraser' : this.kind.rub]; this.waiting = null; if (!this.stroke.begin(this.node, rub ? this.back : this.tip, rub ? _t.copy(this.from).negate().clone() : this.from, t, null, { lean: rub ? 0.72 : this.label === 'glue stick' ? 0.97 : this.label === 'highlighter' ? 0.7 : 0.8 })) return; this.rubbing = rub; this.line = null; this.gone = 0; if (this.rub.kind !== kind) { this.rub.stop(); this.rub.kind = kind; }
  },
  finish() { this.waiting = null; this.stroke.end(); this.stroke.target?.ink.flush(); this.line = null; this.rub.to(0); },
  fixed(h) {
    if (!this.stroke.on) return; const t = this.stroke.target; const ok = this.stroke.fixed(h, (p, step, dt, first) => {
      const uv = t.ink.local(t.face, p, _uv); if (this.rubbing) { this.gone += t.ink.erase(t.face, uv[0], uv[1], 0.0032); return; }
      if (this.wood) { this.worn = (this.worn ?? (seedOf(this.node) % 5)) + step; if (this.line && this.line.pts.length > 160) { this.join = this.line.pts.slice(-2); this.line = null; } } if (this.label === 'glue stick' && t.rec.kind === 'prop') t.ink.glue = Math.min(1, (t.ink.glue ?? 0) + step * 12);
      if (this.dry > 0) { this.dry -= step; if ((this.skip = (this.skip ?? 0.004) - step) < 0) { this.gap = !this.gap; this.skip = (this.gap ? 0.0025 : 0.0015) + 0.004 * this.r(); } if (this.gap && !first) { this.line = null; return; } }
      if (first || !this.line) { if (first) sound(this.sys, 'pen_tap', p); this.line = t.ink.begin(t.face, { color: this.color, width: (this.own?.width ?? this.kind.width) * (this.wood ? 0.8 + 0.8 * Math.min(1, this.worn / BLUNT) : 1), alpha: this.own?.alpha ?? this.kind.alpha, soft: this.own?.soft ?? this.kind.soft, kind: this.label === 'highlighter' ? 'highlighter' : this.kind.kind }); if (this.join) { if (!first) t.ink.add(t.face, this.line, this.join[0], this.join[1]); this.join = null; } } if (this.line) t.ink.add(t.face, this.line, uv[0], uv[1]);
    }); if (!this.stroke.down) this.line = null; if (!ok) this.finish();
  },
  update(dt) {
    if (!this.known) return; if (this.capT !== this.capGoal) { this.capT = clamp(this.capT + (Math.sign(this.capGoal - this.capT) * dt) / CAP); if (Math.abs(this.capT - this.capGoal) < 1e-6) this.capT = this.capGoal; this.placeCap(this.capT); if (this.capT === this.capGoal && this.capT === 0) sound(this.sys, 'cap', this.node, 0.7); }
    if (this.waiting && this.capT >= 1) this.go(); if (this.waiting && !isHeld(this.sys, this.node)) this.waiting = null; const s = this.stroke; if (s.on || this.rub.h) this.rub.to(s.down ? clamp(s.speed / 0.6) : 0, s.last, dt); if (s.on) s.target.ink.flush();
  },
};
