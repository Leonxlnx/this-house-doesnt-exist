// Voices: one playing buffer with its way to the ear. source -> low-pass -> level -> panner -> dry bus, and level -> send -> reverberation.
// Loops are kept as plain numbers and only get audio nodes while they can be heard.
import { clamp } from '../dsp/core.js';

const REF = 0.35;                                          // metres: closer than this nothing gets louder
const HEARD = 10 ** (-70 / 20), GONE = 10 ** (-75 / 20);   // loudness at the ear (A-weighted, room tone is 22 dB above) at which a loop gets nodes / loses them
export const MAX_ONCE = 44, MAX_LOOPS = 20, HRTF_NEAR = 7;

/** Real level at 1 m in dB(A) -> level in the output, dBFS (A-weighted). 60 dB, a voice, lands at -27; the range is squeezed to 65 %. */
export const mapLevel = (db) => -27 + (db - 60) * 0.65;
/** Amplitude factor that gives a buffer of loudness `laf` the wanted real level. */
export const levelGain = (db, laf) => 10 ** ((mapLevel(Math.min(db, 104)) - laf) / 20);

/** Every call is an event the sound thread has to work through, so a value that stays costs nothing: least = the change that is worth one. */
const set = (param, v, t, tc = 0.03, least = 0) => { if (Math.abs(v - param.hsTo) <= least) return; param.hsTo = v; param.setTargetAtTime(v, t, tc); };

class Path {
  /** The nodes between a source and the busses. */
  constructor(mix, near) {
    const c = mix.ctx; this.mix = mix; this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.Q.value = 0.5; this.level = c.createGain(); this.pan = c.createPanner(); this.send = c.createGain();
    this.pan.panningModel = near ? 'HRTF' : 'equalpower'; this.pan.distanceModel = 'inverse'; this.pan.refDistance = REF; this.pan.rolloffFactor = 1; this.pan.maxDistance = 1e4;
    this.lp.connect(this.level); this.level.connect(this.pan); this.level.connect(this.send); this.pan.connect(mix.dry); this.send.connect(mix.wetIn); this.fresh = true; this.cut = 0;
  }
  place(r, gain, t) {
    const p = this.pan, d = gain * r.direct / REF, s = r.direct > 1e-6 ? (r.send / r.direct) * REF : 0;
    if (this.fresh) { this.fresh = false; this.level.gain.value = d; this.send.gain.value = s; this.lp.frequency.value = r.cut; if (p.positionX) { p.positionX.value = r.pos.x; p.positionY.value = r.pos.y; p.positionZ.value = r.pos.z; } else p.setPosition(r.pos.x, r.pos.y, r.pos.z); }
    else { set(this.level.gain, d, t, 0.03, d * 0.004); set(this.send.gain, s, t, 0.06, s * 0.01); if (Math.abs(r.cut - this.cut) > 20) set(this.lp.frequency, r.cut, t, 0.06); if (p.positionX) { set(p.positionX, r.pos.x, t, 0.02, 0.003); set(p.positionY, r.pos.y, t, 0.02, 0.003); set(p.positionZ, r.pos.z, t, 0.02, 0.003); } else p.setPosition(r.pos.x, r.pos.y, r.pos.z); }
    this.cut = r.cut;
  }
  close() { for (const n of [this.lp, this.level, this.pan, this.send]) n.disconnect(); }
}

export class Mix {
  constructor(ctx, space, THREE, report) {
    this.ctx = ctx; this.space = space; this.report = report; this.ear = new THREE.Vector3(); this.route = { pos: new THREE.Vector3(), direct: 1, send: 0, cut: 20000 }; this.V3 = THREE.Vector3; this._v = new THREE.Vector3(); this.once = new Set(); this.loops = new Set(); this.volume = 1; this.dropped = 0;
    this.dry = ctx.createGain(); this.wetIn = ctx.createGain(); this.sum = ctx.createGain(); this.master = ctx.createGain();
    // Safety: a soft knee for peaks, then a hard ceiling just under full scale. The browser's compressor adds make-up gain, taken out behind it.
    this.comp = ctx.createDynamicsCompressor(); this.comp.threshold.value = -9; this.comp.knee.value = 8; this.comp.ratio.value = 10; this.comp.attack.value = 0.002; this.comp.release.value = 0.12; this.trim = ctx.createGain(); this.trim.gain.value = 0.62;
    this.clip = ctx.createWaveShaper(); const n = 2049, curve = new Float32Array(n); for (let i = 0; i < n; i++) { const x = (i / (n - 1)) * 2 - 1, a = Math.abs(x); curve[i] = Math.sign(x) * (a < 0.8 ? a : 0.8 + 0.17 * Math.tanh((a - 0.8) / 0.17)); } this.clip.curve = curve;
    this.dry.connect(this.sum); this.sum.connect(this.comp); this.comp.connect(this.trim); this.trim.connect(this.master); this.master.connect(this.clip); this.clip.connect(ctx.destination);
    // two reverbs, so that walking into another room crossfades
    this.verbs = [0, 1].map(() => { const v = ctx.createConvolver(), g = ctx.createGain(), i = ctx.createGain(); v.normalize = false; g.gain.value = 0; i.gain.value = 0; this.wetIn.connect(i); i.connect(v); v.connect(g); g.connect(this.sum); return { v, g, i }; }); this.active = 0; this.room = null;
  }
  /** Reverberation of the space the listener is in now. */
  setRoom(id, buffer) {
    if (this.room === id) return; this.room = id; const t = this.ctx.currentTime, old = this.verbs[this.active], now = this.verbs[(this.active ^= 1)]; now.v.buffer = buffer;
    now.i.gain.cancelScheduledValues(t); now.g.gain.cancelScheduledValues(t); now.i.gain.setValueAtTime(1, t); now.g.gain.setValueAtTime(0, t); now.g.gain.linearRampToValueAtTime(WET, t + 0.25); old.i.gain.setTargetAtTime(0, t, 0.05); old.g.gain.setTargetAtTime(0, t + 0.1, 0.35);
  }
  setVolume(v) { this.volume = clamp(v, 0, 1); this.master.gain.setTargetAtTime(this.volume ** 1.6, this.ctx.currentTime, 0.03); }

  /** World position of `at` (node, Vector3, [x, y, z] or nothing = the listener). */
  locate(at, out) { if (!at) return out.copy(this.ear); if (at.isObject3D) return at.getWorldPosition(out); if (Array.isArray(at)) return out.fromArray(at); return Number.isFinite(at.x) ? out.set(at.x, at.y, at.z) : out.copy(this.ear); }
  /** Amplitude at the ear of a source with amplitude 1 at one metre. */
  heard(r) { return r.direct / Math.max(REF, r.pos.distanceTo(this.ear)) + r.send * 0.5; }
  routeTo(at, r) { this.locate(at, this._v); return this.space.route(this._v, this.space.zoneAt(this._v), this.ear, r); }

  /** Plays a buffer once. gain = amplitude at one metre. */
  playOnce(entry, { at, gain, rate = 1, delay = 0, cut = 0, send = 1, offset = 0, onended = null }) {
    const r = this.routeTo(at, this.route), a = gain * this.heard(r) * 10 ** (entry.laf / 20), t = this.ctx.currentTime; if (a < HEARD * 0.6) return null; if (cut) r.cut = Math.min(r.cut, cut); r.send *= send;
    if (this.once.size >= MAX_ONCE) { let low = null; for (const v of this.once) if (!low || v.loud < low.loud) low = v; if (low.loud > a) { this.dropped++; return null; } low.stop(0.02); }
    const p = new Path(this, r.pos.distanceTo(this.ear) < HRTF_NEAR), s = this.ctx.createBufferSource(); s.buffer = entry.buffer; s.playbackRate.value = rate; s.connect(p.lp); p.place(r, gain, t); s.start(t + delay, offset);
    const v = { loud: a, path: p, source: s, done: false, stop: (fade = 0.05) => { if (v.done) return; const n = this.ctx.currentTime; p.level.gain.cancelScheduledValues(n); p.level.gain.setTargetAtTime(0, n, fade / 3); try { s.stop(n + fade * 2); } catch { /* not started */ } this.once.delete(v); } };
    s.onended = () => { v.done = true; this.once.delete(v); s.disconnect(); p.close(); onended?.(); }; this.once.add(v); return v;
  }

  /** Gives any source node (behind an envelope gain) a place in the house. */
  attach(source, envelope, { at, gain, cut = 0 }) {
    const r = this.routeTo(at, this.route), t = this.ctx.currentTime, p = new Path(this, r.pos.distanceTo(this.ear) < HRTF_NEAR); if (cut) r.cut = Math.min(r.cut, cut); const direct = r.direct; source.connect(envelope); envelope.connect(p.lp); p.place(r, gain, t);
    source.onended = () => { source.disconnect(); envelope.disconnect(); p.close(); }; return { setGain: (g) => p.level.gain.setTargetAtTime((g * direct) / REF, this.ctx.currentTime, 0.02) };
  }

  update(dt) {
    const t = this.ctx.currentTime; let n = 0;
    for (const l of this.loops) { l.think(dt, t); if (l.path) n++; }
    if (n > MAX_LOOPS) { let low = null; for (const l of this.loops) if (l.path && (!low || l.loud < low.loud)) low = l; low?.sleep(0.2); if (low) low.wait = 1; }
  }
}
const WET = 0.8;                                           // the listener already sits in a real room: 2 dB less than physics

/** A loop as behaviours see it: numbers that can be written every frame. */
export class LoopVoice {
  constructor(mix, bank, spec, { key, job, at, gain = 1, rate = 1, fade = 0.04, db, cut = 0, variants = 1 }) {
    this.mix = mix; this.bank = bank; this.spec = spec; this.key = key; this.job = job; this.at = at; this._gain = gain; this._rate = rate; this.fade = fade; this.db = db; this.lowpass = cut; this.path = null; this.source = null; this.stopped = false; this.loud = 0; this.tick = 0; this.wait = 0; this.r = { pos: new mix.V3(), direct: 1, send: 0, cut: 20000 }; this.last = -1; this.variants = variants; mix.loops.add(this);
  }
  get gain() { return this._gain; } set gain(v) { this._gain = Number.isFinite(v) ? Math.max(0, v) : 0; }
  get rate() { return this._rate; } set rate(v) { this._rate = Number.isFinite(v) ? clamp(v, 0.1, 6) : 1; }
  get playing() { return !this.stopped; }
  setLevel(db) { this.db = db; }
  /** Amplitude at one metre right now. */
  amount(laf) { return this._gain <= 0 ? 0 : levelGain(this.db + clamp(20 * Math.log10(this._gain / this.spec.at), -50, 9), laf); }
  think(dt, t) {
    if (this.stopped) return; this.wait -= dt; if (this.wait > 0) return; if (this._gain <= 0 && !this.path) return;
    this.tick = (this.tick + 1) % 6; if (this.tick === 0 || (this.path && (this.tick === 3 || this._gain !== this.last)) || this.last <= 0) this.mix.routeTo(this.at, this.r); this.last = this._gain; if (this.lowpass) this.r.cut = Math.min(this.r.cut, this.lowpass);
    const b = this.bank.get(this.key, this.job, 0.5 - Math.min(0.4, this._gain * 0.2)); if (!b) return; const g = this.amount(b.laf), a = (this.loud = g * this.mix.heard(this.r) * 10 ** (b.laf / 20));
    if (!this.path) { if (a < HEARD) return; this.wake(b, g, t); return; } if (a < GONE) { this.sleep(0.15); return; }
    this.path.place(this.r, g, t); if (Math.abs(this._rate - this.shown) > 0.002) { this.shown = this._rate; this.source.playbackRate.setTargetAtTime(this._rate, t, 0.04); }
  }
  wake(b, g, t) {
    const p = (this.path = new Path(this.mix, this.r.pos.distanceTo(this.mix.ear) < HRTF_NEAR)), s = (this.source = this.mix.ctx.createBufferSource()), f = (this.open = this.mix.ctx.createGain()); s.buffer = b.buffer; s.loop = true; s.playbackRate.value = this.shown = this._rate; f.gain.setValueAtTime(0, t); f.gain.linearRampToValueAtTime(1, t + this.fade); s.connect(f); f.connect(p.lp); p.place(this.r, g, t); s.start(t, Math.random() * b.buffer.duration);
  }
  sleep(fade = 0.12) {
    const { path: p, source: s, open: f } = this; if (!p) return; this.path = this.source = this.open = null; const t = this.mix.ctx.currentTime; f.gain.cancelScheduledValues(t); f.gain.setTargetAtTime(0, t, fade / 3); s.onended = () => { s.disconnect(); f.disconnect(); p.close(); }; s.stop(t + fade * 2);
  }
  stop(fade = 0.12) { if (this.stopped) return; this.stopped = true; this.mix.loops.delete(this); this.sleep(typeof fade === 'number' ? fade : 0.12); }
}
