// What is always there: the quiet of this room, and the neighbourhood. Outside it surrounds the listener. Inside it comes through the nearest
// opening: low and dull through walls and shut windows, with a thin rest of the birds through the panes, and much louder and open when a
// window or a door stands open. Nothing in it is steady: the neighbour turns his mower, rests, starts again; birds and wind come in waves.
import { clamp } from '../dsp/core.js';
import { levelGain } from './voices.js';
import { KINDS, kindOf } from '../dsp/tone.js';

/** dB(A) outside per time of day. */
const BEDS = { morning: { birds: 47, leaves: 36, street: 35 }, afternoon: { birds: 45, leaves: 40, street: 38, mower: 31 }, evening: { birds: 38, leaves: 35, street: 36, crickets: 38 }, night: { leaves: 31, street: 30, crickets: 42 } };
/** How far each bed comes and goes, dB, and in what time, s. Two waves without a common period, so it never repeats while somebody listens. */
const WAVES = { birds: [4, 19, 47], leaves: [5, 11, 31], street: [4, 26, 71], mower: [4, 27, 63], crickets: [1.5, 23, 61] };
const TREBLE = 0.32;                                       // double glazing takes 10 dB more from 1 kHz up than from the rest; what is left are the birds
const KEEP = 6;                                            // rooms whose quiet stays in memory (0.9 MB each)

export class Ambience {
  constructor(mix, bank, spec) {
    const c = mix.ctx; this.mix = mix; this.bank = bank; this.spec = spec; this.preset = 'afternoon'; this.beds = new Map(); this.tick = 0; this.indoor = null; this.level = 1; this.clock = 0; this.phase = Object.fromEntries(Object.keys(WAVES).map((n) => [n, [Math.random() * 6.28, Math.random() * 6.28]])); this.mow = { on: true, left: 90 + 200 * Math.random(), g: 1, turn: 20 }; this.tones = []; this.quiet = null;
    this.open = c.createGain(); this.open.gain.value = 0; this.open.connect(mix.sum);                                    // outdoors: stereo, all around
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.Q.value = 0.5; this.lp.frequency.value = 800; this.gap = c.createGain(); this.gap.gain.value = 0; this.pan = c.createPanner(); this.pan.panningModel = 'equalpower'; this.pan.distanceModel = 'inverse'; this.pan.refDistance = 2; this.pan.rolloffFactor = 0.5; this.send = c.createGain(); this.send.gain.value = 0.3;
    this.bus = c.createGain(); this.bus.connect(this.open); this.bus.connect(this.lp); this.lp.connect(this.gap); this.gap.connect(this.pan); this.pan.connect(mix.sum); this.gap.connect(this.send); this.send.connect(mix.wetIn);
    this.hp = c.createBiquadFilter(); this.hp.type = 'highpass'; this.hp.Q.value = 0.6; this.hp.frequency.value = 1400; this.thin = c.createGain(); this.thin.gain.value = 0; this.bus.connect(this.hp); this.hp.connect(this.thin); this.thin.connect(this.pan);
  }
  /** One buffer at two places, left and right: wide without two recordings. */
  pair(entry, out, rate = 1) { const c = this.mix.ctx; return [-0.8, 0.8].map((x, i) => { const s = c.createBufferSource(), p = c.createStereoPanner?.() ?? c.createGain(); if (p.pan) p.pan.value = x; s.buffer = entry.buffer; s.loop = true; s.playbackRate.value = rate * (1 + i * 0.013); s.connect(p); p.connect(out); s.start(0, i * entry.buffer.duration * 0.43); s.onended = () => { s.disconnect(); p.disconnect(); }; return s; }); }
  bed(name) {
    let b = this.beds.get(name); if (b) return b; b = { name, gain: null, sources: null }; this.beds.set(name, b);
    if (name === 'room_tone') { b.gain = this.mix.ctx.createGain(); b.gain.gain.value = 0; b.gain.connect(this.mix.sum); return b; }
    this.bank.when('loop/' + name, { k: 'loop', name }, (e) => { b.laf = e.laf; b.gain = this.mix.ctx.createGain(); b.gain.gain.value = 0; b.gain.connect(this.bus); b.sources = this.pair(e, b.gain); }, 2); return b;
  }
  /** Lets the quiet of a space fade in and the last one out. Every space has its own, made from its size, its softness and what is in it. */
  tone(zone) {
    if (this.quiet === zone.id) return; this.quiet = zone.id; const c = this.mix.ctx, key = `tone/${zone.id}`, main = (zone.rooms ?? []).reduce((a, r) => (kindOf(r) !== 'room' && a === 'room' ? kindOf(r) : a), kindOf(zone.id)), kind = (zone.rooms?.length ?? 1) > 2 ? 'room' : main;
    this.bank.when(key, { k: 'tone', size: zone.size ?? [5, 2.7, 4], soft: zone.soft ?? 0.3, kind, seed: 1 + (zone.id.length * 7 + zone.id.charCodeAt(zone.id.length - 1)) % 97 }, (e) => {
      if (this.quiet !== zone.id) return; const t = c.currentTime, g = c.createGain(), db = this.spec.room_tone.db + (KINDS[kind]?.db ?? 0) - clamp(2 * Math.log2(zone.ac.volume / 60), -3, 3); g.gain.value = 0; g.gain.setTargetAtTime(levelGain(db, e.laf) * 0.7, t, 0.35); g.connect(this.bed('room_tone').gain);
      for (const x of this.tones) { x.g.gain.setTargetAtTime(0, t, 0.4); for (const s of x.sources) s.stop(t + 2.5); } this.tones = [{ id: zone.id, g, sources: this.pair(e, g) }];
      this.kept = [...(this.kept ?? []).filter((k) => k !== key), key]; while (this.kept.length > KEEP) this.bank.drop(this.kept.shift());
    }, 0.2);
  }
  time(preset) { this.preset = BEDS[preset] ? preset : 'afternoon'; }
  /** dB that a bed lies above or below its average now. */
  wave(name) { const w = WAVES[name], p = this.phase[name]; return w ? w[0] * (0.6 * Math.sin((6.283 * this.clock) / w[1] + p[0]) + 0.4 * Math.sin((6.283 * this.clock) / w[2] + p[1])) : 0; }
  /** The mower far away: five to nine minutes of work, a break of one to four, and it does not run when one is mowing closer by. */
  mower(dt) {
    const m = this.mow; m.left -= dt; if (m.left <= 0) { m.on = !m.on; m.left = m.on ? 300 + 240 * Math.random() : 60 + 180 * Math.random(); } let near = false; for (const l of this.mix.loops) if (l.key === 'loop/mower' && l.gain > 0.02) near = true;
    m.g += ((m.on && !near ? 1 : 0) - m.g) * (1 - Math.exp(-dt / 1.5)); m.turn -= dt; if (m.turn < -3) m.turn = 18 + 14 * Math.random(); return { g: m.g < 0.01 ? 0 : m.g, rate: m.turn < 0 ? 1.05 : 0.985 + 0.012 * Math.sin(this.clock * 0.7) };                                    // at the end of a lane the blades run free for three seconds
  }
  update(dt) {
    this.tick -= dt; if (this.tick > 0) return; const step = 0.12 - this.tick; this.tick = 0.12; this.clock += step; const t = this.mix.ctx.currentTime, sp = this.mix.space, o = sp.outdoors ?? { gain: 0.01, cut: 500, at: null }, out = sp.here.open, want = BEDS[this.preset];
    if (!out) this.tone(sp.here); this.bed('room_tone').gain.gain.setTargetAtTime(out ? 0 : this.level, t, 0.4);
    for (const n in want) this.bed(n); const mow = this.mower(step);
    for (const b of this.beds.values()) { if (b.name === 'room_tone' || !b.gain) continue; let g = want[b.name] ? levelGain(want[b.name] + this.wave(b.name), b.laf) * 0.7 * this.level : 0; if (b.name === 'mower') { g *= mow.g; for (const s of b.sources) s.playbackRate.setTargetAtTime(mow.rate, t, 0.6); } b.gain.gain.setTargetAtTime(g, t, 0.8); }
    const gap = out ? 0 : clamp(o.gain * 1.4, 0, 1); this.open.gain.setTargetAtTime(out ? 1 : 0, t, 0.25); this.gap.gain.setTargetAtTime(gap, t, 0.2); this.lp.frequency.setTargetAtTime(clamp(o.cut, 150, 18000), t, 0.2);
    this.thin.gain.setTargetAtTime(gap * TREBLE * clamp((o.cut - 350) / 350, 0, 1) * clamp((6000 - o.cut) / 4000, 0, 1), t, 0.2);       // only through glass (its cut-off is 800 Hz, a wall 220-320), and not on top of an open window
    const c = o.at?.p?.center; if (c && this.pan.positionX) { this.pan.positionX.setTargetAtTime(c.x, t, 0.2); this.pan.positionY.setTargetAtTime(c.y, t, 0.2); this.pan.positionZ.setTargetAtTime(c.z, t, 0.2); }
  }
}
