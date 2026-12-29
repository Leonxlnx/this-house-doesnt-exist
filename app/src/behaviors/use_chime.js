// Wind chime, by its name through use_table.js (asset small/out_garden, kind chime): five aluminium tubes in a ring, a wooden clapper on a string between them, a sail below it.
// The clapper is a small pendulum of its own: the wind on the sail and every movement of the chime (a shoulder, a hand, a fall) drive it against a tube. How hard and which one
// decides how it sounds, so a breeze gives one note now and then and a gust a whole run. Without wind and at rest it is silent and costs a distance check.
import { clamp, propOf, rng, seedOf, v3 } from './use_common.js';
import { tone } from './life_common.js';

const G = 9.81, STRING = 0.2, RING = 0.039, TOUCH = 0.031;                 // m: string down to the clapper, circle of the tubes, half a tube and half a clapper (9.5 + 21.5 mm): 8 mm of air to each tube
const SAIL = 0.109;                                                        // m/s2 for 1 m/s of wind: 0.5 * 1.2 * 1.1 * 45 cm2 of sail on 27 g of beech
const BODY = 0.013;                                                        // N for 1 m/s on the tubes: at 5 m/s it leans 2.6 degrees
const HEAR = 26, SEE = 10;                                                 // m: nobody hears it from further away, nobody sees it lean from further away
/** Bar with free ends: beta L and sigma of the first three modes, how much of each a wooden clapper wakes (dB), how long it rings (s). */
const MODES = [[4.73, 0.9825, 0, 2.6], [7.8532, 1.00078, -5, 1.1], [10.9956, 0.99997, -13, 0.4]];
const shape = ([b, s], x) => Math.abs(Math.cosh(b * x) + Math.cos(b * x) - s * (Math.sinh(b * x) + Math.sin(b * x)));
const TUBES = [0.41, 0.352, 0.386, 0.3, 0.326].map((L, i) => {
  const a = (Math.PI * 2 * i) / 5 + 0.5, f = 112.4 / (L * L), x = 0.177 / L;   // 19 mm tube with 1.4 mm of wall: 3.561 * 6.24 mm * 5055 m/s = 112.4 m2/s. The clapper meets it 17.7 cm below its upper end
  return { x: RING * Math.cos(a), z: -RING * Math.sin(a), tones: MODES.map((m) => [f * (m[0] / MODES[0][0]) ** 2, m[2] + 20 * Math.log10(shape(m, x) / shape(MODES[0], x) + 1e-4), m[3] * Math.sqrt(668 / f)]).filter((t) => t[1] > -26) };
});
const _p = v3(), _w = v3(), _v = v3(), _q = { x: 0, y: 0, z: 0, w: 1 };

export default {
  name: 'use_chime',
  setup(node, hs, sys) {
    this.sys = sys; this.r = rng(seedOf(node) + 11); this.x = this.z = this.vx = this.vz = 0; this.n1 = this.n2 = this.n3 = 0; this.vel = v3(); this.fresh = true; this.at = v3(); this.since = TUBES.map(() => 9); this.ringing = TUBES.map(() => null); this.air = 0; this.count = 0;
  },
  dispose() { for (const l of this.ringing) for (const t of l ?? []) t?.stop?.(0.1); },
  still() { this.x = this.z = this.vx = this.vz = 0; this.fresh = true; this.air = 0; },
  /** The clapper meets tube i with u metres a second. Slower than 4.5 cm/s it only leans on it and pushes it along. */
  strike(i, u) {
    if (u < 0.045 || this.since[i] < 0.12) return; this.since[i] = 0; this.count++; for (const t of this.ringing[i] ?? []) t?.stop?.(0.06);          // the wood stops the old note and starts a new one
    const db = clamp(58 + 20 * Math.log10(u / 0.15), 36, 70), hard = clamp((db - 50) / 20, 0, 1);
    this.ringing[i] = TUBES[i].tones.map(([freq, less, long], k) => tone(this.sys, { at: this.at, freq, db: db + less - (k ? 5 * (1 - hard) : 0), gain: 0.5, attack: k ? 0.001 : 0.002, hold: 0.01, decay: long }));
  },
  update(dt) {
    const { sys } = this, r = propOf(sys, this.node), b = r?.body; if (!b || dt <= 0) return; _p.copy(r.p1); const far = sys.camera ? _p.distanceTo(sys.camera.position) : 0; if (far > HEAR) { this.still(); return; }
    this.at.copy(_p); const t = Math.min(dt, 0.1), l = b.linvel(), q = r.q1; _q.x = -q.x; _q.y = -q.y; _q.z = -q.z; _q.w = q.w;
    // what the clapper feels: its weight, less the acceleration of the chime, seen from the chime
    _v.set(l.x, l.y, l.z); if (this.fresh) { this.vel.copy(_v); this.fresh = false; } _w.copy(this.vel).sub(_v).divideScalar(t).clampLength(0, 60); this.vel.copy(_v); _w.y -= G; _w.applyQuaternion(_q); const ax = _w.x, az = _w.z;
    _w.set(0, 0, 0); if (!r.held) sys.fx?.windAt?.(_p, _w); const w = Math.hypot(_w.x, _w.z); this.air = w; if (w > 0.05) _w.divideScalar(w).applyQuaternion(_q);
    if (w < 0.5 && Math.abs(ax) + Math.abs(az) < 0.02 && this.vx ** 2 + this.vz ** 2 + 49 * (this.x ** 2 + this.z ** 2) < 1e-6) { this.x = this.z = this.vx = this.vz = 0; for (let i = 0; i < 5; i++) this.since[i] += t; return; }
    const steps = Math.ceil(t * 120), h = t / steps, k = Math.sqrt((2 * h) / 0.22), slow = Math.sqrt((2 * h) / 1.6);
    for (let s = 0; s < steps; s++) {
      // air 24 cm from a wall is never even: it is slower, turns round and back within seconds, and the sail flutters
      this.n1 += -this.n1 * (h / 0.22) + k * (this.r() * 2 - 1) * 1.7; this.n2 += -this.n2 * (h / 0.22) + k * (this.r() * 2 - 1) * 1.7;
      this.n3 += -this.n3 * (h / 1.6) + slow * (this.r() * 2 - 1) * 1.7; const a = 1.3 * this.n3 + 0.25 * this.n2, f = SAIL * (0.75 * w * Math.max(0, 1 + 0.3 * this.n1)) ** 2, push = f * Math.cos(a), side = f * Math.sin(a);
      this.vx += h * (ax + push * _w.x - side * _w.z - (G / STRING) * this.x - 0.9 * this.vx); this.vz += h * (az + push * _w.z + side * _w.x - (G / STRING) * this.z - 0.9 * this.vz); this.x += h * this.vx; this.z += h * this.vz;
      for (let i = 0; i < 5; i++) {
        this.since[i] += h; const T = TUBES[i], dx = this.x - T.x, dz = this.z - T.z, d = Math.hypot(dx, dz) || 1e-6; if (d >= TOUCH) continue; const nx = dx / d, nz = dz / d, u = -(this.vx * nx + this.vz * nz);
        this.x = T.x + nx * TOUCH; this.z = T.z + nz * TOUCH; if (u > 0) { this.strike(i, u); this.vx += 1.45 * u * nx; this.vz += 1.45 * u * nz; }
      }
    }
    // in a gust the whole thing leans and swings a little on its ring, only while somebody can see it
    if (w > 2.2 && far < SEE && !r.held && r.home?.p && r.home.p.distanceToSquared(_p) < 0.04 && b.isDynamic?.()) { const F = BODY * (w * (1 + 0.3 * this.n1)) ** 2 * t; _w.set(_w.x, 0, _w.z).applyQuaternion(q); b.applyImpulse({ x: _w.x * F, y: 0, z: _w.z * F }, true); }
  },
};
