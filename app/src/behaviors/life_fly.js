// The fly that came in with the groceries, and the mosquito that finds the ear in the dark.
// The fly is a real thing of 7 mm: it circles in the kitchen, never straight for longer than half a second, comes down on the fruit, the counter, a
// window pane or the ceiling, walks a few centimetres, cleans its legs, and is off as soon as somebody comes nearer than an arm or takes away what it
// sits on. Where it lands is asked from the physics (one ray), so it stands on things and not in them. It is only there when somebody is near the kitchen.
import { HUM, THREE, Voice, between, eye, fuse, isDay, isNight, lifeOf, matte, outside, say, show, hide, things } from './life_common.js';

const ROOM = 'f1_kitchen', FOOD = /fruit|banana|peach|apple|bread|bagel|plate|pan\b|glass|mug|trash|sink|cutting|board|lemon|tomato/i;
const SPEED = 1.7, SHY = 0.62, WALK = 0.05;                  // m/s in the air; metres to an eye that make it fly; m/s on foot
const WING = 192;                                            // beats a second of a house fly
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _n = new THREE.Vector3(), _x = new THREE.Vector3(), _m = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);

export default {
  name: 'life_fly', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.fly = null; this.box = null; this.hall = null; this.p = new THREE.Vector3(); this.v = new THREE.Vector3(); this.goal = new THREE.Vector3(); this.up = new THREE.Vector3(0, 1, 0); this.f = new THREE.Vector3(0, 0, 1); this.host = null; this.hostAt = new THREE.Vector3(); this.voice = new Voice(sys, 'transformer', this.p, 45); this.state = 'off'; const life = this.life;
    life.act({ id: 'fly', family: 'insect', loud: 0, every: [70, 220], first: [12, 50], max: 110, when: () => !isNight(sys) && !!sys.physics?.raycast && this.near(), start: () => this.come(), update: (dt, t) => this.live(dt, t), stop: () => this.gone() });
    this.ear = new THREE.Vector3(); this.whine = new Voice(sys, 'transformer', this.ear, 40);
    life.act({ id: 'mosquito', family: 'insect', loud: 0, every: [170, 460], first: [40, 140], max: 26, when: () => !isDay(sys) && (outside(sys) || isNight(sys)), start: () => { this.len = between(this.r, 7, 17); this.side = this.r() < 0.5 ? 1 : -1; this.pitch = between(this.r, 545, 610); this.sit = 0; }, update: (dt, t) => this.tease(dt, t), stop: () => this.whine.stop(0.08) });
  },
  dispose() { this.life.drop('fly'); this.life.drop('mosquito'); this.voice.stop(0.1); this.whine.stop(0.1); if (this.fly) hide(this.sys, this.fly); this.fly = null; },

  // ---------------------------------------------------------------- the fly
  /** The kitchen is loaded and the person is in it or can look into it from the dining table. */
  near() {
    const W = this.sys.world, room = W?.plan?.rooms?.get?.(ROOM)?.boxes?.[0]; if (!room || W.rooms?.get?.(ROOM)?.ready === false) return false; if (!this.box) { this.hall = room.clone().expandByScalar(0.03); this.box = room.clone(); this.box.min.y = Math.max(room.min.y, 0) + 0.05; this.box.max.y = Math.min(room.max.y, 3.05) - 0.02; this.box.min.x += 0.12; this.box.max.x -= 0.12; this.box.min.z += 0.12; this.box.max.z -= 0.12; }
    const e = eye(this.sys); return e.y > 0 && e.y < 3 && this.box.distanceToPoint(e) < 4;
  },
  /** Feet at y 0, head to +z. Body 7 mm, wings folded back over it as they are when it sits. */
  build() {
    const ball = (rx, ry, rz, x, y, z) => { const g = new THREE.SphereGeometry(1, 8, 6); g.scale(rx, ry, rz); g.translate(x, y, z); return g; }, L = [ball(0.0013, 0.0012, 0.0019, 0, 0.0021, 0.0008), ball(0.0013, 0.0011, 0.0022, 0, 0.0019, -0.0021), ball(0.0011, 0.0010, 0.0008, 0, 0.0021, 0.0032)];
    for (const s of [-1, 1]) { const wing = new THREE.CircleGeometry(0.0011, 7); wing.scale(1, 2.7, 1); wing.rotateX(-Math.PI / 2 + 0.10); wing.rotateY(-s * 0.30); wing.translate(s * 0.0013, 0.0033, -0.0024); const under = wing.clone(), N = under.attributes.normal.array; under.index.array.reverse(); for (let i = 0; i < N.length; i++) N[i] = -N[i]; L.push(wing, under); for (const z of [-0.0004, 0.0008, 0.0019]) { const from = _a.set(s * 0.0009, 0.0017, z), to = _b.set(s * 0.0030, 0.0001, z * 2.2 - 0.0008), leg = new THREE.BoxGeometry(0.00022, 0.00022, from.distanceTo(to)); _m.lookAt(from, to, UP); leg.applyMatrix4(_m); leg.translate((from.x + to.x) / 2, (from.y + to.y) / 2, (from.z + to.z) / 2); L.push(leg); } }
    const m = new THREE.Mesh(fuse(L), matte('plastic_black', 0x17181a, 0.45)); m.name = 'life_fly'; m.userData = { fx: true }; m.castShadow = m.receiveShadow = false; m.visible = false; return show(this.sys, m);             // no shadow: a caster that moves has the shadow of the sun drawn again in every picture
  },
  come() {
    this.fly ??= this.build(); const b = this.box, e = eye(this.sys); this.p.set(Math.abs(b.min.x - e.x) > Math.abs(b.max.x - e.x) ? b.min.x + 0.4 : b.max.x - 0.4, 2.3, Math.abs(b.min.z - e.z) > Math.abs(b.max.z - e.z) ? b.min.z + 0.4 : b.max.z - 0.4); this.v.set(0, 0, 0); this.len = between(this.r, 35, 85); this.state = 'air'; this.leaving = false; this.tick = 0; this.air = 0; this.host = null; this.fly.visible = true; this.aim(); return true;
  },
  gone() { this.state = 'off'; this.voice.stop(0.2); if (this.fly) this.fly.visible = false; this.host = null; },
  /** The next place to sit: something that smells, or wherever a line through the room ends. up = the way out of that surface. */
  aim() {
    const P = this.sys.physics, r = this.r, e = eye(this.sys); this.air = 0; this.found = null; this.pane = false; if (this.leaving) { this.goal.copy(this.box.max); this.goal.y = 2.2; if (e.distanceToSquared(this.goal) < 9) this.goal.x = this.box.min.x; this.goal.z = this.box.max.z; this.up.copy(UP); return; }
    let hit = null; const l = things(this.sys, 'flyfood', FOOD); if (l.length && r() < 0.6) { const n = l[Math.floor(r() * l.length)].node; if (n?.parent) { n.getWorldPosition(_a); if (this.box.containsPoint(_a)) { _a.x += (r() - 0.5) * 0.14; _a.z += (r() - 0.5) * 0.14; _a.y += 0.42; hit = P.raycast(_a, DOWN, 0.9); } } }
    for (let i = 0; i < 4 && !hit; i++) { _b.set(r() - 0.5, r() * 1.1 - 0.7, r() - 0.5).normalize(); hit = P.raycast(this.p, _b, 5); if (hit && (hit.distance < 0.25 || !this.hall.containsPoint(hit.point))) hit = null; }
    if (!hit || hit.point.distanceTo(e) < SHY + 0.25) { this.goal.set(between(r, this.box.min.x + 0.5, this.box.max.x - 0.5), between(r, 1.3, 2.4), between(r, this.box.min.z + 0.5, this.box.max.z - 0.5)); this.up.set(0, 1, 0); return; }          // nowhere to sit: another round
    this.goal.copy(hit.point); this.up.set(hit.normal.x, hit.normal.y, hit.normal.z).normalize(); this.found = hit.node; this.pane = hit.rec?.mat === 'glass' || /glass|pane|win_/i.test(hit.node?.name ?? '');
  },
  live(dt, t) {
    if (!this.fly || !this.box) return true; const e = eye(this.sys); if (!this.leaving && t > this.len) { this.leaving = true; if (this.state !== 'air') this.off(); else this.aim(); }
    if (this.state === 'air') this.wing(Math.min(dt, 0.1), t); else if (this.ground(dt, e)) this.off();
    if (this.leaving && this.state === 'air') { _a.subVectors(this.p, e); const d = _a.length(); this.sys.camera?.getWorldDirection?.(_b); if (d > 5.5 || (d > 1.5 && _a.dot(_b) < 0.2 * d)) return true; }             // nobody looks at it any more
    this.pose(); return false;
  },
  /** Straight for a tenth to half a second, then a turn on the spot: that is how they fly. */
  wing(dt, t) {
    const { p, v, goal, r } = this; this.air += dt; _a.subVectors(goal, p); let d = _a.length(); if (!this.found && d < 0.3) { this.aim(); _a.subVectors(goal, p); d = _a.length(); } if (this.air > 7) { this.aim(); return; }
    if (this.found && d < 0.16) {                              // feet first, slowly
      const go = Math.min(d, 0.55 * dt); if (d > 1e-5) p.addScaledVector(_a, go / d); if (d - go < 0.002) this.land(); this.voice.set(0.4, (WING - 14) / HUM); return;
    }
    if ((this.tick -= dt) <= 0) {
      this.tick = between(r, 0.10, 0.42); if (this.found && d < 0.6) _a.addScaledVector(this.up, 0.12); _a.normalize(); const wild = 0.35 + 0.9 * Math.min(1, d / 1.6); _b.set(r() - 0.5, (r() - 0.5) * 0.7, r() - 0.5).multiplyScalar(2 * wild); _a.add(_b).normalize(); const s = SPEED * between(r, 0.55, 1.2), hit = this.sys.physics.raycast(p, _a, s * this.tick + 0.06);
      if (hit) { _n.set(hit.normal.x, hit.normal.y, hit.normal.z); const k = _a.dot(_n); if (k < 0) _a.addScaledVector(_n, -1.7 * k).normalize(); this.tick = Math.min(this.tick, 0.15); if (hit.distance < 0.03 && r() < 0.4) say(this.sys, 'button_up', p, 0.05, 2.4); } v.copy(_a).multiplyScalar(s);
    }
    p.addScaledVector(v, dt); this.box.clampPoint(p, _b); if (_b.distanceToSquared(p) > 0) { p.copy(_b); this.tick = 0; } this.f.copy(v); this.voice.set(0.5, (WING + 12 * Math.sin(t * 5.3) + 8 * Math.sin(t * 13.1)) / HUM);
  },
  land() {
    this.p.copy(this.goal); this.state = 'sit'; this.voice.set(0); this.host = this.found; if (this.host) this.host.getWorldPosition(this.hostAt); this.stay = between(this.r, 2, 11); this.wait = between(this.r, 0.3, 1.4); this.step = 0; this.rub = 0;
    _a.copy(this.f).addScaledVector(this.up, -this.f.dot(this.up)); if (_a.lengthSq() < 1e-6) _a.set(this.up.y, this.up.z, this.up.x).cross(this.up); this.f.copy(_a.normalize());
  },
  /** On its feet. True when it wants to fly. */
  ground(dt, e) {
    if (e.distanceTo(this.p) < SHY || (this.stay -= dt) <= 0) return true; const h = this.host; if (h) { h.getWorldPosition(_a); if (!h.parent || _a.distanceToSquared(this.hostAt) > 9e-6) return true; }
    if (this.step > 0) { const s = Math.min(this.step, WALK * dt); this.step -= s; this.p.addScaledVector(this.f, s); return false; }
    this.rub = Math.max(0, this.rub - dt); if ((this.wait -= dt) > 0) return false; this.wait = between(this.r, 0.25, 1.9); const x = this.r(); if (x < 0.3) { this.rub = this.wait; return false; } if (x > 0.8) return false;
    // a new direction and a few steps, but only where the ground goes on
    this.f.applyAxisAngle(this.up, (this.r() - 0.5) * 2.6).normalize(); const go = between(this.r, 0.008, 0.045); _a.copy(this.p).addScaledVector(this.f, go + 0.004).addScaledVector(this.up, 0.008); _b.copy(this.up).negate(); const hit = this.sys.physics.raycast(_a, _b, 0.011); if (hit && Math.abs(hit.distance - 0.008) < 0.0015) this.step = go; return false;
  },
  off() { this.state = 'air'; this.p.addScaledVector(this.up, 0.004); this.v.copy(this.up).multiplyScalar(0.9).addScaledVector(this.f, 0.7); this.tick = 0.09; const again = this.pane && !this.leaving && this.r() < 0.55; if (again) { this.air = 0; _x.crossVectors(this.up, this.f).multiplyScalar((this.r() - 0.5) * 0.3); this.goal.addScaledVector(this.f, 0.16 * this.r()).add(_x); say(this.sys, 'button_up', this.p, 0.05, 2.3); } else this.aim(); },
  pose() {
    const m = this.fly, up = this.state === 'air' ? UP : this.up; _x.crossVectors(up, this.f); if (_x.lengthSq() < 1e-8) _x.set(1, 0, 0); _x.normalize(); _a.crossVectors(_x, up); m.position.copy(this.p); if (this.rub > 0) m.position.addScaledVector(up, 0.00025 * Math.sin(this.sys.time * 46)); _m.makeBasis(_x, up, _a); m.quaternion.setFromRotationMatrix(_m);
  },

  // ---------------------------------------------------------------- the mosquito
  /** Never seen, 3 mm: a thin whine that comes from the side, passes the ear, stops, and starts again behind the head. */
  tease(dt, t) {
    if (t > this.len) return true; if (this.sit > 0) { this.sit -= dt; this.whine.set(0); return false; } if (this.r() < dt * 0.16) { this.sit = between(this.r, 0.7, 2.6); this.side = -this.side; return false; }
    const e = eye(this.sys), a = t * 1.9 * this.side, d = 0.14 + 0.8 * Math.abs(Math.sin(t * 0.83 + 1)), near = Math.min(1, t / 1.5) * Math.min(1, (this.len - t) / 1.2); this.ear.set(e.x + Math.cos(a) * d, e.y + 0.05 + 0.12 * Math.sin(t * 2.7), e.z + Math.sin(a) * d); this.whine.set(0.5 * Math.max(0, near), (this.pitch * (1 + 0.02 * Math.sin(t * 6.1)) + 14 * Math.sin(t * 1.3)) / HUM); return false;
  },
};
