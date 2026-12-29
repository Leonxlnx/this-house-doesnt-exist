// Gas water heater: {"behavior":"water_heater"} on the root, heater_dial (0..270), heater_gas and heater_shutoff (0 open, 90 closed). The burner comes on when the water is colder than the dial says:
// a click of the valve, the flame catches, and a low roar for a while. With the gas closed it stays cold.
import { clamp } from './kitchen_util.js';
import { parts, play } from './garage_util.js';

export default {
  name: 'water_heater',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.p = parts(sys, node); this.dial = this.gas = null; this.T = 118 + 6 * Math.random(); this.on = false; this.fire = null; this.level = 0; this.wait = 0; },
  dispose() { this.fire?.stop?.(); this.fire = null; },
  /** What the dial asks for, degrees Fahrenheit: 90 to 150. */
  get want() { return 90 + 60 * clamp((this.dial?.value ?? 135) / 270); },
  update(dt) {
    this.dial ??= this.sys.joints?.of?.(this.p.get('heater_dial')) ?? null; this.gas ??= this.sys.joints?.of?.(this.p.get('heater_gas')) ?? null; const supply = !this.gas || this.gas.value < 60, want = this.want;
    this.T += ((this.on ? 0.22 : 0) - 0.012) * dt; if (this.wait > 0) this.wait -= dt;
    if (!this.on && supply && this.wait <= 0 && this.T < want - 5) { this.on = true; play(this.sys, 'valve_click', this.node, 0.5, 0.8); play(this.sys, 'gas_ignite', this.p.get('heater_dial') ?? this.node, 0.35, 0.75); } else if (this.on && (!supply || this.T > want + 2)) { this.on = false; this.wait = 4; play(this.sys, 'valve_click', this.node, 0.45, 0.7); }
    const goal = this.on ? 1 : 0; if (this.level !== goal) this.level = goal ? Math.min(1, this.level + dt / 1.2) : Math.max(0, this.level - dt / 0.35);
    if (this.level > 0) { this.fire ??= this.sys.audio?.loop?.('gas_fire', { at: this.node, gain: 0, rate: 0.7 }) ?? null; if (this.fire) { this.fire.gain = 0.34 * this.level; this.fire.rate = 0.66 + 0.06 * this.level; } } else if (this.fire) { this.fire.stop?.(); this.fire = null; }
  },
  prompt(ev) { const n = ev?.part; return n === 'heater_dial' ? 'Set the water heater' : n === 'heater_gas' ? 'Turn the gas valve' : n === 'heater_shutoff' ? 'Turn the water valve' : null; },
};
