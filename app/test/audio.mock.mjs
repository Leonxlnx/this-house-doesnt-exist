// A stand-in for WebAudio: enough nodes and parameters to run the audio engine in Node, and to ask afterwards what it did.
class Param { constructor(v = 0) { this.value = v; this.log = 0; } setTargetAtTime(v) { if (!Number.isFinite(v)) throw new TypeError('param target ' + v); this.value = v; this.log++; return this; } setValueAtTime(v) { return this.setTargetAtTime(v); } linearRampToValueAtTime(v) { return this.setTargetAtTime(v); } exponentialRampToValueAtTime(v) { return this.setTargetAtTime(v); } cancelScheduledValues() { return this; } }
class Node_ {
  constructor(ctx, kind, params = {}) { this.context = ctx; this.kind = kind; this.outs = new Set(); for (const k in params) this[k] = new Param(params[k]); ctx.nodes.add(this); }
  connect(n) { if (!n) throw new TypeError('connect to nothing'); this.outs.add(n); return n; } disconnect() { this.outs.clear(); this.context.nodes.delete(this); }
}
class Source extends Node_ { start(t = 0, offset = 0) { if (this.started) throw new Error('started twice'); if (!Number.isFinite(t + offset)) throw new TypeError('start time'); this.started = true; this.t0 = t; this.off = offset; this.context.playing.add(this); this.context.total++; } stop(t = 0) { if (!this.started) throw new Error('stop before start'); this.t1 = Math.max(t, this.context.currentTime); } }
export class MockContext {
  constructor() { this.currentTime = 0; this.state = 'running'; this.nodes = new Set(); this.playing = new Set(); this.total = 0; this.sampleRate = 48000; this.destination = new Node_(this, 'destination'); const P = (v) => new Param(v); this.listener = { positionX: P(), positionY: P(), positionZ: P(), forwardX: P(), forwardY: P(), forwardZ: P(), upX: P(), upY: P(), upZ: P() }; }
  createGain() { return new Node_(this, 'gain', { gain: 1 }); } createBiquadFilter() { return new Node_(this, 'biquad', { frequency: 350, Q: 1, gain: 0 }); } createConvolver() { return new Node_(this, 'convolver'); } createWaveShaper() { return new Node_(this, 'shaper'); }
  createPanner() { return new Node_(this, 'panner', { positionX: 0, positionY: 0, positionZ: 0 }); } createStereoPanner() { return new Node_(this, 'stereo', { pan: 0 }); } createDynamicsCompressor() { return new Node_(this, 'comp', { threshold: -24, knee: 30, ratio: 12, attack: 0.003, release: 0.25 }); }
  createBufferSource() { return new Source(this, 'source', { playbackRate: 1 }); } createOscillator() { const o = new Source(this, 'osc', { frequency: 440 }); o.setPeriodicWave = (w) => { o.wave = w; }; return o; } createPeriodicWave() { return {}; }
  createBuffer(n, len, sr) { const ch = Array.from({ length: n }, () => new Float32Array(len)); return { numberOfChannels: n, length: len, sampleRate: sr, duration: len / sr, getChannelData: (i) => ch[i], copyToChannel: (x, i) => ch[i].set(x) }; }
  resume() { this.state = 'running'; return Promise.resolve(); } suspend() { this.state = 'suspended'; return Promise.resolve(); }
  /** Lets time pass and ends what is over. */
  tick(dt) { this.currentTime += dt; for (const s of [...this.playing]) { const end = s.t1 ?? (s.loop || !s.buffer ? Infinity : s.t0 + (s.buffer.duration - s.off) / s.playbackRate.value); if (this.currentTime >= end) { this.playing.delete(s); s.onended?.(); } } }
}
/** Amplitude that reaches the ear directly from a playing source (follows the gains and the inverse distance), and its reverb send. */
export function reach(source, ctx) {
  const L = ctx.listener, seen = []; let g = 1, cut = 20000, dist = 0, send = 0; for (let n = source; n; ) { if (n.gain && n.kind === 'gain') g *= n.gain.value; if (n.kind === 'biquad') cut = Math.min(cut, n.frequency.value); if (n.kind === 'panner') { dist = Math.hypot(n.positionX.value - L.positionX.value, n.positionY.value - L.positionY.value, n.positionZ.value - L.positionZ.value); g *= n.refDistance / Math.max(n.refDistance, dist); break; } seen.push(n); const outs = [...n.outs]; const side = outs.find((o) => o.kind === 'gain' && outs.some((x) => x.kind === 'panner')); if (side) send = g * side.gain.value; n = outs.find((o) => o.kind === 'panner') ?? outs[0]; } return { g, cut, dist, send };
}
/** Bank without a worker: makes buffers in the next microtask, short ones only if asked. */
export const settle = async (bank, ms = 30000) => { const t = Date.now(); while ((bank.queue.length || bank.busy) && Date.now() - t < ms) await new Promise((r) => setTimeout(r, 0)); };
