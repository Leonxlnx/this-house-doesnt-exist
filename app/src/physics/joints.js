// Jointed parts: doors, drawers, lids, knobs, levers, buttons, switches.
//
// Every joint is one coordinate `q` (radians or metres) with its own small dynamics (springs, dampers, latch, detents, the hand).
// How that coordinate meets the rest of the world depends on the mode:
//   body     hinge or slide on the house itself. A dynamic Rapier body that can only move along its joint: a hinge body has its centre of
//            mass on the pivot, locked translations and a huge inertia about the other axes. Contacts are solved by Rapier with the real
//            mass, afterwards the pose is put back exactly on the joint. So limits are exact, contents move by contact and friction, and a
//            thing caught in a closing drawer stops the drawer instead of exploding.
//   linked   a slide on a moving part (tray in a drawer): Rapier prismatic joint.
//   control  small things and everything that hangs on a moving part: no body, the colliders ride on the owner.
//
// Inside, forces and speeds are taken at the edge of the part (`arm` metres from the axis), see feel.js.
import * as THREE from 'three';
import { feelOf, curveAt } from './feel.js';

const RAD = Math.PI / 180, ZERO = { x: 0, y: 0, z: 0 };
/** Rapier writes into these when it is asked something in every step. Never keep them. */
const _at = { x: 0, y: 0, z: 0 }, _turn = { x: 0, y: 0, z: 0, w: 1 }, _speed = { x: 0, y: 0, z: 0 }, _base = { x: 0, y: 0, z: 0 };
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion(), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _r = new THREE.Vector3();
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const LATCH_TRAVEL = 0.004;                                   // a latch gives way after it was pushed this far against its force (m)
const SLOW = 1;                      // seconds a part creeps against something before it stops
const BRACE = 0.25;                  // seconds a closed part is pressed before it is held like a wall
const LEAN = 1.5;                    // the same for one that stands open and does not give way: the sheet of music on the fallboard of the piano kept both awake for good, and every step of the house dear (28 Dec)
/** Share of a way that is gone after dt when it is k in 1/120 s: smoothing that does not depend on the step. */
const share = (k, dt) => 1 - (1 - k) ** (dt * 120);
const NUDGE = 2e-3, HAIR = 5e-5;     // m/s and m: a tray on a thing (mode linked) that is slower than this and this close to its end is at rest. Pushed back in every step the lever and the crumb tray of the toaster hopped by a hundredth of a millimetre and kept the physics of the whole house awake for ever (27 Dec, a third of its cost at rest)
/**
 * Whatever is called on a body from here makes Rapier 0.21 sort the contacts of the whole house anew in its next step (every modified body counts as "the awake ones are not the same any more": 2 to 4 ms with a kitchen full of things,
 * 0.01 ms without). So a part that moves is told a new speed only when the one it has is wrong by more than 15 % or OFF_V (m/s at its edge), when it is more than OFF_X (m) behind or ahead of where it should be,
 * or after AGAIN seconds, because Rapier puts slow things to sleep; and it is put back on its rail only when it has left it by more than OFF_X / 8 or came to an end.
 */
const OFF_V = 0.08, OFF_X = 8e-4, AGAIN = 0.2;
const HUGE = 1e4;                                            // inertia about the locked axes, relative to the free one

/** Metadata like {"min":0,"max":-105}: the part opens to the negative side. The joint then turns its axis round, so that inside `lo` is always closed. */
export const opensBackwards = (hs) => hs.joint !== 'press' && hs.joint !== 'toggle' && Math.min(hs.min ?? 0, hs.max ?? 0) < 0 && Math.max(hs.min ?? 0, hs.max ?? 0) <= 0;

export class Joint {
  /**
   * @param phys  physics internals (index.js)
   * @param node  Object3D, its origin is the pivot
   * @param o     {hs, axis (local Vector3, points to the open side), sign (-1 when that is the opposite of hs.axis), owner {body|null, node|null}, arm, extent, com (local Vector3), parts (collider parts), mode}
   */
  constructor(phys, node, o) {
    const hs = o.hs; this.phys = phys; this.node = node; this.hs = hs; this.name = hs.name ?? node.name; this.kind = hs.joint; this.feel = feelOf(hs);
    this.mode = o.mode; this.owner = o.owner; this.angular = hs.joint !== 'slide' && hs.joint !== 'press'; this.unit = (this.angular ? RAD : 1) * (o.sign ?? 1); this.scale = Math.abs(this.unit);   // q = value * unit
    this.min = hs.joint === 'press' ? 0 : hs.min ?? 0; this.max = hs.joint === 'press' ? hs.depth ?? 0.003 : hs.max ?? (this.angular ? 90 : 0.4);
    if (this.max < this.min) [this.min, this.max] = [this.max, this.min];
    this.endless = !!hs.endless; const a = this.min * this.unit, b = this.max * this.unit; this.lo = this.endless ? -Infinity : Math.min(a, b); this.hi = this.endless ? Infinity : Math.max(a, b);
    this.axis = o.axis; this.arm = this.angular ? Math.max(o.arm, 0.006) : 1; this.com = o.com; this.parts = o.parts; this.colliders = []; this.body = null; this.children = []; this.slow = 0; this.press = 0; this.braced = false; this.slept = false;
    // exported pose = value `rest` (default 0); p0, q0 are the local pose at value 0
    const rest = clamp((hs.rest ?? 0) * this.unit, Math.min(this.lo, 0), Math.max(this.hi, 0));
    this.q0 = node.quaternion.clone(); this.p0 = node.position.clone();
    if (this.angular) this.q0.multiply(_q.setFromAxisAngle(this.axis, -rest)); else this.p0.addScaledVector(_v.copy(this.axis).applyQuaternion(this.q0), -rest);
    const start = hs.start !== undefined ? hs.start * this.unit : hs.joint === 'toggle' ? this.lo : rest;
    this.q = clamp(start, this.lo, this.hi); this.v = 0; this.qPrev = this.q; this.qShown = NaN; this.vBefore = 0; this.goal = this.q; this.lastEmit = this.q;
    this.extent = o.extent; this.mass = hs.mass ?? this.feel.mass ?? clamp((this.feel.areal ?? 10) * o.extent, 0.05, 120);
    this.m = this.mode === 'control' ? this.feel.mass && !hs.mass ? this.feel.mass : Math.min(this.mass, 6) / (this.angular ? 3 : 1) : this.mass / (this.angular ? 3 : 1);   // effective mass at the edge
    const zone = (z) => (!z ? 0 : this.angular ? (z.deg ?? 0) * RAD * this.arm : z.m ?? 0);
    this.softZone = this.feel.soft ? Math.min(zone(this.feel.soft), (this.hi - this.lo) * this.arm * 0.5) : 0; this.latchZone = zone(this.feel.latch);
    this.closes = this.kind === 'hinge' || this.kind === 'slide'; this.home = clamp(0, this.lo, this.hi); this.reach = Math.max(this.hi - this.home, this.home - this.lo) || 1;
    this.atClosed = this.closes && this.q <= this.lo + 1e-5; this.latched = this.atClosed && !!this.feel.latch; this.released = false; this.lever = null;
    this.locked = false; this.lockReason = null; this.hand = null; this.motor = null; this.fingerOn = false; this.isPressed = false; this.ext = 0; this.live = false; this.stuck = 0; this.strain = 0;
    this.detents = hs.detents ? hs.detents.map((d) => d * this.unit) : null; this.detentAt = this.detents ? this.nearestDetent(this.q) : -1;
    this.listeners = new Map(); this.sound = null;
    // what comes later (index.js, makeBody, contacts) has its place from the start: joints of several forms make the browser build a new number object for every q and v that is read
    this.id = 0; this.room = null; this.parentJoint = null; this.bc = null; this.bh = null; this.hsNode = node; this.rec = null; this.follow = false; this.held = 0; this.extT = 0; this.fingerV = 0.6; this.atOpen = false; this.aligned = false; this.free = null; this.rapier = null; this.shownV = NaN; this.lag = 0; this.told = 0;      // shownV: speed of the body, lag: how far it is from where it should be since it was told the last time (m at the edge), told: seconds since then
    // world frame at value 0
    this.P = new THREE.Vector3(); this.Q = new THREE.Quaternion(); this.A = new THREE.Vector3(); this.relP = new THREE.Vector3(); this.relQ = new THREE.Quaternion();
    this.initFrame(); this.showPose(this.q);
  }

  // ---------------------------------------------------------------- public API (app/README.md)
  get value() { return this.q / this.unit; }
  get open01() { return this.endless ? 0 : clamp((this.q - this.lo) / (this.hi - this.lo || 1), 0, 1); }
  /** 0..1 travel away from the resting position (levers may turn either way), and the value at full travel. */
  get turned() { return Math.abs(this.q - this.home) / this.reach; }
  get farValue() { return (this.hi - this.home >= this.home - this.lo ? this.hi : this.lo) / this.unit; }
  get velocity() { return this.v / this.unit; }
  /** Speed at the outer edge in m/s. */
  get edgeSpeed() { return Math.abs(this.v) * this.arm; }

  /** Drive to a value (degrees or metres). o: speed (value units per s), force (N at the edge), hold (keep driving), done (callback). */
  target(v, o = {}) {
    if (this.locked) return this;
    const t = clamp(v * this.unit, this.lo, this.hi);
    if (this.kind === 'toggle') { this.goal = t > (this.lo + this.hi) / 2 ? this.hi : this.lo; this.wake(); return this; }
    if (this.kind === 'press') { this.finger(t > this.hi * 0.5); return this; }
    const speed = o.speed ? Math.abs(o.speed) * this.scale : (this.feel.use?.speed ?? 0.12) / this.arm;
    this.motor = { ref: this.q, rv: this.v, to: t, speed: Math.max(speed, 1e-4), force: o.force ?? this.feel.hand * 1.4, hold: !!o.hold, done: o.done, wait: 0, late: 0 };
    if (this.latched && t > this.q + 1e-5) { if (this.lever && this.feel.latch.type === 'bolt') { this.lever.target(this.lever.farValue, { speed: 420 }); this.motor.wait = 0.14; } else this.unlatch(); }
    this.wake(); return this;
  }
  /** Jump to a value. */
  set(v) {
    this.loosen();
    this.q = this.qPrev = clamp(v * this.unit, this.lo, this.hi); this.v = 0; this.motor = null; this.goal = this.q; const closed = this.closes && this.q <= this.lo + 1e-5;
    this.latched = closed && !!this.feel.latch; const was = this.atClosed; this.atClosed = closed; this.writeBody(true); this.live = true; this.moveColliders();
    if (this.kind === 'press') this.isPressed = this.q > this.hi * 0.6;
    this.changed(); if (was && !closed) this.emit('open', { speed: 0 }); if (!was && closed) this.emit('close', { speed: 0 }); if (this.kind === 'toggle') this.emit(this.q === this.hi ? 'open' : 'close', { speed: 0 });
    if (this.body) this.phys.wakeAround(this.body); return this;
  }
  lock(reason = true) { this.locked = true; this.lockReason = reason; this.motor = null; return this; }
  unlock() { this.locked = false; this.lockReason = null; return this; }
  /** Events: change(value), open({speed}) leaves the closed position, close({speed}), opened (end stop reached), press({velocity}), release, detent({index, value}). Toggles: open = max side, close = min side. */
  on(ev, fn) { let s = this.listeners.get(ev); if (!s) this.listeners.set(ev, (s = new Set())); s.add(fn); return () => s.delete(fn); }
  emit(ev, a) { const s = this.listeners.get(ev); if (s) for (const f of s) { try { f(a, this); } catch (e) { this.phys.report(`joint ${this.name} ${ev}`, e); } } }

  // ---------------------------------------------------------------- the hand
  /** World axis, pivot and the direction a point of the part moves in. Returns metres per unit of q. */
  tangentAt(point, out) {
    this.updateFrame(); if (!this.angular) { out.copy(this.A); return 1; }
    _r.copy(point).sub(this.P); out.crossVectors(this.A, _r); const l = out.length(); if (l < 1e-4) { out.set(0, 0, 0); return 1e-4; } out.multiplyScalar(1 / l); return l;
  }
  /** Take the part by the hand. `radius`: metres per unit of q at the grabbed point. */
  grab(radius = this.arm) {
    this.motor = null; this.hand = { q: this.q, v: 0, last: this.q, ratio: clamp(radius / this.arm, 0.05, 1.5) };
    if (this.lever && this.latched) this.lever.target(this.lever.farValue, { speed: 420, hold: true });
    this.wake(); return this.hand;
  }
  /** Where the hand wants the part to be. */
  handTo(q) { if (this.hand) { this.hand.q = clamp(q, this.lo - 0.05 / this.arm, this.hi + 0.05 / this.arm); this.live = true; } }
  letGo() { if (!this.hand) return; this.hand = null; if (this.lever) { this.lever.motor = null; this.lever.live = true; } this.live = true; }
  /** Finger on a button or key. velocity 0..1. */
  finger(on, velocity = 0.6) { if (this.locked) return; this.fingerOn = on; if (on) this.fingerV = clamp(velocity, 0.05, 1); this.wake(); }
  flip() { if (this.locked) return; if (this.kind === 'toggle') { this.goal = this.goal === this.hi ? this.lo : this.hi; this.wake(); } }
  /** Contact force of another body at a point, newtons (vector), felt by small controls. */
  touched(force, point) { this.updateFrame(); const l = this.tangentAt(point, _w); this.ext = force.dot(_w) * (l / this.arm); this.extT = 0.05; this.live = true; }

  // ---------------------------------------------------------------- frames, colliders, body
  initFrame() {
    const n = this.node, par = n.parent, P = _v.copy(this.p0), Q = _q.copy(this.q0);
    if (par) { P.applyMatrix4(par.matrixWorld); par.getWorldQuaternion(_q2); Q.premultiply(_q2); }
    this.P.copy(P); this.Q.copy(Q); this.A.copy(this.axis).applyQuaternion(this.Q).normalize();
    const b = this.owner.body, h = this.owner.home; if (b) { const t = h?.p ?? b.translation(), r = h?.q ?? b.rotation();      // home: the place in the file of a thing that has settled by a hair since (image.js)
      _q2.set(r.x, r.y, r.z, r.w).invert(); this.relP.copy(this.P).sub(t).applyQuaternion(_q2); this.relQ.copy(_q2).multiply(this.Q); }
  }
  updateFrame() {
    const b = this.owner.body; if (!b) return;
    const t = b.translation(_at), r = b.rotation(_turn); _q2.set(r.x, r.y, r.z, r.w); this.P.copy(this.relP).applyQuaternion(_q2).add(t); this.Q.copy(_q2).multiply(this.relQ); this.A.copy(this.axis).applyQuaternion(this.Q);
  }
  /** Pose of the part at q in the world, into (p, r). */
  poseAt(q, p, r) { if (this.angular) { p.copy(this.P); r.copy(this.Q).multiply(_q2.setFromAxisAngle(this.axis, q)); } else { p.copy(this.P).addScaledVector(this.A, q); r.copy(this.Q); } }

  /** Along which of the three axes a slide of the house runs, if it is one of them: then Rapier holds it on its rail. */
  rails() { if (this.mode !== 'body' || this.angular) return; const a = this.A, e = 0.99999, k = Math.abs(a.x) > e ? 0 : Math.abs(a.y) > e ? 1 : Math.abs(a.z) > e ? 2 : -1; this.aligned = k >= 0; if (k >= 0) this.free = [k === 0, k === 1, k === 2]; }
  /** Creates the Rapier body (modes body and linked). Called once by physics. */
  makeBody(R, world) {
    this.poseAt(this.q, _v, _q); const d = R.RigidBodyDesc.dynamic().setTranslation(_v.x, _v.y, _v.z).setRotation(_q).setGravityScale(0).setSoftCcdPrediction(0.09);
    if (this.angular) d.lockTranslations(); else d.lockRotations();
    this.rails(); if (this.aligned) d.enabledTranslations(...this.free);
    const b = (this.body = world.createRigidBody(d));
    if (this.angular) { const I = this.m * this.arm * this.arm; _q.setFromUnitVectors(_w.set(1, 0, 0), this.axis); b.setAdditionalMassProperties(Math.max(this.mass, 1) * HUGE, ZERO, { x: I, y: I * HUGE, z: I * HUGE }, { x: _q.x, y: _q.y, z: _q.z, w: _q.w }, false); }
    else { const I = this.mass * 0.1; b.setAdditionalMassProperties(this.mass, { x: this.com.x, y: this.com.y, z: this.com.z }, { x: I, y: I, z: I }, { x: 0, y: 0, z: 0, w: 1 }, false); }
    if (!this.angular && !this.aligned) {                                                             // skewed or moving rail
      const base = this.owner.body ?? this.phys.ground, t = base.translation(), r = base.rotation(); _q2.set(r.x, r.y, r.z, r.w).invert();
      const a1 = _r.copy(this.P).sub(t).applyQuaternion(_q2).clone(), f2 = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), this.axis), f1 = _q2.clone().multiply(this.Q).multiply(f2);
      const jd = R.JointData.prismatic(a1, ZERO, { x: 1, y: 0, z: 0 }), j = (this.rapier = world.createImpulseJoint(jd, base, b, false));
      j.setLocalFrame1(a1, f1); j.setLocalFrame2(ZERO, f2); j.setLimits(this.lo, this.hi); j.setContactsEnabled(false);
    }
    return b;
  }
  /** Small parts: move the colliders on their owner. */
  moveColliders() {
    if (this.mode !== 'control' || !this.colliders.length || !this.follow) return;
    const b = this.owner.body, P = b ? this.relP : this.P, Q = b ? this.relQ : this.Q;
    _q.copy(Q); _v.copy(P); if (this.angular) _q.multiply(_q2.setFromAxisAngle(this.axis, this.q)); else _v.addScaledVector(_w.copy(this.axis).applyQuaternion(Q), this.q);
    for (let i = 0; i < this.colliders.length; i++) { const c = this.colliders[i], p = this.parts[i]; _r.copy(p.pos).applyQuaternion(_q).add(_v); _q2.copy(_q).multiply(_q3.set(p.rot.x, p.rot.y, p.rot.z, p.rot.w)); c.setTranslationWrtParent(_r); c.setRotationWrtParent(_q2); }          // on the house itself the parent is the ground body at the origin
  }
  writeBody(jump) {
    const b = this.body; if (!b) return; this.updateFrame(); this.poseAt(this.q, _v, _q); b.setTranslation(_v, false); b.setRotation(_q, false);
    if (this.angular) b.setAngvel(_w.copy(this.A).multiplyScalar(this.v), false); else { _w.copy(this.A).multiplyScalar(this.v); if (this.owner.body) _w.add(this.owner.body.linvel(_base)); b.setLinvel(_w, false); }
    this.shownV = this.v; this.lag = this.told = 0; if (jump) b.wakeUp();
  }

  /**
   * Things lean on a closed door from inside (bottles in the fridge, plates in a cupboard): it was pushed a hair and put back in every step, and that keeps
   * everything that touches it awake, and with it the physics of the whole house. After a while it is held like a wall, until it moves, is used or is hit.
   */
  brace(on) { if (on === this.braced) return; this.braced = on; const b = this.body, f = this.free; if (this.angular) b.lockRotations(on, false); else if (on || !f) b.lockTranslations(on, false); else b.setEnabledTranslations(f[0], f[1], f[2], false); }
  pressed(dt, write = true) { this.press += dt; if (this.press > (this.atClosed || this.locked ? BRACE : LEAN) && !this.braced && !this.live && !this.hand && !this.motor && !this.owner.body && this.v === 0) this.brace(true); if (write) this.writeBody(false); }
  loosen(seconds = 0) { this.press = -seconds; this.slow = 0; if (this.braced) this.brace(false); }
  /** It slept and something near it moved. When it stood against an obstacle, that may be gone now: it tries again. */
  stirred() { if (this.braced && !this.atClosed && !this.locked) this.loosen(); }

  wake() { this.loosen(); if (!this.angular) this.phys.rides?.take(this); if (this.body?.isSleeping()) { if (this.live) this.body.wakeUp(); else this.phys.wakeOn(this.body); } this.live = true; }
  get idle() { return !this.live && (!this.body || this.body.isSleeping()); }

  unlatch(speed = 0) { if (!this.latched) return; this.latched = false; this.strain = 0; this.phys.jointSound(this, 'unlatch', 0.5 + Math.min(speed, 1) * 0.3); }

  // ---------------------------------------------------------------- one step
  /** Before the world step: forces to a new speed. */
  pre(dt) {
    this.qPrev = this.q; this.vBefore = this.v;
    if (this.kind === 'press') return this.stepPress(dt);
    if (this.kind === 'toggle') return this.stepToggle(dt);
    const f = this.feel, arm = this.arm, m = this.m; if (this.owner.body) this.updateFrame();
    if (this.mode === 'linked') this.measure();
    let u = this.v * arm, F = 0, C = f.damping ?? 0; const L = f.latch; const x = (this.endless ? 0 : this.q - this.lo) * arm;
    if (this.locked) { this.v = 0; this.held = Infinity; if (this.body) this.writeSpeed(0, dt); if (!this.hand) this.live = false; return; }
    if (f.drag) C += f.drag * Math.abs(u);
    if (f.curve) F += curveAt(f.curve, this.angular ? this.q / RAD : this.q);
    if (f.gravity && this.angular) { _r.copy(this.com).applyQuaternion(_q.copy(this.Q).multiply(_q2.setFromAxisAngle(this.axis, this.q))); const g = (this.A.dot(_w.set(-_r.z, 0, _r.x)) * this.mass * 9.81 * -1) / arm; if (!(g < 0 && this.q > this.hi - 0.03 && -g < 0.12 * this.mass * 9.81)) F += g; }          // opened to its stop and nearly upright it stays, like every lid with a stay
    let load = 0; if (f.spring) { const k = f.spring / Math.max(this.reach * arm, 1e-3); load = k * (this.q - this.home) * arm; F -= load; C += k * dt; }              // load: what a hand or a motor adds against the spring, or a toaster lever would stop two thirds down
    if (this.ext) { F += this.ext; this.extT -= dt; if (this.extT <= 0) this.ext = 0; }
    // soft-close: a light spring pulls it home, an oil damper that gets stiffer towards the end sets the speed
    if (this.softZone && x < this.softZone) { const s = x / this.softZone; F -= f.soft.spring * Math.min(1, 0.4 + 2 * s); if (u < 0) C += f.soft.damping * (1 + 1.6 * (1 - s)); }
    // hand and motor: spring-dampers with limited strength
    let slack = f.friction ?? 0; const small = this.mode === 'control';
    if (this.hand) {
      const h = this.hand, w = small ? 55 : 17, k = m * w * w, c = 1.9 * m * w, r = h.ratio; h.v += ((h.q - h.last) / dt - h.v) * share(0.25, dt); h.last = h.q;
      let qt = h.q; if (this.detents) { const i = this.nearestDetent(qt), d = this.detents[i] - qt, width = (f.detent?.deg ?? 8) * this.scale; if (Math.abs(d) < width * 0.5) qt += d * 0.85; }
      const e = (qt - this.q) * arm, Fk = k * e + load + (this.latched ? 0 : c * h.v * arm) + (small ? 0 : slack) * clamp(e / 0.004, -1, 1), lim = f.hand * r;
      if (Math.abs(Fk - c * u) > lim) F += Math.sign(Fk - c * u) * lim; else { F += Fk; C += c; }
      if (small) slack = 0;
    } else if (this.motor) {
      const g = this.motor;
      if (g.wait > 0) { g.wait -= dt; if (g.wait <= 0) { this.unlatch(); if (this.lever) { this.lever.motor = null; this.lever.live = true; } } }
      else {
        const acc = g.speed / 0.22, d = g.to - g.ref, vd = Math.sign(d) * Math.min(g.speed, Math.sqrt(2 * acc * Math.abs(d))); g.rv += clamp(vd - g.rv, -acc * dt, acc * dt); g.ref += g.rv * dt;
        if ((g.to - g.ref) * d <= 0) { g.ref = g.to; g.rv = 0; }
        const w = small ? 60 : 22, k = m * w * w, c = 1.9 * m * w, Fk = k * (g.ref - this.q) * arm + load + c * g.rv * arm + (small ? 0 : slack) * (g.ref === g.to ? clamp(((g.to - this.q) * arm) / 0.002, -1, 1) : Math.sign(d));
        if (Math.abs(Fk - c * u) > g.force) { F += Math.sign(Fk - c * u) * g.force; this.stuck += dt; } else { F += Fk; C += c; this.stuck = 0; }
        if (small) slack = 0;
        const there = Math.abs(this.q - g.to) * arm < (small ? 4e-4 : 2.5e-3) && g.ref === g.to;
        const home = g.to === this.lo && this.closes && !g.hold && x < Math.max(this.softZone, L?.pull ? this.latchZone : 0);   // a push, then the damper or the magnet does the rest
        if (g.ref === g.to) g.late += dt;
        if ((there && !g.hold) || home || (g.late > 0.8 && !g.hold) || this.stuck > 0.7) { const blocked = this.stuck > 0.7; this.motor = null; this.stuck = 0; if (!blocked) try { g.done?.(); } catch (e) { this.phys.report('joint done', e); } }
      }
    } else if (this.detents && f.detent) {                                                            // falls into the nearest click
      const d = this.detents[this.nearestDetent(this.q)] - this.q, w = 70; if (d !== 0 && Math.abs(d) < f.detent.deg * this.scale) { F += clamp(m * w * w * d * arm, -f.detent.hold, f.detent.hold); C += 1.6 * m * w; slack = 0; if (Math.abs(d) * arm < 2e-5 && Math.abs(u) < 0.01) { this.q += d; u = 0; F = 0; } }
    }
    // latch; one that was knocked loose without opening catches again
    if (L && !this.latched && this.atClosed && x < 1e-4 && !this.hand && !(this.motor?.to > this.lo) && !this.released && !(this.lever?.turned > 0.55)) this.latched = true;
    if (this.latched) {
      const free = this.released || (this.lever && this.lever.turned > 0.55), hold = L.type === 'bolt' && this.lever ? (free ? 0.5 : 400) : free ? 0.5 : L.hold;
      if (F > hold) { this.unlatch(F / 100); u = 0; } else { this.v = 0; this.held = hold; this.strain = Math.max(0, this.strain - hold * dt); if (this.body) this.writeSpeed(0, dt); this.live = !!(this.hand || this.motor); return; }
    } else if (L && x < this.latchZone) {
      if (L.pull) F -= L.pull * (1 - x / this.latchZone) ** 2;
      if (L.push && !this.released) F += x > 0.3 * this.latchZone ? (u < 0 ? L.push : 0) : -1.6 * L.push;
    }
    // pressed against its end stop (by the soft-close spring, its weight, a hand): it stands still, or it would keep itself and its contents awake for ever
    const near = this.mode === 'linked' && !this.hand && !this.motor, still = near ? NUDGE : 0, gap = near ? HAIR : 1e-7;
    if (!this.endless && ((F <= 0 && u <= still && this.q <= this.lo + gap && (this.atClosed || !this.closes)) || (F >= 0 && u >= -still && this.q >= this.hi - gap && this.atOpen))) {
      this.v = 0; this.held = slack + Math.abs(F); if (this.mode === 'body') this.writeSpeed(0, dt); if (!this.hand && !this.motor && !this.ext) this.live = false; return;
    }
    // something stands in its way, and it hardly moves for a second: it rests there, until it is used, hit, or somebody takes the thing away
    if (this.mode === 'body' && !this.hand && !this.motor && !this.ext && !this.owner.body && F !== 0 && Math.abs(u) < 0.01) { if ((this.slow += dt) > SLOW) { this.v = 0; this.held = slack + Math.abs(F); this.writeSpeed(0, dt); this.live = false; this.brace(true); return; } } else this.slow = 0;
    let u1 = u + (F * dt) / m; const du = (slack * dt) / m; this.held = 0; if (this.braced && u1 !== 0) this.loosen();
    if (Math.abs(u1) <= du) { this.held = slack - (Math.abs(u1) * m) / dt; u1 = 0; } else u1 = (u1 - Math.sign(u1) * du) / (1 + (C * dt) / m);
    this.v = u1 / arm;
    if (small) { this.integrate(dt); if (u1 === 0 && !this.hand && !this.motor && !this.ext) this.live = false; }
    else if (this.mode === 'linked') { const j = (u1 - u) * m; if (Math.abs(j) > 1e-9) { const wake = !near || u1 !== 0 || Math.abs(u) > NUDGE; _v.copy(this.A).multiplyScalar(j); this.body.applyImpulse(_v, wake); this.owner.body?.applyImpulse(_v.negate(), wake); } if (u1 === 0 && !this.hand && !this.motor) this.live = false; }
    else { this.writeSpeed(this.v, dt); if (u1 === 0 && !this.hand && !this.motor) this.live = false; }
  }
  writeSpeed(v, dt) {
    const b = this.body, s = this.shownV; if (v === 0 && s === 0) return; this.told += dt;
    if (v !== 0 && s !== 0) { const off = (v - s) * this.arm; this.lag += off * dt; if (Math.abs(off) < Math.min(OFF_V, 0.15 * Math.abs(v) * this.arm) && Math.abs(this.lag) < OFF_X && this.told < AGAIN) return; }      // (not a number: unknown, it is told)
    this.lag = this.told = 0; this.shownV = v; _w.copy(this.A).multiplyScalar(v); if (this.angular) b.setAngvel(_w, v !== 0); else b.setLinvel(_w, v !== 0);
  }

  /** Reads q and v of a linked slide relative to its owner. */
  measure() { const t = this.body.translation(_at), l = this.body.linvel(_speed), o = this.owner.body?.linvel(_base) ?? ZERO; this.q = _r.set(t.x - this.P.x, t.y - this.P.y, t.z - this.P.z).dot(this.A); this.v = _r.set(l.x - o.x, l.y - o.y, l.z - o.z).dot(this.A); }

  /** After the world step: take what the contacts did, put the part back on its rail, limits, latch, events. */
  post(dt) {
    if (!this.body) return;
    if (this.mode === 'linked') { if (this.body.isSleeping()) return; this.updateFrame(); this.measure(); this.q = clamp(this.q, this.lo, this.hi); this.ends(dt, true); this.changed(); return; }
    const b = this.body, v0 = this.v, s0 = v0 === 0 || !(Math.abs(this.shownV) > 0) ? v0 : this.shownV; let v1, q1, off;      // s0: the speed it had before the step. off: how far it left its rail, squared
    if (this.angular) {
      const w = b.angvel(_speed); v1 = w.x * this.A.x + w.y * this.A.y + w.z * this.A.z; if (v0 === 0 && Math.abs(v1) < 1e-7) { this.changed(); return; }
      const r = b.rotation(_turn); _q.copy(this.Q).invert().premultiply(_q2.set(r.x, r.y, r.z, r.w)); const s = _q.x * this.A.x + _q.y * this.A.y + _q.z * this.A.z; q1 = 2 * Math.atan2(s, _q.w); off = 4 * Math.max(0, _q.x * _q.x + _q.y * _q.y + _q.z * _q.z - s * s) * 4; q1 += Math.round((this.q + v1 * dt - q1) / (2 * Math.PI)) * 2 * Math.PI;
    } else { const l = b.linvel(_speed); v1 = l.x * this.A.x + l.y * this.A.y + l.z * this.A.z; if (v0 === 0 && Math.abs(v1) < 1e-7) { this.changed(); return; } const t = b.translation(_at); q1 = _r.set(t.x - this.P.x, t.y - this.P.y, t.z - this.P.z).dot(this.A); off = this.aligned ? 0 : Math.max(0, _r.lengthSq() - q1 * q1); }
    if (v0 === 0 && Math.abs(v1) < 1e-3 && Math.abs(q1 - this.q) * this.arm < 1e-5) { this.pressed(dt, false); this.changed(); return; }       // at rest: writing it back every step would keep everything that lies in it awake
    this.shownV = v1; const dv = v1 - s0;
    const force = (Math.abs(dv) * this.arm * this.m) / dt;                                       // what contacts pushed with, at the edge
    if (v0 === 0 && force <= this.held) { this.v = 0; this.pressed(dt); return; }                // static friction or latch holds against it
    if (this.locked) { this.v = 0; this.pressed(dt); return; }
    if (this.latched) {                                                                              // a hit has to do the work that pushes the latch out of its catch
      this.strain += (force - this.held) * dt; if (this.strain < Math.sqrt(2 * this.held * LATCH_TRAVEL * this.m)) { this.v = 0; this.pressed(dt); return; }
      this.unlatch(force / 100);
    }
    this.press = 0; this.q = q1; const v = Math.abs(dv) * this.arm < 1e-5 ? v0 : v0 + dv; this.v = v; this.live = true; this.ends(dt, false);
    if (this.q !== q1 || this.v !== v || this.v === 0 || off > (OFF_X / 8) ** 2) this.writeBody(false); this.changed();
  }
  integrate(dt) { this.q += this.v * dt; this.ends(dt, false); this.moveColliders(); this.changed(); }

  /** End stops, latching, open and close events. */
  ends(dt, soft) {
    const f = this.feel, u = this.v * this.arm, sp = Math.abs(u); if (this.endless) return;
    if (this.q <= this.lo + (soft || f.latch ? 1e-5 : 1e-7)) {
      if (this.q < this.lo) this.q = this.lo;
      if (this.v <= 0) {
        if (!this.atClosed && this.closes) { this.atClosed = true; if (f.latch) { this.latched = true; } this.closedWith(sp); }
        else if (sp > 0.12 && !this.closes) this.phys.jointStop(this, sp);
        if (!soft) this.v = this.latched || this.softZone || sp < 0.12 ? 0 : -this.v * (f.stop ?? 0.1);
      }
    } else if (this.q >= this.hi - 1e-7) {
      this.q = Math.min(this.q, this.hi);
      if (this.v > 0) { if (sp > 0.08) this.phys.jointStop(this, sp); if (!this.atOpen) { this.atOpen = true; this.emit('opened', { speed: sp }); } if (!soft) this.v = sp < 0.1 ? 0 : -this.v * (f.stop ?? 0.1); }
    }
    if (this.atOpen && this.q < this.hi - 0.01 * (this.hi - this.lo)) this.atOpen = false;
    const gap = this.angular ? 0.7 * RAD : 0.002;
    if (this.atClosed && this.closes && this.q > this.lo + Math.min(gap, (this.hi - this.lo) * 0.05)) { this.atClosed = false; this.phys.jointSound(this, 'opening', 0.4); this.emit('open', { speed: sp }); }
  }
  closedWith(speed) { this.phys.jointClosed(this, speed); this.emit('close', { speed }); }

  nearestDetent(q) { let b = 0; for (let i = 1; i < this.detents.length; i++) if (Math.abs(this.detents[i] - q) < Math.abs(this.detents[b] - q)) b = i; return b; }
  changed() {
    if (this.detents) { const i = this.nearestDetent(this.q); if (i !== this.detentAt && Math.abs(this.detents[i] - this.q) < (this.feel.detent?.deg ?? 8) * this.scale * 0.4) { this.detentAt = i; this.phys.jointSound(this, 'detent', 0.5); this.emit('detent', { index: i, value: this.detents[i] / this.unit }); } }
    if (this.q === this.lastEmit) return; this.lastEmit = this.q; if (this.listeners.has('change')) this.emit('change', this.value);
  }

  stepPress(dt) {
    const w = this.feel.omega ?? 95, pushed = this.fingerOn || this.ext > (this.feel.actuate ?? 0.6), z = this.feel.zeta ?? 0.75, D = this.hi - this.lo;
    if (this.ext) { this.extT -= dt; if (this.extT <= 0) this.ext = 0; }
    if (pushed) { const t = 0.016 + 0.09 * (1 - (this.fingerOn ? this.fingerV ?? 0.6 : 0.6)) ** 2; this.v = Math.min(this.v + (D / t) * dt * 12, D / t); } else this.v = (this.v - w * w * (this.q - this.lo) * dt) / (1 + 2 * z * w * dt + w * w * dt * dt);
    this.q += this.v * dt; if (this.q >= this.hi) { this.q = this.hi; if (this.v > 0) this.v = 0; } if (this.q <= this.lo) { this.q = this.lo; if (this.v < 0) this.v = 0; }
    const s = this.q / (this.hi || 1);
    if (!this.isPressed && s > 0.6) { this.isPressed = true; const velocity = this.fingerOn ? this.fingerV ?? 0.6 : clamp(this.ext / 20, 0.1, 1); this.phys.jointSound(this, 'press', 0.3 + 0.4 * velocity); this.emit('press', { velocity }); }
    else if (this.isPressed && s < 0.4) { this.isPressed = false; this.phys.jointSound(this, 'release', 0.3); this.emit('release', {}); }
    this.moveColliders(); this.changed(); if (!pushed && this.q === this.lo && !this.isPressed) this.live = false;
  }
  stepToggle(dt) {
    const w = this.feel.omega ?? 120, z = this.feel.zeta ?? 0.6, mid = (this.lo + this.hi) / 2;
    if (this.ext) { if (this.ext > 1.5) this.goal = this.hi; else if (this.ext < -1.5) this.goal = this.lo; this.extT -= dt; if (this.extT <= 0) this.ext = 0; }
    const was = this.q > mid; this.v = (this.v + w * w * (this.goal - this.q) * dt) / (1 + 2 * z * w * dt + w * w * dt * dt); this.q += this.v * dt;
    if (this.q < this.lo || this.q > this.hi) { this.q = clamp(this.q, this.lo, this.hi); this.v *= -0.15; }
    const is = this.q > mid; if (is !== was) { this.phys.jointSound(this, 'flip', 0.6); this.emit(is ? 'open' : 'close', { speed: Math.abs(this.v) * this.arm }); }
    if (Math.abs(this.goal - this.q) < 1e-4 * (this.hi - this.lo) && Math.abs(this.v) < 0.05) { this.q = this.goal; this.v = 0; if (!this.ext) this.live = false; }
    this.moveColliders(); this.changed();
  }

  // ---------------------------------------------------------------- what is drawn
  /** Writes the node's local transform; alpha interpolates between the last two steps. */
  show(alpha) { if (!this.live && this.v === 0) { if (this.qShown === this.q && this.qPrev === this.q) return false; this.qPrev = this.q; } const q = this.qPrev + (this.q - this.qPrev) * alpha; if (q === this.qShown) return false; this.showPose(q); return true; }
  showPose(q) {
    const n = this.node; this.qShown = q;
    if (this.angular) n.quaternion.copy(this.q0).multiply(_q.setFromAxisAngle(this.axis, q)); else n.position.copy(this.p0).addScaledVector(_v.copy(this.axis).applyQuaternion(this.q0), q);
    if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; }
  }
}
