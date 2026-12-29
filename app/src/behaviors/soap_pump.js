// Soap dispenser: every push gives a small portion that falls into the sink, a pot or a hand. In water it makes foam.
import { THREE, Wires, hsOf, partsOf, play } from './kitchen_util.js';

const p = new THREE.Vector3();
export default {
  name: 'soap_pump',
  setup(node, hs, sys) { this.sys = sys; const parts = partsOf(sys, node); this.wires = new Wires(sys); this.pump = parts.get('pump') ?? null; this.outlet = parts.get('outlet') ?? null; this.color = hs.liquid ?? (this.outlet && hsOf(sys, this.outlet).liquid) ?? 'dish_soap'; this.left = 0; this.gap = 0; this.wires.on(this.pump, 'press', () => { this.left = Math.min(this.left + 4, 8); play(sys, 'soap_pump', this.pump, 0.4); }); },
  update(dt) {
    this.wires.link(); if (!this.left || !this.outlet || (this.gap -= dt) > 0) return; this.gap = 0.09; this.left--; const fx = this.sys.fx; this.outlet.getWorldPosition(p); if (fx?.drop) fx.drop(p, 3.5e-7, fx.liquidOf?.(this.color) ?? this.color);
    for (const s of this.sys.byBehavior?.('sink_basin') ?? []) if (s.under(p)) { s.soap(0.07); break; }
  },
  prompt(ev) { return ev.part === 'pump' ? 'Pump soap' : null; },
  dispose() { this.wires.dispose(); },
};
