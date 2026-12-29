// Opened remote control of the garage door: {"behavior":"garage_remote","target":"door_garage_big"}, opener_btn (press), empty {"fx":"cell_slot"} in the holder of the cell.
// It is dead until a coin cell lies in the holder: click on it with the cell in the hand, or let the cell go close above it. Then its key opens the big door (event `remote`, garage_door.js).
import { adopt, mesh, note, plain, sound, touch } from './use_common.js';
import { parts, play } from './garage_util.js';

const NEAR = 0.055, R = 0.010, T = 0.0032;                                                                       // CR2032
export default {
  name: 'garage_remote',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; this.p = parts(sys, node); this.key = null; this.off = []; this.cell = false; this.slot = null; node.traverse((n) => { if (!this.slot && sys.hs(n).fx === 'cell_slot') this.slot = n; });
    this.a = new sys.THREE.Vector3(); this.b = new sys.THREE.Vector3(); this.off.push(sys.events?.on?.('drop', (e) => { if (!this.cell && e?.node && !e.thrown && this.fits(e.node) && this.gap(e.node) < NEAR) this.put(e.node); }));
  },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; },
  fits(n) { return String(this.sys.hs?.(n)?.name ?? '').toLowerCase() === 'coin cell'; },
  gap(n) { if (!this.slot) return 9; this.slot.getWorldPosition(this.a); n.getWorldPosition(this.b); return this.a.distanceTo(this.b); },
  put(n) {
    const { sys } = this; this.cell = true; try { sys.physics.remove(n); } catch (e) { sys.report?.('garage_remote', e); }
    const m = mesh(new sys.THREE.CylinderGeometry(R, R, T, 28).translate(0, T / 2 + 0.0004, 0), plain('coin_cell', '#c9cbca', 0.28, { metalness: 0.9 }), null, 'coin_cell'); (this.slot ?? this.node).add(m); adopt(sys, m); touch(sys, m); sound(sys, 'battery_in', this.node, 0.6, 1.2); sys.events?.emit?.('battery', { node: this.node, cells: 1, in: n });
  },
  press() {
    const at = this.p.get('opener_btn') ?? this.node; play(this.sys, 'remote_button', at, 0.4); if (!this.cell) { note(this.sys, 'It needs a coin cell'); return; } this.sys.events?.emit?.('remote', { target: this.hs.target, from: this.node });
  },
  update() { if (this.key) return; this.key = this.sys.joints?.of?.(this.p.get('opener_btn')) ?? null; const f = this.key?.on('press', () => this.press()); if (f) this.off.push(f); },
  interact(kind, ev) {
    if (kind !== 'use') return false; if (ev.tool) { if (ev.held !== this.node) return false; this.press(); return true; }
    if (!ev.held || ev.held === this.node || this.cell || !this.fits(ev.held)) return false; const n = ev.held; this.sys.grab?.drop?.(); if (!this.cell) this.put(n); return true;
  },
  prompt(ev) { if (ev?.held && ev.held !== this.node) return !this.cell && this.fits(ev.held) ? 'Put in the cell' : null; return ev?.tool || ev?.part === 'opener_btn' ? (this.cell ? 'Open the garage door' : 'Press the key') : null; },
};
