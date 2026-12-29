// Caps and lids that screw: water bottle, steel bottle, travel mug, pill bottle, jar. {"behavior": "use_screwcap"}; "turns" (default by the size of the cap).
// Right button or E with it in the hand: the other hand unscrews the cap and keeps it; the same again puts it back. When the bottle is put down the cap lies beside it, a thing of its own:
// click with it on the bottle, or take the bottle and use it again, and it is screwed on. Pills rattle when they are shaken and fall out one by one when the open bottle is tipped over.
import * as THREE from 'three';
import { boxOf, clamp, isHeld, islands, lerp, loose, pile, pivot, plain, propOf, smooth, sound, split, touch, v3 } from './use_common.js';

const TURN = 0.42, PITCH = 0.0032, MOVE = 0.22;             // seconds of one turn, metres it rises per turn, seconds the hand needs to put it aside
const _p = v3(), _u = v3(), _v = v3(), _q = new THREE.Quaternion();
export default {
  name: 'use_screwcap',
  setup(node, hs, sys) {
    this.sys = sys; this.ready = false; this.o = 0; this.want = 0; this.away = 0; this.lost = null; this.pills = 0; this.jerk = 0; this.mute = 0; this.lv = v3(); this.metal = /jar|steel/.test(hs.name ?? ''); this.drug = /pill|vitamin|tablet/.test(hs.name ?? ''); this.off = [sys.events.on('drop', (e) => { if (e.node === node) this.lay(); }), sys.events.on('grab', (e) => { if (e.node === node) this.learn(); })];
  },
  dispose() { for (const f of this.off) f(); this.parts?.undo(); this.parts = null; },
  get closed() { return this.o === 0; }, get isOpen() { return this.o === 1; },
  /** The cap: what sits as a whole in the last third of one end and is nearly as wide as the bottle. */
  learn() {
    if (this.ready) return !!this.cap; this.ready = true; const { node } = this, list = islands(node); if (!list.length) return false; const b = (this.box = boxOf(node)), s = b.getSize(v3()), k = s.y >= Math.max(s.x, s.z) * 0.8 ? 1 : s.x > s.z ? 0 : 2, L = s.getComponent(k), W = Math.min(...[0, 1, 2].filter((i) => i !== k).map((i) => s.getComponent(i))), e = v3(); let best = null;
    for (const sign of k === 1 ? [1] : [1, -1]) { const end = sign > 0 ? b.max.getComponent(k) : b.min.getComponent(k), cap = list.filter((q) => { const d = sign > 0 ? end - q.box.min.getComponent(k) : q.box.max.getComponent(k) - end; q.box.getSize(e); return d < L * 0.36; }), wide = cap.filter((q) => { q.box.getSize(e); return Math.min(...[0, 1, 2].filter((i) => i !== k).map((i) => e.getComponent(i))) > W * 0.4; }); if (wide.length && (!best || wide.length > best.wide.length)) best = { sign, cap, wide }; }
    if (!best) return false; const n = v3().setComponent(k, best.sign), box = new THREE.Box3(); for (const q of best.wide) box.union(q.box); this.k = k; this.n = n; const edge = best.sign > 0 ? box.min.getComponent(k) : box.max.getComponent(k); this.set = new Set(best.cap.filter((q) => (best.sign > 0 ? q.box.min.getComponent(k) >= edge - 0.001 : q.box.max.getComponent(k) <= edge + 0.001) && !(q.box.getSize(e).length() < 0.012 && this.drug))); this.capBox = box; this.r = Math.min(...[0, 1, 2].filter((i) => i !== k).map((i) => box.getSize(e).getComponent(i))) / 2; this.h = Math.abs(box.getSize(e).getComponent(k)); this.turns = this.hs.turns ?? (this.drug ? 0.6 : this.r > 0.028 ? 1.0 : 1.6); this.list = list; this.cap = true;
    this.beads = this.drug ? list.filter((q) => q.box.getSize(e).length() < 0.022 && !this.set.has(q)) : []; this.pills = this.hs.pills ?? (this.beads.length || (this.drug ? 24 : 0)); return true;
  },
  build() {
    if (this.parts) return; const c = this.capBox.getCenter(v3()), beads = this.beads, tag = new Map(); beads.forEach((q, i) => tag.set(`${q.mesh.uuid}|${q.tris[0]}`, `pill_${i}`)); const capKeys = new Set([...this.set].map((q) => `${q.mesh.uuid}|${q.tris[0]}`)); this.parts = split(this.sys, this.node, (q) => { const id = `${q.mesh.uuid}|${q.tris[0]}`; return capKeys.has(id) ? 'cap' : tag.get(id) ?? null; }, this.list); this.home = c; pivot(this.parts.cap, c); this.liquid(false);
  },
  /** Moving water in the bottle pours only without the cap. */
  liquid(open) { const w = (this.sys.interact?.registry?.byNode?.get(this.node) ?? []).find((b) => b.water)?.water; if (w && 'lid' in w) w.lid = !open; },
  /** Where the other hand holds it: left of the bottle, a little lower, open side up a bit. World. */
  hand(out) { const e = this.sys.camera.matrixWorld.elements; out.copy(this.box.getCenter(_v)).lerp(this.capBox.getCenter(_u), 0.5).applyMatrix4(this.node.matrixWorld); return out.addScaledVector(_u.set(e[0], e[1], e[2]), -0.075 - this.r).addScaledVector(_u.set(0, 1, 0), 0.01); },
  toggle() {
    if (!this.learn()) return false; if (this.lost) { const n = this.lost.node; if (!n.parent) this.lost = null; else { if (isHeld(this.sys, n)) return false; const d = (propOf(this.sys, n)?.p1 ?? n.position).distanceTo(propOf(this.sys, this.node)?.p1 ?? this.node.position); if (d > 1.5) return false; this.fetch(); } } this.build(); this.want = this.want ? 0 : 1; if (this.want) sound(this.sys, 'cap_seal', this.node, this.drug ? 0.4 : 0.8); this.tick = -1; return true;
  },
  /** The loose cap comes back as part of the bottle. */
  fetch() { const l = this.lost; if (!l) return; this.lost = null; const at = l.node.getWorldPosition(v3()); if (l.node.parent) this.sys.physics.remove(l.node); this.parts.cap.visible = true; touch(this.sys, this.parts.cap); this.o = this.want = 1; this.away = 1; this.from = at; },
  /** The bottle was let go: a cap in the other hand is laid beside it. */
  lay() {
    if (this.o < 0.999) { if (this.o > 0 && this.want) this.want = 0; return; } if (this.lost || !this.parts) return; const cap = this.parts.cap, w = cap.getWorldPosition(v3()), q = cap.getWorldQuaternion(new THREE.Quaternion()), ms = cap.children.filter((m) => m.isMesh).map((m) => { const c = new THREE.Mesh(m.geometry.clone(), m.material); c.name = 'cap'; c.castShadow = c.receiveShadow = true; return c; }), s = this.capBox.getSize(v3());
    const r = loose(this.sys, { name: this.metal ? 'jar lid' : 'cap', mass: this.metal ? 0.012 : 0.0025, mat: this.metal ? 'metal_thin' : 'plastic', meshes: ms, cols: [{ size: s.toArray() }], pos: w, quat: q, hs: { rolls: true, cap: this.node.userData?.id ?? true } }); if (!r) return; this.lost = r; cap.visible = false; touch(this.sys, cap); const v = propOf(this.sys, this.node)?.body?.linvel?.(); if (v) r.body.setLinvel({ x: v.x * 0.5, y: v.y * 0.5, z: v.z * 0.5 }, true);
  },
  prompt(ev) { return !ev?.tool && ev?.held && this.lost?.node === ev.held ? 'Screw on' : null; },
  interact(kind, ev) {
    if (kind !== 'use') return false; if (!ev.tool) { if (!ev.held || this.lost?.node !== ev.held) return false; this.sys.grab.drop(); this.fetch(); this.want = 0; this.tick = -1; return true; } return isHeld(this.sys, this.node) ? this.toggle() : false;
  },
  update(dt) {
    if (!this.parts?.cap || this.lost) return; const cap = this.parts.cap; if (this.o === this.want && this.away === this.o && this.o === 0) return;
    // screw first, then aside; back the other way round
    const free = this.turns * TURN; if (this.want) { if (this.o < 1) this.o = Math.min(1, this.o + dt / free); else this.away = Math.min(1, this.away + dt / MOVE); } else if (this.away > 0) this.away = Math.max(0, this.away - dt / MOVE); else this.o = Math.max(0, this.o - dt / free);
    const t = Math.floor(this.o * this.turns * 5); if (t !== this.tick && this.away === 0 && this.o < 1 && this.o > 0) { this.tick = t; sound(this.sys, this.metal ? 'lid_metal' : 'cap_turn', this.node, 0.6, this.want ? 1 : 0.94); } if (this.o === 1 && this.want && !this.isFree) { this.isFree = true; this.liquid(true); } if (this.o < 1 && this.isFree) { this.isFree = false; this.liquid(false); } if (this.o === 0 && !this.want) { sound(this.sys, 'cap', this.node, 0.9, 0.85); cap.position.copy(this.home); cap.quaternion.identity(); this.away = 0; touch(this.sys, cap); return; }
    cap.position.copy(this.home).addScaledVector(this.n, this.o * this.turns * PITCH); cap.quaternion.setFromAxisAngle(this.n, this.o * this.turns * 2 * Math.PI);
    if (this.away > 0) { const a = smooth(this.away); this.node.updateWorldMatrix(true, false); this.hand(_p); if (this.from) _p.lerp(this.from, this.want ? 1 - a : 0); this.node.worldToLocal(_p); cap.position.lerp(_p, a).addScaledVector(this.n, 0.03 * Math.sin(Math.PI * a)); if (this.away === 1) this.from = null; } touch(this.sys, cap);
  },
  fixed(h) {
    if (!this.drug) return; const r = propOf(this.sys, this.node); if (!r?.body) return; const l = r.body.linvel(); _v.set(l.x, l.y, l.z); const j = _v.distanceTo(this.lv); this.lv.copy(_v); if (r.body.isSleeping() && !r.held) return; this.jerk = Math.max(this.jerk * Math.exp(-h * 30), j); this.mute -= h; if (this.pills !== 0 && this.jerk > 0.10 && this.mute <= 0) { this.mute = 0.07; sound(this.sys, 'pills', r.p1, clamp(this.jerk / 0.5, 0.25, 1.3)); this.jerk = 0; }
    if (this.o < 1 || this.pills <= 0 || !this.n) return; const up = _u.copy(this.n).applyQuaternion(r.q1).y; if (up > -0.15) { this.wait = 0.12; return; } if ((this.wait = (this.wait ?? 0) - h) > 0) return; this.wait = lerp(0.28, 0.10, clamp(-up)) * (0.6 + 0.8 * Math.random()); this.pill(r);
  },
  pill(r) {
    this.pills--; const i = this.beads.length - 1 - (this.beads.length - 1 - (this.pills % Math.max(1, this.beads.length))), own = this.pills < this.beads.length ? this.parts[`pill_${i}`] : null; if (own) { own.visible = false; touch(this.sys, own); } _p.copy(this.capBox.getCenter(_v)).applyQuaternion(r.q1).add(r.p1); _u.copy(this.n).applyQuaternion(r.q1); _p.addScaledVector(_u, 0.012); const mat = own?.children[0]?.material ?? plain('pill', '#e9ded2', 0.5); let g = null; if (own) { g = own.children[0].geometry.clone(); g.computeBoundingBox(); const c = g.boundingBox.getCenter(v3()); g.translate(-c.x, -c.y, -c.z); } else g = new THREE.SphereGeometry(1, 10, 8).scale(0.0068, 0.0026, 0.0038);
    const p = loose(this.sys, { name: 'pill', mass: 0.0015, mat: 'plastic', meshes: [mesh1(g, mat)], cols: [{ size: [0.012, 0.0046, 0.0068] }], pos: _p, quat: _q.random().clone(), hs: { rolls: true } }); if (!p) return; pile(this.sys, 'pill', p.node, 30); const v = r.body.linvel(); p.body.setLinvel({ x: v.x + _u.x * 0.25, y: v.y + _u.y * 0.3, z: v.z + _u.z * 0.25 }, true); sound(this.sys, 'pills', _p, 0.25, 1.3); this.sys.events?.emit?.('pill', { node: p.node, left: this.pills });
  },
};
const mesh1 = (g, m) => { const x = new THREE.Mesh(g, m); x.name = 'pill'; x.castShadow = true; return x; };
