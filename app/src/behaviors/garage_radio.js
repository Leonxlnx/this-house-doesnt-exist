// Old portable radio, runs from the mains (its cord: kitchen/appliance_cord; without the plug the key only clicks): {"behavior":"garage_radio"} on the root, radio_power (press), radio_volume (0..300), radio_tune (0..300). Three stations, hiss between them.
import { powered } from './appliance_util.js';
import { clamp, parts, play } from './garage_util.js';

const STATIONS = [[54, 'tv_weather'], [118, 'tv_match'], [221, 'tv_coast']], WIDE = 11;                    // place on the dial (degrees), what is on, half width of a station
export default {
  name: 'garage_radio',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.p = parts(sys, node); this.on = false; this.vol = this.tune = null; this.off = []; this.hiss = null; this.voice = null; this.name = ''; this.g = 0; this.live = true; this.look = 0; },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; this.quiet(); },
  quiet() { this.hiss?.stop?.(); this.voice?.stop?.(); this.hiss = this.voice = null; this.name = ''; },
  link() {
    if (this.vol) return true; const of = (n) => { const x = this.p.get(n); return x ? this.sys.joints?.of?.(x) ?? null : null; }, v = of('radio_volume'); if (!v) return false; this.vol = v; this.tune = of('radio_tune');
    const f = of('radio_power')?.on('press', () => this.set(!this.on)); if (f) this.off.push(f); return true;
  },
  /** Somebody who switches it on with the knob at zero hears nothing: it starts at a third. */
  set(on) { if (on === this.on) return; this.on = on; play(this.sys, 'switch_flip', this.p.get('radio_power') ?? this.node, 0.3, 1.2); if (on && this.vol && this.vol.value < 12) this.vol.target(95, { speed: 260 }); if (!on) this.quiet(); },
  update(dt = 0) {
    if (!this.link() || !this.on) return; if ((this.look -= dt) <= 0) { this.look = 0.2; this.live = powered(this.sys, this.node); if (!this.live) this.quiet(); } if (!this.live) return; const { audio } = this.sys, x = this.tune?.value ?? 118, loud = clamp(this.vol.value / 300) ** 1.4; let best = null, d = 1e9; for (const s of STATIONS) { const e = Math.abs(x - s[0]); if (e < d) { d = e; best = s; } }
    const clear = clamp(1.5 - d / WIDE), want = clear > 0 ? best[1] : ''; if (want !== this.name) { this.voice?.stop?.(); this.voice = want ? audio?.loop?.(want, { at: this.node, gain: 0 }) ?? null : null; this.name = want; }
    this.hiss ??= audio?.loop?.('static', { at: this.node, gain: 0 }) ?? null; const flutter = 0.92 + 0.08 * Math.sin(this.sys.time * 3.1) * Math.sin(this.sys.time * 0.7);
    if (this.voice) { this.voice.gain = 0.8 * loud * clear * flutter; this.voice.rate = 1; } if (this.hiss) this.hiss.gain = loud * (0.05 + 0.5 * (1 - clear));
  },
  interact(kind, ev) { if (kind !== 'use' || ev.held || ev.part) return false; this.set(!this.on); return true; },
  prompt(ev) { if (ev?.held) return null; const n = ev?.part; return n === 'radio_volume' ? 'Volume' : n === 'radio_tune' ? 'Find a station' : this.on ? 'Turn off the radio' : 'Turn on the radio'; },
};
