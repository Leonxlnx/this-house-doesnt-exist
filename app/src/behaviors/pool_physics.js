// Billiard physics on the bed of a pool table, without Rapier: used by pool.js. No default export: this file is not a behaviour.
//
// Frame of the table: x along the length, y across (to the left when one looks along +x), z up. Origin: middle of the cloth. Metres, seconds, kilograms, radians.
// Between two hits every ball moves on its exact path: a sliding ball on a parabola (friction of the cloth is constant and points against the slip of its lowest point),
// a rolling ball on a straight line, the spin about the vertical axis dies down by itself. Hits are found on the way (quadratic equation for two balls, distance to a line for the
// cushions), in the order in which they happen, so a tight rack breaks the same way at any frame rate.
//
// What the numbers mean and where they come from (usual values from billiard physics, measured by many people on good cloth):
//   slide 0.20, roll 0.010   friction of worsted cloth; a ball at 1 m/s rolls 5 m
//   spin 10 rad/s2           how fast side spin dies
//   ball to ball             restitution 0.95, friction 0.01 + 0.108 exp(-1.088 v): thin cuts and slow shots throw the object ball
//   cushion                  the nose is 63.5 % of the ball high, so it presses the ball down; rebound 0.92 at walking pace, less when hit hard; friction 0.2 turns side spin into an angle
export const G = 9.81;
/** Eight foot table, 88 x 44 inches between the noses. The asset hands over its own numbers in hs.pool. */
export const TABLE = { L: 2.2352, W: 1.1176, R: 0.028575, m: 0.17, nose: 0.0363, rail: 0.0408, corner: 0.08535, side: 0.0667, cornerCut: 38, sideCut: 76, depth: 0.050, cornerIn: 0.0267, cornerR: 0.060, sideIn: 0.0635, sideR: 0.0585, back: 0.004 };
export const FEEL = { slide: 0.20, roll: 0.010, spin: 10, ball: 0.95, throwA: 0.00995, throwB: 0.108, throwC: 1.088, rail: 0.92, railLoss: 0.022, railMin: 0.68, railMu: 0.20, jaw: 0.80, slate: 0.45 };
export const REST = 0, TABLETOP = 1, FALL = 2, AWAY = 3;
const EPS = 1e-9, STEP = 0.003, TOUCH = 5e-4;               // STEP: a ball never moves further between two looks for hits. TOUCH: balls closer than this are squeezed at the same time and share the hit, see press()
const RADDEG = Math.PI / 180;

export class Ball {
  constructor(n = 0) { this.n = n; this.p = [0, 0, 0]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.state = AWAY; this.pocket = -1; this.hop = false; }
  get speed() { return Math.hypot(this.v[0], this.v[1], this.v[2]); }
}

/** Pocket i: 0 left foot, 1 side, 2 ... counter-clockwise from (-x, -y). */
export function pocketsOf(t) {
  const a = t.L / 2 + t.cornerIn, b = t.W / 2 + t.cornerIn, s = t.W / 2 + t.sideIn, k = Math.SQRT1_2;
  return [[-a, -b, t.cornerR, -k, -k], [0, -s, t.sideR, 0, -1], [a, -b, t.cornerR, k, -k], [a, b, t.cornerR, k, k], [0, s, t.sideR, 0, 1], [-a, b, t.cornerR, -k, k]].map(([x, y, r, ox, oy]) => ({ x, y, r, ox, oy }));
}
/** Noses and jaws as line pieces, seen from above. kind 0 nose, 1 jaw. */
export function cushionsOf(t) {
  const out = [], hx = t.L / 2, hy = t.W / 2, c = t.corner, s = t.side, d = t.depth; const add = (ax, ay, bx, by, kind) => out.push({ ax, ay, bx, by, kind, l: Math.hypot(bx - ax, by - ay) });
  const kc = d / Math.tan(t.cornerCut * RADDEG), ks = d / Math.tan(t.sideCut * RADDEG);
  for (const y of [-1, 1]) for (const x of [-1, 1]) {
    add(x * (hx - c), y * hy, x * s, y * hy, 0);                                             // half of a long rail
    add(x * (hx - c), y * hy, x * (hx - c + kc), y * (hy + d), 1);                           // its jaw at the corner
    add(x * s, y * hy, x * (s - ks), y * (hy + d), 1);                                       // its jaw at the side pocket
    add(x * hx, y * (hy - c), x * (hx + d), y * (hy - c + kc), 1);                           // jaw of the short rail
  }
  for (const x of [-1, 1]) add(x * hx, -(hy - c), x * hx, hy - c, 0);
  return out;
}

export class Pool {
  constructor(table = {}, feel = {}) {
    this.t = { ...TABLE, ...table }; this.f = { ...FEEL, ...feel }; this.balls = []; this.events = []; this.pockets = pocketsOf(this.t); this.cushions = cushionsOf(this.t); this.time = 0;
    const R = this.t.R; this.inX = this.t.L / 2 - R - 2 * STEP; this.inY = this.t.W / 2 - R - 2 * STEP; this.tilt = (this.t.nose - R) / R; this.reach = R * Math.sqrt(1 - this.tilt * this.tilt);       // height of the nose above the middle of the ball, and how far away the middle is when they touch
  }
  add(n, x = 0, y = 0) { const b = new Ball(n); b.p[0] = x; b.p[1] = y; b.p[2] = this.t.R; b.state = REST; this.balls.push(b); return b; }
  get moving() { for (const b of this.balls) if (b.state === TABLETOP || b.state === FALL) return true; return false; }
  /** Free place for a ball: not in another one, not in the cushion. */
  free(x, y, except = null, gap = 0.0002) {
    const { L, W, R } = this.t; if (Math.abs(x) > L / 2 - R || Math.abs(y) > W / 2 - R) return false;
    for (const b of this.balls) if (b !== except && b.state !== AWAY && Math.hypot(b.p[0] - x, b.p[1] - y) < 2 * R + gap) return false; return true;
  }

  /**
   * The tip of a cue hits the ball. dir: angle of the shot in the plane (radians), a: offset of the tip to the right, b: upwards (metres, seen along the cue),
   * up: how steep the cue comes down (radians), V: speed of the cue (m/s), M: its mass. Gives back false when the tip slips off.
   */
  strike(ball, dir, a, b, up, V, M = 0.54, limit = 0.55) {
    const { R, m } = this.t, off = Math.hypot(a, b) / R; const slips = off > limit; if (off > 0.95) return false;
    if (slips) V *= 0.35;                                                                                      // a miscue: a weak hit that goes off to the side
    const sq = Math.atan((2.5 * (a / R) * Math.sqrt(1 - (a / R) ** 2)) / (1 + 38 + 2.5 * (1 - (a / R) ** 2))) + (slips ? 0.35 * (a / R) : 0);   // squirt: side spin pushes the ball a little off the line
    const cx = Math.cos(dir), cy = Math.sin(dir), cu = Math.cos(up), su = Math.sin(up), d = [cx * cu, cy * cu, -su], r = [cy, -cx, 0], u = [cx * su, cy * su, cu];
    const J = (1.78 * m * V) / (1 + m / M + (2.5 * (a * a + b * b)) / (R * R)), k = Math.sqrt(Math.max(0, R * R - a * a - b * b));
    const c = [r[0] * a + u[0] * b - d[0] * k, r[1] * a + u[1] * b - d[1] * k, u[2] * b - d[2] * k], I = 0.4 * m * R * R;
    const ca = Math.cos(sq), sa = Math.sin(sq), e = [d[0] * ca - d[1] * sa, d[1] * ca + d[0] * sa, d[2]];     // to the left when hit on the right
    ball.v[0] = (J / m) * e[0]; ball.v[1] = (J / m) * e[1]; ball.v[2] = (J / m) * e[2];
    ball.w[0] = (c[1] * d[2] - c[2] * d[1]) * (J / I); ball.w[1] = (c[2] * d[0] - c[0] * d[2]) * (J / I); ball.w[2] = (c[0] * d[1] - c[1] * d[0]) * (J / I);
    ball.state = TABLETOP; this.land(ball); this.events.push({ type: 'cue', a: ball, j: J, x: ball.p[0], y: ball.p[1], slips }); return !slips;
  }

  // ================================================================ one step
  step(h) {
    let left = h, guard = 0; const end = this.time + h;
    while (left > 1e-7 && guard++ < 4000) {
      let top = 0, falls = false; for (const b of this.balls) if (b.state === TABLETOP || b.state === FALL) { top = Math.max(top, b.speed); if (b.state === FALL || b.hop) falls = true; }
      if (!top && !this.moving) break; let dt = Math.min(left, STEP / Math.max(top, 0.05)); if (falls) dt = Math.min(dt, 1 / 1000);
      left -= dt; this.piece(dt); this.time += dt;
    }
    this.time = end;
  }
  /** A short piece of time with all its hits, in their order. */
  piece(dt) {
    let left = dt, hits = 0; const from = this.time;
    while (left > EPS) {
      let t = left, A = null, B = null, C = null; const n = this.balls.length;
      for (let i = 0; i < n; i++) {
        const a = this.balls[i]; if (a.state === AWAY || (a.state === FALL && a.p[2] < 0)) continue; const move = a.state !== REST;
        for (let j = i + 1; j < n; j++) { const b = this.balls[j]; if (b.state === AWAY || (b.state === FALL && b.p[2] < 0) || (!move && b.state === REST)) continue; const s = this.meet(a, b, t); if (s < t) { t = s; A = a; B = b; C = null; } }
        if (move && (Math.abs(a.p[0]) > this.inX || Math.abs(a.p[1]) > this.inY)) for (const c of this.cushions) { const s = this.touch(a, c, t); if (s < t) { t = s; A = a; B = null; C = c; } }
      }
      for (const b of this.balls) if (b.state === TABLETOP || b.state === FALL) this.travel(b, t);
      left -= t; this.now = from + (dt - left); if (!A) break; if (!B) this.bounce(A, C); else if (this.crowded(A, B)) left -= this.press(left); else this.collide(A, B);
      if (++hits > 600) { for (const b of this.balls) if (b.state === TABLETOP) this.travel(b, left); break; }
    }
    for (const b of this.balls) if (b.state === TABLETOP) this.check(b);
  }
  /** Time until two balls touch, or Infinity. */
  meet(a, b, t) {
    const D = 2 * this.t.R, x = b.p[0] - a.p[0], y = b.p[1] - a.p[1], z = b.p[2] - a.p[2], vx = b.v[0] - a.v[0], vy = b.v[1] - a.v[1], vz = b.v[2] - a.v[2], h = x * vx + y * vy + z * vz; if (h >= -1e-7) return Infinity;
    const c = x * x + y * y + z * z - D * D, v = vx * vx + vy * vy + vz * vz; if (c <= 0) return 0; if (c > 4 * t * Math.sqrt(v) * D + t * t * v) return Infinity;
    const q = h * h - v * c; return q <= 0 ? Infinity : c / (-h + Math.sqrt(q));
  }
  /** Time until a ball touches a cushion. */
  touch(b, c, t) {
    const z = this.t.nose - b.p[2], R = this.t.R; if (z < -0.82 * R || z > 0.95 * R) return Infinity; const reach = Math.sqrt(R * R - z * z);
    const g = (x, y) => { let k = ((x - c.ax) * (c.bx - c.ax) + (y - c.ay) * (c.by - c.ay)) / (c.l * c.l); k = k < 0 ? 0 : k > 1 ? 1 : k; const dx = x - c.ax - k * (c.bx - c.ax), dy = y - c.ay - k * (c.by - c.ay); this.nx = dx; this.ny = dy; return Math.hypot(dx, dy); };
    const d = g(b.p[0], b.p[1]), s = Math.hypot(b.v[0], b.v[1]); if (d - reach > s * t + 1e-6 || d < 1e-6) return Infinity;
    const comes = (l) => { const vn = (b.v[0] * this.nx + b.v[1] * this.ny) / l; return (b.hop || b.state === FALL ? vn * reach - b.v[2] * z : vn) < -1e-6; }; if (d <= reach) return comes(d) ? 0 : Infinity;
    let k = 0; for (let i = 0; i < 12; i++) { const e = g(b.p[0] + b.v[0] * k, b.p[1] + b.v[1] * k) - reach; if (e < 1e-7) return comes(reach) ? k : Infinity; k += e / Math.max(s, 1e-6); if (k > t) return Infinity; }   // creeps up to the contact, never past it
    return comes(reach) ? k : Infinity;
  }

  /** The way of one ball without hits, exact. */
  travel(b, t) {
    if (t <= 0) return; const { R } = this.t, { slide, roll, spin } = this.f, p = b.p, v = b.v, w = b.w; if (b.state === FALL) { this.fall(b, t); return; }
    const w0 = w[0], w1 = w[1], w2 = w[2];
    if (b.hop) { let s = t; const z = p[2] - R, q = v[2] + Math.sqrt(Math.max(0, v[2] * v[2] + 2 * G * Math.max(0, z))), down = q / G; if (down < s) s = down; p[0] += v[0] * s; p[1] += v[1] * s; p[2] += v[2] * s - 0.5 * G * s * s; v[2] -= G * s; if (down <= t) { p[2] = R; this.land(b); } this.turn(b, w0, w1, w2, s); if (t - s > 1e-9) this.travel(b, t - s); return; }
    let left = t; const ux = v[0] - w[1] * R, uy = v[1] + w[0] * R, u = Math.hypot(ux, uy);
    if (u > 1e-6) {
      const tau = (2 * u) / (7 * slide * G), s = Math.min(left, tau), a = slide * G, ex = ux / u, ey = uy / u; p[0] += v[0] * s - 0.5 * a * s * s * ex; p[1] += v[1] * s - 0.5 * a * s * s * ey; v[0] -= a * s * ex; v[1] -= a * s * ey;
      const k = (2.5 * a * s) / R; w[0] -= k * ey; w[1] += k * ex; left -= s;
    }
    if (left > 0) {
      const s = Math.hypot(v[0], v[1]), a = roll * G; if (s > 1e-9) { const e = Math.min(left, s / a), k = 1 - (a * e) / s; const f = e * (1 + k) * 0.5; p[0] += v[0] * f; p[1] += v[1] * f; v[0] *= k; v[1] *= k; if (e === s / a) v[0] = v[1] = 0; }
      w[0] = -v[1] / R; w[1] = v[0] / R;
    }
    w[2] = Math.sign(w[2]) * Math.max(0, Math.abs(w[2]) - spin * t); this.turn(b, (w0 + w[0]) / 2, (w1 + w[1]) / 2, (w2 + w[2]) / 2, t);
    if (v[0] === 0 && v[1] === 0 && Math.abs(w[2]) < 1e-6 && Math.hypot(w[0], w[1]) < 1e-5) { b.state = REST; w[0] = w[1] = w[2] = 0; }
  }
  turn(b, wx, wy, wz, t) {
    const s = Math.hypot(wx, wy, wz), h = 0.5 * s * t; if (h < 1e-9) return; const k = Math.sin(h) / s, x = wx * k, y = wy * k, z = wz * k, c = Math.cos(h), [a, d, e, f] = b.q;
    const q = b.q; q[0] = c * a + x * f + y * e - z * d; q[1] = c * d - x * e + y * f + z * a; q[2] = c * e + x * d - y * a + z * f; q[3] = c * f - x * a - y * d - z * e; const l = 1 / Math.hypot(q[0], q[1], q[2], q[3]); for (let i = 0; i < 4; i++) q[i] *= l;
  }
  /** Comes down on the slate: hops once more, and the cloth grips it. */
  land(b) {
    const v = b.v, { R } = this.t; if (v[2] >= 0) { b.hop = v[2] > 0.03; if (!b.hop) v[2] = 0; return; }
    const J = -v[2] * (1 + this.f.slide * 0), ux = v[0] - b.w[1] * R, uy = v[1] + b.w[0] * R, u = Math.hypot(ux, uy), up = -v[2] * this.f.slate;
    if (u > 1e-6) { const j = Math.min(this.f.slide * (J + up), (2 / 7) * u), ex = ux / u, ey = uy / u; v[0] -= j * ex; v[1] -= j * ey; const k = (2.5 * j) / R; b.w[0] -= k * ey; b.w[1] += k * ex; }
    if (J > 0.25) this.events.push({ type: 'slate', a: b, j: J * this.t.m, x: b.p[0], y: b.p[1] });
    v[2] = up > 0.05 ? up : 0; b.hop = v[2] > 0; if (!b.hop) b.p[2] = R;
  }

  // ================================================================ hits
  collide(a, b) {
    const { R, m } = this.t, f = this.f, x = b.p[0] - a.p[0], y = b.p[1] - a.p[1], z = b.p[2] - a.p[2], l = Math.hypot(x, y, z) || 1, n = [x / l, y / l, z / l], va = a.v, vb = b.v, wa = a.w, wb = b.w;
    const vn = (va[0] - vb[0]) * n[0] + (va[1] - vb[1]) * n[1] + (va[2] - vb[2]) * n[2]; if (vn <= 0) return; const e = f.ball, Jn = (m * (1 + e) * vn) / 2;
    const sx = wa[0] + wb[0], sy = wa[1] + wb[1], sz = wa[2] + wb[2];                                                                   // both surfaces turn past each other at the contact
    let tx = va[0] - vb[0] - vn * n[0] + R * (sy * n[2] - sz * n[1]), ty = va[1] - vb[1] - vn * n[1] + R * (sz * n[0] - sx * n[2]), tz = va[2] - vb[2] - vn * n[2] + R * (sx * n[1] - sy * n[0]); const s = Math.hypot(tx, ty, tz); let Jt = 0;
    if (s > 1e-7) { Jt = Math.min((f.throwA + f.throwB * Math.exp(-f.throwC * s)) * Jn, (m * s) / 7); tx /= s; ty /= s; tz /= s; }
    const J = [-Jn * n[0] - Jt * tx, -Jn * n[1] - Jt * ty, -Jn * n[2] - Jt * tz], I = 0.4 * m * R * R, c = R / I, dx = c * (n[1] * J[2] - n[2] * J[1]), dy = c * (n[2] * J[0] - n[0] * J[2]), dz = c * (n[0] * J[1] - n[1] * J[0]);
    for (let i = 0; i < 3; i++) { va[i] += J[i] / m; vb[i] -= J[i] / m; } wa[0] += dx; wa[1] += dy; wa[2] += dz; wb[0] += dx; wb[1] += dy; wb[2] += dz;
    const gap = 2 * R - l; if (gap > 0) for (let i = 0; i < 2; i++) { a.p[i] -= n[i] * gap * 0.5; b.p[i] += n[i] * gap * 0.5; }
    for (const q of [a, b]) { if (q.state === REST) q.state = TABLETOP; if (q.state === TABLETOP && !q.hop) { if (q.v[2] > 0.06) q.hop = true; else q.v[2] = 0; } }
    if (Jn > 2e-5) this.events.push({ type: 'click', a, b, j: Jn, x: (a.p[0] + b.p[0]) / 2, y: (a.p[1] + b.p[1]) / 2 });
  }
  /** Does one of the two lie against a third ball? */
  crowded(a, b) { const D = 2 * this.t.R + TOUCH; for (const c of this.balls) if (c !== a && c !== b && c.state !== AWAY && c.p[2] > 0) for (const q of [a, b]) if (Math.abs(c.p[0] - q.p[0]) < D && Math.abs(c.p[1] - q.p[1]) < D && Math.hypot(c.p[0] - q.p[0], c.p[1] - q.p[1], c.p[2] - q.p[2]) < D) return true; return false; }
  /**
   * Balls that touch, a rack above all, are hit all at once: a contact lasts about 0.3 ms and the balls are a little soft (Hertz, phenolic resin). Here the forces are followed in steps of
   * 4 microseconds until nobody presses any more. Gives back the time that took; it may be more than was left.
   */
  press(left) {
    const { R, m } = this.t, f = this.f, D = 2 * R, dt = 4e-6, K = 4.6e8, le = Math.log(f.ball), eta = ((-Math.sqrt(5) * le) / Math.sqrt(le * le + Math.PI * Math.PI)) * Math.sqrt((m / 2) * K), I = 0.4 * m * R * R, L = this.balls.filter((b) => b.state !== AWAY && b.p[2] > 0), P = [];
    for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) if (Math.hypot(L[i].p[0] - L[j].p[0], L[i].p[1] - L[j].p[1]) < D + 0.03) P.push({ a: L[i], b: L[j], J: 0 }); let T = 0, still = 0;
    while (T < 0.004 && still < 12) {
      let press = false;
      for (const c of P) {
        const { a, b } = c, x = b.p[0] - a.p[0], y = b.p[1] - a.p[1], z = b.p[2] - a.p[2], l = Math.hypot(x, y, z), over = D - l; if (over <= 0) continue; const n0 = x / l, n1 = y / l, n2 = z / l, v0 = a.v[0] - b.v[0], v1 = a.v[1] - b.v[1], v2 = a.v[2] - b.v[2], vn = v0 * n0 + v1 * n1 + v2 * n2;
        const F = K * over * Math.sqrt(over) + eta * Math.sqrt(Math.sqrt(over)) * vn; if (F <= 0) continue; press = true; const Jn = F * dt; c.J += Jn; const sx = a.w[0] + b.w[0], sy = a.w[1] + b.w[1], sz = a.w[2] + b.w[2];
        const tx = v0 - vn * n0 + R * (sy * n2 - sz * n1), ty = v1 - vn * n1 + R * (sz * n0 - sx * n2), tz = v2 - vn * n2 + R * (sx * n1 - sy * n0), s = Math.hypot(tx, ty, tz), k = s > 1e-9 ? Math.min((f.throwA + f.throwB * Math.exp(-f.throwC * s)) * Jn, (m * s) / 7) / s : 0;
        const J0 = -Jn * n0 - k * tx, J1 = -Jn * n1 - k * ty, J2 = -Jn * n2 - k * tz; a.v[0] += J0 / m; a.v[1] += J1 / m; b.v[0] -= J0 / m; b.v[1] -= J1 / m; if (a.hop) a.v[2] += J2 / m; if (b.hop) b.v[2] -= J2 / m;
        const e = R / I, d0 = e * (n1 * J2 - n2 * J1), d1 = e * (n2 * J0 - n0 * J2), d2 = e * (n0 * J1 - n1 * J0); a.w[0] += d0; a.w[1] += d1; a.w[2] += d2; b.w[0] += d0; b.w[1] += d1; b.w[2] += d2;
      }
      for (const b of L) { b.p[0] += b.v[0] * dt; b.p[1] += b.v[1] * dt; if (b.hop) b.p[2] = Math.max(R, b.p[2] + b.v[2] * dt); } T += dt; still = press ? 0 : still + 1;
    }
    for (const c of P) if (c.J > 2e-5) this.events.push({ type: 'click', a: c.a, b: c.b, j: c.J, x: (c.a.p[0] + c.b.p[0]) / 2, y: (c.a.p[1] + c.b.p[1]) / 2 });
    for (const b of L) if (b.state === REST && Math.hypot(b.v[0], b.v[1]) + R * Math.hypot(b.w[0], b.w[1], b.w[2]) > 1e-6) b.state = TABLETOP; void left; return T;
  }
  bounce(b, c) {
    const { R, m } = this.t, f = this.f; let k = ((b.p[0] - c.ax) * (c.bx - c.ax) + (b.p[1] - c.ay) * (c.by - c.ay)) / (c.l * c.l); k = k < 0 ? 0 : k > 1 ? 1 : k; const dx = b.p[0] - c.ax - k * (c.bx - c.ax), dy = b.p[1] - c.ay - k * (c.by - c.ay), d = Math.hypot(dx, dy) || 1, nx = dx / d, ny = dy / d;
    const s = Math.max(-0.8, Math.min(0.9, (this.t.nose - b.p[2]) / R)), co = Math.sqrt(1 - s * s), N = [nx * co, ny * co, -s], r = [-R * N[0], -R * N[1], -R * N[2]], v = b.v, w = b.w, vn = b.hop || b.state === FALL ? -(v[0] * N[0] + v[1] * N[1] + v[2] * N[2]) : -(v[0] * nx + v[1] * ny); if (vn <= 0) return;
    const e = Math.max(f.railMin, f.rail - f.railLoss * vn) * (c.kind ? f.jaw : 1), Jn = (m * (1 + e) * vn) / (b.hop || b.state === FALL ? 1 : co);          // on the cloth the slate takes the part that presses down
    const ux = v[0] + w[1] * r[2] - w[2] * r[1], uy = v[1] + w[2] * r[0] - w[0] * r[2], uz = v[2] + w[0] * r[1] - w[1] * r[0], un = ux * N[0] + uy * N[1] + uz * N[2]; let tx = ux - un * N[0], ty = uy - un * N[1], tz = uz - un * N[2]; const t = Math.hypot(tx, ty, tz);
    const Jt = t > 1e-7 ? Math.min(f.railMu * Jn, (2 / 7) * m * t) / t : 0; tx *= Jt; ty *= Jt; tz *= Jt; const J = [Jn * N[0] - tx, Jn * N[1] - ty, Jn * N[2] - tz], I = 0.4 * m * R * R;
    for (let i = 0; i < 3; i++) v[i] += J[i] / m; w[0] += (r[1] * J[2] - r[2] * J[1]) / I; w[1] += (r[2] * J[0] - r[0] * J[2]) / I; w[2] += (r[0] * J[1] - r[1] * J[0]) / I;
    if (b.state === TABLETOP && !b.hop) v[2] = 0;
    const need = R * co - d; if (need > 0) { b.p[0] += nx * need; b.p[1] += ny * need; } this.events.push({ type: 'rail', a: b, j: Jn, x: b.p[0], y: b.p[1], jaw: c.kind });
  }

  // ================================================================ pockets
  check(b) {
    for (let i = 0; i < 6; i++) { const q = this.pockets[i], d = Math.hypot(b.p[0] - q.x, b.p[1] - q.y); if (d < q.r && b.p[2] < this.t.R * 2.2) { b.state = FALL; b.pocket = i; b.hop = false; return; } }
    const { L, W, R, depth } = this.t; if (Math.abs(b.p[0]) > L / 2 + depth * 0.4 || Math.abs(b.p[1]) > W / 2 + depth * 0.4) { if (b.p[2] > this.t.nose + 0.3 * R) { b.state = AWAY; this.events.push({ type: 'off', a: b, j: 0, x: b.p[0], y: b.p[1] }); } }
  }
  /** Over the edge of the slate, against the leather at the back, down into the net. */
  fall(b, t) {
    const { R, back } = this.t, q = this.pockets[b.pocket], p = b.p, v = b.v; v[2] -= G * t; for (let i = 0; i < 3; i++) p[i] += v[i] * t; this.turn(b, b.w[0], b.w[1], b.w[2], t);
    let x = p[0] - q.x, y = p[1] - q.y; const d = Math.hypot(x, y) || 1e-9; x /= d; y /= d; const outer = x * q.ox + y * q.oy > 0.05, r = outer ? q.r + back : q.r, z = outer ? Math.min(p[2], 0.034) : Math.min(0, p[2]);
    const cx = p[0] - q.x - x * r, cy = p[1] - q.y - y * r, cz = p[2] - z, l = Math.hypot(cx, cy, cz);
    if (l < R && d < r + R * 0.5) {
      const nx = d < r ? cx / l : -x, ny = d < r ? cy / l : -y, nz = d < r ? cz / l : 0, vn = v[0] * nx + v[1] * ny + v[2] * nz, push = R - l; p[0] += nx * push; p[1] += ny * push; p[2] += nz * push;
      if (vn < 0) { const e = outer ? 0.25 : 0.10; v[0] -= (1 + e) * vn * nx; v[1] -= (1 + e) * vn * ny; v[2] -= (1 + e) * vn * nz; if (vn < -0.35) this.events.push({ type: 'leather', a: b, j: -vn * this.t.m, x: p[0], y: p[1] }); }
    }
    if (d > q.r + 0.0015 && !outer && p[2] >= R - 0.0015) { b.state = TABLETOP; b.pocket = -1; p[2] = R; if (v[2] > 0.05) b.hop = true; else v[2] = 0; return; }
    if (p[2] < -0.085) { b.state = AWAY; this.events.push({ type: 'pocket', a: b, j: this.t.m * b.speed, x: p[0], y: p[1], pocket: b.pocket }); }
  }

  /** Middle of the balls of a tight rack: the first ball on the foot spot (+x quarter), the rows behind it. loose() gives -1..1: no rack is perfect, balls lie up to 0.05 mm off. */
  rackSpots(gap = 0.00003, loose = null) { const { R, L } = this.t, out = [], d = 2 * R + gap; for (let i = 0; i < 5; i++) for (let j = 0; j <= i; j++) out.push([L / 4 + i * d * Math.cos(Math.PI / 6) + (loose ? loose() * 0.00005 : 0), (j - i / 2) * d + (loose ? loose() * 0.00005 : 0)]); return out; }
}
/** Which ball lies where in a rack for eight ball: 1 in front, the 8 in the middle, a full and a half one in the two corners behind. */
export const RACK = [1, 11, 5, 2, 8, 10, 9, 7, 14, 4, 6, 15, 13, 3, 12];

/** Smallest angle (radians) at which the cue clears the rail and the balls behind the cue ball. x, y: ball, dir: shot, height: tip above the cloth. */
export function clearance(pool, ball, dir, height, thick = 0.009) {
  const { L, W, R, rail } = pool.t, cx = Math.cos(dir), cy = Math.sin(dir), x = ball.p[0], y = ball.p[1]; let D = Infinity;
  if (cx > 1e-6) D = Math.min(D, (x + L / 2) / cx); else if (cx < -1e-6) D = Math.min(D, (x - L / 2) / cx); if (cy > 1e-6) D = Math.min(D, (y + W / 2) / cy); else if (cy < -1e-6) D = Math.min(D, (y - W / 2) / cy);
  let up = 0.045; if (D < 1.4) up = Math.max(up, Math.atan2(rail + thick + 0.003 - height, Math.max(0.012, D - R)));
  for (const b of pool.balls) if (b !== ball && b.state !== AWAY) { const bx = x - b.p[0], by = y - b.p[1], back = bx * cx + by * cy, side = Math.abs(bx * cy - by * cx); if (back > 0 && back < 1.4 && side < R + thick) up = Math.max(up, Math.atan2(R + Math.sqrt((R + thick) ** 2 - side * side) + 0.002 - height, Math.max(0.012, back - R))); }
  return Math.min(up, 1.1);
}
