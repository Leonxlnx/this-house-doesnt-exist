// Table football without Rapier: used by foosball.js. No default export: this file is not a behaviour.
// Frame: x along the table (red shoots to +x), y across, origin = middle of the field, z up from the field. Metres, seconds.
// The ball rolls on the field (rolling friction), bounces off walls, goal posts and off the feet of the men. A man is a foot of 18 x 23 mm at the end of a pendulum round his rod: it only meets the ball
// while it is lower than the top of the ball, so a rod that is turned up lets the ball through, exactly like the real one.
export const RED = 1, YELLOW = -1, PLAY = 0, IN = 1, OUT = 2;
const FEEL = { roll: 0.22, drag: 0.10, wall: 0.72, foot: 0.52, grip: 0.18, edge: 0.55, edgeWide: 0.030, max: 14 }, HX = 0.0093, HY = 0.0114, { hypot, sign, abs, min, max, sin, cos } = Math, clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
export const DEFAULT = { FX: 0.6, FY: 0.342, goal: 0.1, high: 0.084, foot: 0.078, R: 0.0172, rods: [[-0.525, [-0.2, 0, 0.2], 0.105, 1], [-0.375, [-0.12, 0.12], 0.185, 1], [-0.225, [-0.185, 0, 0.185], 0.12, -1], [-0.075, [-0.24, -0.12, 0, 0.12, 0.24], 0.065, 1], [0.075, [-0.24, -0.12, 0, 0.12, 0.24], 0.065, -1], [0.225, [-0.185, 0, 0.185], 0.12, 1], [0.375, [-0.12, 0.12], 0.185, -1], [0.525, [-0.2, 0, 0.2], 0.105, -1]] };

export class Foos {
  constructor(table = {}, seed = 5) {
    this.t = { ...DEFAULT, ...table }; this.rods = this.t.rods.map(([x, men, stroke, side], i) => ({ i, x, men, stroke, side, slide: 0, angle: 0, toSlide: 0, toAngle: 0, vs: 0, va: 0, held: false })); this.ball = { x: 0, y: 0, vx: 0, vy: 0, state: OUT, goal: 0, spin: [0, 0, 0, 1] }; this.events = []; this.s = seed; this.quiet = 0; this.level = 0.62; this.think = this.rods.map(() => ({ wait: 0, off: 0, kick: 0 }));
  }
  rand() { this.s = (this.s * 16807) % 2147483647; return this.s / 2147483647; }
  /** The ball comes in at the middle of a side wall. */
  serve(from = -1) { const b = this.ball; b.x = 0; b.y = from * (this.t.FY - this.t.R - 0.002); b.vx = (this.rand() - 0.5) * 0.24; b.vy = -from * (0.75 + 0.35 * this.rand()); b.state = PLAY; this.quiet = 0; this.events.push({ type: 'serve', x: b.x, y: b.y, v: 1 }); }
  drop(x, y, vx = 0, vy = 0) { const b = this.ball, { FX, FY, R } = this.t; b.x = clamp(x, -FX + R, FX - R); b.y = clamp(y, -FY + R, FY - R); b.vx = vx; b.vy = vy; b.state = PLAY; this.quiet = 0; }
  /** x of a foot against its rod, and how high its sole is. */
  reach(r) { return { dx: this.t.foot * sin(r.angle), low: this.t.high - this.t.foot * cos(r.angle) }; }

  step(h) {
    for (const r of this.rods) {
      const s0 = r.slide, a0 = r.angle; r.slide = clamp(r.slide + clamp(r.toSlide - r.slide, -3.2 * h, 3.2 * h), -r.stroke, r.stroke); const da = r.toAngle - r.angle; const w = (r.rate ?? 70) * h; r.angle += clamp(da, -w, w); if (abs(r.slide) >= r.stroke - 1e-6 && abs(r.slide - s0) > 0.004 * h * 120) this.events.push({ type: 'stop', x: r.x, y: sign(r.slide) * this.t.FY, v: abs(r.slide - s0) / h }); r.vs = (r.slide - s0) / h; r.va = (r.angle - a0) / h; r.s0 = s0; r.a0 = a0;
    }
    const b = this.ball; if (b.state !== PLAY) return; const v = hypot(b.vx, b.vy), fast = max(v, ...this.rods.map((r) => abs(r.va) * this.t.foot + abs(r.vs))), n = clamp(Math.ceil((fast * h) / 0.004), 1, 40), dt = h / n; for (let i = 0; i < n && b.state === PLAY; i++) this.piece(dt, (i + 1) / n);
    this.quiet = hypot(b.vx, b.vy) < 0.02 ? this.quiet + h : 0;
  }
  piece(dt, part) {
    const b = this.ball, { FX, FY, R, goal } = this.t, f = FEEL; let v = hypot(b.vx, b.vy); if (v > 0) { const k = max(0, v - (f.roll + f.drag * v * v) * dt) / v; b.vx *= k; b.vy *= k; } const side = FY - R - abs(b.y); if (side < f.edgeWide) b.vy -= sign(b.y) * f.edge * (1 - side / f.edgeWide) * dt;        // the field rises a hair along the walls, so no ball stays there
    const x0 = b.x, y0 = b.y; b.x += b.vx * dt; b.y += b.vy * dt;
    for (const r of this.rods) if (abs(b.x - r.x) < this.t.foot + R + HX) this.kick(r, part);
    if (abs(b.y) > FY - R) { const s = sign(b.y); b.y = s * (FY - R); if (b.vy * s > 0) { this.hit('wall', abs(b.vy)); b.vy *= -f.wall; b.vx *= 0.985; } }
    if (abs(b.x) > FX - R) {
      const s = sign(b.x); if (abs(b.y) < goal - R * 0.35) { if (abs(b.x) > FX + R * 0.6) { b.state = IN; b.goal = s; this.events.push({ type: 'goal', side: s, x: b.x, y: b.y, v: hypot(b.vx, b.vy) }); return; } const p = goal - R * 0.9; if (abs(b.y) > p && b.vy * sign(b.y) > 0) { this.hit('post', abs(b.vy)); b.vy *= -0.5; } }
      else { b.x = s * (FX - R); if (b.vx * s > 0) { this.hit(abs(b.y) < goal + R * 0.6 ? 'post' : 'wall', abs(b.vx)); b.vx *= -f.wall; b.vy *= 0.985; } }
    }
    this.roll(b.x - x0, b.y - y0); v = hypot(b.vx, b.vy); if (v > f.max) { b.vx *= f.max / v; b.vy *= f.max / v; }
  }
  /** The feet of one rod. */
  kick(r, part) {
    const b = this.ball, { R, foot, high } = this.t, a = r.a0 + (r.angle - r.a0) * part, low = high - foot * cos(a); if (cos(a) <= 0 || low > 2 * R - 0.002) return; const cx = r.x + foot * sin(a), wide = R * Math.sqrt(max(0, 1 - max(0, (low - R) / R) ** 2)), s = r.s0 + (r.slide - r.s0) * part, vx = foot * cos(a) * r.va, vy = r.vs;
    for (const m of r.men) {
      const y = m + s, dx = b.x - cx, dy = b.y - y, qx = clamp(dx, -HX, HX), qy = clamp(dy, -HY, HY); let nx = dx - qx, ny = dy - qy, d = hypot(nx, ny); if (d >= wide) continue; if (d < 1e-6) { const px = HX - abs(dx), py = HY - abs(dy); if (px < py) { nx = sign(dx) || 1; ny = 0; d = -px; } else { nx = 0; ny = sign(dy) || 1; d = -py; } } else { nx /= d; ny /= d; }
      b.x += nx * (wide - d); b.y += ny * (wide - d); const vn = (b.vx - vx) * nx + (b.vy - vy) * ny; if (vn < 0) { const j = -(1 + (vn < -0.15 ? FEEL.foot : 0)) * vn; b.vx += j * nx; b.vy += j * ny; const tx = -ny, ty = nx, vt = (b.vx - vx) * tx + (b.vy - vy) * ty, k = clamp(-vt * 0.28, -FEEL.grip * j, FEEL.grip * j); b.vx += k * tx; b.vy += k * ty; this.hit('foot', j, r); }
    }
  }
  hit(type, v, rod = null) { if (v > 0.12) this.events.push({ type, x: this.ball.x, y: this.ball.y, v, rod }); }
  /** Turns the picture of the ball. */
  roll(dx, dy) { const { R } = this.t, l = hypot(dx, dy); if (l < 1e-7) return; const a = l / R / 2, k = sin(a) / l, x = -dy * k, y = dx * k, c = cos(a), q = this.ball.spin, [e, f, g, w] = q; q[0] = c * e + x * w + y * g; q[1] = c * f + y * w - x * g; q[2] = c * g + x * f - y * e; q[3] = c * w - x * e - y * f; const n = 1 / Math.hypot(...q); for (let i = 0; i < 4; i++) q[i] *= n; }

  // ================================================================ somebody plays
  /** Which rod of a side is nearest to do something with the ball. */
  best(side) { const b = this.ball; let k = null, d = 1e9; for (const r of this.rods) if (r.side === side) { const e = (b.x - r.x) * side, q = e > -0.045 ? abs(e) : abs(e) * 1.7 + 0.04; if (q < d) { d = q; k = r; } } return k; }
  /** The other player: moves his rods after the ball, a little late and never quite exactly, and shoots when the ball lies in front of a foot. level 0..1. shoots = false: only stands in the way. */
  play(side, h, shoots = true) {
    const b = this.ball, L = this.level; for (const r of this.rods) {
      if (r.side !== side || r.held) continue; r.rate = 38; const q = this.think[r.i]; if ((q.wait -= h) < 0) { q.wait = 0.05 + 0.16 * (1 - L) * this.rand(); q.off = (this.rand() - 0.5) * 0.030 * (1.2 - L); const ahead = b.state === PLAY ? clamp(abs(b.x - r.x) / max(0.5, abs(b.vx)), 0, 0.25) : 0, y = clamp(b.state === PLAY ? b.y + b.vy * ahead * 0.8 : 0, -this.t.FY, this.t.FY) + q.off; let best = 0, d = 1e9; for (const m of r.men) { const s = clamp(y - m, -r.stroke, r.stroke), e = abs(m + s - y) + 0.25 * abs(s - r.slide); if (e < d) { d = e; best = s; } } q.to = best; }
      const speed = 0.35 + 1.1 * L; r.toSlide += clamp((q.to ?? 0) - r.toSlide, -speed * h, speed * h); const dx = (b.x - r.x) * side, near = b.state === PLAY && r.men.some((m) => abs(m + r.slide - b.y) < HY + this.t.R * 0.6), slow = abs(b.vx) < 2.2;
      if (q.kick > 0) { q.kick -= h; r.toAngle = side * (q.kick > 0.16 ? -0.85 : q.kick > 0.05 ? 1.0 : 0); if (q.kick <= 0) q.rest = 0.20 + 0.35 * (1 - L); } else { if (q.rest > 0) q.rest -= h; r.toAngle = b.state === PLAY && dx < -0.03 && dx > -0.30 && b.vx * side > 0.25 ? side * -1.25 : 0; if (shoots && near && slow && dx > -0.012 && dx < 0.062 && !(q.rest > 0)) q.kick = 0.27; else if (shoots && near && dx <= -0.012 && dx > -0.075 && slow && !(q.rest > 0)) { r.toAngle = side * -1.25; if (dx > -0.070) q.kick = 0.20; } }      // men let their own shots through
    }
  }
}
