// Sectional garage door with torsion springs and a belt opener.
//   door     {"behavior":"garage_door","role":"door","sections","height","path":{y0,straight,radius},"travel","speed","box","boxY","arm","drum","cable"}
//   index    one section, origin on its lower joint, middle of the door
//   trolley (red release cord), arm, shaft, cable, motor, button (press joints: wall control, keypad)
// The node "door" owns the logic (class Opener). Every section follows the track: its lower and upper joint lie on the line up the wall,
// around the curve and along the ceiling. The sections are kinematic bodies, so a ball rolls off them and a car stops them.
// The motor runs with the pictures (update), not with the steps of the physics: at 45 pictures a second those come now one and now two in a picture, and the way of the door per picture was uneven by a third.
//
// For others: bigDoor(sys) -> {open(), close(), press(), open01, moving, wants, clear} or null while the garage is not loaded; event `remote` {target: 'door_garage_big', want?: 'open'|'close'}.
// Sounds: garage_start, garage_run (loop), garage_stop, garage_release, garage_hit.
import * as THREE from 'three';
import { GROUPS } from '../physics/groups.js';
import { drain } from '../physics/steps.js';
import { hint } from '../world/pose.js';

const LAMP = 'garage_opener', LAMP_TIME = 270;     // seconds the light stays on after a run
const RAMP = 0.9;                                  // seconds to full speed and back
const EYES = 0.16 + 0.004;                         // height of the photo eyes over the floor
const EDGE = -0.09;                                // metres outwards from the middle of the wall: where the light of the street begins on the sections
const TICK = 1 / 120, LOOK = 0.05;                 // seconds: one step of the motor; between two looks at what is in the way
const FAR = 0.1, NEAR = 1 / 30;                    // seconds between two places of the bodies, see carry()
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _r = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0);
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);

/**
 * Daylight through the open door. The baked light of the room belongs to the closed one. Once the light group DAY is baked (blender/shell/openings.py: a panel in the opening), its map is used; its lamp is
 * weak: 10 W * 0.04 over 5.1 x 2.3 m = 0.034 on a sheet right before it (a lamp of Cycles shines with watts / (pi * area), measured), the street gives 0.82 to 0.9 there (probes of ext_house): GAIN 26. Until then the daylight of the whole room gets stronger and a wide lamp in the opening makes the floor behind it brighter than the back.
 */
const DAY = 'garage_door_day', GAIN = 26, MORE = 3, SPILL = 4.5, STEP = 0.1;      // STEP: seconds between two mixings, each takes about a millisecond
/**
 * A probe beside a window sees all its light on one side, and nine numbers draw that with a dip below zero on the other, for each colour somewhere else: yellow patches on the inside of the door, in the middle of it (blue / green 0.72)
 * or, with every colour flattened by itself, at 1.9 m on the section in the curve (0.61). So the light of such a probe has one hue in all directions, that of its mean, and only its brightness turns: it gets flatter until the darkest
 * direction has LOW of the mean, first the fine part, then all of it (blue / green 1.02 to 1.19 now, build/t/garage_door/r/yel2.mjs). The two rows of probes behind the door, once for every volume.
 */
const LOW = 0.12, DIRS = 48;
const calm = (V, a) => {
  const [nx, ny, nz] = V.count, N = DIRS, B = new Float64Array(N * 8), low = new Float64Array(N), fine = new Float64Array(N), c = [0, 0, 0], e = new Float64Array(8), L = (o) => a[o] * 0.2126 + a[o + 1] * 0.7152 + a[o + 2] * 0.0722;
  for (let i = 0; i < N; i++) { const y = 1 - (2 * i + 1) / N, r = Math.sqrt(1 - y * y), w = i * 2.399963, x = Math.cos(w) * r, z = Math.sin(w) * r; B.set([y, z, x, x * y, y * z, 3 * z * z - 1, x * z, x * x - y * y], i * 8); }
  for (let i = nx * ny * Math.max(0, nz - 2) * 27; i < a.length; i += 27) {
    const m = L(i); if (!(m > 0)) continue; for (let ch = 0; ch < 3; ch++) c[ch] = a[i + ch] / m; for (let q = 0; q < 8; q++) e[q] = L(i + 3 + q * 3) / m;
    for (let d = 0; d < N; d++) { let u = 0, v = 0; for (let q = 0; q < 8; q++) { const w = e[q] * B[d * 8 + q]; if (q < 3) u += w; else v += w; } low[d] = u; fine[d] = v; }
    let k = 1.25, least = 1; do { k -= 0.25; least = 1; for (let d = 0; d < N; d++) least = Math.min(least, 1 + low[d] + k * fine[d]); } while (least < LOW && k > 0);
    const all = least < LOW ? (1 - LOW) / (1 - least) : 1; for (let q = 0; q < 8; q++) for (let ch = 0; ch < 3; ch++) a[i + 3 + q * 3 + ch] = e[q] * m * c[ch] * all * (q > 2 ? k : 1);
  }
};
class Daylight {
  constructor(door) { this.door = door; this.sys = door.sys; this.k = 1; this.c = null; this.t = 0; this.shown = -1; this.lamp = null; this.baked = false; this.at = new THREE.Object3D(); }
  /** The light of the room, once it is loaded; anew after it was unloaded. */
  link() {
    const { lights } = this.sys, c = lights?.rooms?.get?.(this.door.room) ?? null; if (!c || c === this.c) return !!c; this.c = c; this.shown = -1; this.scale = c.skyScale; this.baked = c.groups.includes(DAY) || !!c.volume?.groups.has(DAY); this.lamp?.remove(); this.lamp = null; const V = c.volume;
    if (V?.sky && !V.hsCalm) { V.hsCalm = true; calm(V, V.sky); if (V.groups.get(DAY)) calm(V, V.groups.get(DAY)); this.mix(); }
    if (this.baked) { const g = lights.group(DAY); g.manual = true; g.level = g.goal = 1; g.away(0); return true; }
    (this.door.node.parent ?? this.door.node).traverse((n) => { if (this.sys.hs(n).light?.group === DAY) lights.small(n, { watts: 0.001 }).remove(); });      // its small stand-in lamp
    if (V) { V.hsPlain ??= V.combine; V.combine = (l, tint, level) => V.hsPlain.call(V, l * this.k, tint, level); }
    const watts = (4 * Math.PI * SPILL) / (this.sys.world?.lampScale || 0.04); this.at.parent = this.sys.scene; this.door.node.updateWorldMatrix(true, false); this.door.node.localToWorld(this.at.position.set(0, 1.9, 0.25)); this.at.updateMatrixWorld(true);
    this.lamp = lights.small(this.at, { type: 'spot', watts, kelvin: 7000, range: 9, angle: 84, blend: 1, dir: [0, 0.68, -0.73], level: 0 }); return true;
  }
  update(dt) {
    if ((this.t -= dt) > 0) return; this.t = STEP; if (!this.link()) return; const { sys, c, door } = this, { sky } = sys.lights, open = door.open01, now = open * 1000 + (open > 0 ? sky.level : 0); if (Math.abs(now - this.shown) < 0.004) return; this.shown = now;
    if (this.baked) { sys.lights.group(DAY).away(GAIN * open * sky.level); return; }
    this.k = 1 + MORE * open; c.skyScale = this.scale * this.k; if (c.lm) { const k = c.skyScale * sky.level; c.lm.uLmSkyK.value.set(k * sky.tint[0], k * sky.tint[1], k * sky.tint[2]); }
    this.mix(); this.at.position.y = door.floorY + 0.5 + 1.4 * open; this.lamp.set(open ** 1.6 * sky.level);
  }
  mix() { const { lights } = this.sys, { sky } = lights; this.c.volume?.combine(sky.level, sky.tint, (id) => { const g = lights.group(id); return g.level * g.level * (g.home ?? 1); }); }
  dispose() { this.lamp?.remove(); this.lamp = null; }
}

class Opener {
  constructor(node, hs, sys, room) {
    this.node = node; this.hs = hs; this.sys = sys; this.room = room; this.id = (node.userData?.id ?? node.name).replace(/_door$/, ''); this.n = hs.sections; this.h = hs.height; this.path = hs.path; this.travel = hs.travel;
    this.at = 0; this.v = 0; this.shown = -1; this.goal = 0; this.moving = false; this.last = -1; this.manual = false; this.lamp = 0; this.blink = 0; this.noise = null; this.bodies = null; this.bodyAt = 0; this.worn = 0; this.ask = 0; this.rest = 0; this.free = false; this.beside = false;
    this.joints = Array.from({ length: this.n + 1 }, () => ({ y: 0, z: 0 })); this.tilt = new Float64Array(this.n); this.look = 0; this.wait = 0; this.day = new Daylight(this);
    this.sections = []; this.parts = { cable: [] };
    const root = node.parent ?? node; root.traverse((n) => { const h = sys.hs(n); if (h.behavior !== 'garage_door' || n === node) return; if (h.index !== undefined) this.sections[h.index] = n; else if (h.role === 'cable') this.parts.cable.push(n); else if (h.role && h.role !== 'button') this.parts[h.role] = n; });
    node.updateWorldMatrix(true, false); node.matrixWorld.decompose((this.p0 = new THREE.Vector3()), (this.q0 = new THREE.Quaternion()), _w); this.floorY = this.p0.y;       // the door itself never moves, only what hangs on it
    const was = +sys.state.get(`garage.${this.id}`, 0) || 0; if (was > 0) { this.at = this.goal = this.bodyAt = this.travel * Math.min(1, was); this.last = 1; }
    if (sys.state.get(`light:${LAMP}`, 0)) { sys.state.set(`light:${LAMP}`, 0); this.shine(0, 0); }          // kept by an older version
    this.pose();
  }

  // ---------------------------------------------------------------- the track (Blender axes: y into the garage, z up)
  /** Point of the joint line `p` metres from the floor along the track. */
  point(p, out) {
    const { y0, straight: L, radius: R } = this.path; if (p <= L) { out.y = y0; out.z = p; return out; }
    const a = (p - L) / R; if (a < Math.PI / 2) { out.y = y0 + R * (1 - Math.cos(a)); out.z = L + R * Math.sin(a); return out; }
    out.y = y0 + R + (p - L - (R * Math.PI) / 2); out.z = L + R; return out;
  }
  /** Joints of all sections with the lower edge of the door `at` metres up the track. The upper joint is one section height away as the crow flies. */
  solve(at = this.at) {
    let p = at; const J = this.joints; this.point(p, J[0]);
    for (let i = 0; i < this.n; i++) {
      let lo = p, hi = p + this.h * 1.6; for (let k = 0; k < 26; k++) { const m = (lo + hi) / 2; this.point(m, J[i + 1]); if (Math.hypot(J[i + 1].y - J[i].y, J[i + 1].z - J[i].z) < this.h) lo = m; else hi = m; }
      p = lo; this.point(p, J[i + 1]); this.tilt[i] = -Math.atan2(J[i + 1].y - J[i].y, J[i + 1].z - J[i].z);
    }
  }
  /** Where the trolley stands on its rail with the joints as they are now, and where the arm begins. */
  reach() { const { hs } = this, [i, by, bz] = hs.arm.at, a = this.tilt[i], J = this.joints[i], y = J.y + by * Math.cos(a) - bz * Math.sin(a), dz = hs.arm.z - (J.z + by * Math.sin(a) + bz * Math.cos(a)); this.foot = y; this.rise = dz; return y + Math.sqrt(Math.max(0, hs.arm.length ** 2 - dz * dz)); }
  /** Moves everything that hangs on the door. Blender (x, y, z) is three (x, z, -y), turns about X stay the same. */
  pose() {
    if (this.shown === this.at) return; this.shown = this.at; this.solve(); const J = this.joints, { hs, parts } = this;
    for (let i = 0; i < this.n; i++) { const s = this.sections[i]; if (!s) continue; s.position.set(s.position.x, J[i].z, -J[i].y); s.quaternion.setFromAxisAngle(X, this.tilt[i]); hint(s); }
    if (parts.shaft) parts.shaft.quaternion.setFromAxisAngle(X, -this.at / (hs.drum ?? 0.0535));
    for (const c of parts.cable) c.scale.y = Math.max(0.02, 1 - this.at / hs.cable);
    if (!hs.arm) return; const ty = this.reach(); if (parts.arm) { parts.arm.position.z = -ty; parts.arm.quaternion.setFromAxisAngle(X, -Math.atan2(ty - this.foot, this.rise)); }
    if (parts.trolley) parts.trolley.position.z = -ty;
  }
  /** Straight to a height, without a sound (tests, stills). */
  jump(at) { this.moving = this.manual = false; this.v = 0; this.at = this.goal = this.bodyAt = clamp(at, 0, this.travel); this.last = at > this.travel / 2 ? 1 : -1; this.pose(); this.carry(0, true); this.day.t = 0; }

  // ---------------------------------------------------------------- physics
  makeBodies() {
    const ph = this.sys.physics, R = this.sys.RAPIER, { hs, parts } = this; if (!ph.world || !R || this.bodies) return; this.bodies = []; this.solve(this.bodyAt);
    const [w, t, h] = hs.box; this.sections.forEach((s, i) => { if (s) this.addBody(s, i, R.ColliderDesc.cuboid(w / 2, h / 2 - 0.002, t / 2).setTranslation(0, h / 2, -hs.boxY).setFriction(0.5).setRestitution(0.15).setCollisionGroups(GROUPS.joint), 'static'); });
    if (parts.trolley) this.addBody(parts.trolley, -1, R.ColliderDesc.cuboid(0.05, 0.20, 0.04).setTranslation(0, -0.21, -0.012).setSensor(true).setCollisionGroups(GROUPS.pick), 'pick');
    this.sweep(); this.shown = -1; this.pose(); this.worn = 0;
  }
  /**
   * The sections take the light of the probes wherever they stand, shut too. Their light map belongs to the shut door: under the ceiling they wore the smudges round the struts, and the 2 mm bevels at the joints got the sky through the slit, a white line across the whole door at every joint.
   * The white sheet takes the light of the street, but only up to EDGE metres inside the middle of the wall (records.js: 16 cm): its lower edge, 4 cm behind the front, shone in the slit.
   * Once a second: the bodies are there before the pictures of the room or after them, and a door looked at once wore the light map of the shut door at the second visit.
   */
  probes() {
    const W = this.sys.world, R = W?.records; if (!R?.touch || !R.byMesh) return;
    for (const s of this.sections) { let n = 0; s?.traverse((o) => { const q = o.hsRec; if (!q || q.custom || !(q.mode === 'lm' || q.shift < EDGE)) return; q.mode = 'probe'; q.shift = Math.max(q.shift, EDGE); q.checked.set(1e6, 0, 0); if (q.batched) W.batches?.leave?.(q); n++; }); if (n) R.touch(s); }
  }
  addBody(node, i, shape, kind) {
    const { world } = this.sys.physics; this.place(i); const b = world.createRigidBody(this.sys.RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(_v.x, _v.y, _v.z).setRotation(_q)), c = world.createCollider(shape, b), r = { kind, node, mat: 'metal_thin', room: this.room, body: b };
    this.sys.physics.rec?.(c, r); this.bodies.push({ b, c, node, i, r });
  }
  /** Section i (-1: the trolley) in the world with the joints as they are now: _v, _q. */
  place(i) { if (i < 0) { _v.set(this.parts.trolley.position.x, this.hs.arm.z, -this.reach()); _q.copy(this.q0); } else { _v.set(this.sections[i].position.x, this.joints[i].z, -this.joints[i].y); _q.setFromAxisAngle(X, this.tilt[i]).premultiply(this.q0); } _v.applyQuaternion(this.q0).add(this.p0); }
  /**
   * What the physics made of the door by itself while the room was loaded, at the place it had then: touch zones of the moving parts and of the whole door (nobody could reach through the open doorway), and one still pane for every light of the upper section (physics/panes.js found
   * no collider of this room there). Eight sheets of glass that nobody saw hung in the open doorway. The panes belong to their section now.
   */
  sweep() {
    const ph = this.sys.physics, mine = new Set([...this.sections, ...this.parts.cable, this.parts.trolley, this.parts.arm, this.parts.shaft]), own = new Set(this.bodies.map((o) => o.c.handle)), of = (n) => { for (let o = n; o; o = o.parent) if (mine.has(o)) return o; return null; };
    for (const [handle, r] of [...(ph.recs ?? [])]) { if (own.has(handle) || r.joint || !((r.kind === 'pick' && (r.node === this.node || mine.has(r.node))) || (r.kind === 'static' && of(r.node)))) continue; const c = ph.world.getCollider(handle); if (c && !c.parent()?.isKinematic?.()) { ph.world.removeCollider(c, false); ph.recs.delete(handle); ph.panes?.covers?.delete?.(handle); } }
    for (const u of ph.panes?.units ?? []) { const s = of(u.mesh), o = s && this.bodies.find((q) => q.node === s && q.i >= 0); if (!o || u.rec === o.r || !u.sheets?.some?.((q) => q.state === 0)) continue; try { ph.panes.byRec?.get(u.rec)?.delete(u); u.tick = -1; drain(ph.panes.cover(u, [[o.c, o.r]])); } catch (e) { this.sys.report?.('garage_door panes', e); } }
  }
  dispose() { this.gone = true; const ph = this.sys.physics; for (const { b, c } of this.bodies ?? []) { ph.recs?.delete(c.handle); ph.world.removeRigidBody(b); } this.bodies = null; this.noise?.stop?.(); this.noise = null; this.day.dispose(); }
  /**
   * The bodies follow what is drawn, never faster than the door runs: a slow picture has two steps, and in one jump a section would throw what lies on it. Below 30 pictures a second there are fewer steps than time goes by: what they are behind they make up, faster the more it is.
   * But one body that moves makes the physics compute every step for the whole house (8.8 instead of 1.4 to 2.4 ms a picture for the 13 seconds of a run). So while nothing loose is near the door they sleep and are only put where they belong, FAR seconds apart (19 mm of the way), NEAR with the person beside it.
   */
  carry(h, now = false) {
    if (!this.bodies || (this.bodyAt === this.at && !now)) return;
    if (!now && this.alone(h)) {
      if ((this.rest -= h) > 0) return; this.rest = this.beside ? NEAR : FAR; this.bodyAt = this.at; this.solve(this.bodyAt);
      for (const { b, i } of this.bodies) { this.place(i); if (!b.isSleeping()) b.sleep(); b.setTranslation(_v, false); b.setRotation(_q, false); } return;
    }
    const most = Math.max(Math.abs(this.v) * 1.3 + 0.03, Math.min(1, Math.abs(this.at - this.bodyAt) * 4)) * h; this.bodyAt = now ? this.at : this.bodyAt + clamp(this.at - this.bodyAt, -most, most); this.solve(this.bodyAt);
    for (const { b, i } of this.bodies) { this.place(i); if (now) { b.setTranslation(_v, true); b.setRotation(_q, true); } b.setNextKinematicTranslation(_v); b.setNextKinematicRotation(_q); }
  }
  /** Is there nothing loose in the opening or where the sections run under the ceiling? Asked ten times a second. What touches a sleeping body bounces off it all the same, only what is pushed or carried needs its speed. The bags in the car behind it and the baseball beside the track do not count. */
  alone(h) {
    if ((this.ask -= h) > 0) return this.free; this.ask = 0.1; const ph = this.sys.physics, { y0, straight: L, radius: R } = this.path, w = this.hs.box[0] / 2; this.free = !!ph.near; _r.copy(this.q0).invert();
    for (const [z, hz, y, hy] of [[(L + R) / 2, (L + R) / 2, y0 - 0.08, 0.12], [L + R, 0.45, y0 + this.travel / 2, this.travel / 2 + 0.5]]) {
      if (!this.free) break; _v.set(0, z, -y).applyQuaternion(this.q0).add(this.p0); _w.set(w, hz, hy).applyQuaternion(this.q0); _w.set(Math.abs(_w.x), Math.abs(_w.y), Math.abs(_w.z));
      for (const r of ph.near(_v, _w)) { if (r.kind !== 'prop' && r.kind !== 'shard') continue; const l = r.radius ?? 0.1; _p.copy(r.p1).sub(this.p0).applyQuaternion(_r); if (Math.abs(_p.x) < w - 0.1 + l && Math.abs(_p.y - z) < hz + l && Math.abs(-_p.z - y) < hy + l) { this.free = false; break; } }      // near() answers with boxes that have some air around them
    }
    const p = this.sys.player?.position; if (p) _p.copy(p).sub(this.p0).applyQuaternion(_r); this.beside = !!p && Math.abs(_p.x) < w + 1 && Math.abs(-_p.z - y0) < 1.5; return this.free;
  }
  /** Does the opener have to stop for this? Everything loose, doors and drawers, people, and a car whatever its body is. Not the house. */
  loose() { return (this.asks ??= { exclude: this.sections, filter: (r) => (r.kind !== 'static' && r.kind !== 'pick') || this.isCar(r) }); }
  isCar(r) { const m = (this.cars ??= new WeakMap()); let y = m.get(r); if (y === undefined) { y = false; for (let n = r.node; n && !y; n = n.parent) y = [].concat(this.sys.hs(n)?.behavior ?? []).includes('car'); m.set(r, y); } return y; }
  /** True when something stands in the way: the light beam between the photo eyes, or a thing right under the lower edge. */
  blocked() {
    const { sys, hs } = this, ph = sys.physics, w = hs.box[0] - 0.12, loose = this.loose(), dir = _w.set(1, 0, 0).applyQuaternion(this.q0), from = (z, y) => _v.set(-w / 2, z, -y).applyQuaternion(this.q0).add(this.p0);
    if (ph.raycast(from(EYES, this.path.y0 + 0.06), dir, w, loose)) return true;
    const p = sys.player?.position; if (p && sys.player.enabled !== false) { _p.copy(p).sub(this.p0).applyQuaternion(_r.copy(this.q0).invert()); if (Math.abs(_p.x) < w / 2 + 0.1 && Math.abs(-_p.z - this.path.y0) < 0.34 && p.y < this.floorY + this.at) return true; }
    const c = sys.car; if (c?.driving && this.at < 1.85) { _p.set(c.x, 0, c.z).sub(this.p0).applyQuaternion(_r.copy(this.q0).invert()); if (Math.abs(_p.x) < w / 2 + 0.6 && Math.abs(-_p.z - this.path.y0) < 2.5 * Math.abs(Math.cos(c.yaw)) + 1.0 * Math.abs(Math.sin(c.yaw)) + 0.06) return true; }      // the one that is driven has no bodies here (car_drive.js)
    if (this.at > 0.06) for (const y of [this.path.y0 - hs.box[1] / 2, this.path.y0 + 0.03]) if (ph.raycast(from(this.at - 0.05, y), dir, w, loose)) return 'hit';
    return false;
  }

  // ---------------------------------------------------------------- what the opener does
  /** Button, keypad or remote: start, stop, and the next press runs the other way. want: 'open' or 'close' only. */
  press(want = null) {
    if (this.manual) { this.hook(true); if (!want) return; }
    if (want) { const dir = want === 'open' ? 1 : -1; if (this.wants !== dir && !(dir > 0 ? this.at > this.travel - 0.01 : this.at < 0.01)) this.run(dir); } else if (this.moving) this.stop(); else this.run(this.next);
  }
  open() { this.press('open'); }
  close() { this.press('close'); }
  /** +1 it opens, -1 it closes, 0 it stands. */
  get wants() { return this.moving ? Math.sign(this.goal - this.at) : 0; }
  /** Metres free under the lower edge. */
  get clear() { return Math.max(0, this.at - 0.02); }
  /** Which way the next press sends the door: +1 up, -1 down. */
  get next() { return this.at < 0.01 ? 1 : this.at > this.travel - 0.01 ? -1 : -this.last; }
  tell() { this.sys.state.set(`garage.${this.id}`, Math.round(this.open01 * 1000) / 1000); this.sys.events.emit('opening', { id: this.id, kind: 'garage_door', node: this.node, open01: this.open01 }); }
  run(dir) { this.last = dir; this.goal = dir > 0 ? this.travel : 0; this.moving = true; this.look = 0; if (this.bodies) this.sweep(); this.light(); this.play('garage_start', 0.7); this.sys.events.emit('opening', { id: this.id, kind: 'garage_door', node: this.node, open01: this.open01 }); }
  stop() { this.moving = false; this.goal = this.at; this.play('garage_stop', 0.6); this.tell(); }
  light() { this.lamp = LAMP_TIME; this.shine(1, 0.05); }
  /** Not like a switch somebody pressed (that is kept): who came back within these minutes found the lamp burning for ever. */
  shine(level, fade) { this.sys.lights.group(LAMP).set(level, fade, 'time'); }
  play(name, gain, at = this.parts.motor) { this.sys.audio.play(name, { at: at ?? this.node, gain }); }
  get open01() { return this.at / this.travel; }
  /** Red cord: the door runs free and can be lifted by hand. Pulled again (or button) the trolley takes it back. */
  hook(on) { if (this.manual !== on) return; this.manual = !on; this.moving = false; this.v = on ? 0 : this.v; this.goal = this.at; this.hand = 0; this.play('garage_release', 0.6, this.parts.trolley); if (on) this.last = -1; }
  /** A hand on the door: metres it wants to go up. */
  lift(d) { if (this.manual) this.hand = clamp((this.hand ?? 0) + d, -0.12, 0.12); }

  /** The motor, the springs and the hand, h seconds further. */
  step(h) {
    if (this.moving) {
      const top = this.hs.speed, dir = Math.sign(this.goal - this.at), left = Math.abs(this.goal - this.at), acc = top / RAMP, want = dir * Math.min(top, Math.sqrt(2 * acc * left) + 0.004), step = acc * h * (Math.abs(want) > Math.abs(this.v) ? 1 : 3); this.v += clamp(want - this.v, -step, step);
      if (left <= Math.abs(this.v) * h + 1e-5) { this.at = this.goal; this.v = 0; this.moving = false; this.play('garage_stop', 0.6); if (this.at === 0) this.sys.audio.impact('metal_thin', 'rubber', 3, this.node.getWorldPosition(_v).clone()); this.tell(); return; }
      this.at = clamp(this.at + this.v * h, 0, this.travel);
      if (this.v < 0 && (this.look -= h) <= 0) { this.look = LOOK; const b = this.blocked(); if (b) { if (b === 'hit') this.play('garage_hit', 0.6, this.sections[0]); this.v = 0; this.blink = 10; this.run(1); } }
    } else if (this.manual) {
      // balanced by the springs: friction holds it, near the ends its own weight or the springs win a little
      const v0 = this.v, keep = 0.94 ** (h * 120), f = (this.hand ?? 0) * 38, drift = this.at < 0.25 ? -0.25 : this.at > this.travel - 0.3 ? 0.25 : 0; this.hand = (this.hand ?? 0) * keep; this.v += (f + drift - this.v * 2.2) * h; if (Math.abs(this.v) < 0.012 && Math.abs(f + drift) < 0.3) this.v = 0;
      const was = this.at; this.at = clamp(this.at + this.v * h, 0, this.travel); if ((this.at === 0 || this.at === this.travel) && was !== this.at) { if (Math.abs(this.v) > 0.1) this.sys.audio.impact('metal_thin', 'rubber', Math.min(12, Math.abs(this.v) * 20), this.sections[0].getWorldPosition(_v).clone()); this.v = 0; this.tell(); }
      if (this.v < 0 && (this.look -= h) <= 0) { this.look = LOOK; if (this.blocked() === 'hit') { this.v = 0; this.at = was; } }
      if (v0 !== 0 && this.v === 0 && this.at > 0 && this.at < this.travel) this.tell();          // left standing half way: the next visit finds it there
    } else this.v = 0;
  }

  /** Every step of the physics: only the bodies. */
  fixed(h) { if (!this.bodies) this.makeBodies(); this.carry(h); }

  /** Every picture. */
  update(dt) {
    if ((this.moving || this.manual) && dt > 0) { const n = Math.max(1, Math.min(24, Math.ceil(dt / TICK - 0.01))); for (let i = 0; i < n; i++) this.step(dt / n); }
    this.pose(); if ((this.worn -= dt) <= 0) { this.worn = 1; this.probes(); } this.day.update(dt); const speed = Math.abs(this.v) / this.hs.speed;
    if (speed > 0.02) { this.noise ??= this.sys.audio.loop('garage_run', { at: this.manual ? this.sections[1] : this.parts.motor ?? this.node, gain: 0 }); if (this.noise) { this.noise.gain = Math.min(1, 0.25 + speed * 0.5) * (this.manual ? 0.5 : 1); this.noise.rate = 0.75 + Math.min(speed, 1.6) * 0.25; } }
    else if (this.noise) { this.noise.stop?.(); this.noise = null; }
    if (this.blink > 0) { this.wait -= dt; if (this.wait <= 0) { this.wait = 0.25; this.blink--; this.shine(this.blink % 2 ? 0 : 1, 0.02); } }
    else if (this.lamp > 0 && (this.lamp -= dt) <= 0) this.shine(0, 0.6);
  }
}

const openers = new WeakMap();             // node of the door -> Opener
/** The opener of the big door for others (the car), or null while the garage is not there. */
export function bigDoor(sys) { for (const b of sys.byBehavior?.('garage_door') ?? []) if (b.role === 'door') { const o = openers.get(b.node); if (o && !o.gone) return o; } return null; }

export default {
  name: 'garage_door',
  setup(node, hs, sys) {
    this.node = node; this.hs = hs; this.sys = sys; this.role = hs.index !== undefined ? 'section' : hs.role; this.joint = null; this.opener = null;
    if (this.role !== 'door') return;
    openers.set(node, (this.opener = new Opener(node, hs, sys, this.room ?? 'garage'))); this.always = true;             // it also runs when nobody looks: remote from the car
    this.off = sys.events.on('remote', (e) => { if (e?.target === this.opener.id) this.opener.press(e.want ?? null); });
  },
  dispose() { if (this.role === 'door') { this.off?.(); this.opener.dispose(); } },
  /** The wall control and the keypad may live in another room than the door. */
  find() { if (this.opener?.gone) this.opener = null; return (this.opener ??= bigDoor(this.sys)); },
  fixed(h) { if (this.role === 'door') this.opener.fixed(h); },
  update(dt) {
    if (this.role === 'door') { this.opener.update(dt); return; }
    if (this.role !== 'button') return;
    if (!this.joint) { this.joint = this.sys.joints.of(this.node); this.joint?.on('press', () => this.find()?.press()); }
  },
  /** Buttons need nothing here: the finger presses the joint, the joint tells the opener. */
  interact(kind, ev) {
    const o = this.role === 'trolley' || this.role === 'section' ? this.find() : null; if (!o) return false;
    if (this.role === 'trolley') { if (kind !== 'use') return false; o.hook(o.manual); return true; }
    if (!o.manual) { if (kind !== 'use' || ev?.held) return false; this.sys.audio.play('remote_button', { at: this.sys.player?.position ?? this.node, gain: 0.25 }); o.press(); return true; }      // hooked to the opener nobody lifts it: whoever lives here has the remote in the pocket
    if (kind === 'drag') o.lift((ev?.dy ?? 0) * 2.2); else if (kind === 'use' || (kind === 'release' && ev?.click)) o.lift(o.at < o.travel / 2 ? 0.12 : -0.12);
    return true;
  },
  prompt(ev) {
    const o = this.find(), what = () => (o.moving ? 'Stop the garage door' : o.next < 0 ? 'Close the garage door' : 'Open the garage door'); if (!o) return null;
    if (this.role === 'button') return what();
    if (this.role === 'trolley') return o.manual ? 'Hook the door back in' : 'Pull the release cord';
    if (this.role !== 'section') return ''; return o.manual ? (o.at < o.travel / 2 ? 'Lift the door' : 'Pull the door down') : ev?.held ? '' : what();
  },
};
