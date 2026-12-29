// How driving feels, apart from the tyres (physics/vehicle.js): the driver's head, holding the lane, the line into the garage, what stands between the car and the view from behind. Plain numbers, no three.js,
// so app/test/car.test.mjs can ask all of it. Axes as in vehicle.js: x, z on the ground, the car looks along its +z, its left side is +x.
import { centreAt, metresAt } from '../world/town_ground.js';

const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), turn = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a)), BASE = 2.82, WIDE = 1.9;          // metres between the axles; so far beside its place the garage still helps (the driveway runs 1.35 m beside the line on which the car stands)
export const HEAD = { side: 0.0062, mostSide: 0.026, ahead: 0.0058, mostAhead: 0.034, nod: 0.0032, tilt: 0.0026, w: 5.2 };      // m and rad per m/s2 of the car, the most of it, 1/s of the neck

/** The head on its neck: a spring that never swings over. In a curve it is carried a little outwards, on the brake a little ahead, always late and slowly. */
export class Head {
  constructor() { this.now = [0, 0, 0, 0]; this.fast = [0, 0, 0, 0]; }
  get x() { return this.now[0]; } get z() { return this.now[1]; } get nod() { return this.now[2]; } get tilt() { return this.now[3]; }
  rest() { this.now.fill(0); this.fast.fill(0); }
  /** aside, ahead: what the seat does to him, m/s2 (+ = to the left, + = faster). */
  step(dt, aside, ahead, k = 1) {
    const h = HEAD, goal = [clamp(-aside * h.side, -h.mostSide, h.mostSide) * k, clamp(-ahead * h.ahead, -0.6 * h.mostAhead, h.mostAhead) * k, clamp(ahead * h.nod, -0.020, 0.010) * k, clamp(aside * h.tilt, -0.012, 0.012) * k], e = Math.exp(-h.w * dt);
    for (let i = 0; i < 4; i++) { const d = this.now[i] - goal[i], t = (this.fast[i] + h.w * d) * dt; this.fast[i] = (this.fast[i] - h.w * t) * e; this.now[i] = goal[i] + (d + t) * e; }
  }
}

/** Angle of the front wheels that brings the car onto a point ahead of it. */
const towards = (v, x, z) => { const dx = x - v.x, dz = z - v.z, l = Math.hypot(dx, dz); return l < 0.5 ? 0 : Math.atan((2 * BASE * Math.sin(turn(v.yaw, Math.atan2(dx, dz)))) / l); };

/** Hands off the keys: the car stays where he left it beside the middle of the road, also in a bend. It never pulls him into a lane (somebody may have parked there), and any key ends it at once. */
export class Lane {
  constructor() { this.k = 0; this.off = null; this.wait = 0; this.p = {}; this.angle = 0; }
  drop(wait = 0.25) { this.k = 0; this.off = null; this.wait = wait; return (this.angle = 0); }
  step(dt, v, hands) {
    if (hands || v.u < 4) return this.drop(); if ((this.wait -= dt) > 0) return 0; const m = metresAt(v.x, -v.z); if (m === null) return this.drop(1);
    const p = centreAt(m, this.p), way = v.yaw - Math.PI / 2, s = Math.abs(turn(p.heading, way)) < Math.PI / 2 ? 1 : -1, off = -(v.x - p.x) * Math.sin(p.heading) + (-v.z - p.y) * Math.cos(p.heading), err = turn(p.heading + (s < 0 ? Math.PI : 0), way);
    if (Math.abs(off) > 3.5 || Math.abs(err) > (this.off === null ? 0.12 : 0.30)) return this.drop(0.1); this.off ??= clamp(off, -3.0, 3.0);
    const q = centreAt(m + s * (5 + 0.75 * v.u), this.p, this.off); this.k += (1 - this.k) * (1 - Math.exp(-dt * 2.5)); return (this.angle = clamp(towards(v, q.x, -q.y), -0.13, 0.13) * this.k);
  }
}

/** Into the garage: slowly, along the line on which the car stood when the page began, and it stops there by itself. spot: {x, z, yaw}. */
export class Parking {
  constructor(spot) { this.spot = spot; this.state = ''; this.left = 9; this.done = false; }
  /** Returns {most, back, help, brake}; most, back: m/s, help: angle of the front wheels or 0, brake: 0..1, how hard it holds. */
  step(v, go, hands, fresh) {
    const o = (this.out ??= { most: null, back: null, help: 0, brake: 0 }), { spot } = this, near = Math.abs(v.x - spot.x) < 3.2 && v.z < 9 && v.z > spot.z - 2; o.most = o.back = null; o.help = 0; o.brake = 0; this.state = ''; if (!near) { this.done = false; return o; }
    const in_ = Math.cos(v.yaw) < -0.9, dx = v.x - spot.x; if (v.z < 1.5) o.back = 1.7; if (!in_) return o; this.left = v.z - spot.z; if (this.left > 1.2) this.done = false; if (go > 0 || v.u > 0.1) this.state = 'in';
    o.most = 1.3 + 3.2 * clamp((v.z - 2) / 6); if (!hands && Math.abs(dx) < WIDE && Math.abs(turn(v.yaw, Math.PI)) < 0.45 && v.u > 0.15) o.help = clamp(towards(v, spot.x, v.z - clamp((v.z + 1.5) * 0.7, 3.2, 5.5)), -0.30, 0.30);
    if (this.done) { if (fresh) this.done = false, this.past = true; } if (this.left > 0.6) this.past = false; if (go > 0 && !this.past && v.u >= 0 && Math.abs(dx) < WIDE && this.left < (v.u * v.u) / 2.4 + 0.04 && this.left > -1) { o.brake = this.left < 0.02 ? 1 : clamp((v.u * v.u) / (2 * this.left * 7.6), 0.06, 1); this.state = 'there'; }
    if (!this.past && v.still && Math.abs(this.left) < 0.3 && Math.abs(dx) < WIDE) this.done = true; if (this.done && go > 0) { o.brake = 1; this.state = 'there'; } return o;
  }
}

/** How far one sees from a point (x, y, z) along (dx, dy, dz) between solid things as vehicle.js knows them: {p: outline, y0, y1} or {x, z, r, y0, y1}. */
export function reach(list, x, y, z, dx, dy, dz, far) {
  const flat = dx * dx + dz * dz; if (flat < 1e-9) return far;
  for (const o of list) {
    let a = Infinity, b = -Infinity; if (o.m || o.gone) continue;
    if (o.p) { const p = o.p, n = p.length / 2; for (let i = 0; i < n; i++) { const k = (i + 1) % n, ex = p[k * 2] - p[i * 2], ez = p[k * 2 + 1] - p[i * 2 + 1], c = dx * ez - dz * ex; if (Math.abs(c) < 1e-9) continue; const wx = p[i * 2] - x, wz = p[i * 2 + 1] - z, t = (wx * ez - wz * ex) / c, u = (wx * dz - wz * dx) / c; if (u >= 0 && u <= 1) { a = Math.min(a, t); b = Math.max(b, t); } } }
    else { const wx = x - o.x, wz = z - o.z, h = wx * dx + wz * dz, c = wx * wx + wz * wz - o.r * o.r, d = h * h - flat * c; if (d < 0) continue; const s = Math.sqrt(d); a = (-h - s) / flat; b = (-h + s) / flat; }
    if (b <= 0 || a >= far || a > b) continue; a = Math.max(a, 0); const lo = o.y0, hi = o.y1; if (Math.abs(dy) < 1e-6) { if (y < lo || y > hi) continue; } else { const s = (lo - y) / dy, t = (hi - y) / dy; a = Math.max(a, Math.min(s, t)); b = Math.min(b, Math.max(s, t)); if (a > b) continue; } if (a < far) far = a;
  }
  return far;
}
