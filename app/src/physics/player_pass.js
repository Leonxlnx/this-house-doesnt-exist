// Getting through: the person turns the shoulders in a narrow place, slips round the edge of a door frame or a corner instead of standing against it, and a door that he walks against opens.
// Nobody aims for the middle of a doorway, one looks at what lies behind it. player.js asks before() in every step and tells about doors it touches with touch().
// Switched off with ?no=pass (as it was until 27 Dec).
import * as THREE from 'three';
import { keepShape } from './units.js';

/** Metres: half the width of somebody who goes through sideways, how far ahead one sees the frame coming, and how far one steps to the side for a way through. */
const SLIM = 0.165, AHEAD = 0.34, REACH = 0.3, STEP = 0.05;
/** m/s to the side; seconds the shoulders stay turned after the narrow place; seconds against a door before it opens away from one, and towards one; and the longest he waits for it to go past him. */
const SIDE = 0.95, TURNED = 0.35, PUSH = 0.05, PULL = 0.15, WAIT = 2;
/** Doors one walks through, by feel; others by their name. Fridges, cabinets and lids are nothing one walks through. */
const FEELS = new Set(['door_int', 'door_front', 'door_slider']), NAMES = /(cupboard|shower|screen|closet|store) door|gate/i;
const NOROT = { x: 0, y: 0, z: 0, w: 1 }, _p = new THREE.Vector3(), _d = new THREE.Vector3(), _t = new THREE.Vector3(), _q = new THREE.Quaternion(), _r = new THREE.Quaternion(), clamp = (x, a, b) => (x < a ? a : x > b ? b : x);

export class Pass {
  /** me: {phys, R, world, flags, groups, solid(rec), heavy(rec), at() -> {x, y, z, height, step, radius}} */
  constructor(me) {
    this.me = me; this.shapes = new Map(); this.doors = new WeakMap(); this.met = { collider: null, time_of_impact: 0, witness1: { x: 0, y: 0, z: 0 }, witness2: { x: 0, y: 0, z: 0 }, normal1: { x: 0, y: 0, z: 0 }, normal2: { x: 0, y: 0, z: 0 } };
    /** 0 shoulders square, 1 turned. x, z: speed to the side now, gx, gz: where that is going. */
    this.slim = 0; this.x = 0; this.z = 0; this.gx = 0; this.gz = 0; this.left = 0; this.narrow = 0; this.on = null; this.pressed = 0; this.seen = -99; this.way = { j: null, t: 0, x: 0, z: 0, dx: 0, dz: 0, home: 0, best: 9, held: 0 }; this.touching = 0;
    this.stays = (c) => { const r = me.phys.recs.get(c.handle); return me.solid(r) && !(r.kind === 'prop' && !me.heavy(r)) && !(r.kind === 'joint' && !r.joint.locked && this.door(r.joint)); };
  }
  /** Is this a door somebody walks through? */
  door(j) {
    let d = this.doors.get(j); if (d !== undefined) return d; d = false; const c = j.bc, h = j.bh;
    if (c && h && h.y > 0.7 && j.kind !== 'rotary' && (j.angular ? Math.abs(j.A.y) > 0.9 : Math.abs(j.A.y) < 0.1) && (FEELS.has(j.feel?.name) || NAMES.test(j.name ?? ''))) d = c.y - h.y < 0.3; this.doors.set(j, d); return d;
  }
  shape(r, long) { const key = Math.round(r * 1000) * 1000 + Math.round(long * 100); let s = this.shapes.get(key); if (!s) this.shapes.set(key, (s = keepShape(new this.me.R.Capsule(Math.max(long / 2 - r, 0.005), r)))); return s; }
  /** Metres a body of half the width r can go from a place along (dx, dz), at most far. 0: it does not even stand there. Doors and light things do not count. */
  far(x, z, dx, dz, far, r = SLIM) {
    const { me } = this, a = me.at(), hit = me.world.castShape(_p.set(x, a.y + (a.height + a.step) / 2, z), NOROT, _d.set(dx, 0, dz), this.shape(r, a.height - a.step), 0, far, true, me.flags, me.groups, undefined, undefined, this.stays, this.met); return hit ? hit.time_of_impact : far;
  }
  /**
   * The nearest way past what stands in the way: metres to the right (negative: left), 0 straight on with turned shoulders, null when there is none.
   * door: only when it is an opening, with something on its other side as well; the corner of a table only counts for who already touches it.
   */
  gap(x, z, dx, dz, door) {
    const near = this.far(x, z, dx, dz, 0.6), need = Math.max(0.45, near + 0.3), rx = -dz, rz = dx; if (near >= 0.6) return 0;
    const right = this.far(x, z, rx, rz, REACH + 0.01), left = this.far(x, z, -rx, -rz, REACH + 0.01);
    for (let o = STEP; o <= REACH + 1e-6; o += STEP) for (const s of [1, -1]) {
      if ((s > 0 ? right : left) < o) continue; if (this.far(x + rx * o * s, z + rz * o * s, dx, dz, need) < need - 1e-3) continue;
      if (door) { let other = false; for (const more of [0.35, 0.6, 0.85, 1.1]) if (this.far(x + rx * (o + more) * s, z + rz * (o + more) * s, dx, dz, need, 0.05) < need - 1e-3) { other = true; break; } if (!other) continue; } return (o + 0.02) * s;
    }
    return null;
  }
  /** Before the body moves. wish: where he wants to go (m/s), going: he walks on his feet. blocked: seconds he has not got on. */
  before(h, wish, going, blocked) {
    const { me } = this, l = Math.hypot(wish.x, wish.z); this.narrow = Math.max(0, this.narrow - h); this.left = Math.max(0, this.left - h); if (!this.left) this.gx = this.gz = 0;
    if (this.way.j) { const w = this.way; w.t -= h / (me.phys.sys?.loop?.pace ?? 1); if (w.t <= 0 || !going) this.passed(); }          // in the time of the door: with slow pictures he moves faster than the world (core/loop.js)
    this.homeward(h, wish, l, going);
    if (going && l > 0.3 && !this.way.j && this.way.home <= 0 && (me.phys.every(4) || (blocked > 0 && me.phys.every(2)))) {
      const a = me.at(), dx = wish.x / l, dz = wish.z / l, touch = blocked > 0, near = this.far(a.x, a.z, dx, dz, AHEAD, a.radius);
      if (near < AHEAD - 1e-3) {
        const g = this.gap(a.x, a.z, dx, dz, !touch); if (g !== null) { this.narrow = TURNED; if (g !== 0) { const v = touch ? SIDE : clamp((Math.abs(g) * l) / Math.max(near, 0.05), 0.3, SIDE); this.gx = -dz * Math.sign(g) * v; this.gz = dx * Math.sign(g) * v; this.left = Math.min(Math.abs(g) / v + 0.01, 0.3); } else { this.left = 0; this.gx = this.gz = 0; } }
      }
    }
    if (this.x || this.z || this.gx || this.gz) { const k = 1 - Math.exp(-h * 26); this.x += (this.gx - this.x) * k; this.z += (this.gz - this.z) * k; if (Math.abs(this.x) + Math.abs(this.z) < 4e-3 && !this.gx && !this.gz) this.x = this.z = 0; }
    const was = this.slim; if (this.narrow > 0) this.slim = Math.min(1, this.slim + h * 9);
    else if (this.slim > 0) { const a = me.at(); if (me.phys.every(4) ? this.stand(a, a.radius + 0.012) : this.slim < 1) this.slim = Math.max(0, this.slim - h * 4); } return was !== this.slim;
  }
  stand(a, r) { return !this.me.world.intersectionWithShape(_p.set(a.x, a.y + (a.height + a.step) / 2, a.z), NOROT, this.shape(r, a.height - a.step), this.me.flags, this.me.groups, undefined, undefined, (c) => this.me.solid(this.me.phys.recs.get(c.handle))); }

  /**
   * He walks against a door. point: where, n: from him into it. Away from him it opens at once, so that he does not even get slower; towards him after a moment, and he steps back for it (back()).
   * Who stands behind an open leaf and has the wall before him only pushes it.
   */
  touch(j, point, n, h, wish) {
    const { me } = this, l = Math.hypot(wish.x, wish.z); if (l < 0.3 || j.locked || !this.door(j) || (n.x * wish.x + n.z * wish.z) / l < 0.45) return; const tick = me.phys.stepCount; if (tick - this.seen > 16) this.pressed = 0; else if (tick === this.seen) this.pressed -= h; this.on = j; this.seen = tick; this.pressed += h;
    if (j.angular) {
      const to = j.motor ? j.motor.to - j.q : 0, opens = to > 0.02; if (j.open01 > 0.93 || j.hand || to < -0.02) return; _t.set(point.x - j.P.x, 0, point.z - j.P.z).cross(j.A).negate(); const away = _t.x * wish.x + _t.z * wish.z > 0; if (this.pressed < (away || opens ? PUSH : PULL) || (away && opens)) return;
      const a = me.at(), dx = wish.x / l, dz = wish.z / l, w = this.way; if (!away && this.gap(a.x, a.z, dx, dz, false) === null) return; if (!away && !opens && j.open01 > 0.12 && this.caught(j, a)) { j.target(j.lo / j.unit, { speed: 1.9 / j.arm / j.scale, force: 60 }); this.pressed = 0; return; }
      if (!opens) j.target(j.hi / j.unit, { speed: ((away ? Math.max(1.9, l * 1.5) : 1.5) / j.arm) / j.scale, force: 90 }); this.pressed = 0; if (away) return; w.j = j; w.t = WAIT; if (w.home <= 0) { w.x = a.x; w.z = a.z; w.dx = dx; w.dz = dz; } w.home = 0;          // who has not come back to his line yet keeps it
      return;
    }
    if (this.pressed < PULL || j.motor) return; const a = me.at(), s = (a.x - j.P.x) * j.A.x + (a.z - j.P.z) * j.A.z, c = _t.copy(j.bc).applyQuaternion(j.Q), mid = c.x * j.A.x + c.z * j.A.z, half = j.bh.x + a.radius, end = [j.hi, j.lo].find((q) => Math.abs(s - mid - q) > half - 0.12); if (end === undefined || Math.abs(end - j.q) < 0.05) return; j.target(end / j.unit, { speed: 1.1, force: 160 }); this.pressed = 0;
  }
  /** Behind him is a wall: the leaf cannot get past him, so he shuts it first and has it in front of him. */
  caught(j, a) { const x = a.x - j.P.x, z = a.z - j.P.z, d = Math.hypot(x, z), need = j.arm + SLIM + 0.03 - d; return d > 0.05 && need > 0.1 && this.far(a.x, a.z, x / d, z / d, need) < need - 0.12; }
  /** The door is past him. Then he goes on along the line he came on, not beside it; unless something stands on it, the open leaf itself for example (primary bedroom: he pressed against its edge for 0.8 s). */
  passed() { const w = this.way; w.j = null; w.home = 1.4; w.best = 9; w.held = 0; }
  homeward(h, wish, l, going) {
    const w = this.way; if (w.j || w.home <= 0) return; w.home -= h; if (!going || l < 0.3 || (wish.x * w.dx + wish.z * w.dz) / l < 0.8) { w.home = 0; return; } const a = this.me.at(), off = (w.x - a.x) * -w.dz + (w.z - a.z) * w.dx; if (Math.abs(off) < w.best - 0.004) { w.best = Math.abs(off); w.held = 0; } else w.held += h; if (Math.abs(off) < 0.02 || w.held > 0.12) { w.home = 0; return; }
    const v = clamp(off * 5, -SIDE, SIDE); this.gx = -w.dz * v; this.gz = w.dx * v; this.left = 0.05; this.narrow = TURNED;
  }
  /** Will the leaf still sweep over the place where he stands? */
  before_leaf(j, x, z, d) {
    _t.copy(j.bc).applyQuaternion(_q.copy(j.Q).multiply(_r.setFromAxisAngle(j.axis, j.q))); const s = Math.sign(j.A.y), at = Math.atan2((_t.z * x - _t.x * z) * s, _t.x * x + _t.z * z), half = Math.asin(Math.min(1, (SLIM + 0.03) / d)); return at > -half && at < j.hi - j.q + half;
  }
  /** While a door comes towards him he steps out of its circle and stands there until it has gone past: the wish, or that. Returns true when it was changed. */
  back(wish) {
    const { j, t } = this.way; if (!j) return false; if (!j.motor && !j.hand && !j.locked && j.open01 < 0.86 && t > 0.3) j.target(j.hi / j.unit, { speed: 1.5 / j.arm / j.scale, force: 90 });      // the hand lets go of a leaf that is held up for 0.7 s (joints.js), here by his own body: then it only crept open (front door, half open)
    const slow = Math.abs(j.v) < 0.15 && t < WAIT - 0.45; if (slow && j.open01 > 0.12) { j.target(j.lo / j.unit, { speed: 1.6 / j.arm / j.scale, force: 60 }); this.way.j = null; return false; }      // between the leaf and the wall: it cannot get past him, so he shuts it and has it in front of him
    const a = this.me.at(), x = a.x - j.P.x, z = a.z - j.P.z, d = Math.hypot(x, z); if (j.open01 > 0.86 || d < 0.05 || j.locked || j.hand || !this.before_leaf(j, x, z, d)) { this.passed(); return false; } this.narrow = TURNED;
    if (d > j.arm + SLIM + 0.03) { if (slow) { this.passed(); return false; } wish.set(0, 0, 0); } else wish.set((x / d) * 1.35, 0, (z / d) * 1.35); return true;
  }
}
