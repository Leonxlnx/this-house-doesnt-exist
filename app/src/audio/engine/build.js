// Building blocks for behaviours that make their own sounds: a tone with an envelope, and filtered noise. Both take the same way to the
// ear as everything else (distance, walls, room).
import { LoopVoice, levelGain, mapLevel } from './voices.js';
import { clamp } from '../dsp/core.js';
import { rubName } from './recast.js';

const SINE_LAF = -3;                                       // loudness of a full-scale sine near 1 kHz, dBFS
const NOISES = { white: 'static', pink: 'hvac', brown: 'wind' };

/** Adds an oscillator voice to the mix. db = level at 1 m; attack, hold, decay in seconds; hold = Infinity keeps it until stop(). */
export function tone(mix, { at, freq = 440, type = 'sine', partials = null, gain = 0.5, db = 56, attack = 0.004, hold = 0.1, decay = 0.06, glide = 0, delay = 0, cut = 0 } = {}) {
  const c = mix.ctx, t = c.currentTime + delay, o = c.createOscillator(), e = c.createGain(); if (partials) { const n = partials.length + 1, re = new Float32Array(n), im = new Float32Array(n); partials.forEach((a, i) => { im[i + 1] = a; }); o.setPeriodicWave(c.createPeriodicWave(re, im)); } else o.type = type;
  const laf = SINE_LAF + (type === 'square' && !partials ? 2 : type === 'sawtooth' && !partials ? -1 : 0), amp = (g) => levelGain(db + clamp(20 * Math.log10(Math.max(1e-4, g) / 0.5), -60, 9), laf);
  let g0 = gain, done = false; o.frequency.value = freq; e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(1, t + attack); if (glide) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq + glide), t + attack + Math.min(hold, 60) + decay);
  const v = mix.attach(o, e, { at, gain: amp(gain), cut }); const end = (when, d) => { if (done) return; done = true; e.gain.cancelScheduledValues(when); e.gain.setTargetAtTime(0, when, Math.max(0.004, d / 4)); o.stop(when + d * 2 + 0.05); };
  o.start(t); if (hold < 1e5) end(t + attack + hold, decay);
  return { get freq() { return o.frequency.value; }, set freq(f) { o.frequency.setTargetAtTime(clamp(f, 10, 20000), c.currentTime, 0.012); }, get gain() { return g0; }, set gain(g) { g0 = g; v.setGain(g > 0 ? amp(g) : 0); }, stop(d = decay) { if (done && hold >= 1e5) return; done = false; end(c.currentTime, d); } };
}

/** Steady noise as a loop voice: color white | pink | brown, or cut (low-pass, Hz). Handle like sys.audio.loop. */
export function noise(mix, bank, { at, color = 'white', gain = 0.5, db = 50, rate = 1, cut = 0 } = {}) {
  // the hands of use_common.js ask for noise by colour and cut-off; what they rub with has a sound of its own now. 3 dB less, because nothing is filtered away
  const own = rubName({ color, cut, db }); if (own) return new LoopVoice(mix, bank, { at: 0.5 }, { key: 'loop/' + own, job: { k: 'loop', name: own }, at, gain, rate, db: db - 3 });
  const name = NOISES[color] ?? 'static'; return new LoopVoice(mix, bank, { at: 0.5 }, { key: 'loop/' + name, job: { k: 'loop', name }, at, gain, rate, db, cut });
}
export { mapLevel };
