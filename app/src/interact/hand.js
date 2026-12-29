// The thing in the hand. It stays a normal body in the physics world: a hand with limited strength pulls it to where it should be,
// so it bumps into things, a bowl keeps its fruit, a chair hangs and swings, and a throw has the speed the hand gave it.
import * as THREE from 'three';
import { G as BITS, GROUPS, groups } from '../physics/groups.js';
import { Tumble, catchable, planThrow } from '../behaviors/tumble.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const RAD = Math.PI / 180, G = 9.81, UP = new THREE.Vector3(0, 1, 0), AXIS_X = new THREE.Vector3(1, 0, 0), AXIS_Z = new THREE.Vector3(0, 0, 1);
/** Strength of an arm: newtons at the hand, newton metres in the wrist. Two hands help with heavy things. */
const FORCE = 45, FORCE_PER_KG = 16, FORCE_MAX = 260, WRIST = 7;
const NEAR = 0.24, FAR = 1.25, SPEED = 3.2, FASTEST = 7;
/** So far behind the hand (m) for so long (s) and it slips out of the fingers: a quick turn with a heavy pan, a jerk. */
const SLIP = 0.5, SLIP_TIME = 0.35;                     // from 1.5 kg on, and only when one whirls round: a quick look over the shoulder loses nothing
/** How fast the hand itself moves a thing to where it holds it: speed and acceleration. A bowl with something in it is moved gently, nothing may hop out. */
const MOVE = { speed: 2.2, accel: 26 }, GENTLE = { speed: 1, accel: 3 };
/** With something loose lying on it (a mug on a tray, apples in a bowl) the arms even out the steps and the turns of the person: at most so many m/s². */
const EVEN = 34, KEEP = 42;                              // KEEP: what lies on it is taken along with this much, a person tilts the tray against every push. More than that and it does slide off
/** With something loose on it the arms follow the look with at most this speed and acceleration (rad): the tray swings round behind a quick glance. */
const ROUND = { speed: 5, accel: 22 };

/** What comes out of a full shelf, a drawer or a carton passes its loose neighbours, not the house: so the milk does not drag the juice off the shelf and no egg breaks on its own carton. */
/** The upper edge of what one holds stays this far below the point one looks at (tangent of the angle), and it fills at most this part of half the picture: a quarter of its height. */
const CROSS = 0.045, FILL = 0.5;
/** How far from the eye small things are held at most, metres: an arm that is not quite stretched. */
const ARM_LONG = 0.85;
/** What stops the hand, and what a thing must not be put into. SIDE: so far beside the spot it may stand instead. */
const HARD = groups(BITS.ASK, BITS.STATIC | BITS.JOINT), FULL = groups(BITS.ASK, BITS.STATIC | BITS.JOINT | BITS.CONTROL | BITS.PROP | BITS.SHARD), SIDE = 0.12;
const LEAVING = groups(BITS.HELD, BITS.STATIC | BITS.JOINT | BITS.CONTROL | BITS.ASK), LEAVE = 0.9;
const DRAWER = groups(BITS.HELD, BITS.ASK), led = (c) => c.collisionGroups() === LEAVING || c.collisionGroups() === DRAWER;          // a tray full of cutlery on its way out of the drawer: its rim is under the edge of the counter, there it caught and everything in it fell out

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _e = new THREE.Vector3(), _va = new THREE.Vector3(), _ra = new THREE.Vector3(), _w = new THREE.Vector3(), _J = new THREE.Vector3(), _L = new THREE.Vector3(), _T = new THREE.Vector3();
const _m = new THREE.Matrix4(), DOWN = new THREE.Vector3(0, -1, 0), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion(), _yaw = new THREE.Quaternion(), _K = new THREE.Matrix3(), _x = new THREE.Vector3();
const _r = new THREE.Vector3(), _u = new THREE.Vector3(), _f = new THREE.Vector3(), _h = new THREE.Vector3(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1);
const _qa = new THREE.Quaternion(), _qb = new THREE.Quaternion(), _qc = new THREE.Quaternion(), _mb = new THREE.Matrix4(), _mc = new THREE.Matrix4(), _md = new THREE.Matrix4();

export class Hand {
  constructor(sys) {
    this.sys = sys; this.rec = null; this.node = null;
    this.anchor = new THREE.Vector3();                                    // the grabbed point, in the frame of the thing
    this.last = new THREE.Vector3(); this.follows = false;                // where the hand was one picture ago; false: just taken, no speed yet
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3();       // where the hand is and how it moves, world
    this.quat = new THREE.Quaternion(); this.quatTo = new THREE.Quaternion();
    this.rel = new THREE.Quaternion();                                    // how the thing is held, relative to the direction the person faces
    this.offset = new THREE.Vector3(); this.offsetTo = new THREE.Vector3(); this.offsetV = new THREE.Vector3();   // right, up, forward of the eye
    this.lids = []; this.loose = false; this.close = false; this.tiltTo = 0; this.tilt = 0; this.charge = 0; this.mode = 'hold'; this.lift = 0; this.lost = 0; this.ahead = 0; this.back = 0; this.age = 0; this.motion = MOVE;   // back: how far a wall pushes the hand towards the person
    this.place = { pos: new THREE.Vector3(), quat: new THREE.Quaternion(), p0: new THREE.Vector3(), q0: new THREE.Quaternion(), t: 0, T: 0.3, up: 0, exact: false }; this.from = { on: null, node: null, m: new THREE.Matrix4() };   // from: the thing it stood on or in, and its pose there
    this.arms = 1; this.dangles = false; this.throwing = { dir: new THREE.Vector3(), speed: 0, step: 0, steps: 9, spin: new THREE.Vector3(), under: false }; this.slip = 0; this.heavy = 0; this.auto = true; this.face = 0; this.lean = 0; this.low = 0; this.near = 0; this.turned = 1; this.byHand = false; this.was = new THREE.Quaternion(); this.goal0 = new THREE.Vector3(); this.goal1 = new THREE.Vector3(); this.turn0 = new THREE.Quaternion(); this.turn1 = new THREE.Quaternion(); this.yawV = 0; this.swing = 0; this.fresh = false;   // auto: the height comes from the outline of the thing (below); face 1: it keeps its face to the eye also when one looks up or down; turned 0..1: from how it was taken to how it is held
    this.eyeWas = new THREE.Vector3();
    this.outer = { y: 0, tall: 0, back: 0, far: 1 }; this.on = []; this.spots = new Map(); this.swift = new Map(); this.level = new THREE.Vector3(0, 1, 0); this.beat = 0; this.mid = new THREE.Vector3(); this.half3 = new THREE.Vector3(); this.pts = null;   // on: what lies in or on it; mid, half3: the box around it and them, in its own frame
    this.right = new THREE.Vector3(); this.up = new THREE.Vector3(); this.front = new THREE.Vector3();
    if (sys.physics?.tell) void this.tumble;   /* before the first room settles */ this.inertia = new THREE.Vector3(); this.frame = new THREE.Quaternion();   // principal moments, and their axes in the frame of the thing
  }
  get active() { return !!this.rec; }
  /** What loose things do by themselves lives next to the hand, because the hand gets every step and every picture. */
  get tumble() { return (this.sys.tumble ??= new Tumble(this.sys)); }
  /** Small things are held in the hand, big ones at the spot where they were grabbed. */
  get small() { return this.rec.radius < 0.24 && this.rec.mass < 4; }

  // ---------------------------------------------------------------- taking and letting go
  take(rec, point = null) {
    const phys = this.sys.physics, b = rec?.body; if (!b || this.rec) return false;
    const pl = this.sys.player, hs = rec.hs ?? {}, grip = hs.grip ?? {}; this.rec = rec; this.node = rec.node; this.grip = grip; rec.held = true;
    phys.wakeAround?.(b, 0.04); for (const c of rec.colliders ?? []) c.setCollisionGroups(GROUPS.held); b.enableCcd(true); this.gravity = b.gravityScale(); b.setGravityScale(0, true);   // its weight is applied together with the pull, see fixed()
    if (!(b.mass() > 0)) b.recomputeMassPropertiesFromColliders?.();       // a body that was switched off (crowd.js, panes.js) weighs nothing until the next step
    const t = b.translation(), r = b.rotation(), f = b.principalInertiaLocalFrame(); _q.set(r.x, r.y, r.z, r.w); this.quat.copy(_q); this.inertia.copy(b.principalInertia()); this.frame.set(f.x, f.y, f.z, f.w);
    // what one holds is in the middle in front of one. So it is held at its own middle; only what is too heavy to lift hangs where it was grabbed
    this.dangles = !this.small && !!point && rec.mass >= 8; if (!this.dangles) this.anchor.copy(rec.bc); else this.anchor.copy(point).sub(t).applyQuaternion(_q2.copy(_q).invert());
    { const f = this.from; f.on = null; f.node = null; const c = _c.copy(rec.bc).applyQuaternion(_q).add(t), hit = phys.raycast?.(c, DOWN, rec.radius + 0.03, { exclude: rec.node }); if (hit?.rec?.node && !hit.rec.strip) { f.node = rec.node; f.on = hit.rec; f.m.compose(_a.set(t.x, t.y, t.z), _q, _b.set(1, 1, 1)); if (hit.rec.kind !== 'static') { hit.rec.node.updateWorldMatrix(true, false); f.m.premultiply(_m.copy(hit.rec.node.matrixWorld).invert()); } } }
    this.open = 0;                                                        // the click that took it must not catch it again when it is let go: that time does not run while something is held
    this.facing(_yaw); this.rel.copy(_yaw).invert().multiply(_q); this.was.copy(this.rel);
    this.view(); this.eyeWas.copy(this.eye); _a.copy(this.anchor).applyQuaternion(this.quat).add(t); this.pos.copy(_a); this.vel.set(0, 0, 0); _a.sub(this.eye);
    this.offset.set(_a.dot(_r), _a.dot(_u), _a.dot(_f)); this.follows = false;
    const both = !this.small && (rec.mass > 2 || rec.radius > 0.3 || (rec.radius > 0.25 && rec.mass > 1)); this.arms = both && rec.mass > 1 && rec.mass < 5 ? 1.8 : 1;
    this.offsetV.set(0, 0, 0); this.back = 0; this.age = 0; this.lids = this.cover(rec); const on = this.burden(this.loads()).length > 0, wet = hs.container?.level > 0 || this.filled(rec), full = wet || on || this.lids.length > 0; this.motion = full ? GENTLE : MOVE; this.loose = this.laden = on; this.look2 = null; this.level.copy(UP).applyQuaternion(_q3.copy(this.quat).invert()); this.wet = wet; this.box(); this.corners();
    this.byHand = false; this.near = 0; this.turned = 0; this.auto = true; this.arrange(rec, full); (this.began ??= new THREE.Vector3()).copy(this.offset);
    this.wide = !this.small && on && rec.mass < 4; this.leaving = this.small || this.wide ? 0 : -1; if (this.leaving === 0) { const g = this.wide ? DRAWER : LEAVING; this.pass(g); if (on) this.fasten(g); }
    this.close = false; this.tilt = this.tiltTo = 0; this.charge = 0; this.mode = 'hold'; this.lift = 0; this.lost = 0; this.ahead = 0; this.slip = 0; this.heavy = clamp((rec.mass - 1) / 7, 0, 1); this.right.copy(_r); this.up.copy(_u); this.front.copy(_f); if (pl) pl.handling = clamp(rec.mass / 8, 0.1, 1);
    this.goal0.copy(this.pos); this.goal1.copy(this.pos); this.turn0.copy(this.quat); this.turn1.copy(this.quat); this.yaw = undefined; this.yawV = this.swing = 0; this.quatTo.copy(this.quat); this.balance(rec, 0.42); this.sys.events?.emit('grab', { node: rec.node }); return true;
  }

  /**
   * How a person holds it: in the middle, its good side (Blender -Y, a cover, a screen) to the eye, so far away that it fills at most a quarter of the picture. Fills rel, face and offsetTo.
   * hs.grip.rot decides when there is one; what has something in or on it stays level; what is flat is tipped towards the eye; a spoon or a pen lies aslant in the fingers; a broom points ahead,
   * so it fits through a door; everything else stands upright and shows its front.
   */
  arrange(rec, full) {
    const h = rec.bh, g = this.grip, hs = rec.hs ?? {}, L = Math.max(h.x, h.y, h.z), S = Math.min(h.x, h.y, h.z), M = h.x + h.y + h.z - L - S, small = this.small, up = _b.set(0, 1, 0).applyQuaternion(this.rel).y, level = () => { _b.set(0, 1, 0).applyQuaternion(this.rel); if (Math.abs(_b.y) < 0.999999 || _b.y < 0) this.rel.premultiply(_qa.setFromUnitVectors(_b, UP)); };
    let tilts = null, d0 = small ? 0.36 + 0.7 * rec.radius : Math.max(0.6, 0.28 + rec.radius * 0.6), d1 = small && !hs.hang ? ARM_LONG : hs.hang ? FAR : Math.min(FAR, d0 + 0.35), spear = false; this.face = 0; this.lean = 0; const flat = h.y < 0.3 * Math.min(h.x, h.z), ball = rec.round === 0.001 || hs.collider === 'sphere';
    if (rec.kind === 'shard' || ball || (rec.mass >= 8 && !g.rot)) { /* as it was taken */ }
    else if (full) { if (up > 0.3) level(); }
    else if (g.rot) { this.rel.setFromEuler(blenderEuler(g.rot)); const [a, b, c] = g.rot; if (!b && !c && ((a > 45 && a < 75) || (a < -4 && a > -30))) { this.face = 1; this.lean = a; tilts = a > 0 ? [a, 54, 46, 40] : [a, -24, -33, -40]; } }
    else if (L > 0.3 && M < 0.22 * L) {
      const k = h.x === L ? 'x' : h.y === L ? 'y' : 'z', a = _a.set(0, 0, 0); a[k] = 1; a.applyQuaternion(this.rel); if (k !== 'y' && a.y * 0.6 - a.z < 0) a.negate(); this.rel.premultiply(_qa.setFromUnitVectors(a, _b.set(0, 0.375, -0.927))); d0 = d1 = Math.min(0.16 + L * 0.927, 0.85); spear = true;
    } else if (hs.container && up > -0.2) { level(); if (small) this.rel.identity(); }
    else if (flat) { const dish = rec.hollow, over = up < -0.5; if (over) this.rel.setFromAxisAngle(AXIS_Z, Math.PI); else this.rel.identity(); if (!small && dish) level(); else { this.face = 1; tilts = dish ? [40, 34, 28] : small ? [60, 52, 46, 40, 34, 28] : [44, 36, 30]; this.lean = tilts[0]; _qb.copy(this.rel); } }
    else if (small && L > 2.4 * M && h.y !== L) this.rel.copy(slant(h.x === L ? _a.set(-1, 0, 0) : _a.set(0, 0, -1)));
    else if (small) this.rel.setFromAxisAngle(UP, (h.z > 1.5 * h.x && h.y < 1.2 * h.z ? 58 : 12) * RAD);
    else level();
    // the distance, and how flat it lies in the hand: the first pair that fills no more than a quarter of the picture height. Seen straight ahead and looking down at a table
    const most = FILL * this.half(), base = tilts ? _qc.setFromAxisAngle(AXIS_X, -tilts[0] * RAD).multiply(this.rel) : null; if (tilts && !g.rot) base.copy(_qb); let D = d1, a = this.lean, tall = 0;
    for (const t of tilts ?? [0]) { if (tilts) { this.rel.setFromAxisAngle(AXIS_X, t * RAD).multiply(base); a = t; } _qb.setFromAxisAngle(AXIS_X, (1 - this.face) * 0.55).multiply(this.rel); let fits = false; for (D = d0; ; D = Math.min(D + 0.02, d1)) { tall = Math.max(this.outline(_qb, D).tall, this.face ? 0 : this.outline(this.rel, D).tall); fits = tall <= most; if (fits || D >= d1) break; } if (fits) break; }
    this.lean = a; this.long = spear; { const k = spear || hs.hang || this.laden ? 0 :          /* a picture is looked at, and let go where its nail is */ clamp((tall / most - 1.22) / 0.28, 0, 1); this.low = k * k * (3 - 2 * k) * (this.half() - most - CROSS); } this.offsetTo.set(0, this.height(this.rel, D), D);
  }
  /** Half the height of the picture one metre away. */
  half() { const f = this.sys.camera?.fov; return f ? clamp(Math.tan((f * RAD) / 2), 0.36, 0.6) : 0.44; }
  /** What the eye sees of it, D metres ahead in orientation q (frame of the view: right, up, towards the eye). y: how high its middle is when the upper edge lies just below the cross; tall: tangent from there to its lower edge; back: how far it reaches towards the eye. */
  outline(q, D) {
    const o = this.outer, r = this.rec, h = this.half3, ball = !this.laden && (r.round === 0.001 || r.hs?.collider === 'sphere'), pts = this.pts, n = pts ? pts.length : ball ? 6 : 8, c = _s.copy(this.mid).sub(this.anchor).applyQuaternion(q); let y = Infinity, low = -Infinity; o.back = 0;
    for (let k = 0; k < 2; k++) for (let i = 0; i < n; i++) {
      if (pts) _p.copy(pts[i]).sub(this.anchor).applyQuaternion(q); else { if (ball) _p.set(0, 0, 0).setComponent(i >> 1, (i & 1 ? -1 : 1) * h.getComponent(i >> 1)); else _p.set(i & 1 ? h.x : -h.x, i & 2 ? h.y : -h.y, i & 4 ? h.z : -h.z); _p.applyQuaternion(q).add(c); } const f = D - _p.z; if (!k && _p.z > o.back) o.back = _p.z; if (f < 0.08) continue;
      if (!k) { const top = -CROSS * f - _p.y; if (top < y) { y = top; o.far = f; } } else low = Math.max(low, -(y + _p.y) / f);
    }
    o.y = y === Infinity ? -0.2 : y; o.tall = Math.max(0, low - CROSS); return o;
  }
  /** How high it is held, metres above the line of sight: just below the cross. What would fill more than a quarter of the picture also at arm's length (a chair, a box, a bottle) is carried lower, so that the upper part of it shows. A tray stays in sight itself, however tall the flowers on it are. */
  height(q, D) { const o = this.outline(q, D); return this.laden ? Math.max(o.y, -0.33 * D - this.rec.bh.y) : o.y - this.low * o.far; }
  /** What lies in it or on it (apples in a bowl, a mug on a tray, a book on a book, and what lies on that): it touches it, or something that does, and its weight is straight above it or in it. What only stands beside or under it does not count. */
  loads() {
    const r = this.rec, phys = this.sys.physics, out = []; if (!phys.near || !r.body) return out; const t = r.body.translation(), q = r.body.rotation(); _qa.set(q.x, q.y, q.z, q.w); _qb.copy(_qa).invert(); const down = _L.copy(DOWN).applyQuaternion(_qb), c = _T.copy(r.bc).applyQuaternion(_qa).add(t), w = r.radius + 0.01, rest = [];
    for (const o of phys.near(c, { x: w, y: r.radius + 0.25, z: w })) if (o !== r && (o.kind === 'prop' || o.kind === 'shard') && o.body && !o.held && !this.lids.some((l) => l.r === o)) {
      _p.copy(o.body.worldCom()).sub(t).applyQuaternion(_qb).sub(r.bc); let a = 0, b = 2;
      for (const x of ['x', 'y', 'z']) { if (Math.abs(down[x]) < 1e-6) { if (Math.abs(_p[x]) > r.bh[x]) b = -1; continue; } const u = (-r.bh[x] - _p[x]) / down[x], v = (r.bh[x] - _p[x]) / down[x]; a = Math.max(a, Math.min(u, v)); b = Math.min(b, Math.max(u, v)); } if (a <= b) rest.push(o);
    }
    const mine = r.body.worldCom().y, touch = (x, y) => { const low = y.body.worldCom().y < mine; for (const i of x.colliders ?? []) for (const j of y.colliders ?? []) { if (!i.isValid() || !j.isValid() || i.isSensor() || j.isSensor()) continue; const k = i.contactCollider?.(j, 0.012); if (k && (!low || k.normal1.y > 0.45)) return true; } return false; };          // a crock does not lie on the spoon that leans in it: what has its weight lower than this counts only when it is carried from below
    for (let i = -1; i < out.length && rest.length; i++) { const x = i < 0 ? r : out[i]; for (let k = rest.length - 1; k >= 0; k--) if (touch(x, rest[k])) out.push(rest.splice(k, 1)[0]); } return out;
  }
  /**
   * From now on this lies on it. Neither has Rapier's continuous collision then: it found the mug in the way of the very tray it stands on, held the tray back for a part of every fast step, and
   * after a quick turn the mug was 8 cm further out and broke at the rim. Walls stop the hand before (castShape in update).
   */
  burden(list) {
    for (const [o, was] of this.swift) if (!list.includes(o)) { this.swift.delete(o); this.spots.delete(o); if (was && o.body?.isValid()) o.body.enableCcd(true); } for (const o of list) if (!this.swift.has(o) && o.body?.isValid()) { this.swift.set(o, !!o.body.isCcdEnabled?.()); o.body.enableCcd(false); }
    const aim = this.sys.interact?.aim; if (aim?.accept && !aim.past) { const past = (aim.past = aim.accept); aim.accept = (c) => past(c) && !(this.on.length && this.on.includes(this.sys.physics.recs.get(c.handle))); }          // one looks and puts down past the bottle on the tray
    this.on = list; if (this.rec?.body?.isValid()) this.rec.body.enableCcd(!list.length); return list;
  }
  /** The box around it and what lies on it, in its own frame: a mug on a tray must not cover the cross either. */
  box() {
    const r = this.rec, lo = _a.copy(r.bc).sub(r.bh), hi = _b.copy(r.bc).add(r.bh); this.mid.copy(r.bc); this.half3.copy(r.bh); if (!this.on.length) return; const t = r.body.translation(), q = r.body.rotation(); _qa.set(q.x, q.y, q.z, q.w).invert();
    for (const o of this.on) { const p = o.body.translation(), k = o.body.rotation(); _qb.set(k.x, k.y, k.z, k.w).premultiply(_qa); for (let i = 0; i < 8; i++) { _p.set(i & 1 ? o.bh.x : -o.bh.x, i & 2 ? o.bh.y : -o.bh.y, i & 4 ? o.bh.z : -o.bh.z).add(o.bc).applyQuaternion(_qb).add(_c.set(p.x - t.x, p.y - t.y, p.z - t.z).applyQuaternion(_qa)); lo.min(_p); hi.max(_p); } } this.mid.addVectors(lo, hi).multiplyScalar(0.5); this.half3.subVectors(hi, lo).multiplyScalar(0.5);
  }

  /** The outermost corners of its colliders, in its own frame: a chair fills only a part of its box, the upper corner far from the eye is air, and measured by the box it was carried so low that one saw nothing of it. Null: the box is good enough. */
  corners() {
    const r = this.rec, out = []; this.pts = null; if (this.small || this.laden || !(r.colliders?.length > 1)) return; const t = r.body.translation(), q = r.body.rotation(); _qa.set(q.x, q.y, q.z, q.w).invert();
    for (const c of r.colliders) {
      if (!c.isValid() || c.isSensor()) continue; const s = c.shape, h = s?.halfExtents ?? (s?.radius ? { x: s.radius, y: s.halfHeight ?? s.radius, z: s.radius } : null), v = h ? null : s?.vertices; if (!h && !(v?.length > 8)) return; const a = c.translation(), k = c.rotation(); _qb.set(k.x, k.y, k.z, k.w).premultiply(_qa); _b.set(a.x - t.x, a.y - t.y, a.z - t.z).applyQuaternion(_qa);
      for (let i = 0; i < (h ? 8 : v.length / 3); i++) out.push((h ? new THREE.Vector3(i & 1 ? h.x : -h.x, i & 2 ? h.y : -h.y, i & 4 ? h.z : -h.z) : new THREE.Vector3(v[3 * i], v[3 * i + 1], v[3 * i + 2])).applyQuaternion(_qb).add(_b));
    }
    const keep = new Set(); for (let i = 0; i < 27 && out.length; i++) { _p.set((i % 3) - 1, (((i / 3) | 0) % 3) - 1, ((i / 9) | 0) - 1); let best = out[0], d = -Infinity; for (const x of out) { const e = x.dot(_p); if (e > d) { d = e; best = x; } } if (i !== 13) keep.add(best); } if (keep.size > 3) this.pts = [...keep];
  }

  /** A glass that was filled at the tap: the file says it is empty, the liquid in it knows better. */
  filled(rec) { const all = rec.hs?.container ? this.sys.fx?.receivers : null; if (all) for (const l of all) if (l.kind === 'liquid' && l.litres > 0.01) for (let n = l.node; n; n = n.parent) if (n === rec.node) return true; return false; }
  /** A person balances what is in a glass: the wrist takes more than half of every push. Thrown or dropped the liquid is on its own again. */
  balance(rec, wrist) { const all = rec.hs?.container ? this.sys.fx?.receivers : null; if (all) for (const l of all) if (l.kind === 'liquid') for (let n = l.node; n; n = n.parent) if (n === rec.node) { l.wrist = wrist; break; } }
  /** Out of its place: nothing loose touches it any more, or it took too long. */
  leave(dt) {
    const phys = this.sys.physics; if ((this.leaving += dt) < 0.06) return; if (this.leaving < LEAVE && phys.near) for (const r of [this.rec, ...this.on]) {
      const b = r.body; if (!b?.isValid()) continue; const t = b.translation(), q = b.rotation(), w = r.radius + 0.004; _c.copy(r.bc).applyQuaternion(_q2.set(q.x, q.y, q.z, q.w)).add(t); for (const o of phys.near(_c, { x: w, y: w, z: w })) if (o !== this.rec && !this.on.includes(o) && !this.lids.some((l) => l.r === o) && (((o.kind === 'prop' || o.kind === 'shard') && o.body) || (this.wide && r === this.rec && (o.kind === 'static' || o.kind === 'joint')))) for (const x of o.colliders) for (const c of r.colliders) if (x.isValid() && c.isValid() && x.contactCollider?.(c, 0.002)) return;
    }
    this.free();
  }
  /** From now on it bumps into everything again. */
  free() { this.leaving = -1; this.unfasten(); for (const c of this.rec?.colliders ?? []) if (c.isValid() && led(c)) c.setCollisionGroups(GROUPS.held); for (const { r } of this.lids) for (const c of r.colliders ?? []) if (c.isValid() && led(c)) c.setCollisionGroups(GROUPS.prop); }
  /** Past what stands loose beside it. */
  pass(g = LEAVING) { for (const r of [this.rec, ...this.lids.map((l) => l.r)]) for (const c of r.colliders ?? []) if (c.isValid()) c.setCollisionGroups(g); }
  /** The lid of a pot, a jug or a jar ("lid_for" in its hs): a thumb lies on it while the pot is carried, or it would slide off and through the drawer. */
  cover(rec) {
    const id = rec.node.userData?.id, phys = this.sys.physics, R = phys.R ?? phys.RAPIER, out = []; if (!id || !R || !phys.near) return out; const t = rec.body.translation(), q = rec.body.rotation(); _q3.set(q.x, q.y, q.z, q.w).invert(); const c = _c.copy(rec.bc).applyQuaternion(this.quat).add(t), w = rec.radius + 0.03;
    for (const o of phys.near(c, { x: w, y: w, z: w })) {
      if (o === rec || o.kind !== 'prop' || !o.body || o.held || o.hs?.lid_for !== id) continue; const p = o.body.translation(), d = _b.set(p.x - t.x, p.y - t.y, p.z - t.z).applyQuaternion(_q3); if (Math.hypot(d.x, d.z) > 0.035 || d.y < rec.bc.y) continue;
      const k = o.body.rotation(), f = _q2.set(k.x, k.y, k.z, k.w).premultiply(_q3); try { const j = phys.world.createImpulseJoint(R.JointData.fixed({ x: d.x, y: d.y, z: d.z }, { x: f.x, y: f.y, z: f.z, w: f.w }, { x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: 0, w: 1 }), rec.body, o.body, true); j.setContactsEnabled?.(false); out.push({ r: o, j }); } catch (e) { this.sys.report?.('hand.cover', e); }
    }
    return out;
  }
  /** On the way down what lies on it is led along exactly as it lies there: the hand carries both, and no apple falls through the bowl that passes its neighbours. */
  fasten(g = LEAVING) {
    const r = this.rec, t = r.body.translation(), q = r.body.rotation(), R = new THREE.Quaternion(q.x, q.y, q.z, q.w), inv = R.clone().invert(); this.unfasten();
    this.along = this.on.filter((o) => o.body?.isValid()).map((o) => { const p = o.body.translation(), k = o.body.rotation(), m = o.body.localCom(), rel = new THREE.Quaternion(k.x, k.y, k.z, k.w).premultiply(inv); return { r: o, q: rel, p: new THREE.Vector3(p.x - t.x, p.y - t.y, p.z - t.z).applyQuaternion(inv), m: new THREE.Vector3(m.x, m.y, m.z), was: o.colliders.map((c) => c.collisionGroups()) }; }); for (const l of this.along) for (const c of l.r.colliders) if (c.isValid()) c.setCollisionGroups(g);
  }
  /** One step of it: at the end of this step it is where the pose (p, q) of the thing puts it. */
  lead(p, q, h) {
    for (const l of this.along) { const b = l.r.body; if (!b?.isValid()) continue; const c = b.worldCom(), k = b.rotation(); _p.copy(l.m).applyQuaternion(l.q).add(l.p).applyQuaternion(q).add(p).sub(c).divideScalar(h); if (_p.length() > 9) _p.setLength(9); _p.y += G * h * b.gravityScale(); b.setLinvel(_p, true);
      _qb.copy(q).multiply(l.q); _qc.set(k.x, k.y, k.z, k.w).invert().premultiply(_qb); if (_qc.w < 0) _qc.set(-_qc.x, -_qc.y, -_qc.z, -_qc.w); const m = Math.hypot(_qc.x, _qc.y, _qc.z), a = m > 1e-7 ? (2 * Math.atan2(m, _qc.w)) / m / h : 0; _p.set(_qc.x, _qc.y, _qc.z).multiplyScalar(a); if (_p.length() > 24) _p.setLength(24); b.setAngvel(_p, true); }
  }
  /** Out of the shelf: where the thing in the hand will be at the end of this step, and its load with it. */
  ride(b, h) {
    const l = b.linvel(), a = b.angvel(), c = b.worldCom(), m = b.localCom(), w = Math.hypot(a.x, a.y, a.z); _qa.copy(_q); if (w > 1e-6) _qa.premultiply(_qc.setFromAxisAngle(_h.set(a.x / w, a.y / w, a.z / w), w * h));
    this.lead(_s.set(c.x + l.x * h, c.y + l.y * h, c.z + l.z * h).sub(_h.set(m.x, m.y, m.z).applyQuaternion(_qa)), _qa, h);
  }
  /** It stands: everything on it lies as it did, and still. */
  settle(p, q) { for (const l of this.along ?? []) { const b = l.r.body; if (!b?.isValid()) continue; b.setRotation(_qb.copy(q).multiply(l.q), true); b.setTranslation(_p.copy(l.p).applyQuaternion(q).add(p), true); } }
  unfasten(still = false) { for (const l of this.along ?? []) { l.r.colliders?.forEach((c, i) => { if (c.isValid() && led(c)) c.setCollisionGroups(l.was[i] ?? GROUPS.prop); }); if (still && l.r.body?.isValid()) { l.r.body.setLinvel({ x: 0, y: 0, z: 0 }, true); l.r.body.setAngvel({ x: 0, y: 0, z: 0 }, true); } } this.along = null; }
  /** What lies on it is held by more than friction (see KEEP): it stays at its spot on the tray and turns with it, and does not float when the hand goes down faster than it would fall. What has slid by 5 cm stays there. */
  steady(h) {
    const b = this.rec.body, v = b.linvel(), w = b.angvel(), m = b.worldCom(), q = b.rotation(); _qa.set(q.x, q.y, q.z, q.w); if (_p.copy(this.level).applyQuaternion(this.turn1).y < 0.95 || _p.copy(this.level).applyQuaternion(_qa).y < 0.8) { this.spots.clear(); return; }          // tilted by more than 18 degrees on purpose: it slides
    for (const o of this.on) {
      if (!o.body?.isValid()) continue; const c = o.body.worldCom(), l = o.body.linvel(), a = o.body.angvel(), arm = _s.set(c.x - m.x, c.y - m.y, c.z - m.z); let at = this.spots.get(o); if (!at) this.spots.set(o, (at = arm.clone().applyQuaternion(_qb.copy(_qa).invert())));
      const go = _h.copy(at).applyQuaternion(_qa).sub(arm).setY(0); if (go.lengthSq() > 0.0025) { at.copy(arm).applyQuaternion(_qb.copy(_qa).invert()); go.set(0, 0, 0); } go.multiplyScalar(8);
      _p.set(w.x, w.y, w.z).cross(arm); const x = _p.x + v.x + go.x - l.x, y = _p.y + v.y + G * h, z = _p.z + v.z + go.z - l.z, d = Math.hypot(x, z), k = d > KEEP * h ? (KEEP * h) / d : 1; o.body.setLinvel({ x: l.x + x * k, y: l.y > y + 1e-4 ? Math.max(l.y - KEEP * h, y) : l.y, z: l.z + z * k }, true);
      _p.set(w.x - a.x, w.y - a.y, w.z - a.z); if (_p.length() > 120 * h) _p.setLength(120 * h); o.body.setAngvel(_p.add(a), true);
    }
  }
  uncover() { for (const { r, j } of this.lids) { try { if (j.isValid?.() ?? true) this.sys.physics.world.removeImpulseJoint(j, true); } catch { /* its body is gone */ } for (const c of r.colliders ?? []) if (c.isValid() && led(c)) c.setCollisionGroups(GROUPS.prop); } this.lids = []; }
  /** Opens the hand. The thing keeps the speed it has. */
  drop({ still = false, thrown = false } = {}) {
    const r = this.rec; if (!r) return null; this.uncover(); this.unfasten(still); this.burden([]); this.balance(r, 1); this.rec = null; const node = this.node; this.node = null; r.held = false; const pl = this.sys.player; if (pl) pl.handling = 0;
    try {
      if (r.body?.isValid()) {
        for (const c of r.colliders ?? []) if (c.isValid()) c.setCollisionGroups(r.kind === 'shard' ? GROUPS.shard : GROUPS.prop);
        r.body.setGravityScale(this.gravity, true); const v = r.body.linvel(), s = Math.hypot(v.x, v.y, v.z), k = still ? 0 : s > FASTEST && !thrown ? FASTEST / s : 1; if (k !== 1) r.body.setLinvel({ x: v.x * k, y: v.y * k, z: v.z * k }, true); if (still) r.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
        r.body.enableCcd(thrown || !!r.breakable || !r.bh || Math.min(r.bh.x, r.bh.y, r.bh.z) < 0.06);
      }
    } catch (e) { this.sys.report?.('hand.drop', e); }
    this.sys.events?.emit('drop', { node, thrown }); return node;
  }

  /**
   * Back to the place it was taken from, when the person looks at it: into the row in the drawer, the cell of the egg carton, the gap on the shelf. It goes there exactly, past its loose
   * neighbours; the drawer may have moved since. near: he looks at the front of a neighbour, metres from the middle of the place that still mean it. False: somewhere else, something lies there now, or its place is gone.
   */
  putBack(point, near = 0) {
    const nail = this.mode === 'hold' && this.rec?.hs?.hang ? this.sys.tumble?.hung?.get(this.rec) : null; if (nail && !nail.joint && !nail.tether) {          // a picture, a towel: he looks at the place where it hung
      const p = this.place; p.quat.copy(nail.level); p.pos.copy(nail.local).applyQuaternion(nail.level).negate().add(nail.nail); if (_c.copy(this.rec.bc).applyQuaternion(p.quat).add(p.pos).distanceTo(point) < Math.max(0.25, 0.7 * this.rec.radius)) { p.exact = true; return this.bring(true); }
    }
    const r = this.rec, f = this.from, phys = this.sys.physics; if (!r || this.mode !== 'hold' || f.node !== this.node || !f.on || !f.on.node?.parent) return false; _m.copy(f.m); if (f.on.kind !== 'static') { f.on.node.updateWorldMatrix(true, false); _m.premultiply(f.on.node.matrixWorld); } _m.decompose(_a, _q, _b);
    const c = _c.copy(r.bc).applyQuaternion(_q).add(_a); if (c.distanceTo(point) > Math.max(0.045, r.radius, near)) return false; const w = 0.35 * Math.min(r.bh.x, r.bh.y, r.bh.z); if (phys.near) for (const o of phys.near(c, { x: w, y: w, z: w })) if (o !== r && o !== f.on && !this.lids.some((l) => l.r === o) && (o.kind === 'prop' || o.kind === 'shard')) return false;
    const p = this.place; p.quat.copy(_q); p.pos.copy(_a); p.pos.y += 0.001; p.exact = true; return this.bring();
  }

  /**
   * Sets it down on a surface: the hand moves it there and opens when it stands. Asked by a click (the point is the one of the aim) it needs a free place: exactly there, or up to 12 cm beside it;
   * when there is none it says so and stays in the hand. Behaviours that know their place (a kettle on its base, a glass under the tap) get exactly the point they name.
   */
  putDown(point, normal) {
    const r = this.rec; if (!r || this.mode !== 'hold') return false; if (this.leaving >= 0) this.free(); if (this.laden) this.burden(this.loads()); const p = this.place, cross = this.sys.interact?.aim?.surface?.point, asked = !!cross && cross.distanceToSquared(point) < 1e-6; this.stand(p.quat);
    let ext = 0; for (const [i, k] of [[0, 'x'], [1, 'y'], [2, 'z']]) ext += Math.abs(_a.set(+(i === 0), +(i === 1), +(i === 2)).applyQuaternion(p.quat).dot(normal)) * r.bh[k];
    if (asked && normal.y > 0.94) { if (!this.spot(point, ext, p)) { this.sys.ui?.note?.('No room there', 2); this.sys.events?.emit('noroom', { node: this.node }); return false; } }
    else p.pos.copy(point).addScaledVector(normal, ext + 0.004).sub(_a.copy(r.bc).applyQuaternion(p.quat));
    p.exact = false; return this.bring();
  }
  /** On its way to place.pos: in a third of a second, slower when something could spill, first up a little, then over and down, past its loose neighbours. */
  bring(nail = false) {
    const r = this.rec, p = this.place; p.nail = nail; const b = r.body, t = b.translation(), q = b.rotation(); p.p0.copy(t); p.q0.set(q.x, q.y, q.z, q.w); if (p.q0.dot(p.quat) < 0) p.q0.set(-p.q0.x, -p.q0.y, -p.q0.z, -p.q0.w); const d = p.p0.distanceTo(p.pos), soft = this.wet;
    p.t = 0; p.T = soft ? clamp(0.3 + d * 0.7, 0.35, 1.2) : clamp(0.14 + d * 0.24 + r.mass * 0.03, 0.18, 0.5); const over = this.sys.physics.raycast(_a.copy(r.bc).applyQuaternion(p.quat).add(p.pos), UP, 0.6, { exclude: this.node, filter: solid }); p.up = Math.min(0.05 + Math.max(0, p.pos.y - p.p0.y) * 0.5, over ? Math.max(0, over.distance - r.radius) * 0.4 : 0.2, d * 0.3);
    this.mode = 'place'; this.close = false; this.leaving = -1; this.pass(); if (this.laden) { this.burden(this.loads()); this.fasten(); } this.pos.copy(this.anchor).applyQuaternion(p.quat).add(p.pos); this.vel.set(0, 0, 0); this.quatTo.copy(p.quat); this.follows = false; return true;
  }
  /** How it stands when it is put down: upright, with the side to the person that he sees. What cannot stand (a broom, a candle, a painting) lies; what he turned by hand stands on the side he turned it to. */
  stand(out) {
    const r = this.rec, h = r.bh; this.rest(out); if (this.motion === GENTLE && !this.byHand) { _b.set(0, 1, 0).applyQuaternion(out); if (_b.y > 0.5) return out.premultiply(_qa.setFromUnitVectors(_b, UP)).normalize(); }
    const up = _a.set(0, 1, 0); if (this.byHand || r.kind === 'shard') { let most = -1; for (let i = 0; i < 6; i++) { _b.set(0, 0, 0).setComponent(i >> 1, i & 1 ? -1 : 1); const y = _c.copy(_b).applyQuaternion(out).y; if (y > most) { most = y; up.copy(_b); } } }
    else if (r.mass < 3 && h.y > 1.2 * Math.max(h.x, h.z) && Math.min(h.x, h.z) < 0.2 * h.y) { if (h.z <= h.x) up.set(0, 0, 1); else up.set(1, 0, 0); if (_b.copy(up).applyQuaternion(out).y < -0.3) up.negate(); }
    else if (this.face && _b.copy(up).applyQuaternion(out).y < -0.1) up.negate();                    // face down in the hand, face down on the table
    return out.premultiply(_qa.setFromUnitVectors(_b.copy(up).applyQuaternion(out), UP)).normalize();
  }
  /** Looks for the place: rays find what carries it (its middle and three of four corners must stand on it), its own shape finds what stands there already. */
  spot(point, ext, p) {
    const r = this.rec, phys = this.sys.physics, w = phys.world, half = _h.set(0, 0, 0); for (const [i, k] of [[0, 'x'], [1, 'y'], [2, 'z']]) { _a.set(+(i === 0), +(i === 1), +(i === 2)).applyQuaternion(p.quat).multiplyScalar(r.bh[k]); half.x += Math.abs(_a.x); half.z += Math.abs(_a.z); }
    const b = r.body, t = b.translation(), q = b.rotation(); _qa.set(q.x, q.y, q.z, q.w).invert(); const own = new Set([r, ...this.on, ...this.lids.map((l) => l.r)]), shapes = [...own].flatMap((o) => o.colliders ?? []).filter((c) => c.isValid() && !c.isSensor()).map((c) => { const a = c.translation(), d = c.rotation(); return { s: c.shape, p: new THREE.Vector3(a.x - t.x, a.y - t.y, a.z - t.z).applyQuaternion(_qa), q: _qa.clone().multiply(new THREE.Quaternion(d.x, d.y, d.z, d.w)) }; });
    const mid = r.bc.clone().applyQuaternion(p.quat), other = (c) => { const o = phys.recs.get(c.handle); return !!o && !own.has(o) && !(o.joint && partOfHeld(o, r)); }, from = new THREE.Vector3(), flags = phys.R.QueryFilterFlags.EXCLUDE_SENSORS;
    /** Height of what is below (x, z), or null: a slope, an edge, nothing. */
    const ground = (x, z) => { from.set(x, point.y + 0.3, z); const ray = new phys.R.Ray(from, DOWN), h = w.castRayAndGetNormal(ray, 0.8, false, flags, FULL, undefined, b, other); return h && h.normal.y > 0.9 ? from.y - h.timeOfImpact : null; };
    const roof = phys.raycast(_c.copy(point).setY(point.y + 0.02), UP, 0.35, { exclude: this.node, filter: solid }), top = roof ? point.y + roof.distance * 0.9 + 0.02 : point.y + 0.3;
    const groundIn = (x, z) => { if (top >= point.y + 0.3) return ground(x, z); from.set(x, top, z); const ray = new phys.R.Ray(from, DOWN), h = w.castRayAndGetNormal(ray, 0.8, false, flags, FULL, undefined, b, other); return h && h.timeOfImpact > 0 && h.normal.y > 0.9 ? from.y - h.timeOfImpact : null; };
    /** soft: a seat, a bed, a folded blanket: not flat, the thing sinks into place. */
    const free = (x, z, soft = false) => {
      const y0 = groundIn(x, z), under = soft ? 0.035 : 0.006, over = soft ? 0.035 : 0.02; if (y0 === null || Math.abs(y0 - point.y) > 0.04) return false; let y = y0, n = 0; for (const [i, k] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const g = groundIn(x + i * half.x * 0.62, z + k * half.z * 0.62); if (g !== null && g > y0 - under && g < y0 + over) { n++; y = Math.max(y, g); } } if (n < 3) return false;
      for (const lift of [0.0012, 0.004, 0.009]) { p.pos.set(x, y + ext + lift, z).sub(mid); if (shapes.every((s) => !w.intersectionWithShape(_a.copy(s.p).applyQuaternion(p.quat).add(p.pos), _qb.copy(p.quat).multiply(s.q), s.s, flags, FULL, undefined, b, other))) return true; }
      return false;
    };
    if (free(point.x, point.z) || free(point.x, point.z, true)) return true; const turn = this.facing(_qc), a0 = 2 * Math.atan2(turn.y, turn.w);
    for (let d = 0.015; d <= SIDE + 1e-6; d += 0.015) for (let i = 0; i < 16; i++) { const a = a0 + ((i + 1) >> 1) * (i & 1 ? 1 : -1) * (Math.PI / 8) + Math.PI / 2; if (free(point.x + Math.cos(a) * d, point.z - Math.sin(a) * d)) return true; }
    for (let d = 0.03; d <= SIDE + 1e-6; d += 0.03) for (let i = 0; i < 8; i++) { const a = a0 + (i * Math.PI) / 4; if (free(point.x + Math.cos(a) * d, point.z - Math.sin(a) * d, true)) return true; }
    return false;
  }

  /** power 0..1. target: where the person looks. */
  toss(power, target) {
    const r = this.rec; if (!r) return false; if (this.leaving >= 0) this.free(); const t = this.throwing; planThrow(t, r, power, this.where(_a).clone(), target, this.sys.player?.pitch ?? 0);
    t.step = 0; this.mode = 'throw'; this.close = false; return true;
  }

  // ---------------------------------------------------------------- where it should be
  facing(q) { const pl = this.sys.player; let yaw = pl?.yaw; if (yaw === undefined) { this.sys.camera.getWorldDirection(_f); yaw = Math.atan2(-_f.x, -_f.z); } return q.setFromAxisAngle(UP, yaw); }
  view() {
    const pl = this.sys.player, cam = this.sys.camera; this.eye = pl?.eye?.isVector3 && pl.enabled ? pl.eye : cam.position;
    if (pl?.yaw !== undefined && pl.enabled && pl.forward) { pl.forward(_f); _r.set(Math.cos(pl.yaw), 0, -Math.sin(pl.yaw)); _u.crossVectors(_r, _f); } else { cam.updateMatrixWorld(); cam.matrixWorld.extractBasis(_r, _u, _f); _f.negate(); }
  }
  /** World position of the grabbed point now. */
  where(out) { const b = this.rec.body, t = b.translation(), r = b.rotation(); return out.copy(this.anchor).applyQuaternion(_q2.set(r.x, r.y, r.z, r.w)).add(t); }
  /** Orientation the thing should have. */
  rest(out) { this.facing(_yaw); return out.copy(_yaw).multiply(_q2.setFromAxisAngle(AXIS_Z, this.tilt)).multiply(this.rel); }

  /** Turn it with the mouse: pixels, and wheel notches around the line of sight. */
  rotate(dx, dy, wheel = 0) {
    if (!this.rec) return; if (dx || dy || wheel) { this.byHand = true; if (this.turned < 1) { this.rel.copy(this.turning(_q3)); this.turned = 1; } } const k = 0.0075; this.rel.premultiply(_q.setFromAxisAngle(UP, dx * k)).premultiply(_q.setFromAxisAngle(AXIS_X, dy * k)); if (wheel) this.rel.premultiply(_q.setFromAxisAngle(AXIS_Z, -wheel * 15 * RAD)); this.rel.normalize();
  }
  /** Nearer or farther. */
  reach(notches) { if (this.rec) this.offsetTo.z = clamp(this.offsetTo.z + notches * 0.06, NEAR + this.rec.radius * 0.6, FAR); }
  look(on) { this.close = on && !!this.rec && this.small; }

  /** Every frame: the hand follows the person. */
  update(dt) {
    this.tumble.update(dt); const r = this.rec; if (!r) { if (dt > 0) this.reachOut(dt); return; } if (!r.body) { this.uncover(); this.unfasten(); this.burden([]); this.rec = null; this.node = null; return; } if (dt <= 0) return; if (this.leaving >= 0) this.leave(dt); if (this.laden && this.leaving < 0 && this.mode === 'hold' && ++this.beat % 8 === 0) this.loose = this.burden(this.loads()).length > 0;
    this.view(); const jump = this.eye.distanceToSquared(this.eyeWas) > 1.5; this.eyeWas.copy(this.eye); if (jump) this.jumped(); const to = _c.copy(this.offsetTo), pitch = clamp(this.sys.player?.pitch ?? 0, -1.35, 1.2); this.near += ((this.close ? 1 : 0) - this.near) * (1 - Math.exp(-dt * 9)); this.age += dt;
    if (this.turned < 1 && ((this.age > 0.1 && this.offset.distanceTo(this.began) > Math.min(0.7 * r.radius, 0.16)) || this.age > 0.4 || r.kind === 'shard')) this.turned = Math.min(1, this.turned + dt / 0.3);
    // how it is held, seen from the eye: its face stays turned to the eye when one looks up or down, and quite so when one looks closely
    _qb.setFromAxisAngle(AXIS_X, this.face * (pitch + this.near * (this.lean > 0 ? 84 - this.lean : -4 - this.lean) * RAD)).multiply(_q2.setFromAxisAngle(AXIS_Z, this.tilt)).multiply(this.turning(_q3)); _qc.setFromAxisAngle(AXIS_X, -pitch).multiply(_qb);
    // over a table the hand stays well above what one looks at: it must not sweep off what stands there
    { const it = this.sys.interact, s = it?.aim?.surface; if (this.auto && !this.long && s?.rec && !(this.loose && s.rec.kind === 'prop') && s.distance < 1.9 && it.act?.mode !== 'carry') to.z = Math.min(to.z, Math.max(s.distance * 0.84 - this.outer.back, this.outer.back + 0.16, NEAR)); }
    if (this.close) to.set(0, -0.01, clamp(0.17 + r.radius * 2, NEAR, 0.7)); else if (this.auto) to.y = this.height(_qc, Math.max(this.offset.z - this.back, 0.12)); else this.outline(_qc, to.z);
    if (this.charge > 0) { const c = this.charge; to.z = Math.max(to.z - 0.17 * c, NEAR); to.y -= 0.03 * c; }
    this.glide(to, dt); this.tilt += (this.tiltTo - this.tilt) * (1 - Math.exp(-dt * 8));
    const lag = 1 - Math.exp(-dt / Math.max(0.17 * this.heavy, 1e-4)); this.right.lerp(_r, lag).normalize(); this.up.lerp(_u, lag).normalize(); this.front.lerp(_f, lag).normalize(); if (this.front.dot(_f) < 0) { this.right.copy(_r); this.up.copy(_u); this.front.copy(_f); } const round = (this.loose || this.heavy > 0.07) && this.sys.player?.yaw !== undefined; if (round) this.swingRound(dt, pitch, jump); else this.look2 = null;
    if (round) _yaw.setFromAxisAngle(UP, this.look2.yaw); else this.facing(_yaw); this.quatTo.copy(_yaw).multiply(_qb); { const y = 2 * Math.atan2(_yaw.y, _yaw.w); let d = y - (this.yaw ?? y); d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI; this.yaw = y; this.yawV = this.follows && Math.abs(d) < 0.8 && dt > 1e-4 ? this.yawV + (d / dt - this.yawV) * 0.5 : 0; }
    // never into a wall: the hand stops in front of the house, other loose things are pushed aside. The shape of the thing goes ahead from the body to where it is to be; it gives way smoothly
    const o = this.offset, least = Math.min(this.long ? 0.1 : this.outer.back + 0.1, o.z), way = o.z - least; let back = 0; this.tight = false; if (way > 0.01 && this.mode === 'hold' && this.sys.physics.world?.castShape) {
      const phys = this.sys.physics, R = phys.R, S = (this.probe ??= new R.Cuboid(0.1, 0.1, 0.1)).halfExtents; S.x = Math.max(this.half3.x - 0.004, 0.003); S.y = Math.max(this.half3.y - 0.004, 0.003); S.z = Math.max(this.half3.z - 0.004, 0.003); carried = r;
      _a.copy(this.mid).sub(this.anchor).applyQuaternion(this.quatTo).add(this.eye).addScaledVector(this.right, o.x).addScaledVector(this.up, o.y).addScaledVector(this.front, least); const hit = phys.world.castShape(_a, this.quatTo, this.front, this.probe, 0.004, way, true, R.QueryFilterFlags.EXCLUDE_SENSORS, HARD, undefined, r.body, this.stops ??= (c) => { const x = phys.recs.get(c.handle); return !!x && !partOfHeld(x, carried); }); if (hit) { back = way - Math.max(0, hit.time_of_impact - 0.004); this.tight = hit.time_of_impact < 0.006; }
    }
    const step = this.motion.speed * 1.4 * dt; this.back += back > this.back ? Math.min((back - this.back) * (1 - Math.exp(-dt * 70)), 5 * dt) : Math.max((back - this.back) * (1 - Math.exp(-dt * 10)), -step); if (jump) this.back = back; _T.copy(this.eye).addScaledVector(this.right, o.x).addScaledVector(this.up, o.y).addScaledVector(this.front, Math.max(o.z - this.back, 0.05));
    if (this.mode === 'place') { const p = this.place; _T.copy(this.anchor).applyQuaternion(p.quat).add(p.pos); this.quatTo.copy(p.quat); }
    _b.copy(_T).sub(this.last); if (!this.follows || this.mode === 'place') { this.follows = true; _b.set(0, 0, 0); } this.last.copy(_T);
    if (_b.lengthSq() > 0.25) _b.set(0, 0, 0);                                                          // the person was teleported
    this.vel.lerp(_b.divideScalar(dt), 0.5); this.pos.copy(_T); this.ahead = 0; this.fresh = true; if (jump) this.bringAlong();
  }
  /** right, up and front of the arms when something lies loose on what they carry, or when it is heavy: they come round behind the look on an arc, never faster than the load can follow (a chair slipped out of the hands when one looked round quickly). lag: how far, the way round the person turned; more than half a turn ahead (whirled round) and a heavy thing does slip. */
  swingRound(dt, pitch, jump) {
    const yaw = this.sys.player.yaw, l = (this.look2 ??= { yaw, pitch, vy: 0, vp: 0, lag: 0, seen: yaw }), k = this.heavy, speed = ROUND.speed - 2 * k, accel = ROUND.accel - 12 * k, go = (d, v) => { const want = Math.sign(d) * Math.min(speed, 11 * Math.abs(d), Math.sqrt(1.3 * accel * Math.abs(d))); return v + clamp(want - v, -accel * dt, accel * dt); };
    if (jump) { l.yaw = l.seen = yaw; l.pitch = pitch; l.vy = l.vp = l.lag = 0; } let d = yaw - l.seen; l.seen = yaw; l.lag += d - Math.round(d / (2 * Math.PI)) * 2 * Math.PI; if (Math.abs(l.lag) > 3.6) { if (!this.loose && this.mode === 'hold') this.slip = 9; l.lag -= Math.sign(l.lag) * 2 * Math.PI; } d = l.lag; l.vy = go(d, l.vy); l.vp = go(pitch - l.pitch, l.vp); l.yaw += l.vy * dt; l.lag -= l.vy * dt; l.pitch += l.vp * dt;
    const c = Math.cos(l.pitch); this.front.set(-Math.sin(l.yaw) * c, Math.sin(l.pitch), -Math.cos(l.yaw) * c); this.right.set(Math.cos(l.yaw), 0, -Math.sin(l.yaw)); this.up.crossVectors(this.right, this.front);
  }
  /** The person is somewhere else all at once (a menu, back to the start): no way in between, the thing is simply there too, with what lies in it. */
  jumped() { if (this.mode === 'place') this.mode = 'hold'; this.free(); this.turned = 1; this.right.copy(_r); this.up.copy(_u); this.front.copy(_f); this.offset.copy(this.offsetTo); this.offsetV.set(0, 0, 0); this.follows = false; this.yaw = undefined; }
  bringAlong() {
    const r = this.rec, b = r.body, t = b.translation(), q = b.rotation(), phys = this.sys.physics; if (!phys.place) return; const now = _mb.compose(_a.set(t.x, t.y, t.z), _qa.set(q.x, q.y, q.z, q.w), ONE).clone().invert(); _c.copy(this.anchor).applyQuaternion(this.quatTo); _c.subVectors(this.pos, _c); now.premultiply(_mc.compose(_c, this.quatTo, ONE));
    for (const o of [...this.on, ...this.lids.map((l) => l.r)]) { if (!o.body?.isValid?.() || o === r) continue; const p = o.body.translation(), k = o.body.rotation(); _md.compose(_a.set(p.x, p.y, p.z), _qb.set(k.x, k.y, k.z, k.w), ONE).premultiply(now).decompose(_a, _qb, _b); phys.place(o.node, _a, _qb); } phys.place(r.node, _c, this.quatTo);
    this.vel.set(0, 0, 0); this.goal0.copy(this.pos); this.goal1.copy(this.pos); this.turn0.copy(this.quatTo); this.turn1.copy(this.quatTo); this.slip = this.lost = 0;
  }
  /** From how it was taken to how it is held, in a third of a second and only when it is out of its shelf. */
  turning(out) { const t = this.turned; return t >= 1 ? out.copy(this.rel) : out.slerpQuaternions(this.was, this.rel, t * t * (3 - 2 * t)); }

  /** An open hand and a click while something flies past: caught. */
  reachOut(dt) {
    const { sys } = this, inp = sys.input, it = sys.interact, on = !!inp?.pressed && (it?.engaged ?? inp.locked) !== false && !sys.play?.active; if (on && inp.pressed('Mouse0')) this.open = 0.16; else this.open = Math.max(0, (this.open ?? 0) - dt); if (!(this.open > 0) || (it?.pull?.active)) return;
    this.view(); const r = catchable(sys, this.eye, _f); if (!r) return; _b.copy(r.bc).applyQuaternion(r.q1).add(r.p1).sub(this.eye); if (sys.physics.raycast(this.eye, _a.copy(_b), Math.max(_b.length() - r.radius, 0.01), { filter: solid })) return; const speed = r.speed, was = it?.act; if (was && !['done', 'wait', 'put', 'carry'].includes(was.mode)) return; if (!this.take(r)) return; this.open = 0; if (was) was.mode = 'done';
    this.offsetV.set(0, 0, 0); sys.audio?.impact?.(r.mat, 'leather', r.mass * speed * 0.6, r.p1); sys.events?.emit('catch', { node: r.node, speed });
  }

  /** Moves the offset with limited speed and acceleration, slowing down early enough. */
  glide(to, dt) {
    const { speed, accel } = this.motion, o = this.offset, v = this.offsetV; to.sub(o); const d = to.length(); if (d < 1e-5 && v.lengthSq() < 1e-8) return;
    to.multiplyScalar(d > 1e-6 ? Math.min(speed, 9 * d, Math.sqrt(1.3 * accel * d)) / d : 0).sub(v); const top = accel * dt; if (to.length() > top) to.setLength(top); v.add(to); o.addScaledVector(v, dt);
  }

  // ---------------------------------------------------------------- the pull
  /** Every physics step, before the world moves. */
  fixed(h) {
    this.tumble.fixed(h); const r = this.rec; if (!r) return; const b = r.body; if (!b?.isValid()) { this.unfasten(); this.burden([]); this.rec = null; this.node = null; return; }
    const m = r.mass, t = b.translation(), q = b.rotation(), v = b.linvel(), w = b.angvel(), com = b.worldCom(); _q.set(q.x, q.y, q.z, q.w); _w.set(w.x, w.y, w.z); _q3.copy(_q).multiply(this.frame);
    _a.copy(this.anchor).applyQuaternion(_q).add(t); _ra.copy(_a).sub(com); _va.crossVectors(_w, _ra).add(v);

    if (this.mode === 'throw') {
      const s = this.throwing, f = Math.min(1, (s.step += Math.max(1, Math.round(h * 120))) / s.steps); _J.copy(s.dir).multiplyScalar(s.speed * f).sub(v); _J.multiplyScalar(m); const lim = 420 * h; if (_J.length() > lim) _J.setLength(lim);
      b.applyImpulse(_J, true); _L.copy(s.spin).multiplyScalar(f * f).sub(_w).multiplyScalar(0.45); this.spin(b, _L, h, WRIST * 3 + m); if (s.step >= s.steps) this.drop({ thrown: true }); return;
    }
    if (this.mode === 'place') { this.setting(b, h, t); return; }
    this.goal0.copy(this.goal1); if (this.fresh) { this.fresh = false; this.pos.addScaledVector(this.vel, -(this.sys.loop?.alpha ?? 0) * h); this.swing = -(this.sys.loop?.alpha ?? 0) * h * this.yawV; }          // the steps run behind the pictures by a part of a step: without this the goal jumps to and fro by a centimetre while one walks
    if (this.ahead < 0.034) { this.pos.addScaledVector(this.vel, h); this.ahead += h; } this.goal1.copy(this.pos);
    // the turn of the view goes on between two pictures as well
    this.turn0.copy(this.turn1); if (this.ahead < 0.034) this.swing += this.yawV * h; _qc.setFromAxisAngle(UP, this.swing).multiply(this.quatTo); this.turn1.copy(_qc);
    const omega = clamp(25 / (1 + m / 5), 9, 25), stiff = 1 / (1 + 2 * omega * h + omega * omega * h * h);
    _e.copy(this.pos).sub(_a); const gap = _e.length();
    // new speed of the grabbed point: a critically damped spring, solved for the end of the step
    _b.copy(_va).addScaledVector(_e, omega * omega * h).addScaledVector(this.vel, 2 * omega * h).multiplyScalar(stiff);
    let busy = false; if (this.loose) {
      const w = Math.max(Math.hypot(_e.x, _e.z), 1e-4), s = Math.min(14, Math.sqrt((1.2 * EVEN) / w)), x = this.vel.x + _e.x * s - _va.x, z = this.vel.z + _e.z * s - _va.z, l = Math.hypot(x, z), k = l > EVEN * h ? (EVEN * h) / l : 1; _b.x = _va.x + x * k; _b.z = _va.z + z * k;
      const y = this.vel.y + _e.y * Math.min(14, Math.sqrt((1.2 * EVEN) / Math.max(Math.abs(_e.y), 1e-4))) - _va.y; _b.y = _va.y + clamp(y, -EVEN * h, EVEN * h); busy = Math.abs(y) > 0.3 * EVEN * h;
    }
    _c.copy(_b).sub(this.vel); const top = gap > 0.35 && m < 1.5 ? SPEED * 2 : SPEED; if (_c.length() > top) _b.copy(this.vel).add(_c.setLength(top));          // a pillow catches up with a quick turn of the head
    // what is held at its middle is held in both hands: the pull goes through its centre of weight and turns nothing (a pot with tall branches, held at the middle of its box, swung to and fro by half a metre: the pull at that point lost itself in a turn that the wrist took back)
    _J.copy(_b).sub(_va); if (this.dangles) this.toImpulse(b.invMass(), _ra, _J); else _J.multiplyScalar(m); const weight = m * G * this.gravity * h; _J.y += weight;
    // what lies on it is weighed, what is in it (water) the hand has to find out, while it moves calmly
    if (busy) this.lift *= 0.92; else if (gap < 0.3) this.lift = clamp(this.lift + _e.y * m * 1200 * h, 0, 180); let on = 0; _T.set(0, 0, 0); if (this.loose && !this.along) for (const o of this.on) if (o.body?.isValid()) { const w = o.mass ?? 0, c = o.body.worldCom(); on += w; _T.x += (c.z - com.z) * w * G * h; _T.z -= (c.x - com.x) * w * G * h; } _J.y += (this.lift + on * G) * h;          // _T: a heavy vase at the rim tips the tray, the hands hold against it
    const lim = (this.tight ? 5 + 11 * m : Math.min(FORCE * this.arms + FORCE_PER_KG * m, FORCE_MAX)) * h; if (_J.length() > lim) _J.setLength(lim);
    if (this.dangles) { b.applyImpulseAtPoint(_J, _a, true); _T.add(_c.crossVectors(_ra, _J)); } else b.applyImpulse(_J, true); _b.set(0, -weight, 0); b.applyImpulse(_b, true);

    // orientation, with the strength of a wrist: a chair held at its back hangs down
    _q2.copy(_q).invert().premultiply(this.turn1); if (_q2.w < 0) _q2.set(-_q2.x, -_q2.y, -_q2.z, -_q2.w); const s = Math.hypot(_q2.x, _q2.y, _q2.z), angle = 2 * Math.atan2(s, _q2.w), W = this.small ? 30 : 20;
    _L.set(_q2.x, _q2.y, _q2.z).multiplyScalar(s > 1e-6 ? (angle / s) * W * W * h : 0).add(_w); _L.y += 2 * W * h * this.yawV; _L.multiplyScalar(1 / (1 + 2 * W * h + W * W * h * h)); if (_L.length() > 9) _L.setLength(9);
    _L.sub(_w); this.spin(b, _L, h, WRIST + m + (this.loose ? _T.length() / h : 0), _T);

    if (this.along) this.ride(b, h); else if (this.loose) this.steady(h);
    this.slip = gap > SLIP && m >= 1.5 && _c.copy(this.vel).sub(_va).length() > 2.5 ? this.slip + h : Math.max(0, this.slip - h); if (!this.loose && this.slip > Math.max(0.2, SLIP_TIME - 0.022 * m)) { this.sys.events?.emit('lost', { node: this.node }); this.drop(); return; }
    this.lost = gap > 0.85 ? this.lost + h : 0; if (this.lost > (this.loose ? 0.9 : 0.4)) { this.sys.events?.emit('lost', { node: this.node }); this.drop(); }
  }
  /** The way down: a smooth curve from the hand to the place, exactly on time. Held back by the house (a shelf in between) it comes back to the hand instead of falling. */
  setting(b, h, t) {
    const p = this.place, r = this.rec; p.t += h; const x = Math.min(1, p.t / p.T), s = x * x * x * (10 - 15 * x + 6 * x * x), gap = _a.set(t.x, t.y, t.z).distanceTo(p.pos);
    if (x >= 1 && gap < 0.0015 && _q2.copy(_q).invert().premultiply(p.quat) && Math.abs(_q2.w) > 0.99997) { b.setTranslation(p.pos, true); b.setRotation(p.quat, true); if (this.along) this.settle(p.pos, p.quat); this.drop({ still: true }); return; }
    if (p.nail && x >= 1 && gap < 0.03) { this.drop({ still: true }); return; }          // tumble.js hangs it up
    if (p.t > p.T + 0.35) { if (gap < 0.05) { this.drop({ still: true }); return; } this.mode = 'hold'; this.follows = false; this.goal0.copy(this.where(_a)); this.goal1.copy(_a); this.turn0.copy(_q); this.turn1.copy(_q); this.yaw = undefined; this.yawV = 0; this.free(); this.sys.ui?.note?.('No room there', 2); this.sys.events?.emit('noroom', { node: this.node }); return; }
    _b.lerpVectors(p.p0, p.pos, s).addScaledVector(UP, p.up * (ease(x / 0.35) - ease((x - 0.5) / 0.5))).sub(_a).divideScalar(h); if (_b.length() > 8) _b.setLength(8); b.setLinvel(_b, true);
    _q3.slerpQuaternions(p.q0, p.quat, Math.min(1, s * 1.15)); _q2.copy(_q).invert().premultiply(_q3); if (_q2.w < 0) _q2.set(-_q2.x, -_q2.y, -_q2.z, -_q2.w); const m = Math.hypot(_q2.x, _q2.y, _q2.z), a = m > 1e-7 ? (2 * Math.atan2(m, _q2.w)) / m / h : 0; _b.set(_q2.x, _q2.y, _q2.z).multiplyScalar(a); if (_b.length() > 24) _b.setLength(24); b.setAngvel(_b, true); if (this.along) { const l = b.linvel(); this.lead(_a.set(t.x + l.x * h, t.y + l.y * h, t.z + l.z * h), _q3, h); }
  }
  /** Moment of inertia times v, or its inverse, in world axes. _q3 holds the principal axes of this step. */
  times(v, inverse) { const I = this.inertia; _q2.copy(_q3).invert(); v.applyQuaternion(_q2); if (inverse) v.divide(I); else v.multiply(I); return v.applyQuaternion(_q3); }
  /** Turns a wanted change of speed at the grabbed point (in J) into an impulse there: J = K^-1 dv, K = the speed that point gets per impulse. */
  toImpulse(im, r, J) {
    if (r.lengthSq() < 1e-8) { J.multiplyScalar(1 / im); return; }
    for (let i = 0; i < 3; i++) { _x.set(0, 0, 0).setComponent(i, 1); const col = this.times(_c.crossVectors(r, _x), true).cross(r).addScaledVector(_x, im); _K.elements[i * 3] = col.x; _K.elements[i * 3 + 1] = col.y; _K.elements[i * 3 + 2] = col.z; }
    J.applyMatrix3(_K.invert());
  }
  /** Changes the spin by dw, minus what the pull at the grabbed point does to it, with limited torque. */
  spin(b, dw, h, strength, already = null) {
    this.times(dw, false); if (already) dw.sub(already);
    const lim = strength * h; if (dw.length() > lim) dw.setLength(lim); b.applyTorqueImpulse(dw, true);
  }
}

const ease = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const solid = (r) => r.kind === 'static' || r.kind === 'joint';
/** Is it a lid, lever or knob of the thing `held` (its record)? A kettle must not find its own lid in the way, nor may it be aimed at. */
export function partOfHeld(r, held) { if (!held?.body) return false; for (let j = r.joint; j; j = j.parentJoint) if (j.owner?.body === held.body) return true; return false; }
let carried = null;
/** A spoon, a pen, a knife in the fingers: the axis a of the thing points up, away and to the left, its upper side to the eye. */
function slant(a) {
  const d = new THREE.Vector3(-0.7, 0.42, -0.58).normalize(), y = new THREE.Vector3(0, 1, 0), u = new THREE.Vector3(0, 0.6, 0.8); u.addScaledVector(d, -u.dot(d)).normalize(); const A = new THREE.Matrix4().makeBasis(a, y, new THREE.Vector3().crossVectors(a, y)), B = new THREE.Matrix4().makeBasis(d, u, new THREE.Vector3().crossVectors(d, u));
  return new THREE.Quaternion().setFromRotationMatrix(B.multiply(A.transpose()));
}
/** Degrees around the Blender axes x, y, z -> three. */
const blenderEuler = ([x, y, z]) => new THREE.Euler(x * RAD, z * RAD, -y * RAD, 'YZX');
