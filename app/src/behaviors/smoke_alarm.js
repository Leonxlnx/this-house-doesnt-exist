// Smoke alarm and carbon monoxide alarm: {"behavior":"smoke_alarm"} on the fixed thing. A click on it is the test button: the usual three long beeps, twice.
const FREQ = 3100, ON = 0.5, OFF = 0.5, GAP = 1.0;
export default {
  name: 'smoke_alarm',
  setup(node, hs, sys) { this.sys = sys; this.t = -1; this.n = 0; },
  dispose() { this.t = -1; },
  update(dt) {
    if (this.t < 0) return; this.t -= dt; if (this.t > 0) return; if (this.n >= 6) { this.t = -1; return; }
    this.sys.audio?.tone?.({ at: this.node, freq: this.hs.freq ?? FREQ, type: 'square', partials: null, db: 84, attack: 0.004, hold: ON, decay: 0.02 }); this.n++; this.t = ON + OFF + (this.n === 3 ? GAP : 0);
  },
  interact(kind, ev) { if (kind !== 'use' || ev.held) return false; if (this.t >= 0) { this.t = -1; return true; } this.sys.audio?.play?.('button_down', { at: this.node, gain: 0.5 }); this.n = 0; this.t = 0.35; return true; },
  prompt(ev) { return ev?.held ? null : 'Test alarm'; },
};
