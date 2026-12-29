// Drinks fridge with a glass door: {"behavior":"bar_fridge"} on the root, "door" (hinge), "display" (screen material), lamp in the light group loft_fridge. The light bar glows softly as in a shop and gets bright when the door opens; compressor hum, a click of the gasket, a warmer display after a while with the door open, three beeps after a minute.
import { ApplianceLamp, Beeper, Hum, clamp, ease } from './kitchen_util.js';
const AJAR = 3, SHOW = 0.45, ALARM = 60;

export default {
  name: 'bar_fridge',
  setup(node, hs, sys) { this.sys = sys; this.parts = {}; node.traverse((n) => { const p = sys.hs(n).part; if (p) this.parts[p] = n; }); this.lamp = new ApplianceLamp(sys, 'loft_fridge'); this.hum = new Hum(sys, 'fridge_hum', node); this.beeper = new Beeper(sys, node); this.door = null; this.was = false; this.T = 37.2; this.cooling = true; this.level = 0; this.text = ''; this.screen = null; this.openFor = 0; this.show = true; },
  dispose() { this.hum.stop(); this.lamp.set(false); this.screen?.stop?.(); this.screen = null; },
  update(dt) {
    this.door ??= this.sys.joints?.of?.(this.parts.door) ?? null; const v = this.door?.value ?? 0, open = v > AJAR; this.lamp.set(open || this.show, 0.12, open ? 1 : SHOW); this.lamp.update();
    if (open !== this.was) { this.was = open; this.openFor = 0; try { this.sys.audio?.play?.(open ? 'fridge_open' : 'fridge_close', { at: this.node, gain: 0.45, rate: 1.12 }); } catch { /* no sound */ } }
    if (open) { this.openFor += dt; if (this.openFor > ALARM) { this.openFor = ALARM - 20; this.beeper.play?.([[0, 0.5], [0.3, 0.5], [0.6, 0.5]]); } }
    this.T += (open ? (62 - this.T) * 0.0035 * clamp(v / 60, 0.2, 1) : 0.006) * dt - (this.cooling ? 0.035 : 0) * dt; if (this.T > 38.6) this.cooling = true; else if (this.T < 36.4) this.cooling = false; this.level = ease(this.level, this.cooling ? 1 : 0, dt, 1.4); this.hum.set(this.level > 0.01 ? this.level * (open ? 0.6 : 0.32) : 0, 1.08);
    const t = String(Math.round(this.T)); if (t !== this.text) { this.text = t; if (!this.screen && this.parts.display) this.screen = this.sys.screen?.(this.parts.display, 96, 34, (c) => { c.fillStyle = '#020304'; c.fillRect(0, 0, 96, 34); c.fillStyle = '#bfe4ff'; c.font = '600 27px Inter, Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(this.text + '\u00b0', 50, 18); return true; }, { hz: 0, strength: 1.6 }) ?? null; this.screen?.redraw?.(); }
  },
  prompt(ev) { return ev?.part === 'door' && !ev.held ? (this.was ? 'Close the fridge' : 'Open the fridge') : null; },
};
