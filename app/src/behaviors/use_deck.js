// A deck of cards. {"behavior": ["use_target", "use_deck"]}. All 52 are there once: a click with a free hand takes the top one, holding the button takes the deck.
// Deck in the hand: right button held shuffles (a riffle: cut, then the halves fall into each other), a short right click deals a card to where the person looks. A card in the hand is laid back by clicking the deck.
// The box of the cards gives the pack out and takes it back. Cards spread in a hand are taken and played one by one. Two cards laid together become a pack again (use_card).
import * as THREE from 'three';
import { RAD, adopt, boxOf, give, having, holdAs, isHeld, islands, later, loose, mesh, pile, plain, propOf, release, reshape, rng, seedOf, shapeOf, sound, split, touch, v3 } from './use_common.js';

export const SUITS = ['spades', 'hearts', 'clubs', 'diamonds'], RANKS = ['ace', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'jack', 'queen', 'king'];
export const cardName = (i) => `${RANKS[i % 13]} of ${SUITS[Math.floor(i / 13)]}`;
const W = 0.063, D = 0.088, T = 0.00031, SHUFFLE = 0.95, NEAR = 5, _near = v3();                              // NEAR: metres at which the faces begin to be drawn
export const BACK = [0.47168, 1 - 0.512695, 0.533203, 1 - 0.426758];                 // "cardback" on the shm_print sheet
let sheet = null, drawing = null;
/** Draws the faces while nothing else is to do, as soon as somebody is near a deck: all 52 at the first click took 181 ms (28 Dec, full machine). */
function aheadOf(sys) { if (sheet || drawing || typeof document === 'undefined' || !sys.world?.work?.idle) return; drawing = paint(); const part = function* () { while (drawing && !drawing.next().done) yield; }; sys.world.work.idle(part(), null, null, 'cards').catch((e) => sys.report?.('use_deck cards', e)); }
/** The faces, finished at once if nobody had the time before. */
function faces() { if (sheet && !drawing) return sheet; drawing ??= paint(); while (!drawing.next().done); drawing = null; return sheet; }
/** All faces on one canvas, drawn once: 13 x 4 cells of 157 x 220 px, one card per step. */
function* paint() {
  sheet = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.42 }); sheet.name = 'use_cards'; if (typeof document === 'undefined') { sheet.color.set('#f4f2ec'); return sheet; }
  const c = document.createElement('canvas'), w = 157, h = 220; c.width = 13 * w; c.height = 4 * h; const g = c.getContext('2d'), GLYPH = ['\u2660', '\u2665', '\u2663', '\u2666'], TEXT = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'], Y = { 1: [0.5], 2: [0.2, 0.8], 3: [0.2, 0.5, 0.8], 4: [0.2, 0.4, 0.6, 0.8] };
  const pips = [[[0.5, 1]], [[0.5, 2]], [[0.5, 3]], [[0.3, 2], [0.7, 2]], [[0.3, 2], [0.7, 2], [0.5, 1]], [[0.3, 3], [0.7, 3]], [[0.3, 3], [0.7, 3], [0.5, [0.35]]], [[0.3, 3], [0.7, 3], [0.5, [0.35, 0.65]]], [[0.3, 4], [0.7, 4], [0.5, 1]], [[0.3, 4], [0.7, 4], [0.5, [0.3, 0.7]]]]; g.textAlign = 'center'; g.textBaseline = 'middle';
  for (let s = 0; s < 4; s++) for (let r = 0; r < 13; r++) {
    g.save(); g.translate(r * w, s * h); g.fillStyle = '#f6f4ee'; g.fillRect(0, 0, w, h); const ink = s % 2 ? '#b3261f' : '#1d1d20'; g.fillStyle = ink; for (const k of [0, 1]) { g.save(); if (k) { g.translate(w, h); g.rotate(Math.PI); } g.font = '700 25px Georgia, serif'; g.fillText(TEXT[r], 17, 21); g.font = '23px "Segoe UI Symbol", "DejaVu Sans", serif'; g.fillText(GLYPH[s], 17, 44); g.restore(); }
    if (r < 10) { for (const [x, n] of pips[r]) for (const y of Array.isArray(n) ? n : Y[n]) { g.save(); g.translate(x * w, (0.08 + y * 0.84) * h); if (y > 0.5) g.rotate(Math.PI); g.font = `${r ? 38 : 84}px "Segoe UI Symbol", "DejaVu Sans", serif`; g.fillText(GLYPH[s], 0, 0); g.restore(); } } else {
      // a court card: two halves, a figure of plain shapes, crown and collar
      g.strokeStyle = '#2f4f86'; g.lineWidth = 2; g.strokeRect(32, 26, w - 64, h - 52); g.beginPath(); g.rect(33, 27, w - 66, h - 54); g.clip(); for (const k of [0, 1]) { g.save(); if (k) { g.translate(w, h); g.rotate(Math.PI); } g.fillStyle = s % 2 ? '#c8a13a' : '#2f4f86'; g.beginPath(); g.moveTo(34, h / 2); g.lineTo(52, 84); g.lineTo(w - 52, 84); g.lineTo(w - 34, h / 2); g.fill(); g.fillStyle = '#b3261f'; g.fillRect(w / 2 - 7, 84, 14, 30); g.fillStyle = '#efd9bf'; g.beginPath(); g.ellipse(w / 2, 68, 14, 18, 0, 0, 7); g.fill(); g.fillStyle = '#d8b13c'; g.beginPath(); const p = r === 12 ? 5 : r === 11 ? 3 : 1; for (let i = 0; i < p; i++) { const x = w / 2 + (i - (p - 1) / 2) * 11; g.moveTo(x - 6, 54); g.lineTo(x, 36); g.lineTo(x + 6, 54); } g.fill(); g.fillRect(w / 2 - 17, 51, 34, 6); g.fillStyle = '#1d1d20'; g.fillRect(w / 2 - 7, 66, 3, 2); g.fillRect(w / 2 + 4, 66, 3, 2); g.font = '26px "Segoe UI Symbol", serif'; g.fillStyle = ink; g.fillText(GLYPH[s], 48, 46); g.restore(); } } g.restore(); yield;
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.flipY = false; sheet.map = t; drawing = null; return sheet;
}
/** One card, face up (+y), a little bent like after a few games. back: material and uv rectangle of the back side. */
export function cardMesh(i, back) {
  const g = new THREE.Group(), nx = 4, bend = (x) => 0.0006 * (x / (W / 2)) ** 2, build = (side, uv, mat) => { const p = [], t = [], n = [], ix = []; for (let a = 0; a <= nx; a++) for (let b = 0; b <= 1; b++) { const x = (a / nx - 0.5) * W, z = (b - 0.5) * D; p.push(x, bend(x) + 0.0002 + (side > 0 ? T / 2 : -T / 2), z); n.push(0, side, 0); const u = side > 0 ? a / nx : 1 - a / nx; t.push(uv[0] + (uv[2] - uv[0]) * u, uv[1] + (uv[3] - uv[1]) * b); } for (let a = 0; a < nx; a++) { const k = a * 2; if (side > 0) ix.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); else ix.push(k, k + 2, k + 1, k + 2, k + 3, k + 1); } const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); G.setAttribute('uv', new THREE.Float32BufferAttribute(t, 2)); G.setIndex(ix); return mesh(G, mat, null, side > 0 ? 'face' : 'back'); };
  const r = i % 13, s = Math.floor(i / 13); g.add(build(1, [(r + 0.006) / 13, (s + 0.004) / 4, (r + 0.994) / 13, (s + 0.996) / 4], faces())); g.add(build(-1, back?.rect ?? [0.4, 0.4, 0.6, 0.6], back?.mat ?? faces())); return g;
}
const CARD = { behavior: ['use_target', 'use_card'], friction: 0.3, grip: { rot: [62, 0, 0], dist: 0.36, right: 0.05, up: -0.06 } };
const EDGE = '#e6e1d3';
/** A whole pack made here: five blocks that nobody squared up, the back of a card on top, a face below. 52 cards high, thin() makes it lower. */
function packMesh(back, low) {
  const l = [], p = [], n = [], ix = [], r = rng(low * 7919 + 13), slabs = 5, h = (52 * T) / slabs; let y = 0.001;
  for (let i = 0; i < slabs; i++, y += h) { const g = new THREE.BoxGeometry(W, h - 0.00006, D).rotateY((r() - 0.5) * 0.035).translate((r() - 0.5) * 0.0018, y + h / 2, (r() - 0.5) * 0.002), o = p.length / 3; p.push(...g.attributes.position.array); n.push(...g.attributes.normal.array); for (const k of g.index.array) ix.push(k + o); g.dispose(); }
  const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); G.setIndex(ix); l.push(mesh(G, plain('card_edge', EDGE, 0.8), null, 'pack'));
  const top = cardMesh(low, back).children[1], bottom = cardMesh(low, back).children[0]; top.rotation.z = bottom.rotation.z = Math.PI; top.position.y = y + 0.0009; bottom.position.y = 0.001; top.rotation.y = (r() - 0.5) * 0.05; l.push(top, bottom); return l;
}
/** A new loose pack from a list of cards, bottom first. */
export function packOf(sys, cards, back, pos, quat) {
  const r = loose(sys, { name: 'playing cards', mass: 0.004 + 0.0018 * cards.length, mat: 'paper', meshes: packMesh(back, cards[0] ?? 0), cols: [{ size: [W, 52 * T + 0.0015, D], at: [0, (52 * T + 0.0015) / 2, 0] }], pos, quat, hs: { behavior: ['use_target', 'use_deck'], friction: 0.35 } }); if (!r) return null;
  const b = sys.interact?.registry?.byNode?.get?.(r.node)?.find?.((i) => i.behavior === 'use_deck') ?? having(sys, r.node, 'gather'); if (b) { b.learn(); b.neat = true; b.back = back; b.cards = cards.slice(); b.thin(); } return r;
}
export default {
  name: 'use_deck',
  setup(node, hs, sys) { this.sys = sys; this.hs = hs; this.r = rng(seedOf(node) ^ (Date.now() & 0xffff)); this.cards = Array.from({ length: 52 }, (_, i) => i); this.mix(3); this.full = null; this.kind = ''; this.out = false; this.shake = 0; this.press = null; this.dealt = 0; this.posed = false; },
  /** Three things are called "playing cards": the loose pack, the box with the pack in it (6.4 x 9 x 1.9 cm of card board) and some cards spread like in a hand. */
  learn() {
    if (this.full) return; const { node, sys } = this, b = (this.full = boxOf(node)), s = b.getSize(v3()), l = islands(node); let mat = null; for (const e of l) { const T0 = e.mesh.geometry.attributes.uv; if (!T0) continue; const u = T0.getX(e.tris[0]), v = T0.getY(e.tris[0]); mat ??= e.mesh.material; if (u > BACK[0] && u < BACK[2] && v > BACK[1] && v < BACK[3]) { mat = e.mesh.material; break; } } this.back = { mat, rect: BACK }; this.high = s.y;
    this.kind = this.hs.mat === 'cardboard' ? 'box' : s.y < 0.007 && Math.max(s.x, s.z) > 0.1 ? 'fan' : 'deck'; if (this.kind === 'fan') { this.pieces = l.slice().sort((p, q) => p.box.min.y + p.box.max.y - q.box.min.y - q.box.max.y); this.cards.length = Math.min(52, this.pieces.length); }
    this.kids = node.children.filter((c) => !/^col_/.test(c.userData?.name ?? c.name) && !c.userData?.overlay).map((c) => ({ c, y: c.position.y, s: c.scale.y, z: c.rotation.z }));
  },
  /** Gilbert, Shannon and Reeds: how real people riffle. Seven times make it random. */
  mix(times = 1) { for (let k = 0; k < times; k++) { let cut = 0; for (let i = 0; i < this.cards.length; i++) cut += this.r() < 0.5 ? 1 : 0; const a = this.cards.slice(0, cut), b = this.cards.slice(cut), out = []; while (a.length || b.length) out.push(this.r() * (a.length + b.length) < a.length ? a.shift() : b.shift()); this.cards = out; } },
  /** The pack of the asset may show a face on top. As soon as somebody takes from it, it lies there like a pack one plays with: backs up. */
  tidy() { if (this.neat) return; this.neat = true; const { sys, node } = this; for (const { c } of this.kids) { c.visible = false; touch(sys, c); } const g = new THREE.Group(); g.name = 'pack'; for (const m of packMesh(this.back, this.cards[0])) g.add(m); g.position.y = this.full.min.y; node.add(g); adopt(sys, g); this.kids = [{ c: g, y: g.position.y, s: 1, z: 0 }]; this.high = 52 * T + 0.0019; },
  /** The deck gets thinner; with the last card it is gone. */
  thin() {
    this.learn(); const { sys, node } = this, r = propOf(sys, node), n = this.cards.length; if (!n) { later(sys, 0, () => { if (!this.cards.length && node.parent) sys.physics.remove(node); }); node.visible = false; return; }
    if (this.kind === 'fan') { const b = boxOf(node), c = b.getCenter(v3()), s = b.getSize(v3()); if (r) reshape(sys, r, [{ box: [s.x, Math.max(0.0012, s.y), s.z], at: c.toArray() }], { mass: Math.max(0.0018, 0.0018 * n) }); return; }
    const k = Math.max(0.03, n / 52), b = this.full; for (const { c, y, s } of this.kids) { c.scale.y = s * k; c.position.y = b.min.y + (y - b.min.y) * k; } touch(sys, node); const h = Math.max(0.0012, this.high * k); if (r) reshape(sys, r, [{ box: [W, h, D], at: [0, b.min.y + h / 2, 0] }], { mass: 0.004 + 0.0018 * n });
  },
  /** One card of the spread hand: its own piece of the drawing, turned straight, so that it can be turned over and stacked like any other. */
  slip(pos) {
    const { sys, node } = this; if (!this.groups) { const at = new Map(this.pieces.map((e, i) => [e, `c${i}`])), g = split(sys, node, (e) => at.get(e), this.pieces); this.groups = this.pieces.map((e, i) => g[`c${i}`]); } const g = this.groups.pop(); this.cards.pop(); if (!g) return null;
    const xz = [], c = v3(), size = new THREE.Box3(); for (const m of g.children) { const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { xz.push(P.getX(i), P.getZ(i)); size.expandByPoint(c.fromBufferAttribute(P, i)); } } let best = 9, turn = 0;
    for (let d = -45; d < 45; d++) { const k = Math.cos(d * RAD), s = Math.sin(d * RAD); let x0 = 9, x1 = -9, z0 = 9, z1 = -9; for (let i = 0; i < xz.length; i += 2) { const x = xz[i] * k - xz[i + 1] * s, z = xz[i] * s + xz[i + 1] * k; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); } const a = (x1 - x0) * (z1 - z0); if (a < best) { best = a; turn = d * RAD; } }
    size.getCenter(c).setY(size.min.y); const q = node.getWorldQuaternion(new THREE.Quaternion()), at = pos ?? node.localToWorld(c.clone()).add(v3(0, 0.002, 0)), parts = g.children.slice(); release(sys, g); g.removeFromParent(); for (const m of parts) { m.geometry.translate(-c.x, -c.y, -c.z); m.geometry.rotateY(-turn); m.position.set(0, 0, 0); }
    const r = loose(sys, { name: 'playing card', mass: 0.0018, mat: 'paper', meshes: parts, cols: [{ size: [W - 0.002, 0.0012, D - 0.002], at: [0, 0.0003, 0] }], pos: at, quat: q.multiply(new THREE.Quaternion().setFromAxisAngle(v3(0, 1, 0), turn)), hs: CARD }); this.thin(); if (r) { pile(sys, 'card', r.node, 60); this.last = r; } return r;
  },
  draw(pos, quat, up = false) {
    this.learn(); if (this.kind === 'fan') return this.slip(pos); const { sys } = this, i = this.cards.pop(); if (i === undefined) return null; this.tidy(); const q = quat.clone(); if (!up) q.multiply(new THREE.Quaternion(0, 0, 1, 0));
    const r = loose(sys, { name: 'playing card', mass: 0.0018, mat: 'paper', meshes: cardMesh(i, this.back).children.slice(), cols: [{ size: [W - 0.002, 0.0012, D - 0.002], at: [0, 0.0003, 0] }], pos, quat: q, hs: { ...CARD, card: i } }); this.thin(); if (r) { pile(sys, 'card', r.node, 60); this.last = r; } return r;
  },
  /** A card or a whole pack comes on top. True when it was taken. */
  gather(other) {
    const { sys, node } = this; this.learn(); if (this.kind !== 'deck' || !propOf(sys, other)) return false; const c = sys.hs?.(other)?.card, d = c === undefined ? having(sys, other, 'gather') : null; if (c === undefined && (!d || (d.learn(), d.kind !== 'deck'))) return false; if (this.cards.length + (d?.cards.length ?? 1) > 60) return false; this.tidy();
    if (d) { this.cards.push(...d.cards); d.cards.length = 0; } else this.cards.push(c); sys.physics.remove(other); this.thin(); sound(sys, d ? 'shuffle' : 'card', node); return true;
  },
  prompt(ev) {
    this.learn(); const { sys } = this, h = ev?.held; if (this.kind === 'box') { if (!h) return this.out ? null : 'Take out the cards'; const d = this.out && having(sys, h, 'gather'); return d && d.kind === 'deck' ? 'Put back in the box' : null; }
    if (h) return this.kind === 'deck' && sys.hs?.(h)?.card !== undefined ? 'Put back' : null; return this.cards.length > (this.kind === 'fan' ? 1 : 0) ? 'Take a card' : null;
  },
  /** The pack out of its box and in again. The box gets light. */
  unbox(ev) {
    const { sys, node } = this, r = propOf(sys, node); if (ev.held) { const d = this.out ? having(sys, ev.held, 'gather') : null; if (!d || (d.learn(), d.kind !== 'deck')) return false; this.cards = d.cards.slice(); this.out = false; sys.physics.remove(ev.held); if (r) reshape(sys, r, shapeOf(sys, r), { mass: 0.012 + 0.0018 * this.cards.length }); sound(sys, 'paper_soft', node); return true; }
    if (this.out || !r) return false; const top = node.localToWorld(v3(0, this.full.max.y + 0.012, 0)), p = packOf(sys, this.cards, this.back, top, node.getWorldQuaternion(new THREE.Quaternion())); if (!p) return false; this.out = true; reshape(sys, r, shapeOf(sys, r), { mass: 0.012 }); sound(sys, 'paper_soft', node); give(sys, p); return true;
  },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') return true; this.learn(); if (this.kind === 'box') return kind === 'use' && !ev.tool ? this.unbox(ev) : false;
    if (kind === 'use' && !ev.tool) { if (ev.held) { const c = sys.hs?.(ev.held)?.card; return c === undefined ? false : this.gather(ev.held); } if (this.cards.length < (this.kind === 'fan' ? 2 : 1)) return false; const y = this.high * (this.cards.length / 52), r = this.draw(this.kind === 'fan' ? null : node.localToWorld(v3(0, this.full.min.y + y + 0.004, 0)), node.getWorldQuaternion(new THREE.Quaternion())); sound(sys, 'card', node); if (r) give(sys, r); return !!r; }
    if (!ev.tool || !isHeld(sys, node)) return false; if (kind === 'press') { this.press = { t: 0, ev, done: false }; return true; } if (kind === 'release') { const p = this.press; this.press = null; if (p && !p.done && !p.any) this.deal(p.ev); return true; } return false;
  },
  /** One card flies low over the table and slides to a stop. */
  deal(ev) {
    const { sys, node } = this, from = propOf(sys, node)?.p1.clone(); if (!this.cards.length || !from) return false; from.y += 0.01; const to = ev.point.clone(); if (this.kind === 'fan') { const f = to.clone().sub(from).setY(0); from.addScaledVector(f.normalize(), 0.1); }          // the spread cards stand upright in the hand: the played one leaves on their far side
    const flat = ev.normal.y > 0.6 && ev.distance < 2.6, d = to.clone().sub(from), l = Math.max(0.05, Math.hypot(d.x, d.z)), q = new THREE.Quaternion().setFromAxisAngle(v3(0, 1, 0), (sys.player?.yaw ?? 0) + (Math.random() - 0.5) * 0.5), r = this.draw(from, q); if (!r) return false; sound(sys, 'card', from); if (this.kind === 'fan') sys.physics.place(r.node, from, q); if (!flat) { r.body.setLinvel({ x: d.x / Math.max(l, 0.3), y: 0.4, z: d.z / Math.max(l, 0.3) }, true); return true; }
    // it lands before the goal and slides the rest: v^2 = 2 mu g s
    const fall = Math.sqrt(Math.max(0.02, (2 * Math.max(0.01, from.y - to.y)) / 9.81)), slide = 0.12 * l, v = (l - slide) / fall; r.body.setLinvel({ x: (d.x / l) * v, y: 0, z: (d.z / l) * v }, true); r.body.setAngvel({ x: 0, y: (Math.random() - 0.5) * 5, z: 0 }, true); r.body.setAngularDamping(1.5); this.dealt++; return true;
  },
  update(dt) {
    if (!sheet && !drawing && this.sys.camera && this.node.getWorldPosition(_near).distanceToSquared(this.sys.camera.position) < NEAR * NEAR) aheadOf(this.sys);
    // cards spread in the hand are held up so that their owner sees them
    const held = isHeld(this.sys, this.node); if (this.kind === 'fan' && held !== this.posed) { this.posed = held; if (held) holdAs(this.sys, this.node, { rel: new THREE.Quaternion().setFromAxisAngle(v3(1, 0, 0), 58 * RAD) }); }
    const p = this.press; if (p && !p.done && (p.t += dt) > 0.28) { p.done = p.any = true; if (this.kind === 'deck' && this.cards.length > 1) { this.shake = SHUFFLE; sound(this.sys, 'shuffle', this.node); this.mix(1); later(this.sys, 0.22, () => sound(this.sys, 'shuffle', this.node, 0.8, 1.1)); } }
    if (this.shake > 0) { this.shake = Math.max(0, this.shake - dt); this.learn(); const k = 1 - this.shake / SHUFFLE, open = Math.sin(Math.PI * Math.min(1, k * 1.15)), flutter = this.shake ? Math.sin(k * 90) * 0.0012 * open : 0; for (const { c, s, z } of this.kids) { c.rotation.z = z + 0.10 * open + flutter * 8; c.scale.y = s * (this.cards.length / 52) * (1 + 0.5 * open); } touch(this.sys, this.node); if (!this.shake) { for (const { c, z } of this.kids) c.rotation.z = z; this.thin(); if (p && held) { p.done = false; p.t = 0.1; } } }
  },
};
