// A car as a player needs it: a bicycle model with tyres that let go, four springs, and solid things as outlines seen from above. No Rapier body: it can neither tip over nor fall through
// the ground, it costs a few hundredths of a millisecond, and nothing in the house wakes up because of it. Knows nothing of three.js or of the house: behaviors/car_drive.js brings both together.
//   const v = new Vehicle({ ground(x, z, out), near(x, z, r, list) }); v.place(x, z, yaw); every step v.step(h, { drive -1..1, steer -1..1 (+ = left), hand, most, mostBack });
// Axes: three (y up). The car looks along its +z, its left side is +x, yaw turns +z towards +x. x, z: the point on the ground in the middle of the car.
//   ground: writes out.y, out.kind ('asphalt' | 'concrete' | 'grass' | 'gravel'), returns false where the world ends
//   near:   fills list with outlines {p: [x0, z0, x1, z1, ...] convex, y0, y1} or {x, z, r, y0, y1}; m: kilograms of a loose thing (it flies away), else it stands like a wall
import { groundAt, inTown } from '../world/town_ground.js';

const G = 9.81, clamp = (x, a, b) => (x < a ? a : x > b ? b : x), soft = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** How much a tyre holds, and what it costs to roll there (share of the weight; 1/s more with the speed). */
export const GROUND = { asphalt: { grip: 0.95, roll: 0.013, drag: 0 }, concrete: { grip: 0.95, roll: 0.013, drag: 0 }, grass: { grip: 0.55, roll: 0.055, drag: 0.13 }, gravel: { grip: 0.6, roll: 0.035, drag: 0.05 } };
/** A family SUV, 1.9 t. Places in the frame of the car: metres to the left and ahead. */
export const SUV = {
  mass: 1900, turn: 3500, pitch: 2900, roll: 760, high: 0.42, front: 1.485, back: -1.335, track: 0.812, radius: 0.358, middle: 0.10,      // high: how far the weight lies above the axis it leans about; middle: centre of mass, ahead of x, z
  half: [0.945, 2.415], low: 0.27, top: 1.68,              // what hits things: half width, half length, from and up to (over the ground)
  steer: 33 * Math.PI / 180, side: 5.6, stiff: 92000,       // most turn of the front wheels; m/s2 that the wheel gives at most at speed (nobody tears it round at 50 km/h); N/rad per axle
  pull: 3.1, power: 47, brake: 7.6, fast: 15.95, backwards: 4.3, coast: 0.45,        // m/s2, W/kg, m/s2, m/s ahead and back, m/s2 without a foot
  spring: 30500, damp: 2900, anti: 42000, bump: 0.10,       // N/m and N s/m per wheel, N m/rad of both anti-roll bars, way of a spring
};
const WHEELS = [[1, 1], [-1, 1], [1, -1], [-1, -1]];         // left, right; front, rear
const RIM = [-0.26, 0, 0.26];                                // a wheel asks for the ground at three places: so it rolls over an edge instead of jumping onto it

export class Vehicle {
  constructor(world, spec = SUV) {
    this.world = world; this.s = spec; this.x = this.z = this.y = this.yaw = this.pitch = this.roll = 0; this.u = this.w = this.r = 0; this.vy = this.vp = this.vr = 0; this.steer = this.hands = 0; this.ahead = this.aside = 0;       // u: ahead, w: to the left, r: turn
    this.wheels = WHEELS.map(([a, b]) => ({ x: a * spec.track, z: b > 0 ? spec.front : spec.back, front: b > 0, h: 0, goal: 0, at: 0, drop: 0, spin: 0, turn: 0, slip: 0, kind: 'concrete', none: false }));
    this.list = []; this.hits = []; this.rest = 0; this.still = true; this.slip = 0; this.wait = 0; this.gear = 0; this.brakes = false; this.edge = false; this.good = { x: 0, z: 0, yaw: 0 }; this.out = { y: 0, kind: 'concrete' }; this.box = new Float64Array(8); this.on = 0; this.shake = 0;
  }
  get speed() { return this.u; }
  /** Somewhere else, at rest on all four wheels. */
  place(x, z, yaw) {
    this.x = x; this.z = z; this.yaw = yaw; this.u = this.w = this.r = this.vy = this.vp = this.vr = this.steer = this.hands = this.ahead = this.aside = 0; this.pitch = this.roll = 0; this.wait = 0; this.gear = 0; this.still = true; this.rest = 9; this.feel(9, true); this.level(); this.keep(); return this;
  }
  keep() { const g = this.good; g.x = this.x; g.z = this.z; g.yaw = this.yaw; }
  /** Pose of the car on its springs when nothing moves. */
  level() {
    const w = this.wheels, f = (w[0].h + w[1].h) / 2, b = (w[2].h + w[3].h) / 2, l = (w[0].h + w[2].h) / 2, r = (w[1].h + w[3].h) / 2, { front, back, track } = this.s; this.pitch = Math.atan2(f - b, front - back); this.roll = Math.atan2(l - r, 2 * track); this.y = (f * -back + b * front) / (front - back); this.hang();
  }
  hang() { for (const w of this.wheels) { w.at = this.y + w.z * this.pitch + w.x * this.roll; w.drop = clamp(w.h - w.at, -this.s.bump, this.s.bump); } }

  /** The ground under the wheels. A wheel climbs as steeply as 45 degrees at most, so a curb is a push and not a jump. */
  feel(h, jump = false) {
    const { s, out } = this, sn = Math.sin(this.yaw), cs = Math.cos(this.yaw); let lost = 0;
    for (const w of this.wheels) {
      const a = w.front ? this.steer : 0, dx = Math.sin(this.yaw + a), dz = Math.cos(this.yaw + a), X = this.x + w.x * cs + w.z * sn, Z = this.z - w.x * sn + w.z * cs; let best = -Infinity;
      for (const d of RIM) { if (!this.world.ground(X + dx * d, Z + dz * d, out)) continue; const y = out.y - (s.radius - Math.sqrt(s.radius * s.radius - d * d)); if (d === 0) w.kind = out.kind; if (y > best) best = y; }
      w.none = best === -Infinity; if (w.none) { lost++; best = w.goal; } w.goal = best; if (jump) { w.h = best; continue; } const up = (0.25 + 0.8 * Math.abs(this.u)) * h, down = (0.6 + 1.6 * Math.abs(this.u)) * h; w.h += clamp(best - w.h, -down, up);
    }
    this.edge = lost >= 2;
  }

  /** c: {drive: -1..1 (W, S), steer: -1..1 (+ left), hand, most, mostBack: m/s, foot: brake 0..1 by somebody else (parking help), help: angle of the front wheels in radians while nobody steers} */
  step(h, c) {
    const { s } = this; this.hits.length = 0; const want = clamp(c.drive ?? 0, -1, 1), turn = clamp(c.steer ?? 0, -1, 1);
    // which way: S brakes, and when the car stands it goes back; W the same the other way round
    let gas = 0, brake = clamp(c.foot ?? 0, 0, 1); const u = this.u;
    if (want > 0.02) { if (u < -0.25) brake = Math.max(brake, want); else { gas = want; this.gear = 1; } } else if (want < -0.02) { if (u > 0.25) { brake = Math.max(brake, -want); this.wait = 0.12; } else if (this.wait > 0) { this.wait -= h; brake = 1; } else { gas = want; this.gear = -1; } }
    this.brakes = brake > 0.05; this.gas = Math.abs(gas);
    const busy = gas !== 0 || Math.abs(turn) > 0.01 || Math.abs(this.steer) > 0.004; if (this.still && !busy && this.rest > 1.2) return;        // parked: nothing to do
    // the wheel: quick at walking pace, calm at speed, and it comes back by itself
    const v = Math.abs(u), most = Math.min(s.steer, Math.atan((s.side * (s.front - s.back)) / Math.max(v * v, 0.01))), goal = turn !== 0 ? turn * most : clamp(c.help ?? 0, -most, most), rate = (turn !== 0 ? 0.95 : c.help ? 0.6 : 1.4) * (0.45 + 0.55 * (most / s.steer)) + (goal * this.steer < 0 ? 0.8 : 0), e = goal - this.steer; this.hands += (clamp(e * 9, -rate, rate) - this.hands) * (1 - Math.exp(-h * 30)); if (Math.abs(e) < 2e-4 && Math.abs(this.hands) < 0.02) { this.steer = goal; this.hands = 0; } else this.steer += this.hands * h;          // hands begin and end a turn softly
    const n = Math.max(1, Math.ceil(h / (1 / 119))), q = h / n; this.feel(h); this.list.length = 0; this.world.near(this.x, this.z, 2.75 + v * h, this.list); this.slip = 0;
    for (let i = 0; i < n; i++) this.roll1(q, gas, brake, !!c.hand, c.most ?? s.fast, c.mostBack ?? s.backwards);
    if (this.edge) { const g = this.good; this.x = g.x; this.z = g.z; this.yaw = g.yaw; this.u *= -0.25; this.w = this.r = 0; this.hits.push({ speed: 0.4, x: this.x, z: this.z, nx: 0, nz: 0, end: true }); this.feel(h); } else if (Math.hypot(this.x - this.good.x, this.z - this.good.z) > 0.4) this.keep();
    // stands: the brake holds it
    if (gas === 0 && Math.abs(this.u) < 0.12 && Math.abs(this.w) < 0.12) { this.u = this.w = this.r = 0; this.still = true; } else this.still = false;
    this.rest = this.still && Math.abs(this.vy) + Math.abs(this.vp) + Math.abs(this.vr) < 0.004 && this.steer === goal ? this.rest + h : 0;
    for (const w of this.wheels) { const k = !w.front && c.hand ? 0 : 1; w.spin = (w.spin + (k * this.u * h) / s.radius) % (Math.PI * 2); w.turn = w.front ? this.steer : 0; } this.hang();
  }

  roll1(h, gas, brake, hand, most, mostBack) {
    const { s, wheels: W } = this, a = s.front - s.middle, b = s.middle - s.back, L = s.front - s.back, m = s.mass; let grip = 0, roll = 0, drag = 0; for (const w of W) { const g = GROUND[w.kind] ?? GROUND.asphalt; grip += g.grip / 4; roll += g.roll / 4; drag += g.drag / 4; } this.on = grip;
    const u0 = this.u, dir = Math.abs(u0) < 0.02 ? 0 : Math.sign(u0), hill = clamp(((W[0].h + W[1].h) - (W[2].h + W[3].h)) / (2 * L), -0.35, 0.35);
    // ---- ahead
    let A = -G * hill; if (gas > 0) A += gas * Math.min(s.pull, s.power / Math.max(u0, 1)) * clamp((most - u0) / 1.1, -0.6, 1); else if (gas < 0) A += gas * 2.1 * clamp((mostBack + u0) / 0.9, -0.6, 1);
    let hold = roll * G + drag * Math.abs(u0) + (gas === 0 ? s.coast : 0) + (0.55 * u0 * u0) / m + brake * s.brake + (hand ? 3.4 : 0) + (gas === 0 && Math.abs(u0) < 0.6 ? 0.9 : 0); if (gas === 0 && u0 > most) hold += 2.5 * Math.min(1, u0 - most);
    hold = Math.min(hold, grip * G * 0.92); let u = u0 + A * h; if (dir === 0 && gas === 0) { u = Math.abs(A) <= hold ? 0 : u - Math.sign(u) * hold * h; } else { const d = hold * h, sgn = Math.sign(u0 || u); u = Math.abs(u) <= d && gas === 0 ? 0 : u - sgn * Math.min(d, gas === 0 ? Math.abs(u) : d); }
    // ---- aside: at walking pace the wheels lead, faster the tyres decide
    const lead = 1 - soft(2.2, 4.6, Math.abs(u)), r0 = (u * Math.tan(this.steer)) / L, w0 = b * r0; let Fy = 0, r = this.r, w = this.w;
    if (lead < 1) {
      const U = Math.max(Math.abs(u), 1.5), sg = Math.sign(u) || 1, af = Math.atan2(w + a * r, U) - this.steer * sg, ar = Math.atan2(w - b * r, U), load = (m * G) / L, pull = clamp((-(this.ahead) * 0.45) / (L * G), -0.12, 0.12), Ff = load * (b / 1) * (1 + pull * 2), Fr = load * a * (1 - pull * 2), g2 = hand ? grip * 0.42 : grip;
      const lim = (al, F, mu) => { const x = (s.stiff * al) / (mu * F); return -mu * F * Math.tanh(x); }, f = lim(af, Ff, grip), k = lim(ar, Fr, g2); Fy = f + k; const wd = Fy / m, rd = (a * f * Math.cos(this.steer) - b * k) / s.turn; w += wd * h; r += rd * h; this.slip = Math.max(this.slip, clamp((Math.max(Math.abs(af), Math.abs(ar)) - 0.075) * 7, 0, 1) * soft(2, 5, U));
    }
    if (lead > 0) { const k = lead * (1 - Math.exp(-h * 26)); r += (r0 - r) * k; w += (w0 - w) * k; Fy = Fy * (1 - lead) + lead * m * u * r; }
    if (brake * s.brake > grip * G * 0.8 && Math.abs(u) > 3) this.slip = Math.max(this.slip, 0.35);
    // ---- where it is then
    if (lead < 1) { const q = r * h * (1 - lead), c = Math.cos(q), d = Math.sin(q), t = u * c + w * d; w = w * c - u * d; u = t; }                    // the car turns under its own speed
    this.u = u; this.w = w; this.r = r; this.yaw += r * h; const sn = Math.sin(this.yaw), cs = Math.cos(this.yaw), wm = w - r * s.middle; this.x += (u * sn + wm * cs) * h; this.z += (u * cs - wm * sn) * h;
    if (this.list.length) this.bang();
    // ---- on its springs. ax, ay a little late: the tyres and the body in rubber
    const ax = (this.u - u0) / h, k = 1 - Math.exp(-h * 14); this.ahead += (clamp(ax, -9, 9) - this.ahead) * k; this.aside += (clamp(Fy / m, -9, 9) - this.aside) * k;
    let F = 0, Mp = 0, Mr = 0; for (const x of W) { const y = this.y + x.z * this.pitch + x.x * this.roll, v = this.vy + x.z * this.vp + x.x * this.vr, gap = x.h - y; let f = s.spring * gap - s.damp * v; if (Math.abs(gap) > s.bump) f += s.spring * 5 * (gap - Math.sign(gap) * s.bump); f = Math.max(f, (-m * G) / 4); F += f; Mp += f * (x.z - s.middle * 0.5); Mr += f * x.x; }
    this.vy += (F / m) * h; this.vp += ((Mp + m * this.ahead * s.high) / s.pitch) * h; this.vr += ((Mr + m * this.aside * s.high - s.anti * (this.roll - ((W[0].h + W[2].h) - (W[1].h + W[3].h)) / (4 * s.track))) / s.roll) * h; this.y += this.vy * h; this.pitch += this.vp * h; this.roll += this.vr * h;
    this.pitch = clamp(this.pitch, -0.45, 0.45); this.roll = clamp(this.roll, -0.35, 0.35);
  }

  /** The four corners of the car on the ground: front left, front right, rear right, rear left. */
  corners() { const { box: q, s } = this, sn = Math.sin(this.yaw), cs = Math.cos(this.yaw), [X, Z] = s.half; let i = 0; for (const [a, b] of [[X, Z], [-X, Z], [-X, -Z], [X, -Z]]) { q[i++] = this.x + a * cs + b * sn; q[i++] = this.z - a * sn + b * cs; } return q; }
  /** Solid things: pushed out along the shortest way, and the speed into them is gone (a little comes back). */
  bang() {
    const { s, list } = this, lo = this.y + s.low, hi = this.y + s.top, I = s.turn, m = s.mass;
    for (let round = 0; round < 3; round++) {
      let any = false;
      for (const o of list) {
        if (o.y1 < lo || o.y0 > hi || o.gone) continue; const c = o.p ? this.against(o.p) : this.round(o); if (!c) continue; any = true; const { nx, nz, px, pz } = c, d = Math.min(c.d, 0.25), sn = Math.sin(this.yaw), cs = Math.cos(this.yaw), cx = this.x + s.middle * sn, cz = this.z + s.middle * cs;
        let vx = this.u * sn + this.w * cs, vz = this.u * cs - this.w * sn; const rx = px - cx, rz = pz - cz, wx = vx + this.r * rz, wz = vz - this.r * rx, vn = wx * nx + wz * nz;       // turn about +y: (r x) = (r * rz, -r * rx)
        if (o.m) { o.gone = true; const M = o.m / (o.m + m); if (vn < 0) { this.hits.push({ speed: -vn, x: px, z: pz, nx, nz, thing: o, vx: wx, vz: wz }); vx -= vx * M; vz -= vz * M; } this.u = vx * sn + vz * cs; this.w = vx * cs - vz * sn; continue; }
        this.x += nx * d; this.z += nz * d; if (vn >= 0) continue; const arm = rz * nx - rx * nz, e = vn < -1.5 ? 0.12 : 0, j = (-(1 + e) * vn) / (1 / m + (arm * arm) / I), tx = -nz, tz = nx, vt = wx * tx + wz * tz, arm2 = rz * tx - rx * tz, jt = clamp(-vt / (1 / m + (arm2 * arm2) / I), -0.3 * j, 0.3 * j);
        vx += (j * nx + jt * tx) / m; vz += (j * nz + jt * tz) / m; this.r += (j * arm + jt * arm2) / I; this.r = clamp(this.r, -2.2, 2.2); this.u = vx * sn + vz * cs; this.w = vx * cs - vz * sn; if (vn < -0.25) { this.hits.push({ speed: -vn, x: px, z: pz, nx, nz, thing: o }); const k = clamp(-vn, 0, 6); this.vp += (nx * sn + nz * cs) * -0.05 * k; this.vr += (nx * cs - nz * sn) * -0.06 * k; }
      }
      if (!any) break;
    }
  }
  /** The car against a convex outline: the shortest way out {nx, nz, d, px, pz}, or null. */
  against(p) {
    const q = this.corners(), n = p.length / 2; let best = Infinity, bx = 0, bz = 0;
    const axis = (ax, az) => { let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity; for (let i = 0; i < 8; i += 2) { const t = q[i] * ax + q[i + 1] * az; if (t < a0) a0 = t; if (t > a1) a1 = t; } for (let i = 0; i < p.length; i += 2) { const t = p[i] * ax + p[i + 1] * az; if (t < b0) b0 = t; if (t > b1) b1 = t; } const up = b1 - a0, down = a1 - b0; if (up <= 0 || down <= 0) return false; if (up < best) { best = up; bx = ax; bz = az; } if (down < best) { best = down; bx = -ax; bz = -az; } return true; };
    const sn = Math.sin(this.yaw), cs = Math.cos(this.yaw); if (!axis(sn, cs) || !axis(cs, -sn)) return null; for (let i = 0; i < n; i++) { const k = (i + 1) % n, ex = p[k * 2] - p[i * 2], ez = p[k * 2 + 1] - p[i * 2 + 1], l = Math.hypot(ex, ez); if (l > 1e-4 && !axis(ez / l, -ex / l)) return null; }
    // where they touch: corners of one inside the other
    let sx = 0, sz = 0, c = 0; for (let i = 0; i < 8; i += 2) if (within(p, q[i], q[i + 1])) { sx += q[i]; sz += q[i + 1]; c++; } for (let i = 0; i < p.length; i += 2) if (within(q, p[i], p[i + 1])) { sx += p[i]; sz += p[i + 1]; c++; }
    if (!c) { const [X, Z] = this.s.half; let mx = 0, mz = 0; for (let i = 0; i < p.length; i += 2) { mx += p[i] / n; mz += p[i + 1] / n; } const dx = mx - this.x, dz = mz - this.z, a = clamp(dx * cs - dz * sn, -X, X), b = clamp(dx * sn + dz * cs, -Z, Z); sx = this.x + a * cs + b * sn; sz = this.z - a * sn + b * cs; c = 1; }
    const o = this.touch ??= { nx: 0, nz: 0, d: 0, px: 0, pz: 0 }; o.nx = bx; o.nz = bz; o.d = best; o.px = sx / c; o.pz = sz / c; return o;
  }
  round(t) {
    const [X, Z] = this.s.half, sn = Math.sin(this.yaw), cs = Math.cos(this.yaw), dx = t.x - this.x, dz = t.z - this.z, a = dx * cs - dz * sn, b = dx * sn + dz * cs, ca = clamp(a, -X, X), cb = clamp(b, -Z, Z); let ea = ca - a, eb = cb - b, l = Math.hypot(ea, eb), d;
    if (l >= t.r) return null; if (l < 1e-6) { if (X - Math.abs(a) < Z - Math.abs(b)) { ea = -Math.sign(a || 1); eb = 0; d = t.r + X - Math.abs(a); } else { ea = 0; eb = -Math.sign(b || 1); d = t.r + Z - Math.abs(b); } } else { ea /= l; eb /= l; d = t.r - l; }
    const o = this.touch ??= { nx: 0, nz: 0, d: 0, px: 0, pz: 0 }; o.nx = ea * cs + eb * sn; o.nz = -ea * sn + eb * cs; o.d = d; o.px = this.x + ca * cs + cb * sn; o.pz = this.z - ca * sn + cb * cs; return o;
  }
}
/** Inside a convex outline, whichever way round it runs. */
function within(p, x, z) { let s = 0; for (let i = 0, n = p.length; i < n; i += 2) { const k = (i + 2) % n, c = (p[k] - p[i]) * (z - p[i + 1]) - (p[k + 1] - p[i + 1]) * (x - p[i]); if (Math.abs(c) < 1e-9) continue; if (s === 0) s = Math.sign(c); else if (Math.sign(c) !== s) return false; } return true; }

// ================================================================ the ground in front of our house
/**
 * What is under a wheel, from world/town_ground.js (one truth for the tool that builds the street, the walkers and the car), plus the floor of our garage.
 * reach(): may one drive beyond our own lane (the made neighbourhood is there)? Without it the world ends where the built lane ends, and 40 m beside a road in any case.
 */
export function roads(reach = () => true) {
  const o = {}; return (x, z, out) => {
    const y = -z; if (y > 1.088 && y < 8.5 && x > 15.9 && x < 23) { out.y = -0.4; out.kind = 'concrete'; return true; }
    groundAt(x, y, o); if (o.e > 40 || (inTown(x, y) && !reach())) return false; out.y = o.z; out.kind = o.kind; return true;
  };
}
/** Back to our driveway: nose to the street. */
export const HOME = { x: 19.6, z: 6.2, yaw: 0 };

// ================================================================ solid things of the house as outlines
/** Convex outline (seen from above) of points x, z. */
export function outline(pts) {
  const a = [...pts].sort((p, q) => p[0] - q[0] || p[1] - q[1]), half = (l) => { const h = []; for (const p of l) { while (h.length > 1 && (h.at(-1)[0] - h.at(-2)[0]) * (p[1] - h.at(-2)[1]) - (h.at(-1)[1] - h.at(-2)[1]) * (p[0] - h.at(-2)[0]) <= 1e-9) h.pop(); h.push(p); } h.pop(); return h; };
  return Float64Array.from([...half(a), ...half(a.reverse())].flatMap((p) => [p[0], p[1]]));
}
const _t = { x: 0, y: 0, z: 0 }, _q = { x: 0, y: 0, z: 0, w: 1 };
/**
 * The Rapier colliders of the house as things to drive against. What stands is measured once. skip(rec) -> true: not this one (the car itself, what lies in it).
 * loose(rec) -> kilograms of a thing that flies away, 0: it stands like a wall. ground(x, z, out): what lies no higher than 20 cm over it everywhere is no wall (the slab of the driveway, which falls 30 cm, is higher at its upper end than the car at its lower one).
 */
export class Solids {
  constructor(phys, { skip = () => false, loose = () => 0, ground = null } = {}) { this.ground = ground; this.under = {}; this.phys = phys; this.skip = skip; this.loose = loose; this.known = new WeakMap(); this.half = { x: 1, y: 1.4, z: 1 }; this.at = { x: 0, y: 0, z: 0 }; this.seen = 0; this.list = null; this.each = (c) => { this.take(c); return true; }; }
  /** What is within r of a place. Asked in every step, so the search itself (some 100 colliders) is only done again after half a metre or ten steps; in between only what moves is looked at. */
  near(x, y, z, r, list) {
    if (this.kept === undefined || this.age++ > 9 || r > this.kept.r || Math.abs(x - this.kept.x) + Math.abs(z - this.kept.z) > 0.5) {
      this.age = 0; const k = (this.kept = { x, z, r, l: [] }); this.list = k.l; this.at.x = x; this.at.y = y + 1; this.at.z = z; this.half.x = this.half.z = r + 0.55; this.phys.world.collidersWithAabbIntersectingAabb(this.at, this.half, this.each);
    } else for (const o of this.kept.l) if (o.moves) { const c = o.c; if (!c.isValid()) { o.gone = true; continue; } if (o.fresh || !(c.parent()?.isSleeping?.() ?? false)) { this.measure(c, o); o.fresh = false; } o.gone = false; }
    for (const o of this.kept.l) list.push(o); return list;
  }
  /** Ask again at once: the car was put somewhere, or things were taken in or out. */
  forget() { this.kept = undefined; }
  take(c) {
    let o = this.known.get(c); if (o && !o.moves) { if (!o.flat && c.isEnabled()) this.list.push(o); return; } if (!c.isEnabled() || c.isSensor()) return; const r = o ? o.rec : this.phys.recs.get(c.handle); if (!r || r.kind === 'pick' || r.kind === 'player' || this.skip(r)) return; const fixed = r.kind === 'static' && !(c.parent()?.isKinematic?.() ?? false);
    if (!o) this.known.set(c, (o = { p: null, x: 0, z: 0, r: 0, y0: 0, y1: 0, m: 0, rec: r, gone: false, moves: !fixed, fresh: false, flat: false, c }));
    if (!this.measure(c, o)) { o.flat = true; return; } if (o.flat) return; o.m = r.kind === 'prop' || r.kind === 'shard' ? this.loose(r) : 0; o.gone = false; o.fresh = true; this.list.push(o);
  }
  measure(c, o) {
    const t = c.translation(_t), q = c.rotation(_q), type = c.shapeType(), turn = (x, y, z) => { const { x: a, y: b, z: d, w } = q, tx = 2 * (b * z - d * y), ty = 2 * (d * x - a * z), tz = 2 * (a * y - b * x); return [x + w * tx + (b * tz - d * ty) + t.x, z + w * tz + (a * ty - b * tx) + t.z, y + w * ty + (d * tx - a * tz) + t.y]; };
    let pts = null; if (type === 1 || type === 12) { const h = c.halfExtents(); pts = []; for (let i = 0; i < 8; i++) pts.push(turn(i & 1 ? h.x : -h.x, i & 2 ? h.y : -h.y, i & 4 ? h.z : -h.z)); }
    else if (type === 10 || type === 2 || type === 11) { const R = c.radius(), H = c.halfHeight() + (type === 2 ? R : 0), up = turn(0, 1, 0), stands = Math.abs(up[2] - t.y) > 0.97; if (stands) { o.p = null; o.x = t.x; o.z = t.z; o.r = R; o.y0 = t.y - H; o.y1 = t.y + H; return true; } pts = []; for (let i = 0; i < 16; i++) { const a = (i / 8) * Math.PI; pts.push(turn(Math.cos(a) * R, i < 8 ? H : -H, Math.sin(a) * R)); } }
    else if (type === 0) { const R = c.radius(); o.p = null; o.x = t.x; o.z = t.z; o.r = R; o.y0 = t.y - R; o.y1 = t.y + R; return true; }
    else { let v = null; try { v = c.vertices?.(); } catch { v = null; } if (!v?.length || v.length > 6000) return false; pts = []; for (let i = 0; i < v.length; i += 3) pts.push(turn(v[i], v[i + 1], v[i + 2])); }
    o.y0 = Infinity; o.y1 = -Infinity; for (const p of pts) { if (p[2] < o.y0) o.y0 = p[2]; if (p[2] > o.y1) o.y1 = p[2]; } o.p = outline(pts); if (!o.moves && this.ground && pts.length < 400) { const u = this.under; o.flat = pts.every((p) => this.ground(p[0], p[1], u) && p[2] < u.y + 0.2); } return o.p.length >= 6;
  }
}
