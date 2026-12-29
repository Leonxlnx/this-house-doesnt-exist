// What loose things do beyond the rigid bodies of Rapier: air, rolling, soft seats, marks on drywall, lamps with a cord and a bulb,
// pictures on a nail, table runners, glasses that hold something. One object for the whole house, `sys.tumble`, made by interact/hand.js.
//
// Metadata it understands on a prop (hs), all optional, lengths in metres in the frame of the asset (Blender axes):
//   "hang": [x, y, z]         hangs on one nail at this point, front towards -Y. Swings when bumped, comes off when it is taken or hit hard.
//                             Cloth (clothes on a hanger, a bag, a towel on a hook) swings to all sides, everything else flat on its wall
//   "tether": true          with "hang": it is tied there (a ball on a string from the ceiling). Swings to all sides for a long time, bumps into everything, never comes off; a hand can pull it aside
//   "cord": {"from": [x, y, z], "length": 1.83}    power cord that ends in the nearest outlet. Lamps with a mesh of cord material get one by themselves
//   "strip": 14               a cloth strip (table runner) of so many links along its longer side
//   "soft": 0.03              gives way by so much; seat cushions do by themselves
//   "balloon": "air" | "helium"
//   "sheet": true             flat and light: glides and flutters (found by itself for thin paper)
//   "container": {...}        lane B: when nobody else owns the liquid, it is made here and spills when the thing falls over
// This file has no default export on purpose: it is no behaviour of one node.
import * as THREE from 'three';
import { G as BITS, GROUPS, groups } from '../physics/groups.js';
import { bounceLoss, material, rollOf } from '../physics/materials.js';

const G = 9.81, RHO = 1.2, UP = new THREE.Vector3(0, 1, 0), AX = ['x', 'y', 'z'];
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _d = new THREE.Vector3(), _n = new THREE.Vector3(), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _W = new THREE.Vector3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4();
/** Blender axes of an asset -> three. */
const fromBlender = ([x, y, z]) => new THREE.Vector3(x, z, -y);
const isBad = (v) => !(Math.abs(v.x) + Math.abs(v.y) + Math.abs(v.z) < 1e4);

/** Two more bits for collision groups: big things carry cloth, and cushions and pillows know each other. */
const BIG = 1 << 9, FLUFF = 1 << 11;
/** How far something gives way (m), 0 for hard things. A word ("bed", "sofa") is for behaviors/seat.js, not for here. */
const softOf = (hs) => typeof hs.soft === 'number' ? hs.soft : ([].concat(hs.behavior ?? []).includes('sofa_cushion') && hs.role === 'seat' ? 0.03 : 0);

export class Tumble {
  constructor(sys) {
    this.sys = sys; this.phys = sys.physics; this.air = new WeakMap(); this.lamps = new Map(); this.cords = new Set(); this.hung = new Map(); this.strips = new Map(); this.softs = new Map(); this.liquids = new Map(); this.racks = []; this.marks = new Marks(sys);
    this.fresh = []; this.seen = 0; this.count = 0; this.beat = 0; this.kicks = 0; this.top = 0; this.off = [];
    const p = this.phys; if (!p?.tell || !p.props) return;                                             // no physics, or a stand-in
    const tell = p.tell, self = this; p.tell = function (r, o, impulse, c, speed) { tell.call(this, r, o, impulse, c, speed); self.hit(r, o, impulse, c, speed); };
    const push = p.impulse; p.impulse = function (node, ...a) { const r = this.byNode.get(node) ?? this.recOf(node); if (r) r.free = true; return push.call(this, node, ...a); };      // a push from code is meant as it is
    // rubber on a rug, a sofa, a book: how much of the bounce is gone is a property of both materials
    if (p.soften) p.soften = (a, b, n) => { const k = bounceLoss(a.mat, b.mat); for (const r of [a, b]) if (k && r.mass && r.body && material(r.mat).rule === 'max') { const l = r.body.linvel(), v = l.x * n.x + l.y * n.y + l.z * n.z; r.body.setLinvel({ x: l.x - n.x * v * k, y: l.y - n.y * v * k, z: l.z - n.z * v * k }, true); } };
    // behind the loading screen a room settles in one go: pictures are on their nails before, and cushions already carry
    const settle = p.settle; if (settle) p.settle = function () {
      if (!this.unsettled?.size) return; self.look(Infinity, true); const w = this.world, step = w.step, rooms = [...this.unsettled], round = [...this.props].filter((r) => r.body && !self.hung.has(r) && (r.round ??= roundness(r))); w.step = (...a) => { self.settling(round); return step.apply(w, a); };
      try { for (let i = 0; i < 3; i++) { settle.call(this); let up = 0; w.forEachActiveRigidBody(() => up++); if (!up || i === 2) break; for (const x of rooms) this.unsettled.add(x); } } finally { delete w.step; this.unsettled.clear(); }
    };
    const gone = p.removeRoom; if (gone) p.removeRoom = function (room) { gone.call(this, room); self.left(room); };
    const e = sys.events, on = (n, f) => { const x = e?.on?.(n, f); if (x) this.off.push(x); };
    on('grab', ({ node }) => this.taken(node)); on('drop', ({ node, thrown }) => this.dropped(node, thrown)); on('light', (x) => this.lit(x)); on('break', ({ node }) => this.forget(node));
  }

  // ---------------------------------------------------------------- which things are new
  /** New props since the last look, a few at a time (what hangs at once). Rooms come and go, so nobody has to tell. */
  look(limit = 8, early = false) {
    const { phys, fresh } = this; if (phys.nextId !== this.seen) { this.seen = phys.nextId; for (const r of phys.props) if (!r.tumbles) { r.tumbles = true; this.sort(r); r.early = !!(r.hs.hang || r.hs.strip || softOf(r.hs)); if (r.early) fresh.unshift(r); else fresh.push(r); } }
    for (let i = 0, k = 0; i < fresh.length && k < limit;) { const r = fresh[i]; if (early && !r.early) return; if (r.body && r.body.isEnabled?.() === false) { i++; continue; } fresh.splice(i, 1); if (!r.early) k++; if (!r.body) continue; try { this.meet(r); } catch (e) { this.sys.report?.(`tumble ${r.node.name}`, e); } }
    if (this.count % 60 === 0) this.sweep(); if (this.racks.length && this.count % 20 === 0) this.tie();
  }
  get lists() { return [this.lamps, this.hung, this.strips, this.softs, this.liquids]; }
  /** Forgets what is not there any more. */
  sweep() { for (const m of this.lists) for (const [r, x] of m) if (!r.body && !x.keep) { m.delete(r); x.dispose?.(); } }
  /** A room was taken out of the house, and with it the nail of a picture that somebody carries around. */
  left(room) { if (room === undefined || room === null) return; for (const [r, x] of this.hung) if (x.room === room && r.body) { this.hung.delete(r); x.release(); x.dispose(); } this.sweep(); }
  settling(round) {
    this.beat++; for (const r of round) if (r.body && !r.body.isSleeping()) { const w = r.body.angvel(); r.wv.set(w.x, w.y, w.z); this.roll(r, 1 / 120); }
    for (const s of this.softs.values()) { this.phys.read(s.rec); for (const r of s.near) if (r.body) { this.phys.read(r); r.awake = true; } s.carry(1 / 120); }
  }
  meet(r) {
    const { hs } = r, has = (b) => [].concat(hs.behavior ?? []).includes(b);
    if (hs.balloon) this.inflate(r); if (hs.hang) this.hang(r); if (r.mass > 2 && !hs.hang && hooksOf(this.sys, r).length) this.racks.push(r); if (hs.strip) this.strips.set(r, new Strip(this, r));
    if (has('lamp') || hs.cord) this.lamps.set(r, new Plugged(this, r));
    const soft = softOf(hs); if (soft) this.softs.set(r, new Soft(this, r, soft));
    const c = hs.container; if (c?.level > 0 && c.content && !hs.behavior && this.sys.fx?.liquid) { const i = c.inner ?? [0.03, 0.035, 0.08], b = c.base ?? 0.004, l = this.sys.fx.liquid(r.node, { profile: c.profile?.length > 1 ? c.profile : [[i[0] * 0.94, b], [i[0], b + Math.min(0.006, i[2] * 0.15)], [i[1], b + i[2]]], capacity: c.capacity, level: c.level, color: c.content }); if (l) this.liquids.set(r, l); }
  }
  /** A lamp has its weight in the foot. By volume it would be in the shade, and the lamp would fall over when somebody walks past. */
  ballast(r) {
    const H = 2 * r.bh.y, low = r.bc.y - r.bh.y, b = r.body, c = b.localCom(); if (c.y - low < 0.42 * H) return; const m = r.mass, w = Math.max(r.bh.x, r.bh.z), across = 0.15 * m * H * H, I = new THREE.Vector3(across, 0.32 * m * w * w, across);
    for (const x of r.colliders) x.setDensity(0); b.setAdditionalMassProperties(m, { x: r.bc.x * 0.2 + c.x * 0.8, y: low + 0.32 * H, z: r.bc.z * 0.2 + c.z * 0.8 }, { x: I.x, y: I.y, z: I.z }, { x: 0, y: 0, z: 0, w: 1 }, true); b.recomputeMassPropertiesFromColliders?.();
  }
  sort(r) {
    if (r.body && !r.hs.com && [].concat(r.hs.behavior ?? []).includes('lamp')) this.ballast(r);
    const fluffy = r.mat === 'fabric' || r.mat === 'foam', big = r.mass > 4 || r.radius > 0.35; if (r.body && !r.groups && (fluffy || big)) this.group(r, r.colliders.map(() => (GROUPS.prop | (((fluffy ? FLUFF : 0) | (big ? BIG : 0)) << 16)) >>> 0));
  }
  /** Collision groups of its own, also after it was in the hand. */
  group(r, list) { r.groups = list; if (!r.held) r.colliders.forEach((c, i) => c.setCollisionGroups(list[i] ?? list[0] ?? GROUPS.prop)); }
  /** Another collision shape for a thing: `at` in its own frame. */
  reshape(r, shape, at, vol) {
    const { phys } = this; for (const c of r.colliders) { phys.recs.delete(c.handle); phys.world.removeCollider(c, true); } r.colliders.length = 0;
    phys.rec(phys.world.createCollider(phys.desc([{ shape, pos: { x: at.x, y: at.y, z: at.z }, rot: { x: 0, y: 0, z: 0, w: 1 }, vol }], r.mat, r.hs, GROUPS.prop, Math.max(0.25, 2.2 * r.mass * G)).setMass(r.mass), r.body), r); r.body.recomputeMassPropertiesFromColliders?.();
  }
  forget(node) { const r = [...this.liquids.keys()].find((x) => x.node === node); if (r) { const l = this.liquids.get(r); this.liquids.delete(r); if (l.litres > 0.005) this.sys.fx.spill?.({ at: r.p1.clone(), litres: l.litres, liquid: l.liquid }); l.dispose?.(); } }

  // ---------------------------------------------------------------- time
  /** Every physics step, before the world moves. Costs nothing while the house is at rest. */
  fixed(h) {
    if (!this.phys?.props) return; this.beat++; if (this.fresh.length || this.phys.nextId !== this.seen) this.look(); for (const c of this.cords) if (c.live) c.step(h); if (!this.phys.awake) return;
    let top = this.around(); for (const r of this.phys.active) if (r.awake && r.body && r.mass) { this.guard(r); this.quiet(r, h); this.fly(r, h); if (r.round ??= roundness(r)) this.roll(r, h); }
    for (const s of this.softs.values()) s.carry(h); for (const s of this.strips.values()) s.carry(h); for (const r of this.phys.active) if (r.awake && r.body) { const l = r.body.linvel(); r.before = Math.hypot(l.x, l.y, l.z); if (r.before > top) top = r.before; } this.top = top;
  }
  update(dt) {
    if (!this.phys?.props) return; this.count++; this.look(); this.marks.update();
    for (const s of this.strips.values()) s.draw(); for (const l of this.lamps.values()) l.update(dt); for (const c of this.cords) if (c.live) c.draw(); for (const x of this.hung.values()) x.update(dt);
  }

  // ---------------------------------------------------------------- nothing explodes
  /** Speed of what is no loose thing but can push one: the person, doors and drawers. */
  around() { const v = this.sys.player?.velocity; let s = v ? Math.hypot(v.x, v.y, v.z) : 0; for (const j of this.phys.stepped ?? []) if (j.body) s = Math.max(s, Math.abs(j.v) * j.arm); return s; }
  /**
   * Thin things that were pressed into each other are thrown apart by Rapier with more energy than there was. Nothing leaves a hit faster than the fastest
   * thing that took part in it (rubber up to twice as fast), so what is faster after a hit than anything around it was gets that speed back.
   */
  guard(r) {
    const was = r.before; if (was === undefined || r.held || r.free) { r.free = false; return; } if (!(this.phys.stepCount - r.struck < 9)) return; const l = r.body.linvel(), s = Math.hypot(l.x, l.y, l.z), top = Math.max(was, (r.mat === 'rubber' ? 1.9 : 1.3) * (this.top ?? 0)) + 0.3; if (s <= top) return;
    const k = top / s, w = r.body.angvel(); r.body.setLinvel({ x: l.x * k, y: l.y * k, z: l.z * k }, false); r.body.setAngvel({ x: w.x * k, y: w.y * k, z: w.z * k }, false); this.kicks++;
  }

  /**
   * What has been lying there for three seconds and still trembles (a bottle that leans in a door, a round thing against a round thing) is no movement, it is
   * noise of the contact solver: it is held until something really moves it. Then it falls asleep by itself. Never put it to sleep from here, see physics/index.js.
   * A splinter of a few grams under a heavy lamp trembles fast without going anywhere: light things are judged by the way they make, not by their speed.
   */
  quiet(r, h) {
    if (r.held || r.free) { r.calm = r.spent = 0; return; } if (r.mass < 0.05) { if (!this.stays(r, h)) return; } else {
      if (r.lv.lengthSq() > 0.0036 || r.wv.lengthSq() > 0.36) { r.calm = 0; return; } if (!r.calm) { (r.lay ??= new THREE.Vector3()).copy(r.p1); (r.layq ??= new THREE.Quaternion()).copy(r.q1); } r.calm = (r.calm ?? 0) + h; if (r.calm < 3) return;
      if (r.lay.distanceToSquared(r.p1) > 1e-4 || Math.abs(r.layq.dot(r.q1)) < 0.9999) { r.calm = 0; return; }
    }
    const l = r.body.linvel(), w = r.body.angvel(); r.body.setLinvel({ x: l.x * 0.5, y: l.y * 0.5, z: l.z * 0.5 }, false); r.body.setAngvel({ x: w.x * 0.5, y: w.y * 0.5, z: w.z * 0.5 }, false);
  }

  /** A light thing has kept its pose for 1.5 s, or has not left a spot of 2 cm for 4 s. */
  stays(r, h) {
    if (!r.spent || r.spot.distanceToSquared(r.p1) > 4e-4) { (r.spot ??= new THREE.Vector3()).copy(r.p1); r.spent = 0; } r.spent += h;
    if (!r.calm || r.lay.distanceToSquared(r.p1) > 9e-6 || Math.abs(r.layq.dot(r.q1)) < 0.999) { (r.lay ??= new THREE.Vector3()).copy(r.p1); (r.layq ??= new THREE.Quaternion()).copy(r.q1); r.calm = 0; } r.calm += h; return r.calm > 1.5 || r.spent > 4;
  }

  // ---------------------------------------------------------------- air
  /** Areas and weights that decide how much the air matters. */
  airOf(r) {
    let a = this.air.get(r); const h = r.bh, form = h.x + 3 * h.y + 7 * h.z; if (a && (a.form ?? form) === form) return a; const A = new THREE.Vector3(4 * h.y * h.z, 4 * h.x * h.z, 4 * h.x * h.y), s = [h.x, h.y, h.z], thin = s.indexOf(Math.min(...s)), others = s.filter((_, i) => i !== thin), face = A.getComponent(thin), areal = r.mass / Math.max(face, 1e-6);
    const sheet = r.hs.sheet ?? (areal < 0.45 && s[thin] < 0.08 * Math.min(...others)); const boxy = r.vol ? clamp(r.vol / (8 * h.x * h.y * h.z), 0.3, 1) : 0.7;
    a = { form, A: A.multiplyScalar(boxy ** 0.66), thin: AX[thin], face, side: Math.sqrt(face), sheet, areal, light: r.mass / Math.max(A.x, A.y, A.z) < 6, soft: r.mat === 'fabric' || r.mat === 'foam' }; this.air.set(r, a); return a;
  }
  fly(r, h) {
    const s = r.lv.length(), a = this.airOf(r); if (r.held ? !a.light : s < (a.light ? 0.15 : 2)) return; const b = r.body, l = b.linvel(); _v.set(l.x, l.y, l.z);
    if (a.light && this.sys.fx?.windAt) { this.sys.fx.windAt(r.p1, _w.set(0, 0, 0)); _v.sub(_w); } const v = _v.length(); if (v < 0.05) return; _q.copy(r.q1);
    if (a.sheet && !r.held) { this.glide(r, a, v, h); return; }
    // blunt body: area seen from the front, drag coefficient about 1 (cloth and pillows 1.2)
    _n.copy(_v).applyQuaternion(_q2.copy(_q).invert()); const area = (Math.abs(_n.x) * a.A.x + Math.abs(_n.y) * a.A.y + Math.abs(_n.z) * a.A.z) / v, k = (0.5 * RHO * (r.hs.balloon ? 0.5 : a.soft ? 1.15 : r.round ? 0.5 : 0.95) * area * v * h) / this.inertiaOf(r), f = k / (1 + k);
    _v.multiplyScalar(-f); b.setLinvel({ x: l.x + _v.x, y: l.y + _v.y, z: l.z + _v.z }, false);
  }
  inertiaOf(r) { return r.heavy ?? r.mass; }
  /** A sheet of paper, a leaf: the force stands on its face and acts in front of its middle, so it swings from side to side, tips over and tumbles. */
  glide(r, a, v, h) {
    const b = r.body, t = b.angvel(), k0 = 0.5 * RHO * 1.7 * a.face; _n.set(0, 0, 0)[a.thin] = 1; _n.applyQuaternion(_q); const vn = _v.dot(_n); _a.copy(_v).addScaledVector(_n, -vn); const vt = _a.length();
    const k = (k0 * v * h) / (r.mass + 0.6 * RHO * a.face * a.side * 0.25), dv = (-vn * k) / (1 + k), drag = (0.02 + 0.13 * clamp((vt - 1.5) / 4, 0, 1)) * RHO * a.face * v * h / r.mass;                    // edge on it glides, but fast it bends and flaps. Implicit, a light sheet stops at once
    const J = dv * r.mass; b.setLinvel(_b.set(b.linvel().x, b.linvel().y, b.linvel().z).addScaledVector(_n, dv).addScaledVector(_a, -drag / (1 + drag)), false);
    // where the force acts: a quarter of the length in front of the middle when it flies edge on, in the middle when it falls flat
    _w.set(t.x, t.y, t.z); if (vt > 1e-3) { const arm = 0.21 * a.side * (vt / v); _c.copy(_a).multiplyScalar(arm / vt).cross(_d.copy(_n).multiplyScalar(J)); const I = (r.mass * a.side * a.side) / 12 + 0.02 * RHO * a.side ** 5; _w.addScaledVector(_c, 1 / I); }
    const spin = _w.length(), damp = ((0.09 * RHO * a.side ** 5 * (spin + 1.2 * v / a.side)) / ((r.mass * a.side * a.side) / 12)) * h; _w.multiplyScalar(1 / (1 + damp)); if (_w.length() > 30) _w.setLength(30); if (!isBad(_w)) b.setAngvel(_w, false);
  }
  /** Air or helium inside: it has the inertia of the air it moves, and hardly any weight. */
  inflate(r) {
    const gas = r.vol * RHO, helium = r.hs.balloon === 'helium', skin = Math.min(r.mass, gas * 0.45), all = skin + gas * (helium ? 0.14 : 1.02) + gas * 0.5, net = helium ? skin + gas * 0.14 - gas : skin + gas * 0.02;
    for (const c of r.colliders) c.setMass(all / r.colliders.length); r.body.recomputeMassPropertiesFromColliders?.(); r.body.setGravityScale(net / all, true); r.mass = r.heavy = all;
  }

  // ---------------------------------------------------------------- rolling
  /** A ball on a rug stops soon, on oak it rolls on. Also takes the endless spin on the spot away. */
  roll(r, h) {
    if (r.held || r.wv.lengthSq() < 0.01) return; const b = r.body; if ((this.beat + r.id) % 6 === 0) { r.under = null; this.phys.world.contactPairsWith(r.colliders[0], (c) => { const o = this.phys.recs.get(c.handle); if (o && (!r.under || o.kind === 'static')) r.under = o.mat; }); }
    if (!r.under) return; const w = b.angvel(), R = Math.max(r.kind === 'shard' ? r.radius * 0.5 : Math.min(r.bh.x, r.bh.y, r.bh.z), 0.004), slow = ((rollOf(r.under) + rollOf(r.mat) * 0.4 + (r.hs.rolls ? 0 : r.round)) * G * h * 2.5) / R;        // turning that is lost in this step
    _w.set(w.x, 0, w.z); const s = _w.length(), y = w.y - Math.sign(w.y) * Math.min(Math.abs(w.y), slow * 0.5); const k = s > 1e-4 ? Math.max(0, 1 - slow / s) : 0; b.setAngvel({ x: w.x * k, y, z: w.z * k }, false);
  }

  // ---------------------------------------------------------------- hits
  hit(r, o, impulse, c, speed) {
    if (r.kind !== 'prop' && r.kind !== 'shard') return; r.struck = this.phys.stepCount;
    if (o.kind === 'static' && r.kind === 'prop') this.marks.hit(r, o, c, speed);
    const l = this.lamps.get(r) ?? this.lamps.get(o); if (l) l.hit(speed, l.rec === r ? o : r);
    const x = this.hung.get(r); if (x) x.hit(impulse, c);
  }
  taken(node) { const r = this.phys?.byNode?.get(node); const h = this.hung.get(r); if (!h?.tether) h?.release(); if (r?.strip) for (const c of r.colliders) c.setCollisionGroups(CLOTH_HELD); }
  /** A picture that is let go in front of its nail is hung up again. */
  dropped(node, thrown) { const r = this.phys?.byNode?.get(node); if (!r) return; r.free = true; if (r.body && r.groups) this.group(r, r.groups); if (!thrown) this.hung.get(r)?.back(); }
  lit({ id, level }) { if (level > 0) for (const l of this.lamps.values()) if (l.dead && l.group === id) l.again = 0.12; }
  hang(r) { this.hung.set(r, new Hung(this, r)); }
  /** Loose things with hooks of their own (the stand of the fire tools): what hangs on them moves with them. */
  tie() { for (let i = this.racks.length - 1; i >= 0; i--) { const r = this.racks[i]; if (!r.body) { this.racks.splice(i, 1); continue; } for (const x of this.hung.values()) if (!x.host && x.rec !== r) x.tie(r); } }

  stats() { return { kicks: this.kicks, marks: this.marks.n, cords: this.cords.size, hung: this.hung.size, soft: this.softs.size }; }
  dispose() { for (const f of this.off) f(); for (const m of this.lists) { for (const x of m.values()) x.dispose?.(); m.clear(); } this.marks.dispose(); }
}

/** 0 for things that do not roll, otherwise how uneven they are (rolling loss): a ball 0.001, an apple 0.02. */
function roundness(r) {
  const h = [r.bh.x, r.bh.y, r.bh.z].sort((a, b) => a - b), fill = r.vol / (8 * h[0] * h[1] * h[2]), kind = r.hs.collider, food = r.mat.startsWith('food');      // fruit is flat, long or crooked, and its soft skin stops it from rocking
  if (r.kind === 'shard') return 0.015;                                                                // a curved splinter rocks, and must not do so for ever
  if (r.parts > 1) return 0; if (kind === 'sphere' || (h[2] - h[0] < (food ? 0.4 : 0.12) * h[2] && fill > 0.42 && fill < 0.62)) return food ? 0.02 : 0.001;
  if (kind === 'cylinder' || kind === 'capsule' || (fill > 0.68 && fill < 0.82 && Math.min(h[1] - h[0], h[2] - h[1]) < 0.03 * h[2])) return 0.002; return 0;
}

// ==================================================================================================== throwing and catching
/** An arm: about this much of its own mass moves along, and without anything in the hand it is this fast (m/s). */
const ARM = 0.45, ARM_SPEED = 19;
/** It flies where the person looks: at most this much higher (radians, 7 degrees). Without the limit a weak throw at something far away left the hand at 45 degrees. */
const LIFT = 0.12;
/** Speed of a throw. power 0..1: from a soft toss to all one has. A mug 14 m/s, an apple 16, a pillow 7 (too big to whip), a chair 3. */
export function throwSpeed(mass, radius, power) { const top = ARM_SPEED * Math.sqrt(ARM / (ARM + mass)) * Math.max(0.56, 1 / (1 + (radius / 0.42) ** 2)), soft = Math.min(4.2, top * 0.5); return soft + (top - soft) * clamp(power, 0, 1) ** 1.2; }

/**
 * Fills `plan` {dir, speed, spin, steps, under} for a throw from `from` to `target`. People aim so that it arrives: the lower of the two arcs that hit the
 * spot, and when it is too far away for this speed, as far as it goes. pitch: how far the person looks down (radians, negative).
 */
export function planThrow(plan, r, power, from, target, pitch = 0) {
  const under = pitch < -0.42 || (power < 0.12 && r.mass < 6), v = throwSpeed(r.mass, r.radius, power) * (pitch < -0.42 ? 0.72 : 1); _a.copy(target).sub(from); const y = _a.y, x = Math.hypot(_a.x, _a.z), flat = _b.copy(_a).setY(0); if (x < 1e-3) flat.set(0, 0, -1); else flat.divideScalar(x);
  const straight = Math.atan2(y, x), q = v ** 4 - G * (G * x * x + 2 * y * v * v); let up = x < 0.05 ? straight : q >= 0 ? Math.atan((v * v - Math.sqrt(q)) / (G * x)) : Math.PI / 4 + straight / 2;
  up = Math.min(up, straight + 0.75, Math.max(1.1, straight + 0.04)); up = Math.min(up, Math.max(straight - 0.02, Math.min(straight, pitch + 0.035) + LIFT)); if (straight < -1.2) up = straight; plan.dir.copy(flat).multiplyScalar(Math.cos(up)).setY(Math.sin(up)); plan.speed = v; plan.steps = Math.round(clamp(9 + r.mass * 1.2 - (under ? -4 : 0), 9, 24)); plan.under = under;
  // the wrist: a ball leaves with backspin, a plate turns flat like a disc, everything else tips over slowly, never twice the same
  const side = _c.crossVectors(flat, UP), h = r.bh, thin = h.y < 0.3 * Math.min(h.x, h.z), quick = v / Math.max(throwSpeed(r.mass, r.radius, 1), 0.1), wob = () => Math.random() - 0.5, soft = r.mat === 'fabric' || r.mat === 'foam'; plan.spin.set(0, 0, 0);
  if (r.round === undefined) r.round = roundness(r);
  if (r.round && r.kind !== 'shard') plan.spin.addScaledVector(side, (under ? 6 : 16) * quick + 2 * wob()); else if (thin && !soft && Math.max(h.x, h.z) < 0.25) plan.spin.addScaledVector(UP, -(4 + 9 * quick)).addScaledVector(side, wob() * 1.5);
  else plan.spin.addScaledVector(side, ((under ? 1.2 : -1) * (soft ? 2.2 : 5.5) * (0.35 + 0.65 * quick) * (0.8 + 0.4 * Math.random())) / (1 + r.mass * 0.45)).addScaledVector(UP, (wob() * 3) / (1 + r.mass)).addScaledVector(flat, (wob() * 2) / (1 + r.mass));
  return plan;
}

/** The thing in the air an open hand would catch: it comes close (or is just falling past), in front of the person. */
export function catchable(sys, eye, forward) {
  let best = null, score = 0.86; for (const r of sys.physics?.active ?? []) { if (!r.awake || !r.body || r.held || r.kind !== 'prop' || !(r.speed > 0.9) || r.mass > 4) continue; _a.copy(r.bc).applyQuaternion(r.q1).add(r.p1).sub(eye); const d = _a.length() - r.radius * 0.5; if (d > 1.35 || d < 0.05) continue; const c = _a.normalize().dot(forward) + (0.5 - d) * 0.05; if (c > score) { score = c; best = r; } }
  return best;
}

// ==================================================================================================== marks
const MAX_MARKS = 40, CELL = 96;
/** Material names of what a hit leaves something on. Scuffs only on hard paint, dents where drywall is behind it. */
const DRYWALL = /^(paint_wall|paint_ceiling|drywall)/, PAINTED = /^(paint_trim|paint_door|liv_painted|k_cab)/;

/** Small dents and scuffs: one mesh with room for 40 squares that lighten and darken what is behind them, so they always have the light of the wall. */
class Marks {
  constructor(sys) { this.sys = sys; this.n = 0; this.next = 0; this.mesh = null; this.wait = []; this.painted = new WeakMap(); this.last = -9; this.ray = new THREE.Raycaster(); }

  /** Energy and hardness decide: a pillow never leaves anything, an apple a faint smear, a mug a dent of a thumbnail. */
  hit(r, o, c, speed) {
    const hard = r.mat === 'paper' && r.mass > 0.2 ? 0.35 : material(r.mat).hard; if (hard < 0.2 || speed < 0.9 || !o.node) return; const n = _n.copy(c.normal), at = _W.copy(c.point);
    // what breaks at once has no contact to ask any more, then physics says "in its middle, upwards": it is where it was flying to
    if (n.y > 0.999 && r.body && c.point.distanceToSquared(r.body.translation()) < 1e-8) { const v = r.lv.length(); if (v < 1) return; n.copy(r.lv).multiplyScalar(-1 / v); at.addScaledVector(n, -Math.min(r.radius, 0.12)); } if (Math.abs(n.y) > 0.6 && at.y < (this.sys.camera?.position.y ?? 1.6)) return;
    const E = 0.5 * Math.min(r.mass, 6) * speed * speed * hard; if (E < 0.22 || this.wait.length > 3 || this.sys.time - this.last < 0.06) return; this.last = this.sys.time;
    this.wait.push({ E, r, at: at.clone(), n: n.clone(), along: r.lv.clone(), corner: r.round ? 0 : 1, rubber: r.mat === 'rubber' });
  }
  update() {
    // a hard hit may tear the board or go through it (damage_house.js, from about 6 J, one picture later at most): then there is nothing left to draw on
    const w = this.wait[0]; if (!w || !(w.late = (w.late ?? -1) + 1)) return; this.wait.shift(); const spot = this.wall(w); if (!spot) return;
    if (this.sys.damage?.house?.spots?.some((s) => s.distanceToSquared(spot.p) < 0.0064 && Math.abs(_a.copy(s).sub(spot.p).dot(spot.n)) < 0.015)) { this.clear(spot.p); return; } const dent = spot.dry && !w.rubber && w.E > (w.corner ? 1.1 : 2.6), k = Math.cbrt(w.E);      // something round spreads the blow, rubber gives way itself
    // direction of the smear on the wall
    _a.copy(w.along).addScaledVector(spot.n, -w.along.dot(spot.n)); const slip = _a.length(); if (slip < 0.05) _a.crossVectors(spot.n, UP).applyAxisAngle(spot.n, Math.random() * 6.28); _a.normalize();
    if (dent) this.add(spot, _c.copy(UP).applyAxisAngle(spot.n, 0.7 * (Math.random() - 0.5)).clone(), w.corner && w.E > 4 ? 2 : 1, clamp(0.011 * k, 0.012, 0.036), clamp(0.011 * k, 0.012, 0.036) * (0.85 + 0.3 * Math.random()), clamp(0.35 + 0.16 * k, 0.4, 0.95));
    if (!dent || slip > 0.8) this.add(spot, _a, 0, clamp(0.010 + 0.004 * slip, 0.012, 0.045), clamp(0.006 + 0.0035 * k, 0.007, 0.016), clamp(0.22 + 0.16 * k, 0.25, 0.6) * (spot.dry ? 1 : 0.8));
  }
  /** Older marks at a place where the board is gone now would hang in the air. */
  clear(at) { const P = this.mesh?.geometry.attributes.position; if (P) for (let i = 0; i < this.n * 4; i += 4) { _v.fromBufferAttribute(P, i).add(_c.fromBufferAttribute(P, i + 2)).multiplyScalar(0.5); if (_v.distanceToSquared(at) < 0.005) { for (let j = 0; j < 4; j++) P.setXYZ(i + j, 0, 0, 0); P.needsUpdate = true; } } }
  /** The painted surface at the hit: only the few hundred triangles of the painted walls of the rooms near it are asked. */
  wall({ at, n }) {
    const rooms = this.sys.world?.rooms?.values ? [...this.sys.world.rooms.values()].filter((r) => r.group && r.aabb?.distanceToPoint?.(at) < 0.3).map((r) => r.group) : [this.sys.scene], meshes = [];
    for (const g of rooms) { let l = g === this.sys.scene ? null : this.painted.get(g); if (!l) { l = []; g.traverse((m) => { if (m.isMesh && !m.isBatchedMesh && (DRYWALL.test(nameOf(m)) || PAINTED.test(nameOf(m)))) l.push(m); }); this.painted.set(g, l); } for (const m of l) if (m.parent) meshes.push(m); } if (!meshes.length) return null;      // looked for once per room, that is most of the work
    for (const s of [1, -1]) { this.ray.set(_a.copy(at).addScaledVector(n, 0.12 * s), _b.copy(n).multiplyScalar(-s)); this.ray.far = 0.26; const layers = this.ray.layers.mask; this.ray.layers.enableAll(); const h = this.ray.intersectObjects(meshes, false)[0]; this.ray.layers.mask = layers; if (!h?.face) continue; const N = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (N.dot(_b) > 0) continue; return { p: h.point.clone(), n: N, dry: DRYWALL.test(nameOf(h.object)) }; }
    return null;
  }
  /** kind: 0 smear, 1 dent, 2 dent of a corner with torn paint. up: direction of the top of the picture. */
  add(spot, up, kind, w, h, strength) {
    if (!this.mesh) this.make(); const i = this.next, P = this.mesh.geometry.attributes.position, U = this.mesh.geometry.attributes.uv; this.next = (i + 1) % MAX_MARKS; this.n = Math.min(this.n + 1, MAX_MARKS);
    _c.copy(up).addScaledVector(spot.n, -up.dot(spot.n)); if (_c.lengthSq() < 1e-4) _c.set(1, 0, 0).addScaledVector(spot.n, -spot.n.x); _c.normalize(); _d.crossVectors(_c, spot.n); if (kind === 0) { _v.copy(_c); _c.copy(_d); _d.copy(_v); }                      // a smear runs along its direction
    const row = strength > 0.62 ? 2 : strength > 0.4 ? 1 : 0, flip = kind && Math.random() < 0.5 ? 0.96 : 0, u0 = (kind + 0.02 + flip) / 3, u1 = (kind + 0.98 - flip) / 3, v0 = (row + 0.02) / 3, v1 = (row + 0.98) / 3; let k = i * 4;
    for (const [x, y, u, v] of [[-1, -1, u0, v0], [1, -1, u1, v0], [1, 1, u1, v1], [-1, 1, u0, v1]]) { _v.copy(spot.p).addScaledVector(_d, x * w).addScaledVector(_c, y * h).addScaledVector(spot.n, 0.0006 + i * 1e-5); P.setXYZ(k, _v.x, _v.y, _v.z); U.setXY(k++, u, v); }
    P.needsUpdate = U.needsUpdate = true; this.mesh.geometry.computeBoundingSphere(); this.mesh.visible = true;
  }
  make() {
    const g = new THREE.BufferGeometry(), ix = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(MAX_MARKS * 12), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(MAX_MARKS * 8), 2)); for (let i = 0; i < MAX_MARKS; i++) ix.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3); g.setIndex(ix);
    // the picture is 2 * wall * mark: 0.5 changes nothing, less is darker, more is lighter
    const t = new THREE.DataTexture(paintMarks(), CELL * 3, CELL * 3, THREE.RGBAFormat); t.colorSpace = THREE.NoColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
    const m = new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }); m.color.setScalar(127.5 / 128); m.forceSinglePass = true; m.name = 'tumble_marks';
    this.mesh = new THREE.Mesh(g, m); this.mesh.name = 'tumble_marks'; this.mesh.renderOrder = -5; this.mesh.castShadow = this.mesh.receiveShadow = false; this.mesh.raycast = () => {}; this.sys.scene.add(this.mesh);
  }
  dispose() { if (this.mesh) { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); this.mesh.material.map.dispose(); this.mesh.material.dispose(); this.mesh = null; } }
}
const nameOf = (m) => (Array.isArray(m.material) ? m.material[0] : m.material)?.name || m.hsRec?.name || '';

/** 3 x 3 pictures: columns smear, dent, corner dent; rows from faint to strong. Values around 128. */
function paintMarks() {
  const S = CELL * 3, out = new Uint8Array(S * S * 4), hash = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
  const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, s = u * u * (3 - 2 * u), t = v * v * (3 - 2 * v); return (hash(i, j) * (1 - s) + hash(i + 1, j) * s) * (1 - t) + (hash(i, j + 1) * (1 - s) + hash(i + 1, j + 1) * s) * t; };
  const step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  for (let row = 0; row < 3; row++) for (let kind = 0; kind < 3; kind++) for (let j = 0; j < CELL; j++) for (let i = 0; i < CELL; i++) {
    const x = (i + 0.5) / CELL * 2 - 1, y = (j + 0.5) / CELL * 2 - 1, seed = row * 17 + kind * 31, k = [0.45, 0.72, 1][row]; let r = 0, warm = 0;
    if (kind === 0) {                                                                                  // smear: fine streaks along x that start hard and run out
      const body = step(-0.95, -0.7, x) * (1 - step(-0.2, 0.95, x + 0.35 * noise(y * 5 + seed, 3))) * (1 - step(0.25, 0.8, Math.abs(y + 0.12 * Math.sin(x * 2 + seed))));
      const lines = 0.35 + 0.65 * step(0.3, 0.75, noise(x * 2.2 + seed, y * 15 + seed)); r = -0.34 * k * body * lines * (0.6 + 0.4 * noise(x * 14, y * 40)); warm = -0.02 * k * body;
    } else {
      const wob = 0.10 * (noise(Math.atan2(y, x) * 1.6 + 9 + seed, 2.3) - 0.5) * (kind === 2 ? 3.2 : 1.6), d = Math.hypot(x * (kind === 2 ? 1.25 : 1.06), y) + wob, R = 0.56;
      // the wall bends in at the edge, its floor is nearly flat. Light comes from above and a little from one side: the upper edge looks down and is darker, the lower one catches it, but less
      const slope = Math.exp(-(((d - R * 0.80) / 0.13) ** 2)), up = (0.92 * y + 0.38 * x) / Math.max(d, 0.05); r = slope * k * (up > 0 ? -0.25 * up : -0.13 * up) - 0.045 * k * (1 - step(R * 0.5, R, d));
      r += 0.03 * k * Math.exp(-(((d - R * 1.12) / 0.06) ** 2)) * (0.3 + noise(x * 9 + seed, y * 9));
      if (kind === 2) {                                                                                  // the edge of a mug or a book cuts the paint along an arc, and a shred of paper comes off beside it
        const a = Math.hypot(x - 0.18, y + 0.62) - 0.74 + 0.05 * (noise(x * 7 + seed, 4) - 0.5), along = 1 - step(0.20, 0.44, Math.abs(x + 0.05)), thick = 0.016 + 0.022 * noise(x * 11 + seed, 8);
        const torn = step(0.45, 0.55, noise(x * 8 + seed * 2, y * 8 + 3)) * step(0, 0.03, -a) * (1 - step(0.09, 0.17, -a)) * along; r = r * (1 - 0.6 * torn) + torn * 0.10 * k * (0.5 + noise(x * 34, y * 34));
        r += along * k * (0.09 * Math.exp(-(((a + 0.05) / 0.03) ** 2)) - 0.34 * Math.exp(-((a / thick) ** 2)) * (0.5 + 0.5 * noise(x * 16, seed)));
      }
    }
    const edge = 1 - step(0.86, 0.99, Math.max(Math.abs(x), Math.abs(y))), at = ((row * CELL + j) * S + kind * CELL + i) * 4; for (let c = 0; c < 3; c++) out[at + c] = clamp(Math.round(128 + 128 * edge * (r + warm * (c === 2 ? 1 : 0))), 0, 255); out[at + 3] = 255;
  }
  return out;
}

// ==================================================================================================== lamps
/** A lamp that stands on its own feet: cord to the outlet, a bulb that does not survive a fall. */
class Plugged {
  constructor(T, r) {
    this.T = T; this.sys = T.sys; this.rec = r; this.group = r.hs.group ?? null; this.dead = false; this.again = 0; this.bulbs = []; this.cord = null; let stub = null;
    r.node.traverse((n) => { if (!n.isMesh) return; const m = nameOf(n); if (/bulb/.test(m)) this.bulbs.push(n); else if (/yarn|cord|cable/.test(m)) stub ??= n; });
    try { this.cord = Cord.of(T, r, stub); } catch (e) { this.sys.report?.('tumble cord', e); }
  }
  /** Its bulb as physics/panes.js knows it: then that file decides when it breaks, with real splinters, and takes its share out of the light. */
  get glass() { return (this.unit ??= this.sys.panes?.of?.(this.rec.node)?.find((u) => u.kind === 'bulb') ?? null); }
  get works() { return !this.dead && !this.glass?.sheets?.some((x) => x.state === 2); }
  /** Did it fall over, or was it hit hard? The shade takes a part of the blow. */
  hit(speed, other) {
    if (this.dead || this.glass || !this.bulbs.length) return; const up = _a.set(0, 1, 0).applyQuaternion(this.rec.q1).y, blow = speed * (0.45 + 0.55 * material(other.mat).hard);
    if (blow > (up < 0.45 ? 1.15 : 3.6)) this.pop();
  }
  pop() {
    this.dead = true; const s = this.sys, at = this.bulbs[0].getWorldPosition(new THREE.Vector3()); if (!this.bulbs[0].geometry.boundingSphere) this.bulbs[0].geometry.computeBoundingSphere(); at.copy(this.bulbs[0].geometry.boundingSphere.center).applyMatrix4(this.bulbs[0].matrixWorld);
    const was = this.group ? s.lights?.group?.(this.group)?.level ?? 0 : 0; for (const b of this.bulbs) b.visible = false; try { s.audio?.play?.('break_glass', { at, gain: 0.3, rate: 1.55 }); s.fx?.crumbs?.({ at, count: 16, size: 0.0022, speed: 0.6, kind: 'glass' }); } catch (e) { s.report?.('tumble bulb', e); }
    if (was > 0) this.dark(0.05); s.events?.emit('bulb', { node: this.rec.node, group: this.group });
  }
  dark(seconds) { if (this.group && !this.others()) this.sys.lights?.group?.(this.group)?.set?.(0, seconds); }
  /** Another lamp of the same group that still works keeps its light. */
  others() { for (const l of this.T.lamps.values()) if (l !== this && l.group === this.group && l.works && l.rec.body) return true; return false; }
  update(dt) { if (this.again > 0 && (this.again -= dt) <= 0 && this.dead) this.dark(0); if (this.cord) this.cord.watch(); }
  unplugged() { if (this.dead) return; this.dead = true; this.dark(0); this.sys.audio?.play?.('plug_pop', { at: this.cord.end, gain: 0.35 }); }
  dispose() { this.cord?.dispose(); }
}

const LINKS = 30, SIDES = 6;
/** Power cord: a chain of points with friction on the floor. Drawn as one tube, asleep when the lamp stands. */
class Cord {
  /** Finds the way from the foot of the lamp to the nearest outlet. Returns null when there is none in reach. */
  static of(T, r, stub) {
    const hs = r.hs.cord ?? {}; if (!stub && !hs.from) return null; const { phys, sys } = T, inv = _m.compose(r.p1, r.q1, _a.set(1, 1, 1)).clone().invert(); let from, radius = 0.003, out = new THREE.Vector3(0, 0, 1);
    if (hs.from) from = fromBlender(hs.from); else {                                                   // the modelled stub: its end nearest to the lamp is where the cord comes out
      const P = stub.geometry.attributes.position, best = { near: Infinity, far: 0 }, end = new THREE.Vector3(); from = new THREE.Vector3(); stub.updateWorldMatrix(true, false);
      for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(stub.matrixWorld).applyMatrix4(inv); const d = Math.hypot(_a.x, _a.z); if (d < best.near) { best.near = d; from.copy(_a); } if (d > best.far) { best.far = d; end.copy(_a); } }
      out.copy(end).sub(from).setY(0).normalize(); from.y = Math.max(from.y, 0.006);
    }
    const start = from.clone().applyQuaternion(r.q1).add(r.p1), plug = nearestOutlet(sys, r, start); if (!plug) return null; const length = Math.max(hs.length ?? 1.83, 0);
    const c = new Cord(T, r, from, out.applyQuaternion(r.q1), start, plug, length, radius, stub); if (!c.route(phys)) return null; T.cords.add(c); if (stub) stub.visible = false; return c;
  }
  constructor(T, r, from, out, start, plug, length, radius, stub) {
    this.T = T; this.rec = r; this.from = from; this.out = out; this.start = start.clone(); this.plug = plug; this.end = plug.p.clone(); this.length = length; this.radius = radius; this.stub = stub; this.fixed = true; this.live = false; this.calm = 0; this.pull = 0; this.k = 0;
    this.p = Array.from({ length: LINKS }, () => new THREE.Vector3()); this.o = Array.from({ length: LINKS }, () => new THREE.Vector3()); this.ground = new Float32Array(LINKS); this.pose = r.p1.clone(); this.turn = r.q1.clone(); this.mesh = null;
  }
  floorAt(p) { const h = this.T.phys.raycast(_a.copy(p).setY(p.y + 0.04), _b.set(0, -1, 0), 4, { exclude: this.rec.node, filter: (r) => r.kind === 'static' || (r.kind === 'prop' && r.mass > 4) }); return h ? h.point.y : p.y; }
  /** Straight to the edge of what the lamp stands on, down, along the floor with some slack, up to the outlet. */
  route(phys) {
    const { start, plug } = this, way = [start.clone()], dir = _c.copy(plug.p).sub(start).setY(0), far = dir.length(); if (far < 1e-3) return false; dir.divideScalar(far); const d0 = dir.clone(), base = this.floorAt(start);
    way.push(start.clone().addScaledVector(this.out, 0.05).setY(base + this.radius)); let edge = null; for (let s = 0.05; s < far; s += 0.03) { const y = this.floorAt(_d.copy(start).addScaledVector(d0, s)); if (y < base - 0.08) { edge = start.clone().addScaledVector(d0, s + 0.01); edge.y = base + this.radius; way.push(edge, edge.clone().addScaledVector(d0, 0.02).setY(y + this.radius)); break; } }
    const foot = plug.p.clone().addScaledVector(plug.n, 0.05); foot.y = this.floorAt(foot) + this.radius; way.push(foot, plug.p.clone().addScaledVector(plug.n, 0.03)); void phys;
    let L = 0; for (let i = 1; i < way.length; i++) L += way[i].distanceTo(way[i - 1]); if (L > Math.max(this.length * 1.25, 2.6)) return false; this.length = Math.max(this.length, L * 1.06);
    // points at equal distances, the slack lies in a loose wave on the floor
    const seg = this.length / (LINKS - 1), side = _n.crossVectors(UP, d0).clone(), a = way.length - 2, flat = way[a].distanceTo(way[a - 1]), extra = this.length - L, amp = Math.sqrt(Math.max(0, extra * flat)) * 0.42, put = (t, out) => { let x = t; for (let i = 1; i < way.length; i++) { const l = way[i].distanceTo(way[i - 1]); if (x <= l || i === way.length - 1) { const u = l > 1e-5 ? Math.min(1, x / l) : 0; out.lerpVectors(way[i - 1], way[i], u); if (i === a) out.addScaledVector(side, amp * Math.sin(u * Math.PI) * Math.sin(u * 7.5 + 0.6)); return; } x -= l; } };
    for (let i = 0; i < LINKS; i++) { put((i / (LINKS - 1)) * L, this.p[i]); this.o[i].copy(this.p[i]); this.ground[i] = this.floorAt(this.p[i]); } this.seg = seg;
    for (let i = 0; i < 200; i++) this.step(1 / 120, true); this.build(); this.draw(); this.live = false; return true;
  }
  /** The lamp moved: the cord follows until it lies still. */
  watch() { const r = this.rec; if (!r.body) return; if (r.p1.distanceToSquared(this.pose) > 4e-6 || Math.abs(this.turn.dot(r.q1)) < 0.99999) { this.pose.copy(r.p1); this.turn.copy(r.q1); this.live = true; this.calm = 0; } }
  step(h, quiet = false) {
    const { p, o, ground, rec, seg, radius } = this, g = -G * h * h, last = LINKS - 1; let move = 0;
    for (let n = 0; n < 3; n++) { const i = (this.k = (this.k + 1) % LINKS); if (!quiet) ground[i] = this.floorAt(p[i]); }
    for (let i = 1; i < LINKS; i++) { if (i === last && this.fixed) continue; const x = p[i], y = o[i], low = x.y <= ground[i] + radius * 1.4, k = low ? 0.80 : 0.992, vx = (x.x - y.x) * k, vy = (x.y - y.y) * 0.992, vz = (x.z - y.z) * k; y.copy(x); x.x += vx; x.y += vy + g; x.z += vz; }
    if (rec.body) p[0].copy(this.from).applyQuaternion(rec.q1).add(rec.p1); if (this.fixed) { p[last].copy(this.end).addScaledVector(this.plug.n, 0.012); p[last - 1].copy(this.end).addScaledVector(this.plug.n, 0.012 + seg * 0.75).y -= seg * 0.35; }
    let taut = 0; for (let it = 0; it < 14; it++) {
      for (let i = it & 1; i < last; i += 1) { const a = p[i], b = p[i + 1]; _d.subVectors(b, a); const l = _d.length() || 1e-6, e = (l - seg) / l, wa = i === 0 ? 0 : 1, wb = i + 1 === last && this.fixed ? 0 : 1, w = wa + wb; if (!w) continue; a.addScaledVector(_d, (e * wa) / w); b.addScaledVector(_d, (-e * wb) / w); }
      if (it % 3 === 2) for (let i = 0; i + 2 < LINKS; i++) { const a = p[i], b = p[i + 2]; _d.subVectors(b, a); const l = _d.length() || 1e-6, want = seg * 1.72; if (l < want) { const e = (0.25 * (l - want)) / l, wa = i === 0 ? 0 : 1, wb = i + 2 === last && this.fixed ? 0 : 1; a.addScaledVector(_d, e * wa); b.addScaledVector(_d, -e * wb); } }       // it does not like to be bent
      for (let i = 1; i < LINKS; i++) if (p[i].y < ground[i] + radius) p[i].y = ground[i] + radius;
    }
    for (let i = 0; i < last; i++) taut = Math.max(taut, p[i].distanceTo(p[i + 1]) / seg - 1); for (let i = 1; i < last; i++) move = Math.max(move, p[i].distanceToSquared(o[i]));
    if (quiet) return; if (taut > 0.05 && this.fixed && rec.body) this.tug(taut, h); else this.pull = 0;
    this.calm = move < (0.012 * h) ** 2 ? this.calm + h : 0; if (this.calm > 0.4) this.live = false;
  }
  /** Fully stretched: it holds the lamp back, and with more than about 20 N the plug slips out of the wall. */
  tug(taut, h) {
    const F = Math.min(20, 400 * (taut - 0.05)), r = this.rec; _d.copy(this.p[1]).sub(this.p[0]).normalize().multiplyScalar(F * h); r.body.applyImpulseAtPoint(_d, this.p[0], true); this.pull = F >= 19.5 ? this.pull + h : 0;
    if (this.pull > 0.03) { this.fixed = false; this.o[LINKS - 1].copy(this.p[LINKS - 1]).addScaledVector(_d.subVectors(this.p[LINKS - 2], this.end).normalize(), -1.6 * h); for (const l of this.T.lamps.values()) if (l.cord === this) l.unplugged(); }
  }
  build() {
    const rings = (LINKS - 1) * 2 + 1, n = rings * SIDES, g = new THREE.BufferGeometry(), ix = []; for (const [k, s] of [['position', 3], ['normal', 3], ['uv', 2]]) { const a = new THREE.BufferAttribute(new Float32Array(n * s), s); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); }
    for (let i = 0; i < rings - 1; i++) for (let j = 0; j < SIDES; j++) { const a = i * SIDES + j, b = i * SIDES + ((j + 1) % SIDES); ix.push(a, a + SIDES, b, b, a + SIDES, b + SIDES); } g.setIndex(ix); for (let i = 0; i < rings; i++) for (let j = 0; j < SIDES; j++) g.attributes.uv.setXY(i * SIDES + j, (j / SIDES) * 0.02, (i / rings) * this.length);
    const m = (this.stub && (Array.isArray(this.stub.material) ? this.stub.material[0] : this.stub.material)) ?? new THREE.MeshStandardMaterial({ color: 0x191919, roughness: 0.6 }); this.node = new THREE.Group(); this.node.name = 'tumble_cord'; this.mesh = new THREE.Mesh(g, m); this.mesh.name = 'tumble_cord'; this.mesh.castShadow = this.mesh.receiveShadow = true; this.node.position.copy(this.start); this.node.add(this.mesh);
    const pm = new THREE.MeshStandardMaterial({ color: 0x8d8b84, roughness: 0.55 }); this.head = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.020, 0.030), pm); this.head.name = 'tumble_plug'; this.head.castShadow = true; this.node.add(this.head); (this.T.sys.scene).add(this.node); this.node.updateMatrixWorld(true); this.draw(); try { this.T.sys.world?.adopt?.(this.node); } catch (e) { this.T.sys.report?.('tumble cord', e); }
  }
  draw() {
    const { p, node, mesh } = this, P = mesh.geometry.attributes.position, N = mesh.geometry.attributes.normal, at = node.position; let k = 0; const last = LINKS - 1; _n.set(0.3, 0.9, 0.2).normalize();
    for (let i = 0; i <= last * 2; i++) {
      const a = i >> 1, odd = i & 1; if (odd) { const m = p[Math.max(a - 1, 0)], b = p[a], c = p[a + 1], d = p[Math.min(a + 2, last)]; _v.set(0, 0, 0).addScaledVector(m, -0.0625).addScaledVector(b, 0.5625).addScaledVector(c, 0.5625).addScaledVector(d, -0.0625); _w.subVectors(c, b); } else { _v.copy(p[a]); _w.subVectors(p[Math.min(a + 1, last)], p[Math.max(a - 1, 0)]); }
      if (_w.lengthSq() < 1e-12) _w.set(0, 0, 1); _w.normalize(); _n.addScaledVector(_w, -_n.dot(_w)); if (_n.lengthSq() < 1e-6) _n.set(_w.y, _w.z, _w.x).addScaledVector(_w, -(_w.y * _w.x + _w.z * _w.y + _w.x * _w.z)); _n.normalize(); _b.crossVectors(_w, _n);
      for (let j = 0; j < SIDES; j++, k++) { const t = (j / SIDES) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), x = _n.x * c + _b.x * s, y = _n.y * c + _b.y * s, z = _n.z * c + _b.z * s; N.setXYZ(k, x, y, z); P.setXYZ(k, _v.x - at.x + x * this.radius, _v.y - at.y + y * this.radius, _v.z - at.z + z * this.radius); }
    }
    P.needsUpdate = N.needsUpdate = true; mesh.geometry.computeBoundingSphere(); this.head.position.copy(p[last]).sub(at); _w.subVectors(p[last], p[last - 1]).normalize(); this.head.quaternion.setFromUnitVectors(_c.set(0, 0, 1), this.fixed ? _a.copy(this.plug.n).negate() : _w); this.end.copy(this.fixed ? this.end : p[last]); this.T.sys.world?.touch?.(node);
  }
  dispose() { this.T.cords.delete(this); try { this.T.sys.world?.release?.(this.node); } catch { /* optional */ } this.node?.removeFromParent(); this.mesh?.geometry.dispose(); }
}

/** Outlets of a room: things called outlet, or the white plates the shell builder puts 0.40 m above the floor. [{p, n, used}]. use_socket.js and use_cord.js ask here too. */
const outlets = new WeakMap();
export function outletsOf(sys, group) {
  let l = outlets.get(group); if (l) return l; l = []; outlets.set(group, l);
  group.traverse((n) => { if (/outlet/.test(n.userData?.asset ?? '') || sys.hs?.(n)?.outlet) { n.updateWorldMatrix(true, false); const e = n.matrixWorld.elements; l.push({ p: new THREE.Vector3(e[12], e[13], e[14]), n: new THREE.Vector3(e[8], 0, e[10]).normalize() }); } });
  group.traverse((m) => {                                                                              // dark slots of a receptacle: six small faces close together
    if (!m.isMesh || nameOf(m) !== 'plastic_black' || /^col_/.test(m.name)) return; const P = m.geometry.attributes.position, N = m.geometry.attributes.normal, heaps = new Map(); m.updateWorldMatrix(true, false);
    for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); const key = `${Math.round(_a.x / 0.09)},${Math.round(_a.y / 0.09)},${Math.round(_a.z / 0.09)}`; let h = heaps.get(key); if (!h) heaps.set(key, (h = { n: 0, box: new THREE.Box3(), dir: new THREE.Vector3() })); h.n++; h.box.expandByPoint(_a); if (N) h.dir.add(_b.fromBufferAttribute(N, i).transformDirection(m.matrixWorld)); }
    const list = [...heaps.values()]; for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) if (list[i] && list[j] && list[i].box.distanceToPoint(list[j].box.getCenter(_a)) < 0.045) { list[i].box.union(list[j].box); list[i].n += list[j].n; list[i].dir.add(list[j].dir); list[j] = null; }
    for (const h of list) { if (!h || h.n < 12) continue; h.box.getSize(_a); const s = [_a.x, _a.z].sort((a, b) => a - b); if (_a.y > 0.03 && _a.y < 0.075 && s[1] < 0.035 && s[1] > 0.008 && s[0] < 0.006) { h.dir.y = 0; if (h.dir.lengthSq() < 0.5) continue; l.push({ p: h.box.getCenter(new THREE.Vector3()), n: h.dir.clone().normalize() }); } }
  });
  return l;
}
function nearestOutlet(sys, r, from) {
  const groups = sys.world?.rooms?.values ? [...sys.world.rooms.values()].filter((x) => x.group && (x.id === r.room || x.aabb?.distanceToPoint?.(from) < 0.2)).map((x) => x.group) : [sys.scene]; let best = null, d = 3.2;
  for (const g of groups) for (const o of outletsOf(sys, g)) { if (o.used && o.used.body) continue; const x = Math.hypot(o.p.x - from.x, o.p.z - from.z); if (x < d && Math.abs(o.p.y - from.y) < 1.4) { d = x; best = o; } } if (best) best.used = r; return best && { p: best.p.clone().addScaledVector(best.n, 0.002).setY(best.p.y + 0.018), n: best.n };
}

// ==================================================================================================== pictures
/** On one nail: a pendulum with some friction at the wall. */
class Hung {
  constructor(T, r) {
    this.T = T; this.rec = r; this.room = r.room; const at = Array.isArray(r.hs.hang) ? r.hs.hang : [0, 0, r.bc.y + r.bh.y * 0.7]; this.local = fromBlender(at); this.normal = new THREE.Vector3(0, 0, 1).applyQuaternion(r.home.q).setY(0).normalize();
    this.nail = this.local.clone().applyQuaternion(r.home.q).add(r.home.p); this.level = r.home.q.clone(); this.joint = null; this.wait = 0; this.tether = !!r.hs.tether; this.free = this.tether || r.mat === 'fabric'; const c = r.body.localCom(), l = Math.max(Math.hypot(c.x - this.local.x, c.y - this.local.y, c.z - this.local.z), 0.01); this.w2 = (G * l) / (l * l + (r.bh.x ** 2 + r.bh.y ** 2) / 3); this.catchIt();
  }
  catchIt() {
    const { T, rec: r } = this, R = T.sys.RAPIER; if (this.joint || !r.body) return; const l = this.level;
    this.pin ??= T.phys.world.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(this.nail.x, this.nail.y, this.nail.z).setRotation({ x: l.x, y: l.y, z: l.z, w: l.w })); this.pin.userData = null;
    this.joint = T.phys.world.createImpulseJoint(this.free ? R.JointData.spherical({ x: 0, y: 0, z: 0 }, this.local) : R.JointData.revolute({ x: 0, y: 0, z: 0 }, this.local, { x: 0, y: 0, z: 1 }), this.pin, r.body, true); this.joint.setContactsEnabled?.(false);
    if (this.tether) { r.body.setAngularDamping(0.3); r.body.setLinearDamping(0.2); return; }          // air and a knot: half the swing is gone after 7 s (the swing is all linear motion), and what it meets on the way is solid
    for (const c of r.colliders) c.setCollisionGroups(HANGING); r.body.setAngularDamping((this.free ? 1.8 : 0.9) * clamp(Math.sqrt(this.w2) / 5, 1, 3)); r.body.setLinearDamping(this.free ? 0.4 : 0.1);
  }
  release() { if (!this.joint) return; const { T, rec: r } = this; try { T.phys.world.removeImpulseJoint(this.joint, true); } catch { /* gone with the body */ } this.joint = null; this.wait = 0.4; if (r.body) { r.body.setAngularDamping(0.25); r.body.setLinearDamping(0.02); if (!r.held) T.group(r, r.groups ?? r.colliders.map(() => GROUPS.prop)); } }
  /** Is my hook one of r's? Then nail and level belong to r. */
  tie(r) {
    if (!this.nail || _a.copy(this.nail).sub(r.p1).length() > 2 * r.radius + 0.1 || !hooksOf(this.T.sys, r).some((p) => _a.copy(p).applyQuaternion(r.q1).add(r.p1).distanceTo(this.nail) < 0.02)) return; const back = r.q1.clone().invert();
    this.host = { r, nail: this.nail.clone().sub(r.p1).applyQuaternion(back), level: back.clone().multiply(this.level), normal: this.normal.clone().applyQuaternion(back) };
  }
  /** Once a picture: the nail goes where its stand is. When the stand lies down, what hung on it is loose. */
  ride() {
    const { host, rec: r } = this, h = host.r; if (!h.body) { this.host = null; this.release(); return; } const p = h.body.translation(), q = h.body.rotation(); _q.set(q.x, q.y, q.z, q.w); _d.copy(host.nail).applyQuaternion(_q).add(p); const way = _d.distanceTo(this.nail); _q2.copy(_q).multiply(host.level);
    if (way < 1e-4 && Math.abs(_q2.dot(this.level)) > 0.999999) return; this.nail.copy(_d); this.level.copy(_q2); this.normal.copy(host.normal).applyQuaternion(_q).setY(0).normalize(); const l = this.level;
    this.pin.setTranslation({ x: _d.x, y: _d.y, z: _d.z }, true); this.pin.setRotation({ x: l.x, y: l.y, z: l.z, w: l.w }, true); if (!this.joint || !r.body || r.held) return; if (_n.set(0, 1, 0).applyQuaternion(_q).y < 0.8) { this.release(); return; }
    if (way > 0.15) this.T.phys.place(r.node, this.nail.clone().sub(_a.copy(this.local).applyQuaternion(l)), l.clone()); else r.body.wakeUp();          // a jump: it is there too, not dragged through the room
  }
  /** Angle from level, radians. */
  get lean() { _a.set(1, 0, 0).applyQuaternion(this.rec.q1); _b.set(1, 0, 0).applyQuaternion(this.level); return Math.atan2(_c.crossVectors(_b, _a).dot(this.normal), _a.dot(_b)); }
  /** A knock from below lifts the wire off the nail, a hard one tears it off. */
  hit(impulse, c) { if (!this.joint || this.tether) return; const r = this.rec, dv = impulse / r.mass, up = Math.abs(c.normal.y) > 0.6 && c.point.y < r.p1.y ? (this.free ? 1.2 : 0.55) : this.free ? 5 : 1.9; if (dv > up) this.wait = -1; }
  update(dt) {
    if (this.host) this.ride(); if (this.wait < 0) { this.release(); return; } if (!this.joint || !this.rec.body) return;
    if (this.tether) {          // awake until it hangs straight, or until it has leaned against something for two seconds
      const r = this.rec; if (!r.awake) return; const w = r.body.angvel(), tilt = Math.acos(clamp(_d.set(0, 1, 0).applyQuaternion(r.q1).y, -1, 1)); this.quiet = w.x * w.x + w.y * w.y + w.z * w.z < 1e-5 ? (this.quiet ?? 0) + dt : 0; if (tilt > 0.004 && this.quiet < 2) r.body.wakeUp(); return;
    }
    // Rapier lets a pendulum fall asleep at its turning point, crooked: it stays awake as long as there is a swing left in it
    if (this.rec.awake) { const w = this.rec.body.angvel(), s2 = w.x * w.x + w.y * w.y + w.z * w.z, tilt = Math.acos(clamp(_d.set(0, 1, 0).applyQuaternion(this.rec.q1).dot(_n.set(0, 1, 0).applyQuaternion(this.level)), -1, 1)); if (s2 > 0.0036 && tilt * tilt + s2 / this.w2 > 1.6e-4) this.rec.body.wakeUp(); }
    if (this.free) { this.sway(dt); return; }
    // friction between frame and wall: small swings stop, also when it does not hang level any more
    const r = this.rec; if (r.awake) { const w = r.body.angvel(), s = Math.hypot(w.x, w.y, w.z), lean = Math.abs(this.lean); if (s > 0) { const k = s < 0.10 && lean < 0.02 ? 0 : Math.max(0, 1 - (0.10 * dt) / s); r.body.setAngvel({ x: w.x * k, y: w.y * k, z: w.z * k }, false); } }
  }
  /** Clothes: the hook turns on the rod with some friction, so it comes back from a twist, but not quite. Cloth stops soon. */
  sway(dt) {
    const r = this.rec; if (!r.awake) return; _a.set(1, 0, 0).applyQuaternion(r.q1).setY(0); _b.set(1, 0, 0).applyQuaternion(this.level).setY(0); const yaw = Math.atan2(_c.crossVectors(_b, _a).y, _a.dot(_b)), tilt = 1 - _d.set(0, 1, 0).applyQuaternion(r.q1).dot(_n.set(0, 1, 0).applyQuaternion(this.level));
    const w = r.body.angvel(), s = Math.hypot(w.x, w.y, w.z), k = s < 0.08 && tilt < 2e-4 ? 0 : Math.max(0, 1 - (0.25 * dt) / Math.max(s, 1e-6)), turn = Math.abs(yaw) > 0.07 ? -Math.sign(yaw) * Math.min(9 * (Math.abs(yaw) - 0.05), 8) * dt : 0;
    if (s > 0 || turn) r.body.setAngvel({ x: w.x * k, y: w.y * k + turn, z: w.z * k }, false);
  }
  back() {
    if (this.joint || !this.rec.body) return; const r = this.rec, d = _a.copy(this.local).applyQuaternion(r.q1).add(r.p1).sub(this.nail), out = d.dot(this.normal), side = Math.hypot(d.x - this.normal.x * out, d.z - this.normal.z * out);
    if (out > (this.free ? -0.45 : -0.1) && out < 0.55 && side < 0.22 && Math.abs(d.y) < 0.22 && _b.set(0, 0, 1).applyQuaternion(r.q1).dot(this.normal) > (this.free ? -2 : 0.5)) { const tilt = (Math.random() - 0.5) * 0.05; _q.copy(this.level).multiply(_q2.setFromAxisAngle(_c.set(0, 0, 1), tilt)); _d.copy(this.local).applyQuaternion(_q); this.T.phys.place(r.node, _d.negate().add(this.nail), _q.clone()); this.catchIt(); this.T.sys.audio?.play?.('metal_tick', { at: this.nail, gain: 0.25 }); }
  }
  dispose() { this.joint = null; try { if (this.pin?.isValid()) this.T.phys.world.removeRigidBody(this.pin); } catch { /* the world is gone */ } this.pin = null; }
}
/** The hooks a loose thing carries itself, in its own frame ({"socket": "hook"}). Nearly none has any: asked once, of things over 2 kg only. */
const hooksOf = (sys, r) => (r.hooks ??= (() => { const out = []; r.node.updateWorldMatrix(true, true); r.node.traverse((n) => { if (n !== r.node && sys.hs?.(n)?.socket === 'hook') out.push(r.node.worldToLocal(n.getWorldPosition(new THREE.Vector3()))); }); return out; })());
/** A hanging picture touches loose things, not the wall behind it. */
const HANGING = ((GROUPS.prop & 0xffff0000) | (GROUPS.prop & 0xffff & ~(1 | 2 | 64))) >>> 0;

// ==================================================================================================== cloth strips
// Links of cloth touch the house and big things (tables, chairs), but not what stands on them: a vase of two kilos on a plate of twenty grams is more than
// a contact solver can do. The friction between the two is computed here instead, it is only a line of school physics.
const CLOTH = groups(BITS.PROP, 1 | 2 | 64 | 8 | BIG | (1 << 14)), CLOTH_HELD = groups(16, 1 | 2 | 64 | BIG | (1 << 14));
/** Another friction, also for contacts that exist already: Rapier looks at it again only when something it watches changes, here a bit nobody uses. */
const rub = (x, friction, rule) => { x.setFriction(friction); x.setFrictionCombineRule(rule); x.setCollisionGroups((x.collisionGroups() ^ ((1 << 10) << 16)) >>> 0); };
/** Table runner: a chain of thin plates. What stands on it is carried along when it is pulled slowly, and stays behind when it is pulled fast. */
class Strip {
  constructor(T, r) {
    // A cloth whose ends hang down over the table has a flat plate to lie with (col_...): the links are made from that one, the box around everything would give plates 19 cm thick inside the table.
    const own = r.colliders.length === 1 ? r.colliders[0] : null, he = own?.halfExtents?.(), at = he && he.y < 0.3 * r.bh.y ? own.translationWrtParent?.() : null, bc = at ? new THREE.Vector3(at.x, at.y, at.z) : r.bc, bh = at ? new THREE.Vector3(he.x, he.y, he.z) : r.bh;
    this.T = T; const { phys, sys } = T, R = sys.RAPIER, n = (this.n = clamp(r.hs.strip | 0, 4, 24)), k = bh.x > bh.z ? 'x' : 'z', o = k === 'x' ? 'z' : 'x', len = (2 * bh[k]) / n, th = Math.max(bh.y, 0.0012); this.axis = k; this.mesh = null;
    r.node.traverse((m) => { if (m.isMesh && !/^col_/.test(m.name)) this.mesh ??= m; }); this.node = r.node; this.name = r.hs.name ?? 'table runner'; const world = new THREE.Matrix4().compose(r.p1, r.q1, _a.set(1, 1, 1)), mass = Math.max(r.mass / n, 0.012), room = r.room;
    phys.dropProp(r); this.links = []; this.rest = []; const size = { x: 0, y: 2 * th, z: 0 }; size[k] = len * 0.985; size[o] = 2 * bh[o]; const geo = new THREE.BoxGeometry(size.x, size.y, size.z), mat = new THREE.MeshBasicMaterial({ visible: false });
    for (let i = 0; i < n; i++) {
      const g = new THREE.Object3D(); g.name = `${r.node.name}_${i}`; g.userData = { hs: { prop: true, mass, mat: 'fabric', collider: 'box', name: this.name, friction: r.hs.friction ?? 0.35 } }; const c = new THREE.Mesh(geo, mat); c.name = 'col_strip'; c.visible = false; c.userData.name = 'col_strip'; g.add(c);
      const p = new THREE.Vector3().copy(bc); p[k] = bc[k] - bh[k] + (i + 0.5) * len; this.rest.push(p.clone()); g.position.copy(p).applyMatrix4(world); g.quaternion.copy(r.q1); sys.scene.add(g); g.updateMatrixWorld(true); const rec = phys.adopt(g); rec.room = room; rec.radius = Math.min(rec.radius, 0.2); this.links.push(rec); const e = th * 0.9; T.reshape(rec, new R.RoundCuboid(size.x / 2 - e, th - e, size.z / 2 - e, e), { x: 0, y: 0, z: 0 }, size.x * size.y * size.z); rec.strip = this; T.group(rec, [CLOTH]); rec.body.setLinearDamping(0.9); rec.body.setAngularDamping(5); rec.body.setDominanceGroup(1);      // until somebody pulls: a vase of 2.4 kg pressed a plate of 20 g through the table top, sank in and crept away
      if (i) { const a = { x: 0, y: 0, z: 0 }, b = { x: 0, y: 0, z: 0 }; a[k] = len / 2; b[k] = -len / 2; const j = phys.world.createImpulseJoint(R.JointData.spherical(a, b), this.links[i - 1].body, rec.body, true); j.setContactsEnabled?.(false); }
    }
    const m = this.mesh; if (m) { m.updateWorldMatrix(true, false); const old = m.geometry, g = old.clone(), P = old.attributes.position, N = old.attributes.normal, toRest = _m.copy(world).invert().multiply(m.matrixWorld).clone(), nm = new THREE.Matrix3().setFromMatrix4(toRest); this.src = new Float32Array(P.count * 3); this.nor = new Float32Array(P.count * 3); this.bind = new Float32Array(P.count);
      for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(toRest); _a.toArray(this.src, i * 3); if (N) _b.fromBufferAttribute(N, i).applyMatrix3(nm).normalize().toArray(this.nor, i * 3); this.bind[i] = clamp((_a[k] - (bc[k] - bh[k])) / len - 0.5, 0, n - 1.001); }
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P.count * 3), 3)); if (N) g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(P.count * 3), 3)); this.geo = g; this.fresh = true; this.inv = m.matrixWorld.clone().invert(); this.invN = new THREE.Matrix3().setFromMatrix4(this.inv); }
    this.M = Array.from({ length: n }, () => new THREE.Matrix4()); this.on = new Map(); this.tick = 0; this.th = th; this.half = size[k] / 2; this.wide = bh[o]; this.across = o; this.mass = mass; this.firm = true;
  }
  /** Its own record is gone from the start, it lives as long as all of its links: half a cloth would be invisible plates in the way. */
  get keep() { return this.links.every((l) => l.body); }
  /** What stands on it: carried by friction, up to friction times weight. The cloth itself is pressed on the table by the same weight. */
  carry(h) {
    const { links, on, T: { phys } } = this; if (!this.keep) return;
    if (this.tick-- <= 0) {
      this.tick = 6; const near = new Set(); let lo = _a.copy(links[0].p1), hi = _b.copy(links[0].p1); for (const l of links) { lo.min(l.p1); hi.max(l.p1); } const c = _c.addVectors(lo, hi).multiplyScalar(0.5).clone(), half = _d.subVectors(hi, lo).multiplyScalar(0.5).addScalar(this.wide + 0.05).clone(); half.y = Math.min(half.y, 1);
      for (const r of phys.near(c, half)) { if (r.strip || r.kind !== 'prop' || !r.body || r.mass > 12) continue; const l = this.under(r); if (!l || r.held) continue; near.add(r); if (!on.has(r)) on.set(r, null); }
      for (const r of on.keys()) if (!near.has(r)) this.leave(r);
    }
    // While nobody pulls, everything keeps its own friction: by the rule below, which only slows down, a heavy vase crept over the table at 1 cm/s and never came to rest.
    this.pull = links.some((l) => l.held || (l.speed ?? 0) > 0.04) ? 0.5 : Math.max(0, (this.pull ?? 0) - h); if (!this.pull) { for (const [r, m] of on) if (m) { this.leave(r); on.set(r, null); } return; }
    if (this.firm) { this.firm = false; for (const l of links) l.body.setDominanceGroup(0); }
    for (const [r, m] of on) if (!m && r.body) { on.set(r, r.colliders.map((x) => [x.friction(), x.frictionCombineRule?.() ?? 0])); for (const x of r.colliders) rub(x, 0, this.T.sys.RAPIER.CoefficientCombineRule.Min); }
    for (const r of on.keys()) {
      const i = this.under(r); if (!i || !r.body) continue; const l = links[i - 1]; if (r.body.isSleeping()) { if ((l.speed ?? 0) > 0.03) r.body.wakeUp(); else continue; }
      const near3 = [links[i - 2], l, links[i]].filter(Boolean), N = r.mass * G * h, com = r.body.worldCom(); _c.copy(r.bc).applyQuaternion(r.q1).add(r.p1); _c.y = r.p1.y + this.low(r); _w.set(_c.x - com.x, _c.y - com.y, _c.z - com.z); const v = r.body.linvel(), w = r.body.angvel(), u = l.body.linvel(); _v.set(w.x, w.y, w.z).cross(_w); _v.set(_v.x + v.x - u.x, 0, _v.z + v.z - u.z);
      const s = _v.length(); if (s > 1e-5) { const mu = material(r.mat).friction * 0.62, im = r.body.invMass(), J = Math.min(mu * N, s / (im * 3.2 + 1 / (near3.length * this.mass))) / s; _v.multiplyScalar(-J); r.body.applyImpulseAtPoint(_v, _c, false); _v.multiplyScalar(-1 / near3.length); for (const x of near3) x.body.applyImpulse(_v, true); }
      // spinning on the spot
      if (Math.abs(w.y) > 1e-3) r.body.setAngvel({ x: w.x, y: w.y - Math.sign(w.y) * Math.min(Math.abs(w.y), (0.3 * G * h) / Math.max(r.radius * 0.5, 0.02)), z: w.z }, false);
      for (const x of near3) { const t = x.body.linvel(), q = Math.hypot(t.x, t.z); if (q > 1e-5) { const j = Math.min((0.36 * N) / near3.length, q * this.mass * 0.9) / q; x.body.applyImpulse({ x: -t.x * j, y: 0, z: -t.z * j }, true); } }
    }
  }
  /** Off the cloth: it has its own friction again. */
  leave(r) { const m = this.on.get(r); this.on.delete(r); if (r.body && m) r.colliders.forEach((x, i) => { if (m[i]) rub(x, m[i][0], m[i][1]); }); }
  /** Lowest point of a thing below its origin, as it stands now. */
  low(r) { let y = Infinity; for (const p of feet(r)) y = Math.min(y, _a.copy(p).applyQuaternion(r.q1).y); return y; }
  /** Number of the link (from 1) below the middle of a thing that stands on the cloth, 0 when it does not. */
  under(r) {
    _c.copy(r.bc).applyQuaternion(r.q1).add(r.p1); const y = r.p1.y + this.low(r); for (let i = 0; i < this.links.length; i++) { const l = this.links[i]; if (!l.body) continue; _b.copy(_c).setY(y).sub(l.p1); if (_b.lengthSq() > 0.6) continue; _b.applyQuaternion(_q2.copy(l.q1).invert()); if (Math.abs(_b[this.axis]) <= this.half * 1.04 && Math.abs(_b[this.across]) < this.wide && Math.abs(_b.y) < 0.008) return i + 1; } return 0;
  }
  draw() {
    if (!this.mesh) return; let live = false, far = 0; for (const l of this.links) { if (l.awake) live = true; if (l.body) far = Math.max(far, l.p1.distanceToSquared(l.home.p)); } if (!live || far < 4e-6) return;
    const { M, links, rest, src, nor, bind, geo, mesh } = this, P = geo.attributes.position.array, N = geo.attributes.normal?.array; if (this.fresh) { this.fresh = false; this.T.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); mesh.geometry = geo; }
    for (let i = 0; i < links.length; i++) M[i].compose(links[i].p1, links[i].q1, _d.set(1, 1, 1)).multiply(_m.makeTranslation(-rest[i].x, -rest[i].y, -rest[i].z)).premultiply(this.inv);
    for (let i = 0, j = 0; i < bind.length; i++, j += 3) { const a = bind[i] | 0, t = bind[i] - a; _v.fromArray(src, j); _a.copy(_v).applyMatrix4(M[a]); _b.copy(_v).applyMatrix4(M[a + 1]); _a.lerp(_b, t).toArray(P, j); if (N) { _v.fromArray(nor, j); _a.copy(_v).transformDirection(M[a]); _b.copy(_v).transformDirection(M[a + 1]); _a.lerp(_b, t).normalize().toArray(N, j); } }
    geo.attributes.position.needsUpdate = true; if (N) geo.attributes.normal.needsUpdate = true; geo.computeBoundingSphere(); this.T.sys.world?.touch?.(this.node);
  }
  dispose() { for (const r of [...this.on.keys()]) this.leave(r); for (const l of this.links) if (l.body) this.T.phys.remove(l.node); else l.node.removeFromParent(); this.geo?.dispose(); }
}

// ==================================================================================================== soft seats
/** Pressure a cushion answers with, Pa per metre: a book sinks in by 5 mm, a cast iron pan by 2 cm. */
const STIFF = 60000, GRID = 18, HOLD = 55;
/** The top of a cushion is higher than its hard core. In between it carries like foam: light things lie on the cloth, heavy ones sink in. */
class Soft {
  constructor(T, r, depth) {
    this.T = T; this.rec = r; this.depth = depth; this.near = []; this.tick = 0; const inv = _m.compose(r.home.p, r.home.q, _a.set(1, 1, 1)).clone().invert(), H = (this.H = new Float32Array(GRID * GRID).fill(-1e3)), b = r.bh, c = r.bc, A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(); r.node.updateWorldMatrix(true, true);
    const u = (p) => ((p.x - c.x) / b.x + 1) * 0.5 * (GRID - 1), v = (p) => ((p.z - c.z) / b.z + 1) * 0.5 * (GRID - 1);
    r.node.traverse((m) => {
      if (!m.isMesh || /^col_/.test(m.userData.name ?? m.name)) return; const g = m.geometry, P = g.attributes.position, I = g.index, n = I ? I.count : P.count, M = inv.clone().multiply(m.matrixWorld), get = (i, o) => o.fromBufferAttribute(P, I ? I.getX(i) : i).applyMatrix4(M);
      for (let t = 0; t + 2 < n; t += 3) {
        get(t, A); get(t + 1, B); get(t + 2, C); const ax = u(A), az = v(A), bx = u(B), bz = v(B), cx = u(C), cz = v(C), d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(d) < 1e-9) continue;
        for (let j = Math.max(0, Math.ceil(Math.min(az, bz, cz))); j <= Math.min(GRID - 1, Math.max(az, bz, cz)); j++) for (let i = Math.max(0, Math.ceil(Math.min(ax, bx, cx))); i <= Math.min(GRID - 1, Math.max(ax, bx, cx)); i++) { const p = ((bz - cz) * (i - cx) + (cx - bx) * (j - cz)) / d, q = ((cz - az) * (i - cx) + (ax - cx) * (j - cz)) / d; if (p < -0.01 || q < -0.01 || p + q > 1.01) continue; const y = A.y * p + B.y * q + C.y * (1 - p - q), k = j * GRID + i; if (y > H[k]) H[k] = y; }
      }
    });
    const seen = [...H].filter((y) => y > -100).sort((x, y) => x - y); if (!seen.length) throw new Error('no top'); this.top = seen[seen.length - 1]; const low = c.y - b.y; for (let i = 0; i < H.length; i++) if (H[i] < -100) H[i] = low;
    // where it was hard until now: the cover may hang lower than what it stands on
    const old = new THREE.Box3(); r.node.traverse((m) => { if (!m.isMesh || !/^col_/.test(m.userData.name ?? m.name)) return; const P = m.geometry.attributes.position, M = inv.clone().multiply(m.matrixWorld); for (let i = 0; i < P.count; i++) old.expandByPoint(A.fromBufferAttribute(P, i).applyMatrix4(M)); }); if (old.isEmpty()) old.setFromCenterAndSize(c, B.copy(b).multiplyScalar(2)); old.getCenter(A); old.getSize(B).multiplyScalar(0.5); const base = old.min.y;
    // the core: as wide as the cushion, lower by the depth
    const core = Math.min(old.max.y, seen[Math.floor(seen.length * 0.35)] - depth), hy = (core - base) / 2; if (hy > 0.02) {
      // cushions and pillows lie on the old shape, hard things only touch a second one below it
      const { phys } = T, at = { x: A.x, y: base + hy, z: A.z }, soft = groups(BITS.PROP | FLUFF | (r.mass > 4 ? BIG : 0), 1 | 2 | 64 | BITS.PLAYER | BITS.ASK | FLUFF);
      phys.rec(phys.world.createCollider(phys.desc([{ shape: new T.sys.RAPIER.Cuboid(B.x, hy, B.z), pos: at, rot: { x: 0, y: 0, z: 0, w: 1 }, vol: 1e-6 }], r.mat, r.hs, GROUPS.prop, Math.max(0.25, 2.2 * r.mass * G)).setDensity(0), r.body), r); T.group(r, r.colliders.map((_, i, l) => (i === l.length - 1 ? groups(BITS.PROP, BITS.PROP | BITS.HELD | BITS.SHARD) : soft)));
    }
  }
  heightAt(x, z) { const { bc: c, bh: b } = this.rec, u = clamp(((x - c.x) / b.x + 1) * 0.5 * (GRID - 1), 0, GRID - 1.001), v = clamp(((z - c.z) / b.z + 1) * 0.5 * (GRID - 1), 0, GRID - 1.001), i = u | 0, j = v | 0, s = u - i, t = v - j, H = this.H, k = j * GRID + i; return (H[k] * (1 - s) + H[k + 1] * s) * (1 - t) + (H[k + GRID] * (1 - s) + H[k + GRID + 1] * s) * t; }
  carry(h) {
    const S = this.rec, { phys } = this.T; if (!S.body || S.held) return; _q.copy(S.q1); const up = _n.set(0, 1, 0).applyQuaternion(_q).clone(); if (up.y < 0.8) return;
    if (this.tick-- <= 0) { this.tick = 10; _c.copy(S.bc).setY(this.top).applyQuaternion(_q).add(S.p1); this.near.length = 0; for (const r of phys.near(_c, { x: Math.max(S.bh.x, S.bh.z), y: 0.05, z: Math.max(S.bh.x, S.bh.z) })) if (r !== S && r.kind === 'prop' && r.body && r.mat !== 'foam' && r.mat !== 'fabric') this.near.push(r); }
    for (const r of this.near) {
      if (!r.body || !r.awake || r.held || r.body.isSleeping()) continue; const P = feet(r), im = r.body.invMass(), share = Math.max(r.sunk ?? 0, 3), k = (STIFF * footprint(r, up)) / share; let on = 0; _q2.copy(S.q1).invert(); const com = r.body.worldCom(), cx = com.x, cy = com.y, cz = com.z;
      if (!r.gyr) { const [x, y] = [r.bh.x ** 2, r.bh.y ** 2, r.bh.z ** 2].sort((a, b) => a - b); r.gyr = (x + y) / 3; } const hold = (r.hold ??= []); if (r.holdOn !== S) { r.holdOn = S; hold.length = 0; }
      for (let i = 0; i < P.length; i++) {
        _a.copy(P[i]).applyQuaternion(r.q1).add(r.p1); _b.copy(_a).sub(S.p1).applyQuaternion(_q2); if (Math.abs(_b.x - S.bc.x) > S.bh.x || Math.abs(_b.z - S.bc.z) > S.bh.z) { hold[i] = null; continue; }
        const d = this.heightAt(_b.x, _b.z) - _b.y; if (d <= 0 || d > this.depth * 2.5) { hold[i] = null; continue; } on++; _w.set(_a.x - cx, _a.y - cy, _a.z - cz); const l = r.body.linvel(), w = r.body.angvel(); _v.set(w.x, w.y, w.z).cross(_w); _v.x += l.x; _v.y += l.y; _v.z += l.z; const vn = _v.dot(up), m = 1 / (share * im * (1 + _w.lengthSq() / r.gyr));       // what it weighs at this point, a corner gives way more easily than the middle
        const J = Math.max(0, Math.min(k * d, (2.5 * G) / (share * im)) * h - vn * Math.min(1.3 * Math.sqrt(k * m) * h, m)); _v.addScaledVector(up, -vn);
        // cloth on cloth sticks: every point holds on to the spot where it first touched, until the pull is stronger than the friction
        const a = (hold[i] ??= _b.clone()); _c.copy(a).sub(_b).applyQuaternion(S.q1); _c.addScaledVector(up, -_c.dot(up)); _d.copy(_c).multiplyScalar(m * HOLD * HOLD * h).addScaledVector(_v, -m * Math.min(1, 2 * HOLD * h)); const f = _d.length(), most = 0.62 * J; if (f > most) { _d.multiplyScalar(most / f); a.lerp(_b, 0.25); }
        _d.addScaledVector(up, J); if (isBad(_d)) continue; r.body.applyImpulseAtPoint(_d, _a, false);
      }
      r.sunk = on;
    }
  }
}
/** Points of a thing that can touch something soft: the outermost ones in 26 directions, and the middle of each flat side. Its own frame. */
const DIRS = []; for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) DIRS.push(new THREE.Vector3(x, y, z).normalize());
function feet(r) {
  if (r.feet) return r.feet; const best = DIRS.map(() => ({ d: -Infinity, p: null })), inv = _m.compose(r.p1, r.q1, _a.set(1, 1, 1)).clone().invert(), list = []; r.node.updateWorldMatrix(true, true); r.node.traverse((m) => { if (m.isMesh && /^col_/.test(m.userData.name ?? m.name)) list.push(m); }); if (!list.length) r.node.traverse((m) => { if (m.isMesh) list.push(m); });
  // the shown pose may lie between two steps: take the frame of the node itself
  r.node.matrixWorld.decompose(_a, _q, _b); inv.compose(_a, _q, _b.set(1, 1, 1)).invert();
  for (const m of list) { const P = m.geometry.attributes.position, M = inv.clone().multiply(m.matrixWorld); for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(M); for (let k = 0; k < DIRS.length; k++) { const d = _a.dot(DIRS[k]) + 1e-7 * i; if (d > best[k].d) { best[k].d = d; (best[k].p ??= new THREE.Vector3()).copy(_a); } } } }
  const out = []; for (const { p } of best) if (p && !out.some((o) => o.distanceToSquared(p) < 1e-6)) out.push(p.clone()); const h = r.bh, c = r.bc, fill = r.vol / (8 * h.x * h.y * h.z); if (fill > 0.8 && r.parts === 1) for (const k of AX) for (const s of [-1, 1]) { const p = c.clone(); p[k] += s * h[k]; out.push(p); } return (r.feet = out);
}
/** Size of the shadow of its box along `up`, m2. */
function footprint(r, up) { _W.copy(up).applyQuaternion(_c4.copy(r.q1).invert()); const h = r.bh; return 4 * (Math.abs(_W.x) * h.y * h.z + Math.abs(_W.y) * h.x * h.z + Math.abs(_W.z) * h.x * h.y) * (r.mat === 'fabric' ? 0.6 : 0.85); }
const _c4 = new THREE.Quaternion();
