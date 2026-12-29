// The playable piano. Recorded notes when they are there, the string model otherwise; force opens the sound, the pedal lets the other
// strings answer, letting go of a key drops the damper.
import { clamp } from '../dsp/core.js';
import { freq, level, ANCHORS, LAYERS, LOW, HIGH } from '../dsp/piano.js';
import { levelGain } from './voices.js';

export class Piano {
  /** list: [{midi, layers: [{force, key, job}]}] sorted by midi */
  constructor(mix, bank, samples) {
    this.mix = mix; this.bank = bank; this.held = new Map(); this.pedal = 0; this.ready = false; const rec = new Map();
    for (const key in samples) { const m = /^piano\/(\d+)\/(\d)$/.exec(key); if (m) (rec.get(+m[1]) ?? rec.set(+m[1], []).get(+m[1])).push({ key, force: samples[key].force ?? (+m[2] ? 0.8 : 0.4), cents: samples[key].cents ?? 0 }); }
    this.recorded = rec.size >= 12; const ks = this.recorded ? [...rec.keys()].sort((a, b) => a - b) : ANCHORS;
    this.anchors = ks.map((midi) => ({ midi, layers: this.recorded ? rec.get(midi).sort((a, b) => a.force - b.force) : LAYERS.map((force, i) => ({ force, cents: 0, key: `piano/${midi}/m${i}`, job: { k: 'note', midi, force } })) }));
  }
  /** Loads everything, middle of the keyboard first. Call when somebody comes near the piano. */
  prepare(pr = 1) { if (this.ready) return; this.ready = true; for (const a of [...this.anchors].sort((x, y) => Math.abs(x.midi - 62) - Math.abs(y.midi - 62))) for (const l of a.layers) this.bank.order(l.key, l.job ?? { k: 'note', midi: a.midi, force: l.force }, pr + Math.abs(a.midi - 62) / 100); for (let m = 24; m <= HIGH; m += 12) this.bank.order(`piano/release/${m}`, { k: 'release', midi: m }, pr + 0.5); for (let p = 0; p < 12; p++) this.bank.order(`piano/resonance/${p}`, { k: 'resonance', pitch: p }, pr + 1); for (const d of [0, 1]) this.bank.order(`piano/pedal/${d}`, { k: 'pedal', down: !!d }, pr + 0.2); }
  /**
   * midi 21..108, velocity 0..1 (key speed), at = node or point of the string. Returns {release(), stop()}.
   */
  note(midi, velocity = 0.6, { at } = {}) {
    midi = Math.round(clamp(midi, LOW, HIGH)); const force = clamp(velocity, 0.03, 1); this.prepare(0); this.up(midi, true); let a = this.anchors[0]; for (const x of this.anchors) if (Math.abs(x.midi - midi) < Math.abs(a.midi - midi)) a = x;
    let l = a.layers[0]; for (const x of a.layers) if (Math.abs(x.force - force) < Math.abs(l.force - force)) l = x;
    const h = { midi, voice: null, extra: null, down: true, release: () => this.up(midi, false, h), stop: () => { h.voice?.stop(0.08); h.extra?.stop(0.2); } }, t0 = this.mix.ctx.currentTime, rate = 2 ** ((midi - a.midi - l.cents / 100) / 12);
    this.held.set(midi, h); const db = level(midi, force);
    this.bank.when(l.key, l.job ?? { k: 'note', midi: a.midi, force: l.force }, (b) => {
      if (this.mix.ctx.currentTime - t0 > 0.3) return; const soft = force < l.force ? clamp(freq(midi) * (6 + 60 * (force / l.force) ** 2.2), 900, 20000) : 0;   // softer than the recording: the felt gives less brilliance
      h.voice = this.mix.playOnce(b, { at, gain: levelGain(db, b.laf), rate, cut: soft, onended: () => { if (this.held.get(midi) === h) this.held.delete(midi); } }); if (!h.down && !this.pedal) this.damp(h);
    });
    if (this.pedal) this.bank.when(`piano/resonance/${midi % 12}`, { k: 'resonance', pitch: midi % 12 }, (b) => { h.extra = this.mix.playOnce(b, { at, gain: levelGain(db - 21, b.laf) }); });
    return h;
  }
  damp(h) { if (h.midi < 91) { h.voice?.stop(0.1 + 0.16 * clamp((60 - h.midi) / 39, 0, 1)); h.extra?.stop(0.3); } if (this.held.get(h.midi) === h) this.held.delete(h.midi); }     // the top strings have no dampers
  up(midi, again = false, only = null) {
    const h = this.held.get(midi); if (!h || (only && h !== only)) return; h.down = false; if (again) { this.damp(h); return; } if (this.pedal) return; const m = clamp(Math.round(midi / 12) * 12, 24, 108), b = this.bank.get(`piano/release/${m}`, { k: 'release', midi: m }, 1); if (b && h.voice) this.mix.playOnce(b, { at: h.voice.path.pan.positionX ? [h.voice.path.pan.positionX.value, h.voice.path.pan.positionY.value, h.voice.path.pan.positionZ.value] : null, gain: levelGain(46, b.laf) }); this.damp(h);
  }
  /** Right pedal, 0..1 or true/false. */
  setPedal(v, { at } = {}) { const on = +v > 0.4 ? 1 : 0; if (on === this.pedal) return; this.pedal = on; const b = this.bank.get(`piano/pedal/${on}`, { k: 'pedal', down: !!on }, 0); if (b) this.mix.playOnce(b, { at, gain: levelGain(on ? 46 : 43, b.laf) }); if (!on) for (const h of [...this.held.values()]) if (!h.down) this.damp(h); }
}
