// Doors: leaf, lever, spring latch, deadbolt, privacy button, key cylinder, pairs of French doors, the catch of the patio door.
//
// Every part carries {"behavior":"door_lock","role":...}. The LEAF owns the logic (class Door), the other parts hand on to it:
//   leaf      hinge or slide joint. min = closed. Optional: mate (id of the other leaf of a pair), hold (this leaf is the resting one)
//   lever     rotary. Physics keeps a latched leaf shut until the lever is more than half way down
//   latch     spring bolt {axis, throw}, modelled out
//   thumb     rotary, min = open, max = locked: deadbolt turn (the leaf has a bolt), privacy button (hinged leaf), hook (sliding leaf)
//   bolt      deadbolt {axis, throw}, modelled drawn back
//   cylinder  outside lock core {key}. Any held prop with the same `key` in its hs (with or without "key_") opens it
//
// The inside of a leaf is its +Y side (Blender), which is -Z in three.
import * as THREE from 'three';
import { bunchOf, sway } from './key_bunch.js';

const NEAR_KEY = 0.05;                     // metres round the cylinder in which a key in the hand means the lock
const THROWN = 0.35;                       // share of the bolt's travel after which the door is held
const KEY = { in: 0.32, turn: 0.3, back: 0.24, out: 0.28, depth: 0.026 };
const doors = new WeakMap();               // leaf node -> Door
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion();
const Z = new THREE.Vector3(0, 0, 1);
const APART = { mix: 1, recs: [], hs: {} }, LOOK = 1;          // see bothSides; LOOK: seconds between two looks
const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
const ease = (x) => { x = clamp01(x); return x * x * (3 - 2 * x); };
const keyName = (s) => String(s ?? '').replace(/^key_/, '');

class Door {
  constructor(node, hs, sys) {
    this.node = node; this.hs = hs; this.sys = sys; this.id = (node.userData?.id ?? node.name).replace(/_leaf$/, ''); this.label = hs.name ?? 'door';
    this.parts = {}; this.joint = null; this.mate = null; this.resting = hs.hold !== undefined; this.held = null; this.next = null; this.key = null; this.bump = false; this.lastRattle = -9; this.boltAt = -1; this.latchAt = -1; this.lit = 0;
    node.traverse((n) => { const h = n === node ? null : sys.hs(n); if (h?.behavior === 'door_lock' && h.role && !this.parts[h.role]) this.parts[h.role] = { node: n, hs: h, p0: n.position.clone(), q0: n.quaternion.clone(), axis: sys.axes.axis(h.axis ?? 'x') }; });
    this.kind = !this.parts.thumb ? null : this.parts.bolt ? 'deadbolt' : hs.joint === 'slide' ? 'hook' : 'privacy';
  }

  /** Joints exist once physics has seen the room. Cheap until then, once afterwards. */
  link() {
    if (this.joint) return true;
    const { sys, parts } = this; this.joint = sys.joints.of(this.node); if (!this.joint) return false;
    this.lever = parts.lever ? sys.joints.of(parts.lever.node) : null; this.thumb = parts.thumb ? sys.joints.of(parts.thumb.node) : null;
    if (this.hs.mate) this.mate = [...sys.byBehavior('door_lock')].find((b) => b.role === 'leaf' && b.node.userData?.id === this.hs.mate)?.door ?? null;
    this.arm = parts.bolt ? Math.abs(parts.bolt.p0.x) : 0.8;
    if (this.thumb && this.kind !== 'privacy' && sys.state.get(`lock.${this.id}`, false)) this.thumb.set(this.thumb.max);
    const tell = () => { this.settle(); sys.events.emit('opening', { id: this.id, kind: 'door', node: this.node, open01: this.joint.open01 }); };
    this.joint.on('open', tell); this.joint.on('close', tell); this.settle(); return true;
  }

  /**
   * A door between two rooms that was baked shut: its light map belongs to its own room and has no light on the side of the other one (the door to the garage was black from the garage).
   * Such a leaf takes the light of the probes all the time, as every door does while it stands open: a joint in its chain that never comes to rest, in records.js.
   * Looked at again and again: at the usual start the physics is there before the pictures of the room and those before its light, and a leaf that was looked at only once stayed black.
   */
  bothSides() {
    if (this.hs.joint !== 'hinge' || (this.hs.min ?? 0) !== 0) { this.lit = Infinity; return; } this.lit = LOOK;
    const j = this.sys.world?.records?.joints?.get(this.node); if (!j) return; this.through ??= new Map(); let n = 0;
    for (const r of j.recs) {
      if (r.mode !== 'lm' || r.side) continue; const on = r.chain.includes(APART), way = r.doorway ?? null;
      if (!on) { r.chain = [...r.chain, APART]; this.through.set(r, way); n++; } else if (this.through.get(r) !== way) { r.chain = r.chain.filter((c) => c !== APART); this.lit = 0.05; n++; }          // the light of the room behind the doorway came later: once back to the map, then its material is made anew with both rooms
    }
    if (n) { j.mix = -1; j.q.set(0, 0, 0, 0); }          // so that it is looked at once more
  }

  // ---------------------------------------------------------------- state
  get shut() { return this.joint.open01 < 0.002; }
  get thrown() { return this.thumb ? this.thumb.open01 : 0; }
  get locked() { return this.shut && this.kind !== 'privacy' && this.thrown > THROWN; }
  /** Is the player on the side of the thumb turn? */
  get inside() { return this.node.worldToLocal(_v.setFromMatrixPosition(this.sys.camera.matrixWorld)).z < 0; }

  /** Who holds the leaf right now: the bolt, the privacy lock (only from outside), or the other leaf of the pair. */
  settle() {
    let by = null;
    if (this.shut) {
      if (this.thrown > THROWN) by = this.kind !== 'privacy' ? this.kind : this.inside ? null : 'privacy';
      if (!by && this.resting && this.mate?.joint && this.mate.shut) by = 'pair';
    }
    if (by === this.held) return; this.held = by;
    if (by) this.joint.lock(by); else this.joint.unlock();
    if (this.lever && this.kind === 'privacy') { if (by === 'privacy') this.lever.lock(by); else this.lever.unlock(); }
  }

  /** How far from closed something keeps the leaf: a thrown bolt meets the casing, the working leaf waits for the resting one. Joint units. */
  barrier() {
    if (this.kind === 'hook' && this.thrown > THROWN) return 0.010;
    if (this.kind === 'deadbolt' && this.thrown > THROWN) return THREE.MathUtils.radToDeg(Math.asin(0.047 / this.arm));
    return this.mate?.joint && !this.resting && !this.mate.shut ? 3.7 : 0;
  }

  // ---------------------------------------------------------------- what the player does
  use(role, point = null) {
    if (!this.link()) return false;
    if (this.key || this.next) return true;
    if (this.keyWork(role, point)) { this.turnKey(this.heldKey()); return true; }
    if (this.held && this.held !== 'pair') { this.rattle(); return true; }
    if (this.isOpen()) this.close(); else this.open();
    return true;
  }
  /** What the key in the hand would do here: 'Unlock', 'Lock' (only when the person points at the lock itself), or null. */
  keyWork(role, point) {
    if (this.kind !== 'deadbolt' || !this.sys.grab.held || (!this.locked && role !== 'cylinder' && !this.atLock(point)) || this.inside || !this.heldKey()) return null;
    return this.thrown > THROWN ? 'Unlock' : this.joint.open01 < 0.02 ? 'Lock' : null;                                    // the click itself pulls the leaf a hair out of its frame
  }
  /** Is this place at the lock? Its core is only 22 mm wide. */
  atLock(point) { const c = this.parts.cylinder; return !!c && !!point && c.node.getWorldPosition(_w).distanceTo(point) < NEAR_KEY; }
  isOpen() { return this.joint.open01 > 0.1; }
  open() {
    const m = this.mate;
    if (this.kind === 'privacy' && this.thrown > THROWN) this.thumb.target(this.thumb.min);
    if (this.held === 'pair' && m) { m.open(); this.after(() => m.joint.value > m.joint.min + 14, () => { this.settle(); this.swing(this.rest()); }); return; }
    this.swing(this.rest());
  }
  close() {
    const j = this.joint, m = this.mate;
    if (m?.joint && !this.resting && !m.shut) { m.swing(m.joint.min); this.swing(j.min + 9); this.after(() => m.shut && j.velocity > -12, () => this.swing(j.min)); return; }
    this.swing(j.min);
  }
  /** Doors go back to the angle the house was arranged with, but at least so far that somebody fits through (bathroom doors were left ajar by 30 degrees); those that rest closed open to 86 percent. */
  rest() { const j = this.joint; return j.min < -20 ? Math.max(0, Math.min(j.max, j.min + 78)) : j.min + (j.max - j.min) * (this.hs.joint === 'slide' ? 1 : 0.86); }
  /** A latched leaf starts when the lever is down. */
  swing(to) {
    const j = this.joint, l = this.lever; if (!l || !j.latched || j.locked || to <= j.value) { j.target(to); return; }
    l.target(l.max, { speed: 330 }); this.after(() => l.open01 > 0.8, () => { j.unlatch?.(); j.target(to); });
  }
  /** Runs `then` as soon as `test` is true; gives up after four seconds. */
  after(test, then) { this.next = { test, then, t: 0 }; }

  toggleThumb() { if (!this.link() || !this.thumb) return false; const t = this.thumb; t.target(t.open01 > 0.5 ? t.min : t.max, { speed: 420 }); return true; }

  /** Pulling at a locked door: the lever dips, the leaf knocks against its bolt. */
  rattle() {
    const { sys, lever } = this; if (sys.time - this.lastRattle < 0.45) return; this.lastRattle = sys.time;
    if (lever && this.held !== 'privacy') lever.target(lever.max, { speed: 520 });
    const at = (this.parts.lever ?? this.parts.thumb)?.node ?? this.node; sys.audio.play('door_rattle', { at, gain: 0.5 }); sys.audio.impact('metal', 'wood', 0.35, at.getWorldPosition(_v).clone());
  }

  prompt(role, point = null) {
    if (!this.link() || this.key || this.next) return null;
    if (role === 'thumb') return this.thrown > 0.5 ? 'Unlock' : 'Lock';
    const key = this.keyWork(role, point); if (key) return `${key} with the key`;
    if (this.held && this.held !== 'pair') return 'Locked';
    return `${this.isOpen() ? 'Close' : 'Open'} ${this.label}`;
  }

  // ---------------------------------------------------------------- the key
  /** The matching key in the hand: the held thing itself, a part of it, or one that hangs on it (loose keys on a ring). */
  heldKey() {
    const { sys } = this, held = sys.grab.held, want = keyName(this.parts.cylinder?.hs.key); if (!held?.traverse || !want) return null;
    let found = null; const test = (n) => { const k = sys.hs(n).key; if (!found && k && keyName(k) === want) found = n; };
    held.traverse(test);
    const h = sys.hs(held); if (!found && (h.key || h.behavior === 'use_keys' || /\bkeys?\b/i.test(h.name ?? ''))) sys.physics.inside?.(held.getWorldPosition(_w), { x: 0.13, y: 0.16, z: 0.13 }, (r) => test(r.node));
    return found;
  }
  turnKey(real) {
    const { sys } = this, core = this.parts.cylinder; let bunch = null; try { bunch = bunchOf(real, keyName(core.hs.key)); } catch (e) { sys.report?.('door_lock bunch', e); } const show = bunch?.show ?? real.clone(true); show.visible = true;          // one key of the bunch goes in, the ring hangs from it
    if (!bunch) show.traverse((n) => { n.userData = {}; if (n.isMesh) n.layers.set(0); });
    if (bunch) { bunch.key.quaternion.identity(); bunch.key.updateMatrixWorld(true); } const pose = keyPose(bunch?.key ?? real); (bunch?.key ?? show).quaternion.copy(pose.q); if (bunch) { bunch.hang.position.copy(pose.bow); bunch.t = 0; sway(bunch, 0, 0); } show.scale.setScalar(1); show.position.set(0, 0, 0);
    // mouth of the keyway: the socket under the core, else the front of a standard cylinder
    let mouth = null; core.node.traverse((n) => { if (sys.hs(n).socket) mouth = n; });
    this.key = { real, show, bunch, t: 0, tip: pose.tip, mouth: mouth ? mouth.position.clone() : new THREE.Vector3(0, 0, 0.0203), lock: this.thrown <= THROWN, turned: false };
    core.node.add(show); real.visible = false; try { sys.world?.adopt?.(show); } catch { /* optional */ }
    this.poseKey(0); sys.audio.play('key_in', { at: core.node, gain: 0.5 });
  }
  /** depth 0 = tip at the mouth less 3 cm, 1 = home. */
  poseKey(depth) { const k = this.key; k.show.position.copy(k.mouth).addScaledVector(Z, 0.03 - (0.03 + KEY.depth) * depth).sub(k.tip); }
  stepKey(dt) {
    const k = this.key, { sys } = this, core = this.parts.cylinder; k.t += dt; let t = k.t, turn = 0, depth = 1;
    if (t < KEY.in) depth = ease(t / KEY.in);
    else if ((t -= KEY.in) < KEY.turn) { if (!k.turned) { k.turned = true; this.thumb.target(k.lock ? this.thumb.max : this.thumb.min, { speed: 90 / KEY.turn }); sys.audio.play('key_turn', { at: core.node, gain: 0.5 }); } turn = ease(t / KEY.turn); }
    else if ((t -= KEY.turn) < KEY.back) turn = 1 - ease(t / KEY.back);
    else if ((t -= KEY.back) < KEY.out) { if (!k.outSound) { k.outSound = true; sys.audio.play('key_out', { at: core.node, gain: 0.4 }); } depth = 1 - ease(t / KEY.out); }
    else { this.endKey(); return; }
    const angle = ((k.lock ? -1 : 1) * turn * Math.PI) / 2; this.poseKey(depth); core.node.quaternion.copy(core.q0).multiply(_q.setFromAxisAngle(Z, angle)); if (k.bunch) sway(k.bunch, dt, angle);
  }

  /** Gives the real key back, also when the room is taken away in the middle of it. */
  endKey() { const k = this.key, core = this.parts.cylinder; if (!k) return; try { this.sys.world?.release?.(k.show); } catch { /* optional */ } k.show.removeFromParent(); k.real.visible = true; this.key = null; core.node.quaternion.copy(core.q0); }

  // ---------------------------------------------------------------- every frame and every step
  update(dt) {
    if (!this.link()) return; if ((this.lit -= dt) <= 0) this.bothSides();
    if (this.key) this.stepKey(dt);
    if (this.next) { const n = this.next; n.t += dt; if (n.test()) { this.next = null; n.then(); } else if (n.t > 4) this.next = null; }
    if (this.kind === 'privacy' && this.thrown > THROWN) {
      this.settle();                                                                                    // depends on where the player stands
      if (this.lever && !this.lever.locked && this.lever.open01 > 0.5) this.thumb.target(this.thumb.min);   // turning the inside lever releases it
    }
    const { latch, bolt } = this.parts;
    if (latch) { const r = latch.hs.throw * Math.max(this.lever ? clamp01(this.lever.open01 / 0.55) : 0, this.pressed()); if (r !== this.latchAt) { this.latchAt = r; latch.node.position.copy(latch.p0).addScaledVector(latch.axis, -r); } }
    if (this.thumb) {
      const t = this.thrown; if (t === this.boltAt) return; this.boltAt = t;
      if (bolt) bolt.node.position.copy(bolt.p0).addScaledVector(bolt.axis, bolt.hs.throw * t);
      this.settle(); if (this.kind !== 'privacy' && (t === 0 || t === 1)) this.sys.state.set(`lock.${this.id}`, t === 1);
    }
  }
  /** How far the strike plate pushes the spring latch in while the door closes, 0..1. */
  pressed() { const w = Math.abs(this.parts.latch.p0.x), d = w * Math.sin(THREE.MathUtils.degToRad(this.joint.value - this.joint.min)); return d <= 0.0015 || d >= 0.028 ? 0 : d < 0.019 ? 1 : (0.028 - d) / 0.009; }

  fixed() {
    const j = this.joint; if (!j) return;
    if (this.resting) this.settle();
    if (this.shut) return;
    const stop = this.barrier(); if (!stop) { this.bump = false; return; }
    const x = j.value - j.min; if (x < stop) { if (!this.bump) { this.bump = true; this.sys.audio.impact(this.kind === 'deadbolt' ? 'metal' : 'wood', 'wood', Math.min(2, 0.2 + j.edgeSpeed * 2), this.node.getWorldPosition(_v).clone()); } j.set(j.min + stop); } else if (x > stop * 1.3) this.bump = false;
  }
}

/** Rotation, tip and hole of the bow that bring any key into the keyway: blade along -Z (into the lock), flat side upright. Read from its shape: the long
 *  axis is the blade, the wide end is the bow, the thinnest axis is its thickness. */
function keyPose(key) {
  key.updateWorldMatrix(true, true); const inv = key.matrixWorld.clone().invert(), m = new THREE.Matrix4(), box = new THREE.Box3(), pts = [];
  key.traverse((n) => { const p = n.isMesh && n.geometry?.attributes.position; if (!p) return; m.multiplyMatrices(inv, n.matrixWorld); const step = Math.max(1, Math.floor(p.count / 1500)); for (let i = 0; i < p.count; i += step) { const v = new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(m); pts.push(v); box.expandByPoint(v); } });
  if (!pts.length) return { q: new THREE.Quaternion(), tip: new THREE.Vector3(), bow: new THREE.Vector3() };
  const size = box.getSize(new THREE.Vector3()).toArray(), c = box.getCenter(new THREE.Vector3()), order = [0, 1, 2].sort((a, b) => size[b] - size[a]), [L, W, T] = order;
  let lo = 0, hi = 0; const a = box.min.getComponent(L), l = size[L] || 1; for (const p of pts) { const f = (p.getComponent(L) - a) / l, w = Math.abs(p.getComponent(W) - c.getComponent(W)); if (f < 0.3) lo = Math.max(lo, w); else if (f > 0.7) hi = Math.max(hi, w); }
  const dir = hi > lo ? -1 : 1, blade = new THREE.Vector3().setComponent(L, dir), flat = new THREE.Vector3().setComponent(T, 1), up = new THREE.Vector3().crossVectors(flat, blade);
  // key axes (flat, up, -blade) go to (X, Y, Z)
  const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(flat, up, blade.clone().negate())).invert();
  let sum = 0, n = 0; for (const p of pts) { const f = (p.getComponent(L) - a) / l; if (dir > 0 ? f > 0.8 : f < 0.2) { sum += p.getComponent(W); n++; } }
  const tip = c.clone().setComponent(L, dir > 0 ? box.max.getComponent(L) : box.min.getComponent(L)); if (n) tip.setComponent(W, sum / n);
  const bow = c.clone().setComponent(L, dir > 0 ? box.min.getComponent(L) + 0.0055 : box.max.getComponent(L) - 0.0055);
  return { q, tip: tip.applyQuaternion(q), bow: bow.applyQuaternion(q) };
}

export default {
  name: 'door_lock',
  setup(node, hs, sys) {
    this.node = node; this.hs = hs; this.sys = sys; this.role = hs.role ?? 'leaf'; this.door = null; let leaf = node; while (leaf && sys.hs(leaf).role !== 'leaf') leaf = leaf.parent;
    this.leaf = leaf; if (this.role === 'leaf') doors.set(node, (this.door = new Door(node, hs, sys)));
  },
  dispose() { if (this.role === 'leaf') this.door.endKey(); },
  update(dt) { if (this.role === 'leaf') this.door.update(dt); },
  fixed() { if (this.role === 'leaf') this.door.fixed(); },
  interact(kind, ev) {
    if (kind !== 'use') return false;                       // pulling with the hand is done by physics
    const d = (this.door ??= doors.get(this.leaf)); return d ? (this.role === 'thumb' ? d.toggleThumb() : d.use(this.role, ev?.point)) : false;
  },
  prompt(ev) { const d = (this.door ??= doors.get(this.leaf)); return d ? d.prompt(this.role, ev?.point) : null; },
};
