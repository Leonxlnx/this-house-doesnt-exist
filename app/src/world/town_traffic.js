// Three cars that go slowly round the made neighbourhood (town.js draws them: two calls for the whole town, these cars are in them).
// They keep to the right lane, brake in time for the driven car, for somebody on foot, for each other and for whatever else is told to them, never go through any of it,
// and after a while they pull out round something that stays where it is if the other lane is free. While nobody is outside they do not exist.
import * as THREE from 'three';
import { LOOP, centreAt, edge, groundAt, metresAt } from './town_ground.js';
import { outline } from './town.js';

const LANE = 1.95, HALF = 2.35, WIDE = 0.95, HARD = 7, SOFT = 2.6, LOOK = 34, SPEED = [7.4, 9.2], TAU = Math.PI * 2, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const KINDS = [['sedan', [0.367, 0.38, 0.387]], ['minivan', [0.018, 0.032, 0.075]], ['hatch', [0.19, 0.008, 0.007]]];       // the paints of the parked ones (app/town.mjs)

const _e = {}, round = (m) => { m %= LOOP.length; return m > LOOP.length / 2 ? m - LOOP.length : m < -LOOP.length / 2 ? m + LOOP.length : m; };
/**
 * The cars that stand at the curbs of our lane reach 65 to 80 cm into the line a car drives on. Whoever passes one moves over to the middle in time, 55 cm beside it; where one stands on either side
 * only one car at a time gets through (narrow). list: [{ x, z, yaw, half, wide }] in three axes, those in driveways are left out.
 */
export class Parked {
  constructor(list = []) {
    this.cars = []; for (const o of list) { const q = edge(o.x, -o.z, _e), m = metresAt(o.x, -o.z); if (m === null || !q.road || q.e > 0.3 || Math.abs(q.d) < 1.6) continue; const wide = o.wide ?? 0.95; this.cars.push({ ...o, half: o.half ?? 2.35, wide, m, side: q.d > 0 ? 1 : -1, off: clamp(Math.abs(q.d) - wide - 0.55 - 0.93, 0, LANE) }); }
    const l = []; for (const a of this.cars) for (const b of this.cars) { const d = round(b.m - a.m); if (a.side < 0 && b.side > 0 && Math.abs(d) < 21) { const m = round(a.m + d / 2), h = Math.abs(d) / 2 + 9; l.push([m - h, m + h]); } }
    l.sort((a, b) => a[0] - b[0]); this.narrow = []; for (const [a, b] of l) { const z = this.narrow.at(-1); if (z && a - z.to < 14) z.to = Math.max(z.to, b); else this.narrow.push({ from: a, to: b, m: 0, h: 0 }); } for (const z of this.narrow) { z.m = (z.from + z.to) / 2; z.h = (z.to - z.from) / 2; }       // two that are closer than 14 m are one: nobody could wait between them
  }
  /** Metres left of the middle of the road (side 1, right: -1) for a car that drives on that side at m. */
  lane(side, m) { let a = LANE; for (const p of this.cars) if (p.side === side && p.off < a) { const d = Math.abs(round(m - p.m)) - p.half - 3.2, k = d <= 0 ? 1 : d >= 10 ? 0 : 1 - (d / 10) ** 2 * (3 - d / 5); a = Math.min(a, LANE + (p.off - LANE) * k); } return side * a; }
}

export class Traffic {
  /** more(): other things on the road, [{ x, z, yaw, half, wide }] (the car that passes our house). say(what, car): horn. */
  constructor(town, { more = () => [], horn = () => {}, parked = () => [] } = {}) {
    this.town = town; this.sys = town.sys; this.more = more; this.horn = horn; this.parked = parked; this.park = new Parked(); this.on = false; this.p = { x: 0, y: 0, heading: 0 }; this.q = { x: 0, y: 0, heading: 0 }; this.g = {}; this.things = []; this.pool = []; this.n = 0;
    this.cars = KINDS.map(([model, tint], k) => ({ k, model, tint, dir: k === 1 ? -1 : 1, m: 0, v: 0, want: SPEED[0] + (k * 0.9), off: 0, side: 1, roll: 0, stood: 0, honk: 0, gap: 99, x: 0, z: 0, y: 0, yaw: 0, brakes: false, lean: 0, half: HALF, wide: WIDE, solid: { p: new Float64Array(8), y0: 0, y1: 1.5, cx: 0, cz: 0, R: 2.6, m: 0, moves: true, gone: false, what: 'traffic' } })); town.cars = this.cars;
  }
  /** Out of sight of whoever comes out of the house, a third of the round apart from each other. */
  begin() {
    const e = this.sys.car?.driving ? { x: this.sys.car.x, z: this.sys.car.z } : this.sys.camera.position, at = metresAt(e.x, -e.z) ?? 0; this.seen = -1; this.stand(); this.on = true; this.cars.forEach((c, i) => { c.m = at + 170 + (i * (LOOP.length - 300)) / 2.2; c.v = c.want; c.off = -c.dir * LANE; c.side = 1; c.stood = 0; c.gap = 99; c.lean = 0; this.place(c, 0); });
  }
  /** The parked cars, read again when their number has changed: whoever drives off at once is on the street before it is loaded. */
  stand() { const l = this.parked(); if (l.length !== this.seen) { this.seen = l.length; this.park = new Parked(l); } }
  end() { this.on = false; for (const c of this.cars) { this.town.park(c.k); c.solid.R = -1e9; } }
  /** Where the lane of this car is d metres ahead. */
  ahead(c, d, off = c.off) { return centreAt(c.m + c.dir * d, this.p, off); }
  place(c, dt) {
    const p = centreAt(c.m, this.p, c.off); c.x = p.x; c.z = -p.y; const h = p.heading + (c.dir < 0 ? Math.PI : 0); c.yaw = h + Math.PI / 2 + c.lean * c.dir; const s = Math.sin(c.yaw), k = Math.cos(c.yaw), a = groundAt(c.x + s * 1.35, -(c.z + k * 1.35), this.g).z, b = groundAt(c.x - s * 1.35, -(c.z - k * 1.35), this.g).z; c.y = (a + b) / 2;
    c.roll = (c.roll + (c.v * dt) / 0.33) % TAU; const n = centreAt(c.m + c.dir * 2.7, this.q, c.off), turn = Math.atan2(Math.sin(n.heading - p.heading), Math.cos(n.heading - p.heading)); this.town.drive(c.k, c.model, c.tint, c.x, c.y, c.z, c.yaw, Math.atan2(a - b, 2.7), c.roll, turn * 1.1 * c.dir, c.brakes); const o = c.solid; outline(o.p, c.x, c.z, c.yaw, 0.93, HALF); o.cx = c.x; o.cz = c.z; o.R = 2.6; o.y0 = c.y; o.y1 = c.y + 1.5;
    const u = this.town.u, P = u.uBeamP.value[c.k]; P.set(c.x + s * 2.3, c.y + 0.68, c.z + k * 2.3, 1); u.uBeamD.value[c.k].set(s, -0.03, k).normalize();
  }
  /** Everything a car has to stop for, as round things of 1 m in a row along its length. */
  gather() {
    const l = this.things; let n = 0; const put = (x, z, r, who) => { const o = (l[n] ??= {}); o.x = x; o.z = z; o.r = r; o.who = who; n++; }, long = (x, z, yaw, half, wide, who) => { const s = Math.sin(yaw), k = Math.cos(yaw), a = Math.max(0, half - wide); for (const d of [-a, 0, a]) put(x + s * d, z + k * d, wide, who); }, { sys } = this, c = sys.car, e = sys.camera.position;
    if (c && (c.driving || Math.hypot(c.x - e.x, c.z - e.z) < 300)) { long(c.x, c.z, c.yaw, 2.42, 0.98, c); const v = c.driving ? c.speed ?? 0 : 0; if (Math.abs(v) > 0.4) for (const t of [0.6, 1.2]) long(c.x + Math.sin(c.yaw) * v * t, c.z + Math.cos(c.yaw) * v * t, c.yaw, 2.42, 0.98, c); } if (!c?.driving && sys.world.roomAt(e) === null) put(e.x, e.z, 0.45, 'person'); for (const o of this.park.cars) long(o.x, o.z, o.yaw, o.half, o.wide, o); for (const o of this.more()) long(o.x, o.z, o.yaw, o.half ?? 2.3, o.wide ?? 0.95, o); for (const o of this.cars) long(o.x, o.z, o.yaw, HALF, WIDE, o); l.length = n; return l;
  }
  /** Free metres in front of the bumper on one side of the road (1 left, -1 right), up to `far`. from < 0: what is beside and behind it counts as well. */
  free(c, side, far, from = 0.6) {
    const l = this.things, near = this.pool; near.length = 0; for (const o of l) if (o.who !== c && Math.hypot(o.x - c.x, o.z - c.z) < far + 6) near.push(o); if (!near.length) return far;
    for (let d = from; d < far + HALF; d += 0.9) { const to = this.park.lane(side, c.m + c.dir * d), p = this.ahead(c, d, from < 0 || side !== Math.sign(c.off) ? to : c.off + (to - c.off) * Math.min(1, Math.max(0, d) / 9)); for (const o of near) { const dx = o.x - p.x, dz = o.z + p.y; if (Math.hypot(dx, dz) < o.r + WIDE + 0.35 && (d > HALF || from < 0 || dx * Math.sin(c.yaw) + dz * Math.cos(c.yaw) > 0)) return Math.max(0, d - HALF - o.r * 0.6); } } return far;
  }
  /** Metres to the place where it has to wait because somebody comes through between two parked cars, or far. */
  waits(c, far) {
    const me = this.sys.car; for (const z of this.park.narrow) {
      const into = (m, dir) => -dir * round(m - z.m) - z.h, e = into(c.m, c.dir); if (e < 0 || e > far) continue;             // e: metres to its beginning, negative inside
      for (const o of this.cars) { if (o === c || o.dir === c.dir) continue; const q = into(o.m, o.dir); if (q > -2 * z.h - 3 && (q < 0 || (q < 25 && (q < e || (q === e && o.k < c.k))))) return e; }
      if (me?.driving && Math.abs(me.speed ?? 0) > 0.4) { const m = metresAt(me.x, -me.z); if (m !== null) { const h = centreAt(m, this.q, 0).heading + Math.PI / 2, dir = Math.cos(me.yaw - h) * me.speed > 0 ? 1 : -1, q = into(m, dir); if (dir !== c.dir && q > -2 * z.h - 3 && q < Math.min(30, e + 6)) return e; } }
    } return far;
  }
  update(dt, shown) {
    if (shown !== this.on) { if (shown) this.begin(); else this.end(); } if (!this.on || !(dt > 0)) return; if (this.n % 90 === 89) this.stand(); this.gather(); this.n++;
    for (const c of this.cars) {
      const mine = -c.dir; if ((this.n + c.k) % 3 === 0 || c.gap < 6) { c.gap = Math.min(this.free(c, c.side > 0 ? mine : -mine, LOOK), (c.held = c.side > 0 ? this.waits(c, LOOK) : LOOK)); if (c.side > 0 && c.stood > 6 && this.free(c, -mine, 34) > 31 && this.waits(c, LOOK) >= LOOK) { c.side = -1; c.stood = 0; } else if (c.side < 0 && Math.abs(c.off - this.park.lane(-mine, c.m)) < 0.5 && this.free(c, mine, 13, -5.5) >= 13) c.side = 1; }
      const n = centreAt(c.m + c.dir * 9, this.q, 0).heading, a = centreAt(c.m, this.p, 0).heading, bend = Math.abs(Math.atan2(Math.sin(n - a), Math.cos(n - a))) / 9, quick = Math.min(c.want, bend > 0.012 ? Math.sqrt(1.3 / bend) : 99, c.side < 0 ? 4.5 : 99, Math.abs(this.park.lane(mine, c.m + c.dir * 6)) < 1.5 ? 5.6 : 99), room = c.gap - (c.side > 0 && Math.abs(c.off - this.park.lane(mine, c.m)) < 0.5 ? 4.2 : 1.5), may = room <= 0 ? 0 : Math.sqrt(2 * SOFT * room), to = Math.min(quick, may), was = c.v;
      const need = c.v > 0.1 && room < (c.v * c.v) / (2 * SOFT) ? Math.min(HARD, (c.v * c.v) / Math.max(0.3, 2 * room)) : SOFT; c.v = to < c.v ? Math.max(to, c.v - Math.max(need, SOFT) * dt) : Math.min(to, c.v + 1.4 * dt); if (c.gap < 0.25) c.v = 0; if (c.v < 0.03 && to < 0.05) c.v = 0;
      c.brakes = c.v < was - 0.2 * dt || c.v === 0; if (c.v < 0.2) { c.stood += dt; c.honk = c.held < LOOK ? 0 : c.honk + dt; if (c.honk > 9) { c.honk = -8; this.horn(c); } } else { c.honk = Math.max(0, c.honk - dt); if (c.v > 1) c.stood = 0; }
      const goal = this.park.lane(c.side > 0 ? mine : -mine, c.m + c.dir * 1.5), step = clamp((goal - c.off) * 1.6, -1, 1) * Math.min(2.2, c.v * 0.75) * dt; c.off += step; c.lean = c.v > 0.3 ? Math.atan2(step / dt, c.v) : c.lean * 0.98; c.m = (c.m + c.dir * c.v * dt + LOOP.length) % LOOP.length; this.place(c, dt);
    }
  }
}
