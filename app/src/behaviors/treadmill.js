// Treadmill, {"behavior":"treadmill","belt":[half width, y front, y back, height]} (Blender frame of the asset, the belt runs to +Y).
// Start, then faster and slower in half miles per hour, incline 0 to 8 percent, stop, red safety key. The belt takes along who stands on it and whatever lies on it. Somebody who walks against it stays
// where one runs, half a meter behind the console, at any speed: the steps are the person's own, the belt only takes the way back. Nobody on it for half a minute: it stops by itself.
import * as THREE from 'three';
import { Voice } from './life_common.js';

const MPH = 0.44704, MAX = 10, STEP = 0.5, FIRST = 1.5, UP = 0.45, DOWN = 0.75, HARD = 2.6;                     // m/s2: comes up gently, slows down faster, the key stops it at once
const SPOT = 0.10, GRIP = 5.2, ALONE = 30, W = 708, H = 240;                                                       // where one runs (y = -0.10), the most a thing is pulled along with (m/s2)
const _a = new THREE.Vector3(), _m = new THREE.Matrix4(), clamp = (x, a, b) => (x < a ? a : x > b ? b : x), two = (n) => String(n).padStart(2, '0');

export default {
  name: 'treadmill',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; const b = hs.belt ?? [0.25, -0.5, 0.8, 0.15]; this.hw = b[0]; this.front = -b[1]; this.back = -b[2]; this.top = b[3]; this.off = []; this.p = {}; this.v = 0; this.goal = 0; this.count = 0; this.level = 0; this.time = this.way = this.kcal = 0; this.alone = 0; this.on = false; this.hard = false; this.n = 0; this.pic = null; this.glow = 0; this.shown = ''; this.tick = 0; this.known = false; this.fwd = new THREE.Vector3(); this.mid = new THREE.Vector3(); this.half = { x: 0, y: 0.03, z: 0 };
    node.traverse((n) => { const q = sys.hs(n)?.part; if (q) this.p[q] ??= n; }); this.voice = new Voice(sys, 'treadmill', this.p.deck ?? node); this.turns = sys.hs(this.p.belt)?.turns ?? 3; this.uv = null; this.shift = 0;
  },
  dispose() { this.voice.stop(); this.pic?.stop?.(); this.pic = null; for (const f of this.off) f(); this.off.length = 0; },

  // ---------------------------------------------------------------- keys
  wire() {
    const J = (q) => (this.p[q] ? this.sys.joints?.of?.(this.p[q]) ?? null : null); if (!J('start')) return; this.known = true; this.deck = J('deck'); this.deck?.lock('spindle');
    const press = { start: () => this.start(), stop: () => this.halt(false), key: () => this.halt(true), up: () => this.faster(STEP), down: () => this.faster(-STEP), inc_up: () => this.tilt(1), inc_down: () => this.tilt(-1) }; for (const [q, f] of Object.entries(press)) { const j = J(q); if (j) this.off.push(j.on('press', () => { this.wake(); f(); })); }
  },
  beep(name = 'beep', gain = 0.22, rate = 1) { this.sys.audio?.play?.(name, { at: this.p.screen ?? this.node, gain, rate }); },
  wake() { this.on = true; this.idle = 0; },
  start() { if (this.goal || this.count > 0) return; this.count = 3; this.hard = false; if (this.v === 0) { this.time = this.way = this.kcal = 0; } this.beep(); },
  halt(hard) { this.hard = hard; this.count = 0; if (this.goal || this.v) this.beep('beep', 0.26, 0.8); this.goal = 0; },
  faster(d) { if (!this.goal) { if (d > 0) this.start(); return; } const to = clamp(Math.round((this.goal + d) / STEP) * STEP, STEP, MAX); this.beep('beep', 0.16, to === this.goal ? 0.7 : 1.1); this.goal = to; },
  tilt(d) { const to = clamp(this.level + d, 0, 8); this.beep('beep', 0.16, to === this.level ? 0.7 : 1.1); if (to === this.level || !this.deck) return; this.level = to; this.deck.unlock(); this.lifting = true; this.deck.target((Math.atan(to / 100) * 180) / Math.PI, { speed: 0.45, force: 4000 }); },

  // ---------------------------------------------------------------- on the belt
  /** Feet on the running surface, in the frame of the treadmill: true when `p` is there. Leaves the local point in _a. */
  over(p, margin = 0.04) { _a.copy(p).applyMatrix4(_m); const lift = Math.max(0, this.deck ? Math.sin((this.deck.value * Math.PI) / 180) * (_a.z - this.back) : 0), y = _a.y - this.top - lift; return Math.abs(_a.x) < this.hw + margin && _a.z < this.front + 0.05 && _a.z > this.back - 0.02 && y > -0.05 && y < 0.12; },
  fixed(h) {
    if (this.v <= 0) return; const { sys, node, fwd } = this, pl = sys.player; if (!(this.tick++ % 60)) { node.updateWorldMatrix(true, false); fwd.set(0, 0, 1).transformDirection(node.matrixWorld); } _m.copy(node.matrixWorld).invert();
    if (pl?.position && pl.grounded !== false && !pl.seats?.active && this.over(pl.position)) {
      const own = pl.velocity ? pl.velocity.x * fwd.x + pl.velocity.z * fwd.z : 0, net = own > 0.35 ? clamp((SPOT - _a.z) * 2.2, -0.6, 0.6) : own - this.v; pl.position.addScaledVector(fwd, (net - own) * h); this.alone = 0; this.runs = own > 0.35;
    } else this.runs = false;
    if (this.tick % 2 || !sys.physics?.near) return; const L = (this.front - this.back) / 2, c = (this.front + this.back) / 2; this.mid.set(0, this.top + 0.03, c).applyMatrix4(node.matrixWorld); this.half.x = Math.abs(fwd.z) * this.hw + Math.abs(fwd.x) * L; this.half.z = Math.abs(fwd.x) * this.hw + Math.abs(fwd.z) * L;
    for (const r of sys.physics.near(this.mid, this.half)) { if (r.kind !== 'prop' || r.held || !r.body?.isDynamic?.()) continue; const v = r.body.linvel(), along = -(v.x * fwd.x + v.z * fwd.z), dv = clamp(this.v - along, -GRIP * 2 * h, GRIP * 2 * h); if (Math.abs(dv) < 1e-4) continue; r.body.setLinvel({ x: v.x - fwd.x * dv, y: v.y, z: v.z - fwd.z * dv }, true); }
  },
  /** The belt is a closed loop whose picture repeats: its own copy of the coordinates runs along. */
  roll(d) {
    if (this.uv === null) {
      let mesh = null; this.p.belt?.traverse?.((n) => { if (!mesh && n.isMesh) mesh = n; }); const P = mesh?.geometry?.attributes?.position, a = mesh?.geometry?.attributes?.uv; if (!a || !P) { this.uv = false; return; }
      const g = mesh.geometry.clone(), u = new THREE.BufferAttribute(new Float32Array(a.count * 2), 2); for (let i = 0; i < a.count; i++) u.setXY(i, a.getX(i), a.getY(i)); u.setUsage(THREE.DynamicDrawUsage); g.setAttribute('uv', u); mesh.geometry = g; this.v0 = Float32Array.from({ length: a.count }, (_, i) => a.getY(i));
      // two points on the running side tell how much v one metre is and in which sense it grows
      mesh.updateWorldMatrix(true, false); this.node.updateWorldMatrix(true, false); const M = _m.copy(this.node.matrixWorld).invert().multiply(mesh.matrixWorld); let top = -Infinity; const z = [], y = []; for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(M); y.push(_a.y); z.push(_a.z); top = Math.max(top, _a.y); } let A = -1, B = -1; for (let i = 0; i < P.count; i++) if (y[i] > top - 0.002) { if (A < 0 || z[i] < z[A]) A = i; if (B < 0 || z[i] > z[B]) B = i; }
      let lo = Infinity, hi = -Infinity; for (const v of this.v0) { lo = Math.min(lo, v); hi = Math.max(hi, v); } this.per = (this.v0[A] - this.v0[B]) / (z[B] - z[A] || 1); this.one = (hi - lo) / this.turns || 1; this.uv = u;
    }
    if (!this.uv) return; this.shift = (this.shift + d * this.per) % this.one; const A = this.uv.array; for (let i = 0; i < this.v0.length; i++) A[i * 2 + 1] = this.v0[i] - this.shift; this.uv.needsUpdate = true;
  },
  update(dt) {
    if (!this.known) { this.wire(); return; } if (!this.on && !this.v) return; const was = Math.ceil(this.count);
    if (this.count > 0) { this.count -= dt; if (this.count <= 0) { this.goal = FIRST; this.beep('beep_ok', 0.24); } else if (Math.ceil(this.count) !== was) this.beep(); }
    const want = this.goal * MPH; if (this.v < want) this.v = Math.min(want, this.v + UP * dt); else if (this.v > want) this.v = Math.max(want, this.v - (this.hard ? HARD : DOWN) * dt);
    if (this.lifting && this.deck && Math.abs(this.deck.value - (Math.atan(this.level / 100) * 180) / Math.PI) < 0.01) { this.lifting = false; this.deck.lock('spindle'); }
    if (this.v > 0) { this.roll(this.v * dt); this.time += dt; this.way += this.v * dt; if (this.runs) this.kcal += dt * (0.055 + 0.052 * this.v) * (1 + this.level * 0.05); this.alone += dt; if (this.alone > ALONE && this.goal) this.halt(false); this.idle = 0; } else if ((this.idle = (this.idle ?? 0) + dt) > 90 && !this.goal && this.count <= 0) this.on = false;
    const k = this.v / (MAX * MPH); this.voice.set(this.v > 0 ? 0.16 + 0.60 * k + (this.runs ? 0.05 : 0) : 0, 0.55 + 0.85 * k); this.display(dt);
  },

  // ---------------------------------------------------------------- display
  display(dt) {
    if (this.on && !this.pic && this.p.screen) { this.pic = this.sys.screen?.(this.p.screen, W, H, (c) => this.draw(c), { hz: 0, strength: 0.15 }) ?? null; if (this.pic) this.pic.level = 0; } if (!this.pic) return; const want = this.on ? 0.8 : 0; if (this.glow !== want) { this.glow = want > this.glow ? Math.min(want, this.glow + dt * 4) : Math.max(want, this.glow - dt * 2); this.pic.level = this.glow; }
    const s = this.count > 0 ? `c${Math.ceil(this.count)}` : `${Math.floor(this.time)} ${(this.v / MPH).toFixed(1)} ${this.level} ${this.hard}`; if (s !== this.shown) { this.shown = s; this.pic.redraw(); }
  },
  draw(c) {
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.fillStyle = '#070b0a'; c.fillRect(0, 0, W, H); const F = (s, x, y, size, col, w = 600, al = 'center') => { c.font = `${w} ${size}px "DIN Alternate", Bahnschrift, Arial, sans-serif`; c.fillStyle = col; c.textAlign = al; c.textBaseline = 'middle'; c.fillText(s, x, y); }, on = '#8fe3b4', dim = '#4d7a63';
    if (this.count > 0) { F(String(Math.ceil(this.count)), W / 2, H / 2 + 8, 190, on); return; } if (this.hard) { F('SAFETY KEY', W / 2, H * 0.42, 64, '#f0a35c'); F('press START', W / 2, H * 0.76, 34, dim); return; }
    F((this.v / MPH).toFixed(1), W / 2, 104, 140, on); F('MPH', W / 2, 204, 28, dim); const t = Math.floor(this.time); for (const [x, y, v, l] of [[120, 56, `${Math.floor(t / 60)}:${two(t % 60)}`, 'TIME'], [120, 162, (this.way / 1609.34).toFixed(2), 'MILES'], [W - 120, 56, `${this.level} %`, 'INCLINE'], [W - 120, 162, String(Math.floor(this.kcal)), 'KCAL']]) { F(v, x, y, 50, on); F(l, x, y + 40, 21, dim); }
  },
  prompt(ev) { if (ev?.held) return null; return { start: 'Start treadmill', stop: 'Stop treadmill', up: 'Faster', down: 'Slower', inc_up: 'More incline', inc_down: 'Less incline', key: 'Pull safety key', deck: '' }[ev?.part] ?? null; },
  interact(kind, ev) { if (ev?.part !== 'deck') return false; if (ev.held && ev.normal?.y > 0.7) { this.sys.grab?.putDown?.(ev.point.clone(), ev.normal.clone()); return true; } return kind === 'use'; },                          // the running surface is a part that moves, but nobody lifts it by hand
};
