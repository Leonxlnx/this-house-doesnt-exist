// Clocks of the house: everything life_clock.js does (right time, tick, strokes, hands that run when the time of day is changed) and what hands do to a clock.
//   {"behavior": "clock", "fast": minutes, "beat": seconds of half a swing, "wound": days, "quartz": true}      parts: hour, minute, second, pendulum, dial, door, key
// Pendulum clock: a click on the pendulum stops it, the next one pushes it again and then the clock is late by the pause. The key (rotary joint) winds it; run down it stops by itself. A click on the dial (open the glass first) sets the hands right.
// Quartz clock taken off the wall: a click while it is held takes the battery out or puts it back.
import base from './life_clock.js';
import { houseSeconds, say } from './life_common.js';
import { partsOf } from './kitchen_util.js';

const HALF = 43200, SWING = 0.085, MIN_SWING = 0.030, FADE = 26, GROW = 9;           // radians of a pendulum in a small wall clock, below MIN_SWING the escapement does not release any more; seconds
const mod = (a) => ((a % HALF) + HALF) % HALF;

const DIAL = new Set(['hour', 'minute', 'dial']);
export default Object.create(base, Object.getOwnPropertyDescriptors({
  name: 'clock',
  setup(node, hs, sys) {
    this.node ??= node; base.setup.call(this, node, hs, sys); const p = partsOf(sys, node); this.right = this.ahead; this.beat = hs.beat ?? 1; this.quartz = hs.quartz === true || !this.swing; this.key = p.get('key') ?? null; this.jk = null; this.off = [];
    this.wound = (hs.wound ?? 5) * 86400; this.days = 8 * 86400; this.going = true; this.a = SWING; this.phase = 0.7; this.last = 1; this.quiet = 0;
  },
  dispose() { base.dispose.call(this); for (const f of this.off) f(); this.off.length = 0; },
  /** The dial stands at this time from now on; it goes on from there and is late. */
  halt() { if (!this.going) return; this.going = false; this.voice.set(0); },
  start() { if (this.going) return; this.going = true; this.ahead = mod((this.t ?? 0) - houseSeconds(this.sys)); if (this.ahead > HALF / 2) this.ahead -= HALF; this.look = 0; },
  set() { this.ahead = this.right; this.start(); this.ahead = this.right; say(this.sys, 'metal_tick', this.node, 0.3, 0.7); },
  /** Minutes that the dial is wrong now. */
  get off_by() { const d = mod((this.t ?? 0) - houseSeconds(this.sys) - this.right); return (d > HALF / 2 ? d - HALF : d) / 60; },

  update(dt) {
    if (this.key && !this.jk) { this.jk = this.sys.joints?.of?.(this.key) ?? null; if (this.jk) { this.turned = this.jk.value; this.off.push(this.jk.on('change', () => this.wind())); } }
    if (this.going) { base.update.call(this, dt); this.wound -= dt; if (this.swing && this.wound <= 0) this.halt(); }
    if (!this.swing) return;
    // the pendulum: kept at its width by the works, dies away without them
    const live = this.going && this.wound > 0; this.a += ((live ? SWING : 0) - this.a) * (1 - Math.exp(-dt / (live ? GROW : this.caught ? 0.12 : FADE))); if (live && this.a < MIN_SWING) this.a = MIN_SWING; if (this.a < 5e-4) this.a = 0;
    this.phase += (dt * Math.PI) / this.beat; this.swing.rotation.z = this.a * Math.sin(this.phase); this.quiet -= dt;
  },
  /** Half a turn of the key is half a day of the eight-day works; every tooth of the ratchet clicks. */
  wind() { const d = this.jk.value - this.turned; if (Math.abs(d) < 24) return; this.turned = this.jk.value; if (d > 0) this.wound = Math.min(this.days, this.wound + (d / 180) * 43200); if (this.quiet <= 0) { this.quiet = 0.03; say(this.sys, 'metal_tick', this.key, 0.22, d > 0 ? 1.15 : 0.9); } },

  interact(kind, ev) {
    if (kind !== 'use') return false; const part = ev?.part;
    if (ev?.held) { if (!this.quartz || this.swing) return false; if (this.going) this.halt(); else this.start(); say(this.sys, 'switch_flip', this.node, 0.3, 1.2); return true; }
    if (part === 'pendulum') { if (this.going) { this.caught = true; this.halt(); } else if (this.wound > 0) { this.caught = false; this.a = 0.05; this.phase = 0; this.start(); } say(this.sys, 'metal_tick', this.swing, 0.2, 0.6); return true; }
    if (part === 'key' && this.jk) { this.jk.target(this.jk.value + 170, { speed: 360 }); return true; }
    if (DIAL.has(part) && Math.abs(this.off_by) > 0.5) { this.set(); return true; }
    return false;
  },
  prompt(ev) {
    if (ev?.held) return this.quartz && !this.swing ? (this.going ? 'Take battery out' : 'Put battery in') : null; const part = ev?.part;
    if (part === 'pendulum') return this.going ? 'Stop pendulum' : this.wound > 0 ? 'Push pendulum' : 'It has run down'; if (part === 'key') return 'Wind clock'; if (DIAL.has(part) && Math.abs(this.off_by) > 0.5) return 'Set the time'; return null;
  },
}));
