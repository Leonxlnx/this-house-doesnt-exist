// Metronome (blender/assets/study/metronome.py): a click starts and stops the pendulum, a click on the weight takes the next tempo, the height of the weight shows it.
// It ticks twice in a full swing, on time also when nobody looks; the clockwork runs down after some minutes and dies away.
const TEMPI = [60, 72, 88, 100, 120, 144], FIRST = 2;                          // beats per minute
const SWING = (20 * Math.PI) / 180, SPRING = 420, FADE = 6;                    // widest angle; seconds the spring lasts and the last weak swings
const show = (n) => { if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } };

export default {
  name: 'metronome',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.pendulum = this.weight = null; this.lo = 0.03; this.hi = 0.136; this.on = false; this.phase = 0; this.level = 0; this.wound = 0; this.beat = 0; this.i = FIRST; this.slide = 0;
    node.traverse((n) => { const h = n === node ? null : sys.hs(n); if (h?.part === 'pendulum') this.pendulum = n; else if (h?.part === 'weight') { this.weight = n; this.lo = h.lo ?? this.lo; this.hi = h.hi ?? this.hi; } });
    if (this.pendulum) this.q0 = this.pendulum.quaternion.clone(); this.Z = new sys.THREE.Vector3(0, 0, 1); this.q = new sys.THREE.Quaternion(); this.y = this.height(TEMPI[this.i]); this.put(this.y);
  },
  get bpm() { return TEMPI[this.i]; },
  get always() { return this.on === true; },
  /** The scale: 208 at the bottom, 40 at the top, even steps of the thirteen printed marks. */
  height(bpm) { const M = [208, 184, 160, 138, 120, 104, 88, 76, 66, 58, 50, 44, 40]; let k = 0; while (k < M.length - 2 && M[k + 1] > bpm) k++; const f = (M[k] - bpm) / (M[k] - M[k + 1]); return this.lo + ((this.hi - this.lo) * (k + Math.min(1, Math.max(0, f)))) / (M.length - 1); },
  put(y) { this.y = y; if (this.weight) { this.weight.position.y = y; show(this.weight); } },
  start() { this.on = true; this.wound = SPRING; this.phase = 0; this.beat = 0; this.level = Math.max(this.level, 0.35); this.sys.audio?.play?.('metal_tick', { at: this.node, gain: 0.25 }); },
  stop() { this.on = false; },
  update(dt) {
    if (!this.pendulum) return; const to = this.height(this.bpm); if (this.y !== to) { const d = to - this.y, s = 0.35 * dt; this.put(Math.abs(d) <= s ? to : this.y + Math.sign(d) * s); }
    if (!this.on && this.level === 0) return;
    if (this.on && (this.wound -= dt) <= 0) this.on = false;
    const weak = this.on ? Math.min(1, this.wound / FADE) : 0; this.level = this.on ? this.level + (Math.max(0.3, weak) - this.level) * Math.min(1, dt * 1.6) : Math.max(0, this.level - dt * 1.1);
    this.phase += dt * (this.bpm / 60) * Math.PI; const n = Math.floor(this.phase / Math.PI + 0.32); if (n !== this.beat) { this.beat = n; if (this.level > 0.22) this.sys.audio?.play?.('metal_tick', { at: this.node, gain: 0.55 * Math.min(1, this.level + 0.2), rate: n % 2 ? 0.74 : 0.8 }); }
    if (this.phase > Math.PI * 200) { this.phase -= Math.PI * 200; this.beat -= 200; }
    this.pendulum.quaternion.copy(this.q0).multiply(this.q.setFromAxisAngle(this.Z, this.level === 0 ? 0 : SWING * this.level * Math.sin(this.phase))); show(this.pendulum); this.sys.world?.touch?.(this.pendulum);
  },
  interact(kind, ev) {
    if (kind !== 'use' || !this.pendulum || (ev?.held && ev.held !== this.node)) return false;
    if (ev?.part === 'weight') { this.i = (this.i + 1) % TEMPI.length; this.sys.audio?.play?.('knob_click', { at: this.node, gain: 0.3 }); return true; }
    if (this.on) this.stop(); else this.start(); return true;
  },
  prompt(ev) { if (ev?.held) return null; if (ev?.part === 'weight') return `Change the tempo, now ${this.bpm}`; return this.on ? 'Stop the metronome' : 'Start the metronome'; },
};
