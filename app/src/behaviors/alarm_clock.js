// Little alarm clock: {"behavior":"alarm_clock"} on the prop, hands with {"part":"hour"|"minute"|"second"}, a press part {"part":"snooze"}. hs.fast: minutes it runs ahead (-8 = eight minutes late), as in life_clock.js.
// The hands show the time of this computer, the second hand ticks. Pressing the button on top lets it ring; pressing again, or 20 seconds, stops it.
const RING = 20, BEEP = 0.125;               // seconds of ringing, seconds per stroke of the bell
const HANDS = { hour: 43200, minute: 3600, second: 60 };

export default {
  name: 'alarm_clock',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.hands = []; this.button = null; this.joint = null; this.ring = 0; this.beat = 0; this.last = -1; this.off = []; this.fast = Math.round((Number(hs.fast) || 0) * 60);
    node.traverse((n) => { const p = sys.hs(n).part; if (HANDS[p]) this.hands.push([n, HANDS[p]]); else if (p === 'snooze') this.button = n; });
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; },
  toggle() { this.ring = this.ring > 0 ? 0 : RING; this.beat = 0; },
  update(dt) {
    if (!this.joint && this.button) { this.joint = this.sys.joints.of(this.button); if (this.joint) this.off.push(this.joint.on('press', () => this.toggle())); }
    const d = this.now ? this.now() : new Date(), s = d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds() + this.fast;
    if (s !== this.last) {
      this.last = s; for (const [n, period] of this.hands) n.rotation.z = -2 * Math.PI * ((((s % period) + period) % period) / period);         // the face looks along +Z of three.js
      this.sys.world?.touch?.(this.node); this.sys.audio?.tone?.({ at: this.node, freq: 2600, attack: 0.001, hold: 0, decay: 0.008, gain: 0.02 });
    }
    if (this.ring > 0) {
      this.ring -= dt; this.beat -= dt;
      if (this.beat <= 0) { this.beat += BEEP; this.sys.audio?.tone?.({ at: this.node, freq: 2050 + 160 * (Math.round(this.ring / BEEP) & 1), attack: 0.002, hold: 0.03, decay: 0.06, gain: 0.2 }); }
    }
  },
};
