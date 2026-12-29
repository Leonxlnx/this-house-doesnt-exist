// GPU time per pass with EXT_disjoint_timer_query_webgl2. One query is active at a time: mark() ends the
// running one and starts the next. Off by default; dynamic resolution samples a whole frame now and then.

export class GpuTimer {
  constructor(renderer) {
    this.gl = renderer.getContext();
    this.ext = this.gl.getExtension('EXT_disjoint_timer_query_webgl2');
    this.available = !!this.ext;
    this.profile = false;       // per pass, every frame
    this.ms = {};               // GPU ms, smoothed, by pass name
    this.cpu = {};              // CPU ms of the same passes, only while profile is on
    this.low = {};              // lowest GPU ms seen per pass: the cost without other programs on the card
    this.hist = {};             // the last 90 GPU ms per pass while profile is on: a median says more than an average on a shared card
    this.last = 0; this.name = '';
    this.pending = [];
    this.free = [];
    this.running = null;
    this.frameMode = '';        // '' | 'pass' | 'frame'
    this.frameMs = 0;           // last whole-frame value
    this.onFrame = null;
  }

  beginFrame(sample) {
    this.poll();
    if (this.profile) { this.last = performance.now(); this.name = 'setup'; }
    this.frameMode = '';
    if (!this.available || (!this.profile && !sample) || this.pending.length > 40) return;
    // another module may be measuring: only one TIME_ELAPSED query can be active
    if (this.gl.getQuery(this.ext.TIME_ELAPSED_EXT, this.gl.CURRENT_QUERY) !== null) return;
    this.frameMode = this.profile ? 'pass' : 'frame';
    this.start(this.profile ? 'setup' : 'frame');
  }

  start(name) {
    const q = this.free.pop() || this.gl.createQuery();
    this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, q);
    this.running = { q, name };
  }

  stop() {
    if (!this.running) return;
    this.gl.endQuery(this.ext.TIME_ELAPSED_EXT);
    this.pending.push(this.running);
    this.running = null;
  }

  lap(next) {
    const now = performance.now(), k = this.name;
    this.cpu[k] = this.cpu[k] === undefined ? now - this.last : this.cpu[k] * 0.9 + (now - this.last) * 0.1;
    this.last = now; this.name = next;
  }

  mark(name) {
    if (this.profile) this.lap(name);
    if (this.frameMode !== 'pass') return;
    this.stop();
    this.start(name);
  }

  endFrame() { if (this.profile) this.lap(''); if (this.frameMode) { this.stop(); if (this.frameMode === 'pass') this.pending[this.pending.length - 1].last = true; this.frameMode = ''; } }

  poll() {
    if (!this.pending.length) return;
    const gl = this.gl, disjoint = gl.getParameter(this.ext.GPU_DISJOINT_EXT);
    while (this.pending.length) {
      const p = this.pending[0];
      if (!gl.getQueryParameter(p.q, gl.QUERY_RESULT_AVAILABLE)) break;
      const ms = gl.getQueryParameter(p.q, gl.QUERY_RESULT) / 1e6;
      this.pending.shift();
      this.free.push(p.q);
      if (disjoint) continue;
      if (p.name === 'frame') { this.frameMs = ms; if (this.onFrame) this.onFrame(ms); continue; }
      this.sum = (this.sum || 0) + ms;
      this.ms[p.name] = this.ms[p.name] === undefined ? ms : this.ms[p.name] * 0.9 + ms * 0.1;
      this.low[p.name] = Math.min(this.low[p.name] ?? Infinity, ms);
      { const h = (this.hist[p.name] ??= []); h.push(ms); if (h.length > 90) h.shift(); }
      if (p.last) { this.frameMs = this.sum; const h = (this.hist.whole ??= []); h.push(this.sum); if (h.length > 90) h.shift(); this.sum = 0; }
    }
  }
}
