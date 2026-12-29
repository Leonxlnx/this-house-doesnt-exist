// Chest freezer: {"behavior":"garage_freezer"} on the root, freezer_lid (hinge), freezer_dial (rotary). Lamp in the light group garage_freezer, hum of the compressor, cold air that falls over the edge. Its cord (kitchen/appliance_cord) can be pulled: no lamp, no hum, and it gets slowly warmer.
import { ApplianceLamp, Hum, clamp, ease } from './kitchen_util.js';
import { powered } from './appliance_util.js';
import { parts, play } from './garage_util.js';

const AJAR = 5;
export default {
  name: 'garage_freezer',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.p = parts(sys, node); let bulb = null; node.traverse((n) => { if (sys.hs(n).light) bulb ??= n; }); this.lamp = new ApplianceLamp(sys, 'garage_freezer', bulb, 0.8, [-0.15, 0, -0.04]); /* it lights the chest, not the floor around it through the sides */ this.hum = new Hum(sys, 'fridge_hum', node); this.lid = this.dial = null; this.T = 1.2; this.cooling = true; this.level = 0; this.mist = 0; this.was = false; this.live = true; this.look = 0; this.at = new sys.THREE.Vector3(); this.puff = { at: [0, 0, 0], size: 0.42, density: 0.05, seconds: 2.6, white: 1, count: 3, rise: -0.16 }; },
  dispose() { this.hum.set?.(0); this.hum.stop?.(); this.lamp.set(false); this.lamp.dispose(); },
  update(dt) {
    this.lid ??= this.sys.joints?.of?.(this.p.get('freezer_lid')) ?? null; this.dial ??= this.sys.joints?.of?.(this.p.get('freezer_dial')) ?? null; const v = this.lid?.value ?? 0, open = v > AJAR; if ((this.look -= dt) <= 0) { this.look = 0.3; this.live = powered(this.sys, this.node); } this.lamp.set(open && this.live, 0.1); this.lamp.update();
    if (open !== this.was) { this.was = open; if (open) { this.mist = 0; play(this.sys, 'fridge_open', this.node, 0.5, 0.85); } }
    if (open && v > 25 && (this.mist -= dt) <= 0 && this.T < 12) { this.mist = 2.8 + 2 * Math.random(); this.at.set(-0.25 + 0.5 * Math.random(), 0.80, 0.24); this.node.localToWorld(this.at); const a = this.puff.at; a[0] = this.at.x; a[1] = this.at.y; a[2] = this.at.z; this.sys.fx?.puff?.(this.puff); }
    const goal = 8 - 16 * clamp((this.dial?.value ?? 160) / 270); this.T += ((open ? 40 : 0) - this.T) * (open ? 0.004 : 0) * dt + (0.010 - (this.cooling ? 0.030 : 0)) * dt; if (!this.live) this.cooling = false; else if (this.T > goal + 1.5) this.cooling = true; else if (this.T < goal - 1) this.cooling = false;          // degrees Fahrenheit
    this.level = ease(this.level, this.cooling ? 1 : 0, dt, 1.4); this.hum.set(this.level > 0.01 ? this.level * (open ? 0.8 : 0.55) : 0, 0.80 + 0.06 * this.level);
  },
  prompt(ev) { return ev?.part === 'freezer_dial' ? 'Set the freezer' : ev?.part === 'freezer_lid' && !ev.held ? (this.was ? 'Close the freezer' : 'Open the freezer') : null; },
};
