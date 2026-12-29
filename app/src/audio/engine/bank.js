// All sound buffers. `get(key)` answers at once with a buffer or null; a missing one is put in front of the queue. Recordings win over
// synthesis when samples.json knows the key. Keys: once/<name>/<n>, loop/<name>, step/<floor>/<n>, impact/<mat>/<s>/<t>/<n>, room/<id>, piano/...
import { loopify, lafMax, laEq } from '../dsp/core.js';
import { render } from '../dsp/render.js';

const IN_FLIGHT = 2, DECODES = 3, URGENT = 1, AGAIN = 400;       // URGENT: what is asked for with more than this waits while rooms are on their way (busy), and looks again after AGAIN ms

export class Bank {
  /** samples: {key: {f: file, laf, xf}}; urls: {'./samples/<file>': address}; worker: () => Worker or null */
  constructor(ctx, { samples = {}, urls = {}, worker = null, report = () => {}, busy = null } = {}) {
    this.waits = busy; this.timer = 0;
    this.ctx = ctx; this.samples = samples; this.urls = urls; this.report = report; this.store = new Map(); this.queue = []; this.jobs = new Map(); this.busy = 0; this.decoding = 0; this.next = 1; this.bytes = 0; this.made = 0; this.ms = 0;
    try { this.worker = worker?.() ?? null; } catch (e) { report('audio worker', e); this.worker = null; }
    if (this.worker) { this.worker.onmessage = ({ data }) => this.arrived(data); this.worker.onerror = (e) => { report('audio worker', e.message ?? e); this.worker = null; this.busy = 0; for (const [, x] of this.jobs) this.queue.unshift(x); this.jobs.clear(); this.pump(); }; }
  }
  has(key) { return !!this.store.get(key)?.buffer; }
  /** The buffer entry {buffer, laf} or null. job says how to make it, pr how soon (0 first). */
  get(key, job, pr = -1) {
    const x = this.store.get(key); if (x?.buffer) return x; if (x) { if (pr < x.pr) { x.pr = pr; this.sorted = false; this.pump(); } return null; }
    this.order(key, job, pr); return null;
  }
  order(key, job, pr = 1) { if (this.store.has(key)) return this.store.get(key); const x = { key, job, pr, n: this.next++, buffer: null, laf: 0, wait: null }; this.store.set(key, x); this.queue.push(x); this.sorted = false; this.pump(); return x; }
  /** Calls fn(entry) when the buffer is there, now or later. */
  when(key, job, fn, pr = -1) { const b = this.get(key, job, pr); if (b) { fn(b); return; } (this.store.get(key).wait ??= []).push(fn); }
  drop(key) { const x = this.store.get(key); if (x?.buffer) { this.bytes -= x.buffer.length * 4 * x.buffer.numberOfChannels; this.store.delete(key); } }

  pump() {
    if (!this.queue.length) return; if (!this.sorted) { this.queue.sort((a, b) => b.pr - a.pr || b.n - a.n); this.sorted = true; }
    while (this.queue.length) {
      const x = this.queue[this.queue.length - 1]; if (x.pr > URGENT && this.waits?.()) { this.timer ||= setTimeout(() => { this.timer = 0; this.pump(); }, AGAIN); return; }
      const s = this.samples[x.key], url = s && !x.failed ? this.urls['./samples/' + s.f] : null;
      if (url) { if (this.decoding >= DECODES) return; this.queue.pop(); this.decoding++; this.fetch(x, s, url); continue; }
      if (this.busy >= (this.worker ? IN_FLIGHT : 1)) return; this.queue.pop(); this.busy++; const id = this.next++; this.jobs.set(id, x); x.t = performance.now();
      if (this.worker) this.worker.postMessage({ id, job: x.job });
      else setTimeout(() => { let r; try { r = { id, ...render(x.job) }; } catch (e) { r = { id, error: String(e?.message ?? e) }; } this.arrived(r); }, 0);
    }
  }
  arrived({ id, ch, sr, laf, error }) {
    const x = this.jobs.get(id); if (!x) return; this.jobs.delete(id); this.busy--; this.made++; this.ms += performance.now() - x.t;
    if (error) this.report('audio ' + x.key, new Error(error)); else { const b = this.ctx.createBuffer(ch.length, ch[0].length, sr); ch.forEach((c, i) => b.copyToChannel(c, i)); this.fill(x, b, laf); }
    this.pump();
  }
  async fetch(x, s, url) {
    try {
      const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status); let b = await this.ctx.decodeAudioData(await r.arrayBuffer());
      if (s.xf) { const y = loopify(b.getChannelData(0), s.xf), c = this.ctx.createBuffer(1, y.length, b.sampleRate); c.copyToChannel(y, 0); b = c; }
      this.fill(x, b, s.laf ?? (s.xf ? laEq : lafMax)(b.getChannelData(0), b.sampleRate));
      this.missed = 0;
    } catch (e) {                                               // synthesis takes over; a browser that cannot read the files at all says so once
      if ((this.missed = (this.missed ?? 0) + 1) === 1) this.report('audio file ' + s.f, e); if (this.missed >= 4) this.urls = {}; x.failed = true; this.queue.push(x); this.sorted = false;
    }
    this.decoding--; this.pump();
  }
  fill(x, buffer, laf) { x.buffer = buffer; x.laf = laf; x.job = null; this.bytes += buffer.length * 4 * buffer.numberOfChannels; const w = x.wait; x.wait = null; if (w) for (const f of w) { try { f(x); } catch (e) { this.report('audio ' + x.key, e); } } }
}
