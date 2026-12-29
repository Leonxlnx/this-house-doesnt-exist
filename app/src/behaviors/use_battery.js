// The battery door of a remote control. {"behavior": "use_battery"}; "cells": how many are in it (default 2), "cell": "AAA battery". Hold the right button with the remote in the hand: it is
// turned over and the door slides off. Then the right button takes one cell out after the other; without cells nothing works. Click with a cell in the hand on the remote: it goes in again.
// Holding the right button once more closes the door. A short press still does what the remote does (behaviour `remote`).
import * as THREE from 'three';
import { RAD, adopt, boxOf, holdAs, isHeld, loose, mesh, note, plain, propOf, release, smooth, sound, touch, v3, tapped } from './use_common.js';

const HOLD = 0.42, SLIDE = 0.28, R = 0.00525, L = 0.0445;
const _p = v3(), _q = new THREE.Quaternion();
/** A cell as it comes out: sleeve, plus pole, flat minus end. Along x. */
export function cellMeshes() { const s = plain('cell_sleeve', '#2f5d50', 0.35, { metalness: 0.2 }), top = plain('cell_cap', '#b98a4a', 0.35, { metalness: 0.6 }), st = plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), c = (r, l, x, m, n) => mesh(new THREE.CylinderGeometry(r, r, l, 18).rotateZ(-Math.PI / 2).translate(x, 0, 0), m, null, n); return [c(R, L * 0.70, -L * 0.135, s, 'sleeve'), c(R, L * 0.25, L * 0.34, top, 'cap'), c(0.0019, 0.0014, L / 2 - 0.0002, st, 'pole'), c(R * 0.86, 0.0006, -L / 2 + 0.0008, st, 'minus')]; }
export default {
  name: 'use_battery',
  setup(node, hs, sys) { this.sys = sys; this.cells = hs.cells ?? 2; this.max = 2; this.open = 0; this.want = 0; this.down = 0; this.kept = null; this.off = [sys.events.on('drop', (e) => { if (e.node === node) { this.down = 0; this.kept = null; } })]; },
  dispose() { for (const f of this.off) f(); if (this.show) { release(this.sys, this.show); this.show.removeFromParent(); this.show = null; } if (this.other) delete this.other.tv; },
  get works() { return this.cells >= this.max && this.open === 0; },
  /** The behaviour of the remote itself: without power it finds no TV. */
  power() { this.other ??= (this.sys.interact?.registry?.byNode?.get(this.node) ?? []).find((b) => b.behavior === 'remote') ?? null; const o = this.other; if (!o) return; if (this.cells < this.max) o.tv = () => null; else delete o.tv; },
  build() {
    if (this.show) return; const b = (this.box = boxOf(this.node)), s = b.getSize(v3()), k = s.x > s.z ? 0 : 2, w = Math.min(s.x, s.z), l = s.getComponent(k), y = b.min.y, foot = k === 2 ? 1 : -1; this.len = Math.min(0.056, l * 0.42); const g = (this.show = new THREE.Group()); g.name = 'battery_box'; const c = b.getCenter(v3()); g.position.set(c.x, y, c.z); if (k === 0) g.rotation.y = Math.PI / 2; const z = (foot > 0 ? 1 : -1) * (l / 2 - this.len / 2 - 0.012) * (k === 0 ? -1 : 1); this.z = z;
    // everything lies on the closed shell: a dark tray, half cells in it, the door over them
    this.tray = mesh(new THREE.PlaneGeometry(w * 0.74, this.len).rotateX(Math.PI / 2).translate(0, -0.0003, z), plain('bag_inside', '#0c0d10', 1), null, 'tray'); this.door = mesh(new THREE.BoxGeometry(w * 0.80, 0.0012, this.len + 0.004), plain('black_plastic', '#1b1c1e', 0.5), v3(0, -0.0008, z), 'battery_door'); this.bat = [0, 1].map((i) => { const q = new THREE.Group(); for (const m of cellMeshes()) q.add(m); q.rotation.y = i ? -Math.PI / 2 : Math.PI / 2; q.position.set((i ? 1 : -1) * R * 1.12, 0.0024, z); q.scale.setScalar(Math.min(1, (this.len - 0.006) / L)); return q; }); g.add(this.tray, this.door, ...this.bat); this.node.add(g); adopt(this.sys, g); this.draw();
  },
  draw() { if (!this.show) return; const k = smooth(this.open); this.tray.visible = this.open > 0; this.door.visible = this.open < 1; this.door.position.set(0, -0.0008 - 0.010 * k, this.z + Math.sign(this.z) * 0.030 * k); this.bat.forEach((b, i) => { b.visible = this.open > 0 && i < this.cells; }); touch(this.sys, this.show); },
  /** Back up in the hand, and round again. */
  flip(on) { const h = this.sys.interact?.hand; if (!h || h.node !== this.node) return; if (on) { if (!this.kept) { this.kept = { rel: h.rel.clone() }; holdAs(this.sys, this.node, { rel: h.rel.clone().multiply(_q.setFromAxisAngle(v3(0, 0, 1), 180 * RAD)) }); } } else if (this.kept) { holdAs(this.sys, this.node, this.kept); this.kept = null; } },
  slide(to) { this.build(); this.want = to; this.flip(to === 1); sound(this.sys, 'cover_off', this.node, 1, to ? 1 : 0.92); },
  out() { if (!this.cells) return false; const r = propOf(this.sys, this.node); this.cells--; this.power(); this.draw(); this.bat[this.cells].getWorldPosition(_p); this.bat[this.cells].getWorldQuaternion(_q); _p.y += 0.004; const c = loose(this.sys, { name: this.hs.cell ?? 'AAA battery', mass: 0.0115, mat: 'metal', meshes: cellMeshes(), cols: [{ size: [L, R * 1.42, R * 1.42] }, { size: [L * 0.98, R * 1.9, R * 0.8] }, { size: [L * 0.98, R * 0.8, R * 1.9] }], pos: _p, quat: _q.clone(), hs: { rolls: true } }); sound(this.sys, 'battery_in', _p, 0.8, 1.15); if (c?.body && r?.body) { const v = r.body.linvel(); c.body.setLinvel({ x: v.x + 0.15, y: v.y + 0.5, z: v.z + 0.1 }, true); } this.last = c?.node ?? null; this.sys.events?.emit?.('battery', { node: this.node, cells: this.cells, out: this.last }); return true; },
  fits(node) { const n = String(this.sys.hs?.(node)?.name ?? ''); return n === (this.hs.cell ?? 'AAA battery'); },
  prompt(ev) { return !ev?.tool && ev?.held && this.cells < this.max && this.fits(ev.held) ? 'Put in battery' : null; },
  interact(kind, ev) {
    const held = isHeld(this.sys, this.node); if (kind === 'drag') return true;
    if (kind === 'release') { const t = this.down; this.down = 0; if (t > 0 && tapped(ev)) { if (this.open > 0.5) { if (!this.out()) note(this.sys, 'Empty'); } else { this.power(); if (this.other) { const e = { ...ev, tool: true, click: false }; if (!this.other.interact('use', e) && this.cells < this.max) note(this.sys, 'No batteries in it'); } } } return true; }
    if (kind === 'press') { if (!ev.tool || !held) return false; this.down = 1e-4; return true; }
    if (kind === 'use' && !ev.tool && ev.held && ev.held !== this.node) { if (this.cells >= this.max || !this.fits(ev.held)) return false; const n = ev.held; this.sys.grab.drop(); this.sys.physics.remove(n); this.cells++; this.build(); this.power(); this.draw(); sound(this.sys, 'battery_in', this.node); this.sys.events?.emit?.('battery', { node: this.node, cells: this.cells, in: n }); return true; }
    return false;
  },
  update(dt) {
    if (this.down > 0 && (this.down += dt) > HOLD && isHeld(this.sys, this.node)) { this.down = -1; this.slide(this.want ? 0 : 1); } if (this.open === this.want) return; this.open = this.want ? Math.min(1, this.open + dt / SLIDE) : Math.max(0, this.open - dt / SLIDE); this.draw();
  },
};
