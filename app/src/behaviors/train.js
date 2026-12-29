// Wooden train set (blender/assets/kids/train.py, track.py). {"behavior": "train"} sits on the engine, tracks and wagons need nothing.
//
// Click on the engine: the motor runs. On rails the engine and the wagons that hang on its magnets are led along the line of the tracks (kinematic
// bodies, they push light things and carry what lies in them). Off the rails they are ordinary bodies with wheels: grip on two axles, magnets
// between them. So the train runs over the end of an open track onto the floor, and a hand can take any part of it at any time.
// Tracks: a peg in its slot holds the next piece (a joint that a hand undoes); a piece that is let go next to a fitting open end clicks on. A vehicle that is let go on the rails stands in the groove.
//
// Data: engine and wagons hs.train {half: middle to magnet, base: middle to axle, motor}; tracks hs.track {z: groove, len, r + arc | rise}.
// Line of a track in its own axes (three): slot end at +Z, peg end at -Z, a curve bends to -X.
import * as THREE from 'three';
import { clamp, sound, toward, UP, v3 } from './use_common.js';

const SPEED = 0.19;                                  // m/s on the level: battery engines of wooden sets do 0.15 to 0.25
const SLOWEST = 0.06, FASTEST = 0.27, GRADE = 1.9;   // uphill and downhill: speed times 1 - GRADE * slope, the steepest place of the ramp is 0.33
const GAIN = 0.30, BRAKE = 0.55, COAST = 0.16;       // m/s2: motor, motor off (the gears hold it), a wagon alone
const REACH = 3.2;                                   // m around the engine in which tracks belong to it
const JOIN = 0.014, STEP = 0.008, ALONG = Math.cos(0.33);   // two ends are one line: sideways and lengthways, height, direction (19 degrees)
const HOLDS = [0.004, 0.004, Math.cos(0.16)], SLIPS = 0.006;  // a peg is in its slot: gap, height, direction; and the error at which it has come out
const PULL = 0.9, SPRING = 60, DAMP = 1.45, LOSE = 0.015;   // magnets: N, N/m, N s/m, m. A wagon of 50 g on a spring of 60 N/m needs 1.45 for half critical damping
const ACROSS = 0.3, SOFT = 0.12;                     // sideways a magnet sits at the end of a lever and moves only a fifth of the mass: a third of the spring, a tenth of the damping
const GRIP = 0.35, SIDE = 0.5, ROLL = 0.02;          // share of the weight: rubber on the driven axle, wheels sideways, wheels rolling
const G = 9.81, LIGHT = 0.075;                       // kg the engine pushes aside; heavier things stop it: friction 0.45 times weight is then more than its grip
const ALONE = 40, ROUND = 240;                       // s until the motor switches itself off: off the rails or stuck, on a closed line
const TRACK = /^train track/, WAGON = /^train wagon/, ENGINE = /^train engine/;

const _a = v3(), _b = v3(), _c = v3(), _d = v3(), _e = v3(), _x = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4(), AHEAD = v3(0, 0, 1);
const live = (r) => !!r?.body?.isValid?.();
/** Puts a thing somewhere, a few millimetres from where it lay. Rapier keeps the contacts of boxes that hardly move and would lift it back onto the neighbour it rested on: off and on again forgets them. */
const put = (phys, r, p, q) => { phys.place(r.node, p, q); for (const c of r.colliders ?? []) if (c.isEnabled()) { c.setEnabled(false); c.setEnabled(true); } phys.wakeAround?.(r.body, 0.02); };
const upright = (r, least) => _x.copy(UP).applyQuaternion(r.q1).y > least;

// ================================================================ the line
/** Points of a track in the world, slot end first. */
function lineOf(r) {
  const t = r.hs.track ?? guess(r), z = t.z ?? 0.0093, L = t.len, out = [];
  if (t.r) { const A = (t.arc * Math.PI) / 180, n = 8; for (let i = 0; i <= n; i++) { const a = (i / n - 0.5) * A; out.push(v3(t.r * Math.cos(a) - t.r, z, -t.r * Math.sin(a))); } }
  else if (t.rise) { const n = 12, low = Math.max(0, -t.rise); for (let i = 0; i <= n; i++) { const k = i / n; out.push(v3(0, z + low + t.rise * k * k * (3 - 2 * k), (0.5 - k) * L)); } }
  else out.push(v3(0, z, L / 2), v3(0, z, -L / 2));
  for (const p of out) p.applyQuaternion(r.q1).add(r.p1); return out;
}
/** Tracks of family_things.py carry no data: a curve has three colliders, a straight one is as long as its box. */
function guess(r) { return (r.colliders?.length ?? 1) > 1 ? { z: 0.0093, r: 0.182, arc: 45 } : { z: 0.0093, len: 2 * Math.max(r.bh?.x ?? 0.07, r.bh?.z ?? 0.07) }; }
/** The two ends of a piece: where, and the way out of it. Exact, not from the last two points: those are 3 degrees off on a curve. */
function endsOf(r, pts) { const t = r.hs.track ?? guess(r), a = t.r ? (t.arc * Math.PI) / 360 : 0, way = (z) => v3(-Math.sin(a), 0, z * Math.cos(a)).applyQuaternion(r.q1); return [{ p: pts[0], out: way(1) }, { p: pts[pts.length - 1], out: way(-1) }]; }
const meets = (a, b, far = JOIN, high = STEP, along = ALONG) => Math.abs(a.p.y - b.p.y) < high && Math.hypot(a.p.x - b.p.x, a.p.z - b.p.z) < far && a.out.dot(b.out) < -along;

class Path {
  /** seq: [{piece, back}] in the direction of travel. */
  constructor(seq, loop) {
    this.pieces = new Set(seq.map((e) => e.piece.rec)); this.loop = loop; this.pts = []; this.at0 = [0];
    for (const { piece, back } of seq) for (const p of back ? [...piece.pts].reverse() : piece.pts) if (!this.pts.length || p.distanceTo(this.pts[this.pts.length - 1]) > 2e-5) this.pts.push(p);
    if (loop) this.pts.push(this.pts[0]); for (let i = 1; i < this.pts.length; i++) this.at0.push(this.at0[i - 1] + this.pts[i].distanceTo(this.pts[i - 1])); this.length = this.at0[this.at0.length - 1];
    this.poses = [...this.pieces].map((r) => [r, r.p1.clone(), r.q1.clone()]);
  }
  wrap(s) { return this.loop ? ((s % this.length) + this.length) % this.length : s; }
  /** Shortest way from s to t along the line. */
  from(s, t) { let d = t - s; if (this.loop) { d %= this.length; if (d > this.length / 2) d -= this.length; else if (d < -this.length / 2) d += this.length; } return d; }
  /** Point at s; before the start and behind the end the line goes straight on. */
  point(s, out) {
    s = this.wrap(s); const { at0, pts } = this; let lo = 0, hi = at0.length - 2; while (lo < hi) { const k = (lo + hi + 1) >> 1; if (at0[k] <= s) lo = k; else hi = k - 1; }
    return out.lerpVectors(pts[lo], pts[lo + 1], (s - at0[lo]) / Math.max(1e-6, at0[lo + 1] - at0[lo]));
  }
  /** Nearest place on the line: {s, side: metres beside it, high: metres above it, along: unit vector}. */
  find(p) {
    let best = null, d = 1e9; for (let i = 0; i + 1 < this.pts.length; i++) {
      const a = this.pts[i], b = this.pts[i + 1], l = this.at0[i + 1] - this.at0[i]; if (l < 1e-6) continue; _a.subVectors(b, a).divideScalar(l); const t = clamp(_b.subVectors(p, a).dot(_a), 0, l), e = _b.copy(a).addScaledVector(_a, t).distanceToSquared(p);
      if (e < d) { d = e; best = { s: this.at0[i] + t, side: Math.hypot(_b.x - p.x, _b.z - p.z), high: p.y - _b.y, along: _a.clone() }; }
    }
    return best;
  }
  /** Has somebody moved a piece? */
  broken() { return this.poses.some(([r, p, q]) => !live(r) || r.held || r.p1.distanceToSquared(p) > 4e-7 || Math.abs(r.q1.dot(q)) < 0.99998); }
}

/** All tracks that lie the right way up near a point: [{rec, pts, ends}]. */
function tracksNear(phys, p, except = null) {
  const out = []; for (const r of phys.props) if (r !== except && live(r) && !r.held && TRACK.test(r.hs?.name ?? '') && r.p1.distanceToSquared(p) < REACH * REACH && upright(r, 0.985)) { const pts = lineOf(r); out.push({ rec: r, pts, ends: endsOf(r, pts) }); } return out;
}
/** The line through the piece under a point, in the direction `ahead`. Null when nothing is there. */
function pathAt(phys, p, ahead, { side = 0.008, high = 0.010, turn = 0.97 } = {}) {
  const all = tracksNear(phys, p); let start = null, near = 1e9, hit = null;
  for (const t of all) { const f = new Path([{ piece: t, back: false }], false).find(p); if (!f || f.side > side || f.high > high || f.high < -0.006 || Math.abs(f.along.dot(ahead)) < turn) continue; if (f.side < near) { near = f.side; start = t; hit = f; } }
  if (!start) return null; const back = hit.along.dot(ahead) < 0, seq = [{ piece: start, back }], used = new Set([start]); let loop = false;
  const next = (e) => { let b = null, d = 1e9; for (const t of all) for (let k = 0; k < 2; k++) if ((!used.has(t) || t === start) && t.ends[k] !== e && meets(e, t.ends[k])) { const x = e.p.distanceTo(t.ends[k].p); if (x < d) { d = x; b = [t, k]; } } return b; };
  for (let e = start.ends[back ? 0 : 1]; ;) { const n = next(e); if (!n) break; if (n[0] === start) { loop = n[1] === (back ? 1 : 0); break; } used.add(n[0]); seq.push({ piece: n[0], back: n[1] === 1 }); e = n[0].ends[1 - n[1]]; }
  if (!loop) for (let e = start.ends[back ? 1 : 0]; ;) { const n = next(e); if (!n || n[0] === start) break; used.add(n[0]); seq.unshift({ piece: n[0], back: n[1] === 0 }); e = n[0].ends[1 - n[1]]; }
  return new Path(seq, loop);
}

// ================================================================ a vehicle
class Car {
  constructor(sys, r) {
    const t = r.hs.train ?? (ENGINE.test(r.hs.name ?? '') ? { half: 0.0431, base: 0.0235 } : { half: 0.0381, base: 0.0205 }); this.sys = sys;          // without data: the engine and the wagon of small/family_*
    this.rec = r; this.half = t.half; this.base = t.base; this.motor = !!t.motor || ENGINE.test(r.hs.name ?? '');
    this.mode = 'idle'; this.s = 0; this.v = 0; this.dir = 1; this.link = false; this.force = 0; this.away = 0;        // link: hangs on the vehicle in front of it
    // the wheels are the boxes that reach down to the rails
    this.wheels = (r.colliders ?? []).filter((c) => { const h = c.halfExtents?.(), p = c.translationWrtParent?.(), q = c.rotationWrtParent?.(); if (!h || !p) return false; _q.set(q?.x ?? 0, q?.y ?? 0, q?.z ?? 0, q?.w ?? 1); let e = 0; for (const [k, a] of [['x', _a.set(1, 0, 0)], ['y', _b.set(0, 1, 0)], ['z', _c.set(0, 0, 1)]]) e += Math.abs(a.applyQuaternion(_q).y) * h[k]; return p.y - e < 0.0035; });
    this.rub = this.wheels.map((c) => [c.friction(), c.frictionCombineRule()]);
  }
  get ok() { return live(this.rec); }
  /** Direction of travel. */
  ahead(out) { return out.copy(AHEAD).multiplyScalar(this.dir).applyQuaternion(this.rec.q1); }
  /** A magnet in the world: end 1 in front, -1 behind. */
  magnet(end, out) { return out.set(0, 0.0165, end * this.dir * this.half).applyQuaternion(this.rec.q1).add(this.rec.p1); }
  speedAt(p, out) { const l = this.rec.lv, w = this.rec.wv; _x.subVectors(p, this.rec.p1); return out.crossVectors(w, _x).add(l); }
  slide(on) { const C = this.sys.RAPIER.CoefficientCombineRule; this.wheels.forEach((c, i) => { if (!c.isValid()) return; c.setFriction(on ? 0.02 : this.rub[i][0]); c.setFrictionCombineRule(on ? C.Min : this.rub[i][1]); c.setEnabled(false); c.setEnabled(true); }); }        // off and on again: Rapier keeps the friction of contacts that exist
  toRail(s) {
    this.s = s; if (this.mode === 'rail') return; if (this.mode === 'free') this.slide(false); this.mode = 'rail'; this.last = null; this.lastQ = null; const b = this.rec.body; for (const c of this.wheels) if (c.isValid()) c.setEnabled(false); this.sys.physics.wakeAround?.(b, 0.02);
    b.setBodyType(this.sys.RAPIER.RigidBodyType.KinematicPositionBased, true);
  }
  /** Back to an ordinary body with the speed it has. */
  loosen() {
    if (this.mode !== 'rail' || !this.ok) return; const b = this.rec.body; this.ahead(_a); b.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); for (const c of this.wheels) if (c.isValid()) c.setEnabled(true);
    b.setLinvel({ x: _a.x * this.v, y: _a.y * this.v, z: _a.z * this.v }, true); const w = this.turning ?? 0; b.setAngvel({ x: 0, y: Math.abs(w) < 4 ? w : 0, z: 0 }, true); this.sys.physics.active?.add(this.rec); this.sys.physics.wakeAround?.(b, 0.03);
  }
  toFree() { if (this.mode === 'free') return; this.loosen(); this.mode = 'free'; if (this.ok) { this.slide(true); this.rec.body.wakeUp(); } }
  toIdle() { if (this.mode === 'idle') return; const was = this.mode; this.loosen(); this.mode = 'idle'; if (was === 'free' && this.ok) { this.slide(false); this.rec.body.wakeUp(); } }

  /** Stands on the line: both axles on it, the frame between them. */
  pose(path, h, first = false) {
    path.point(this.s + this.base, _a); path.point(this.s - this.base, _b); const p = _c.addVectors(_a, _b).multiplyScalar(0.5), z = _a.sub(_b).normalize(); if (this.dir < 0) z.negate();
    _x.crossVectors(UP, z).normalize(); _e.crossVectors(z, _x); _q.setFromRotationMatrix(_m.makeBasis(_x, _e, z)); const r = this.rec, b = r.body, phys = this.sys.physics;
    // q and -q are the same pose, but Rapier takes the way from one to the other for a whole turn in one step (750 rad/s): what stands in the wagon was shot out of it. So always the one on the side of the last step
    if (_q.dot(this.last ? this.lastQ : _q2.copy(b.rotation())) < 0) _q.set(-_q.x, -_q.y, -_q.z, -_q.w);
    if (first) return { p: p.clone(), q: _q.clone() }; _d.copy(AHEAD).applyQuaternion(r.q1); this.turning = Math.asin(clamp(_d.z * z.x - _d.x * z.z, -1, 1)) / Math.max(h, 1e-3);
    // Rapier may or may not count led bodies as moving: when it does not, the picture is kept up to date here
    if (this.last && r.p1.distanceToSquared(this.last) > 1e-10) { r.p0.copy(r.p1); r.q0.copy(r.q1); r.p1.copy(this.last); r.q1.copy(this.lastQ); } b.setNextKinematicTranslation(p); b.setNextKinematicRotation(_q); (this.last ??= v3()).copy(p); (this.lastQ ??= new THREE.Quaternion()).copy(_q); phys.active?.add(r); return null;
  }

  /** Wheels on a floor. want: speed of the motor, or null when it only rolls. */
  roll(h, want) {
    const { rec: r, sys } = this, phys = sys.physics, m = r.mass; if (!upright(r, 0.8)) return 0; const f = this.ahead(v3()), side = v3().crossVectors(UP, f).normalize(); let down = 0;
    for (const k of [1, -1]) {
      const p = v3(0, 0.0020, k * this.base * this.dir).applyQuaternion(r.q1).add(r.p1), hit = phys.raycast(_a.set(p.x, p.y + 0.006, p.z), _b.set(0, -1, 0), 0.0135, { exclude: r.node }); if (!hit) continue; down++;
      const v = this.speedAt(p, v3()), lat = v.dot(side), lon = v.dot(f), w = (m / 2) * G * h, js = clamp(-lat * m * 0.35, -SIDE * w, SIDE * w); let jl;
      if (want === null) jl = clamp(-lon * m * 0.5, -ROLL * w, ROLL * w); else jl = clamp((want - lon) * m * 0.5, -GRIP * w, GRIP * w);
      phys.impulse(r.node, { x: side.x * js + f.x * jl, y: f.y * jl, z: side.z * js + f.z * jl }, p);
    }
    return down;
  }
}

// ================================================================ the behaviour, on the engine
export default {
  name: 'train',
  setup(node, hs, sys) {
    Object.assign(this, { node, hs, sys, on: false, cars: [], path: null, v: 0, ran: 0, look: 0, seen: 0, stall: 0, hum: null, fresh: [], shape: null, wagons: [], off: [], pegs: [], pegged: 0, shoved: new WeakMap(), dragged: 0 });
    const E = sys.events; if (E?.on) this.off = [E.on('grab', (e) => this.taken(e?.node)), E.on('drop', (e) => this.dropped(e?.node, !!e?.thrown))];
  },
  get rec() { return this.sys.physics?.byNode?.get?.(this.node) ?? null; },
  get me() { return this.cars.find((c) => c.motor && c.rec.node === this.node) ?? null; },

  prompt(ev) { return ev?.held && !ev.tool ? null : this.on ? 'Stop the train' : 'Start the train'; },
  interact(kind, ev) { if (kind !== 'use' || (ev?.held && !ev.tool)) return false; if (this.on) this.stop(); else this.start(); return true; },

  start() { const r = this.rec; if (!live(r)) return; this.on = true; this.ran = 0; this.stall = 0; this.click(1.0); if (!this.cars.length || this.me?.mode === 'idle') this.couple(); },
  stop() { if (!this.on) return; this.on = false; this.click(0.85); },
  click(rate) { this.sys.audio?.play?.('button_down', { at: this.node, gain: 0.30, rate: 1.5 * rate }); },

  /** Looks what hangs together: the engine, the line under it, the wagons on its magnets. */
  couple() {
    const r = this.rec, phys = this.sys.physics; if (!live(r)) return; const old = this.cars; this.cars = []; const me = old.find((c) => c.rec === r) ?? new Car(this.sys, r); me.dir = 1; me.link = false; this.cars = [me]; this.path = null; this.stall = 0; this.blocked = false; for (const c of old) if (c !== me) c.toIdle(); if (r.held) { me.toIdle(); me.mode = 'held'; return; }
    const path = pathAt(phys, r.p1, me.ahead(v3())), f = path?.find(r.p1), on = f && (path.loop || (f.s - me.base > -0.002 && f.s + me.base < path.length + 0.002)); if (on) { this.path = path; me.v = this.v; me.toRail(f.s); } else me.toFree(); this.chain(old);
  },
  /** Wagons whose magnet touches the last or the first vehicle. */
  chain(old = []) {
    this.wagons = [...this.sys.physics.props].filter((r) => live(r) && WAGON.test(r.hs?.name ?? '') && r.p1.distanceToSquared(this.cars[0].rec.p1) < REACH * REACH);
    for (let more = true; more;) { more = false; for (const r of this.wagons) { if (r.held || this.cars.some((c) => c.rec === r)) continue; if (this.hook(old.find((c) => c.rec === r) ?? new Car(this.sys, r))) { more = true; break; } } }
  },
  /** Joins one vehicle to an end of the train when it is there and points the same way. */
  hook(car) {
    const front = this.cars[0], back = this.cars[this.cars.length - 1]; if (!car.ok || !upright(car.rec, 0.9)) return false;
    for (const [end, to] of [[-1, back], [1, front]]) {
      const a = to.magnet(end, v3()), f = to.ahead(v3()), was = car.dir; car.dir = 1; if (car.ahead(_a).dot(f) < 0) car.dir = -1; if (car.ahead(_a).dot(f) < 0.93) { car.dir = was; continue; } const b = car.magnet(-end, v3()); if (a.distanceTo(b) > 0.012) { car.dir = was; continue; }
      if (end < 0) { car.link = true; this.cars.push(car); } else { to.link = true; car.link = false; this.cars.unshift(car); }
      let s = null; if (this.path && to.mode === 'rail') { s = to.s + end * (to.half + car.half + 0.0004); if (!this.path.loop && (s - car.base < -0.002 || s + car.base > this.path.length + 0.002)) s = null; }
      car.v = to.mode === 'rail' ? this.v : 0; if (s !== null) car.toRail(s); else car.toFree(); return true;
    }
    return false;
  },

  // ---------------------------------------------------------------- pegs
  /** Joins all pieces that lie peg in slot: a ball joint in the middle of the gap, without contacts between the two (the boxes of a curve reach 3 mm over its end and would lift the neighbour). The line stays together when something bumps into it, and moves as one when a foot pushes it. */
  peg() {
    const phys = this.sys.physics, R = this.sys.RAPIER, r = this.rec; if (!r || !R?.JointData?.spherical) return; const all = tracksNear(phys, r.p1);
    for (let i = 0; i < all.length; i++) for (let k = i + 1; k < all.length; k++) for (let m = 0; m < 2; m++) {
      const a = all[i], b = all[k], u = a.ends[m], v = b.ends[1 - m]; if (!meets(u, v, ...HOLDS) || this.pegs.some((e) => (e.a === a.rec && e.b === b.rec && e.m === m))) continue;
      const at = (q) => v3().addVectors(u.p, v.p).multiplyScalar(0.5).sub(q.p1).applyQuaternion(_q.copy(q.q1).invert()), la = at(a.rec), lb = at(b.rec); try { const j = phys.world.createImpulseJoint(R.JointData.spherical(la, lb), a.rec.body, b.rec.body, false); j.setContactsEnabled?.(false); this.pegs.push({ a: a.rec, b: b.rec, m, la, lb, j }); } catch (e) { this.sys.report?.('train pegs', e); return; }
    }
  },
  unpeg(which) { this.pegs = this.pegs.filter((e) => { if (!which(e)) return true; try { if (e.j?.isValid?.()) this.sys.physics.world.removeImpulseJoint(e.j, true); } catch { /* its body is gone */ } return false; }); },
  /** Pieces that were taken away, lifted or torn off. */
  loosePegs() { this.unpeg((e) => !live(e.a) || !live(e.b) || e.a.held || e.b.held || _a.copy(e.la).applyQuaternion(e.a.q1).add(e.a.p1).distanceTo(_b.copy(e.lb).applyQuaternion(e.b.q1).add(e.b.p1)) > SLIPS); },

  // ---------------------------------------------------------------- hands
  taken(node) {
    if (!node) return; this.unpeg((e) => e.a.node === node || e.b.node === node); this.fresh = this.fresh.filter((f) => f.rec.node !== node); const i = this.cars.findIndex((c) => c.rec.node === node); if (i < 0) { if (this.path && [...this.path.pieces].some((r) => r.node === node)) this.look = 0; return; }
    const c = this.cars[i], rest = this.cars[i + 1]; if (rest) rest.link = false; c.link = false; c.toIdle(); this.sys.audio && c.v > 0.02 && sound(this.sys, 'coin', c.rec.p1, 0.35, 0.8); if (c.motor) c.mode = 'held'; else this.cars.splice(i, 1);
  },
  dropped(node, thrown) {
    const r = this.sys.physics?.byNode?.get?.(node); if (!live(r)) return; const n = r.hs?.name ?? '', engine = node === this.node; if (!engine && !TRACK.test(n) && !WAGON.test(n)) return; if (r.p1.distanceToSquared(this.rec?.p1 ?? r.p1) > REACH * REACH) return;
    const me = this.me; if (engine && me?.mode === 'held') { me.mode = 'idle'; if (this.on) me.toFree(); else if (this.cars.length === 1) this.quit(); } if (!thrown) this.fresh.push({ rec: r, t: 0 });
  },
  /** Something was just put down: a track finds its neighbour, a vehicle its groove. True when it is done with. */
  settle(f) {
    const { rec: r } = f; if (!live(r) || r.held) return true; if (r.lv.length() > 0.35 && f.t < 1.4) return false; if (!upright(r, 0.93)) return f.t > 1.4;
    return TRACK.test(r.hs.name) ? this.snapTrack(r) || f.t > 1.4 : this.snapCar(r) || f.t > 1.4;
  },
  snapTrack(r) {
    const phys = this.sys.physics, ends = endsOf(r, lineOf(r)), all = tracksNear(phys, r.p1, r); let best = null, d = 0.030;
    for (const t of all) for (let k = 0; k < 2; k++) {                                                  // the slot takes a peg, the peg a slot
      const to = t.ends[k], mine = ends[1 - k], x = Math.hypot(to.p.x - mine.p.x, to.p.z - mine.p.z); if (x > d || Math.abs(to.p.y - mine.p.y) > 0.014 || to.out.dot(mine.out) > -0.90) continue;
      if (all.some((o) => o !== t && o.ends.some((e) => meets(to, e)))) continue; d = x; best = { to, mine };
    }
    if (!best) return false; const { to, mine } = best, yaw = (v) => Math.atan2(v.x, v.z), turn = yaw(_a.copy(to.out).negate()) - yaw(mine.out);
    // upright, turned about the vertical by what is missing, then moved so that the ends meet with 0.7 mm between them
    _x.copy(UP).applyQuaternion(r.q1); const q = new THREE.Quaternion().setFromUnitVectors(_x, UP).multiply(r.q1).premultiply(_q2.setFromAxisAngle(UP, turn)), at = v3().subVectors(mine.p, r.p1).applyQuaternion(_q.copy(r.q1).invert()).applyQuaternion(q), p = to.p.clone().addScaledVector(to.out, 0.0007).sub(at); p.y += 0.0002;
    if (this.cars.some((c) => c.mode === 'rail' && Math.hypot(c.rec.p1.x - p.x, c.rec.p1.z - p.z) < 0.10)) return false; put(phys, r, p, q); sound(this.sys, 'brick_on', p, 0.9, 0.62); this.again = true; this.peg(); return true;
  },
  snapCar(r) {
    const phys = this.sys.physics; if (this.cars.some((c) => c.rec === r && c.mode === 'rail')) return true; const own = this.cars.find((c) => c.rec === r) ?? new Car(this.sys, r); own.dir = 1; const f = own.ahead(v3()), path = pathAt(phys, r.p1, f, { side: 0.014, high: 0.016, turn: 0.90 }); if (!path) return false;
    const hit = path.find(r.p1); let s = path.loop ? hit.s : clamp(hit.s, own.base + 0.004, Math.max(own.base + 0.004, path.length - own.base - 0.004));
    // not into the next vehicle: the magnets pull it to them, or it stands behind them
    for (const o of phys.props) { if (o === r || !live(o) || !(WAGON.test(o.hs?.name ?? '') || ENGINE.test(o.hs?.name ?? '')) || o.p1.distanceToSquared(r.p1) > 0.03) continue; const n = path.find(o.p1); if (n.side > 0.008 || Math.abs(n.high) > 0.01) continue; const apart = own.half + (o.hs.train?.half ?? 0.0381) + 0.0004, d = path.from(n.s, s); if (Math.abs(d) < apart + 0.012) s = n.s + Math.sign(d || 1) * apart; }
    if (!path.loop && (s < own.base || s > path.length - own.base)) return false; own.s = s; const { p, q } = own.pose(path, 0.01, true); put(phys, r, p, q); sound(this.sys, 'stick', p, 0.5, 0.8); sound(this.sys, 'coin', p, 0.12, 0.7);
    if (r.node === this.node && this.on) { for (const c of this.cars) if (c !== own) c.toIdle(); if (own.mode === 'free') own.toIdle(); this.v = 0; this.couple(); } else if (this.path) this.chain(); return true;
  },

  // ---------------------------------------------------------------- every step
  fixed(dt) {
    const phys = this.sys.physics; if (this.fresh.length) this.fresh = this.fresh.filter((f) => { f.t += dt; return f.t < 0.12 || !this.settle(f); });
    if (!this.cars.length) return; const h = Math.min(dt, 1 / 60); this.cars = this.cars.filter((c) => c.ok); const me = this.me; if (!me) { this.quit(); return; }
    this.ran += h; if (this.path && (this.again || (this.look -= h) <= 0)) { this.look = 0.25; const moved = !this.again && this.path.broken(); this.dragged = moved ? this.dragged + 1 : 0; if (this.again || moved) this.relay(); this.again = false; }
    if (this.on && this.ran > (me.mode === 'rail' && this.path?.loop ? ROUND : ALONE)) this.stop();
    const rail = this.cars.filter((c) => c.mode === 'rail'), driven = me.mode === 'rail';
    if (rail.length && this.path) {
      const f = rail[0], slope = this.slope(rail); let want = 0; if (driven && this.on) want = clamp(SPEED * (1 - GRADE * slope), SLOWEST, FASTEST);
      if (driven) { if ((this.seen -= h) <= 0) { this.seen = 0.06; this.probe(f, rail); } if (this.blocked) { want = 0; this.v = Math.min(this.v, 0.004); this.stall += h; if (this.stall > 6) this.stop(); } else this.stall = Math.max(0, this.stall - h / 2); this.v = toward(this.v, want, (want > this.v ? GAIN : BRAKE) * h); }
      else { let F = 0, m = 0; for (const c of rail) { F += c.force; m += c.rec.mass; } this.v = clamp(this.v + (F / Math.max(m, 0.02) - G * slope) * h, 0, 0.6); this.v = toward(this.v, 0, COAST * h); }
      for (const c of rail) { c.v = this.v; c.s += this.v * h; if (!this.path.loop && c.s + c.base > this.path.length) { c.toFree(); continue; } c.pose(this.path, h); }
    }
    for (const c of this.cars) c.force = 0; this.magnets(h);
    for (const c of this.cars) if (c.mode === 'free') { const down = c.roll(h, c.motor ? (this.on ? SPEED : 0) : null); c.away = c.rec.lv.length() < 0.012 ? c.away + h : 0; if (!down && c !== me) c.away += h * 0.5; }
    this.rest(me);
  },
  /** Rise per metre under the vehicles on the line. */
  slope(rail) { let y = 0, m = 0; for (const c of rail) { this.path.point(c.s + c.base, _a); this.path.point(c.s - c.base, _b); y += ((_a.y - _b.y) / (2 * c.base)) * c.rec.mass; m += c.rec.mass; } return m ? y / m : 0; },
  /** The magnets between neighbours. A vehicle on the line keeps the sum of its forces for its speed, a free one is pulled. */
  magnets(h) {
    const { cars } = this; for (let i = 1; i < cars.length; i++) {
      const a = cars[i - 1], b = cars[i]; if (!b.link || (a.mode === 'rail' && b.mode === 'rail') || a.mode === 'held') continue; const pa = a.magnet(-1, v3()), pb = b.magnet(1, v3()), d = v3().subVectors(pa, pb), gap = d.length();
      if (gap > LOSE) { b.link = false; continue; } const va = a.speedAt(pa, v3()), vb = b.speedAt(pb, v3()), f = b.ahead(v3()), w = va.sub(vb), dl = d.dot(f), wl = w.dot(f), F = d.addScaledVector(f, -dl).multiplyScalar(SPRING * ACROSS).addScaledVector(w.addScaledVector(f, -wl), DAMP * SOFT).addScaledVector(f, dl * SPRING + wl * DAMP), l = F.length(); if (l > PULL) F.multiplyScalar(PULL / l);
      for (const [c, p, k] of [[b, pb, 1], [a, pa, -1]]) { if (c.mode === 'rail') c.force += k * F.dot(c.ahead(_a)); else if (c.mode === 'free') this.sys.physics.impulse(c.rec.node, { x: F.x * k * h, y: clamp(F.y * k * h, -2e-4, 2e-4), z: F.z * k * h }, p); }
    }
  },
  /** What is in front of the train: a wagon is taken along, light things are pushed, anything else stops it. */
  probe(f, rail) {
    const phys = this.sys.physics, R = this.sys.RAPIER; this.blocked = this.dragged > 2; if (!this.path) return;                 // three quarters of a second and the rails still move: it pushes against something that hangs on them
    for (const r of this.wagons) {
      if (!live(r) || r.held || this.cars.some((c) => c.rec === r) || r.p1.distanceToSquared(f.rec.p1) > 0.02) continue; const n = this.path.find(r.p1); if (n.side > 0.009 || Math.abs(n.high) > 0.012) continue; const half = r.hs.train?.half ?? 0.0381, d = this.path.from(f.s, n.s); if (d < 0 || d > f.half + half + 0.002) continue;
      const c = new Car(this.sys, r); c.dir = 1; if (c.ahead(_a).dot(f.ahead(_b)) < 0) c.dir = -1; if (c.ahead(_a).dot(_b) < 0.9) continue; const s = f.s + f.half + half + 0.0004; if (!this.path.loop && s + c.base > this.path.length) continue;
      const m = rail.reduce((x, k) => x + k.rec.mass, 0); this.v *= m / (m + r.mass); f.link = true; c.link = false; this.cars.unshift(c); c.v = this.v; c.toRail(s); sound(this.sys, 'coin', r.p1, 0.5, 0.75); return;
    }
    if (!this.on || !R?.Cuboid) return; this.shape ??= new R.Cuboid(0.0115, 0.0200, 0.0100); this.path.point(f.s + f.half + 0.0120, _a); f.ahead(_b); _q.setFromUnitVectors(AHEAD, _b); const at = { x: _a.x, y: _a.y + 0.0300, z: _a.z }, hits = new Set();
    phys.world.intersectionsWithShape(at, _q, this.shape, (c) => { const r = phys.recs?.get?.(c.handle); if (r && !this.path.pieces.has(r) && !this.cars.some((k) => k.rec === r)) hits.add(r); else if (!r) hits.add(c); return hits.size < 8; }, R.QueryFilterFlags?.EXCLUDE_SENSORS);
    let jam = false; for (const r of hits) if (!r.mass || r.held || r.kind !== 'prop' || r.mass > LIGHT) this.blocked = true; else { if (this.v > 0.05 && r.lv.dot(_b) < 0.35 * this.v) jam = true; if (this.v > 0.03) this.shove(r, f); }
    this.jam = jam ? (this.jam ?? 0) + 1 : 0; if (this.jam > 5) this.blocked = true;                       // light, but something behind it holds it: a third of a second and the wheels stop
  },
  /** A light thing on the rails is thrown aside, to the side where its middle lies already. Only pushed it would catch on the end of the next piece and drag the whole line along. */
  shove(r, f) {
    const now = this.sys.time ?? 0; if (now - (this.shoved.get(r) ?? -9) < 0.25) return; this.shoved.set(r, now); const z = f.ahead(v3()), x = v3().crossVectors(UP, z).normalize(), c = v3().copy(r.bc ?? _x.set(0, 0, 0)).applyQuaternion(r.q1).add(r.p1).sub(f.rec.p1).dot(x), s = Math.abs(c) > 0.001 ? Math.sign(c) : r.id & 1 ? 1 : -1, m = r.mass;
    this.sys.physics.impulse(r.node, { x: m * (x.x * s * 0.30 + z.x * 0.16), y: m * 0.42, z: m * (x.z * s * 0.30 + z.z * 0.16) });
  },
  /** A piece of the line was moved: look again what is under the wheels. */
  relay() {
    const rail = this.cars.filter((c) => c.mode === 'rail'); this.path = null; if (!rail.length) return; const lead = rail.find((c) => c.motor) ?? rail[0], path = pathAt(this.sys.physics, lead.rec.p1, lead.ahead(v3()), { side: 0.010, high: 0.012, turn: 0.95 });
    for (const c of rail) { const n = path?.find(c.rec.p1); if (!n || n.side > 0.010 || Math.abs(n.high) > 0.012 || (!path.loop && (n.s - c.base < -0.004 || n.s + c.base > path.length + 0.001))) { c.toFree(); continue; } c.s = n.s; } this.path = path;
    if (path) { const on = this.cars.filter((c) => c.mode === 'rail'); for (let i = 1; i < on.length; i++) if (on[i].link) on[i].s = path.wrap(on[i - 1].s - on[i - 1].half - on[i].half - 0.0004); }          // no gaps from the new measuring
  },
  /** Vehicles that nobody drives or pulls any more are ordinary things again. */
  rest(me) {
    const still = !this.on && this.v < 0.002; if (me.mode === 'rail' ? still : me.mode !== 'held' && !this.on && this.cars.every((c) => c.mode !== 'rail' || this.v < 0.002) && (me.mode === 'idle' || me.away > 0.3)) { this.quit(); return; }
    const k = this.cars.indexOf(me); let a = k, b = k; while (a > 0 && this.cars[a].link) a--; while (b + 1 < this.cars.length && this.cars[b + 1].link) b++;          // what still hangs on the engine
    const drop = this.cars.filter((c, i) => (i < a || i > b) && (c.mode === 'free' ? c.away > 0.25 : c.mode === 'rail' && me.mode !== 'rail' && this.v < 0.002)); if (drop.length) { for (const c of drop) c.toIdle(); this.cars = this.cars.filter((c) => !drop.includes(c)); }
    if (me.mode === 'held' && !this.on && this.cars.length === 1) this.quit();
  },
  quit() { for (const c of this.cars) c.toIdle(); this.cars = []; this.path = null; this.v = 0; this.stall = 0; this.blocked = false; },

  // ---------------------------------------------------------------- sound
  update(dt = 1 / 60) {
    if ((this.pegged += dt) > 0.5) { this.pegged = 0; this.loosePegs(); if (!this.laid && this.rec) { this.laid = true; this.peg(); } }
    const a = this.sys.audio, run = this.on || this.v > 0.02; if (!run) { if (this.hum) { this.hum.stop?.(0.15); this.hum = null; } return; } const me = this.me; if (!this.hum && a?.loop) this.hum = a.loop('train_set', { at: this.node, gain: 0 }) ?? null; if (!this.hum) return;
    const held = !me || me.mode === 'held', v = me?.mode === 'free' ? me.rec.lv.length() : this.v; this.hum.gain = this.on ? (held ? 0.16 : this.blocked ? 0.24 : 0.30 + 0.5 * v) : 0.5 * v; this.hum.rate = this.on ? (held ? 1.22 : this.blocked ? 0.72 : 0.80 + 1.1 * v) : 0.6 + 1.2 * v;
  },
  dispose() { this.on = false; this.quit(); this.unpeg(() => true); this.hum?.stop?.(0.05); this.hum = null; for (const f of this.off) f?.(); this.off = []; this.fresh = []; },
};
