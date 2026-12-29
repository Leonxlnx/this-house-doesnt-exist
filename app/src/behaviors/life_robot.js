// Robot vacuum. It backs out of its dock, follows the walls and the feet of the furniture with the wall on its right, then crosses the rooms in straight
// lines and turns where it bumps, takes crumbs away, gets its brush caught in the fringe of a rug, complains, and finds its way home along its own track.
// It is a loose thing of 3.4 kg like all others: its wheels push with a limited force, so a chair stops it, a ball rolls away, a cable or a shoe is
// in the way for real, and whoever lifts it holds a beeping robot with its wheels in the air. A click starts and stops it.
// The asset pack has none, so a plain one is built here; one that names itself robot vacuum (id, name or asset) is used instead.
import { B, THREE, Voice, between, clamp, hsOf, isNight, lifeOf, matte, say, show, things, tone, undo } from './life_common.js';

/** Where the dock may stand: point on the finished wall and the way out of it, Blender metres. The first one with free floor in front is taken. */
const PLACES = [[11.62, 4.86, 0, 1], [15.16, 4.86, 0, 1], [8.86, 4.86, 0, 1], [12.0, 4.74, 0, -1], [11.75, 2.66, 0, 1]];
const R = 0.173, HIGH = 0.078, MASS = 3.4, GRIP = 34;        // metres, kg, newtons: two driven rubber wheels under most of the weight
const DOCKED = 0.019 + 0.086 + R + 0.004;                    // middle of the robot from the wall: baseboard, dock, itself, a hair
const RUN = 0.27, WALL = 0.045;                              // m/s on the floor, metres between bumper and wall
const TRACK = 0.22, CRUMBS = 900;                            // it remembers its place every 22 cm, up to 200 m
const _p = new THREE.Vector3(), _d = new THREE.Vector3(), _i = new THREE.Vector3(), _q = new THREE.Quaternion(), _u = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0), FREE = { x: 0.2, y: 0.09, z: 0.2 };
const wrap = (a) => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };

export default {
  name: 'life_robot', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.off = []; if (hs.prop) { this.main = this.life.robot ?? null; return; }                           // on the robot itself: only the button
    this.life.robot = this; this.bot = null; this.dock = null; this.rec = null; this.look = 1; this.state = 'dock'; this.t = 0; this.vt = this.wt = 0; this.slow = 0; this.bump = false; this.sense = 0; this.front = this.right = this.side = 1; this.cliff = false; this.wiping = 0; this.crumbs = new Float32Array(CRUMBS * 2); this.n = 0; this.path = []; this.leg = 0; this.rugs = []; this.on = -1; this.caught = 0; this.hits = 0; this.spin = 0; this.voice = null; this.run = 0; this.home = { x: 0, z: 0, nx: 0, nz: 0 };
    this.life.act({ id: 'robot', family: 'cleaning', loud: 2, every: [1300, 2400], first: [80, 230], max: 420, when: () => !isNight(sys) && this.ready() && this.state === 'dock', start: () => this.leave(), update: (dt) => this.think(dt), stop: (why) => this.halt(why) });
  },
  dispose() { if (this.main !== undefined) return; this.life.drop('robot'); this.voice?.stop(); undo(this.off); this.life.robot = null; },

  // ---------------------------------------------------------------- the thing
  ready() { return !!this.rec?.body && !this.rec.held && this.sys.physics?.byNode?.get?.(this.bot) === this.rec; },
  update(dt) {
    if (this.main !== undefined) return; if (!this.bot && (this.look -= dt) <= 0) { this.look = 6; this.find(); } if (!this.bot) return; this.rec = this.sys.physics?.byNode?.get?.(this.bot) ?? null; const live = this.life.is('robot'), spin = live && this.state !== 'lost' && !this.rec?.held ? 1 : 0; this.spin += (spin - this.spin) * (1 - Math.exp(-dt * 3));
    if (this.voice) this.voice.set(this.spin > 0.03 ? 0.5 * this.spin * (this.on >= 0 ? 1.12 : 1) : 0, (0.95 + 0.35 * this.spin) * (this.on >= 0 ? 0.93 : 1) * (this.state === 'caught' ? 0.82 + 0.06 * Math.sin(this.t * 21) : 1));
    if (this.brush && this.spin > 0.02) this.brush.rotation.y -= 14 * this.spin * dt; if (this.eye && this.spin > 0.02) this.eye.rotation.y += 31 * this.spin * dt; if (this.led) { const u = this.sys.fx?.unit?.value ?? 0.0004, bad = this.state === 'lost' || this.state === 'caught', k = 130 * u * (this.state === 'dock' ? 0.55 + 0.45 * Math.sin(this.sys.time * 1.6) : bad ? (this.sys.time % 0.8 < 0.4 ? 1 : 0.1) : 1); this.led.color.setRGB(bad ? k : 0.05 * k, bad ? 0.06 * k : k, bad ? 0.03 * k : 0.35 * k); }
  },
  find() {
    const P = this.sys.physics; if (!P?.adopt) return; const own = things(this.sys, 'robots', (e) => /robot.?vac|vac.*robot/i.test(`${e.id} ${e.asset} ${e.hs?.name}`)).filter((e) => e.node.parent), bot = own.find((e) => e.hs?.prop), dock = own.find((e) => /dock/i.test(`${e.id} ${e.asset} ${e.hs?.part}`));
    if (bot) { this.bot = bot.node; this.bot.getWorldPosition(_p); if (dock) { dock.node.getWorldPosition(_d); _d.sub(_p).setY(0).normalize(); } else this.heading(this.bot, _d); this.home = { x: _p.x, z: _p.z, nx: -_d.x, nz: -_d.z }; this.bot.traverse((n) => { const p = hsOf(this.sys, n).part; if (p === 'brush') this.brush = n; if (p === 'lidar') this.eye = n; }); }
    else { const at = this.place(); if (!at) return; this.build(at); } this.voice = new Voice(this.sys, 'vacuum', this.bot, 60); const reg = this.sys.interact?.registry; if (reg && !reg.byNode.get(this.bot)?.some((i) => i.behavior === 'life_robot')) reg.add(this.bot, 'life_robot', null);
    const u = this.sys.events?.on?.('drop', (e) => { if (e?.node === this.bot) this.set = 2.5; }); if (typeof u === 'function') this.off.push(u);
  },
  /** Half a metre of free wall with a metre of floor in front of it, in a room that is loaded. */
  place() {
    const P = this.sys.physics, W = this.sys.world; for (const [x, y, nx, ny] of PLACES) {
      if (W?.plan) { const room = W.roomAt(B(x + nx * 0.3, y + ny * 0.3, 0.3, _p)); if (!room || !W.rooms.get(room)?.ready) continue; } let free = true; for (const d of [0.26, 0.62]) { B(x + nx * d, y + ny * d, 0.135, _p); for (const r of P.near(_p, FREE)) if (r) { free = false; break; } if (!free) break; } if (!free) continue;
      const floor = P.raycast(B(x + nx * 0.3, y + ny * 0.3, 0.3, _p), DOWN, 0.6); if (!floor || Math.abs(floor.point.y) > 0.02) continue; return { x, z: -y, nx, nz: -ny };
    } return null;
  },
  build(at) {
    const cm = (p) => p.map(([x, y]) => new THREE.Vector2(x, y)), dark = matte('plastic_black', 0x17181a, 0.45), grey = matte('plastic_grey', 0x6d6f72, 0.5), g = new THREE.Group(); g.name = 'life_robot_vacuum'; g.userData = { id: 'life_robot_vacuum', hs: JSON.stringify({ prop: true, mass: MASS, mat: 'plastic', collider: 'compound', name: 'robot vacuum' }) };
    const mesh = (geo, m, x = 0, y = 0, z = 0, to = g) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; to.add(o); return o; };
    mesh(new THREE.LatheGeometry(cm([[0, 0.010], [0.112, 0.010], [0.150, 0.017], [0.166, 0.030], [0.168, 0.052], [0.165, 0.066], [0.156, 0.0745], [0.148, 0.0765], [0.146, 0.0755], [0.143, 0.0755], [0.141, 0.0768], [0, 0.0768]]), 44), dark);
    mesh(new THREE.LatheGeometry(cm([[0.1685, 0.022], [R - 0.0005, 0.024], [R, 0.030], [R, 0.056], [R - 0.0015, 0.061], [0.1685, 0.062]]), 24, -Math.PI / 2 + 0.06, Math.PI - 0.12), grey);                          // the bumper is the front half (+z), it stands a hair out
    this.eye = mesh(new THREE.CylinderGeometry(0.043, 0.046, 0.017, 26), dark, 0, 0.0850, -0.055); mesh(new THREE.BoxGeometry(0.050, 0.009, 0.006), grey, 0, 0, 0.0425, this.eye); mesh(new THREE.CylinderGeometry(0.0125, 0.0125, 0.0014, 20), grey, 0, 0.0772, 0.072);
    const wheel = new THREE.CylinderGeometry(0.034, 0.034, 0.018, 16); wheel.rotateZ(Math.PI / 2); for (const x of [-0.117, 0.117]) mesh(wheel, matte('rubber_black', 0x0e0e0e, 0.9), x, 0.0342, 0); mesh(new THREE.SphereGeometry(0.0095, 10, 8), grey, 0, 0.0097, 0.118);
    this.brush = new THREE.Object3D(); this.brush.position.set(-0.112, 0.0065, 0.112); g.add(this.brush); for (let i = 0; i < 3; i++) { const arm = mesh(new THREE.BoxGeometry(0.078, 0.0022, 0.007), grey, Math.cos(i * 2.094) * 0.044, 0, -Math.sin(i * 2.094) * 0.044, this.brush); arm.rotation.y = i * 2.094; arm.castShadow = false; }                       // side brush on the right: seen from above, +z is ahead, so right is -x
    const col = new THREE.Mesh(new THREE.LatheGeometry(cm([[0, 0], [0.108, 0], [0.170, 0.021], [R, 0.030], [R, 0.062], [0.150, HIGH], [0, HIGH]]), 20), dark); col.name = 'col_body'; col.userData = { hs: '{"collider":"hull"}' }; col.visible = false; g.add(col);           // the flat cone below climbs the edge of a rug
    const yaw = Math.atan2(-at.nx, -at.nz); g.position.set(at.x + at.nx * DOCKED, 0.0005, at.z + at.nz * DOCKED); g.rotation.y = yaw; show(this.sys, g); this.sys.physics.adopt(g); this.bot = g; this.led = new THREE.MeshBasicMaterial({ name: 'life_robot_led' }); const l = mesh(new THREE.RingGeometry(0.0145, 0.0160, 28), this.led, 0, 0.0775, 0.072); l.rotation.x = -Math.PI / 2; l.castShadow = false; l.userData = { fx: true };           // after adopt(): it keeps its own material
    this.home = { x: g.position.x, z: g.position.z, nx: at.nx, nz: at.nz };
    const d = new THREE.Group(); d.name = 'life_robot_dock'; d.userData = { id: 'life_robot_dock', hs: JSON.stringify({ prop: true, mass: 0.6, mat: 'plastic', collider: 'compound', name: 'charging dock' }) }; mesh(new THREE.BoxGeometry(0.150, 0.100, 0.055), dark, 0, 0.0505, 0.0275, d); mesh(new THREE.BoxGeometry(0.120, 0.012, 0.004), grey, 0, 0.074, 0.0570, d); mesh(new THREE.BoxGeometry(0.150, 0.0055, 0.031), dark, 0, 0.0030, 0.0705, d); for (const x of [-0.034, 0.034]) mesh(new THREE.BoxGeometry(0.012, 0.010, 0.0022), matte('metal_brass_polished', 0xc9a55a, 0.3), x, 0.026, 0.0560, d);
    const c = new THREE.Mesh(new THREE.BoxGeometry(0.150, 0.100, 0.055), dark); c.name = 'col_tower'; c.position.set(0, 0.0505, 0.0275); c.visible = false; d.add(c); d.position.set(at.x + at.nx * 0.021, 0.0005, at.z + at.nz * 0.021); d.rotation.y = Math.atan2(at.nx, at.nz); show(this.sys, d); this.sys.physics.adopt(d); this.dock = d;
  },

  // ---------------------------------------------------------------- driving
  heading(node, out) { node.getWorldQuaternion(_q); return out.set(0, 0, 1).applyQuaternion(_q).setY(0).normalize(); },
  yaw() { _u.set(0, 0, 1).applyQuaternion(this.rec.q1); return Math.atan2(_u.x, _u.z); },
  /** Every physics step: the wheels push towards the speed that was asked for, sideways they hold. */
  fixed(h) {
    if (this.main !== undefined || !this.rec || !this.life.is('robot') || this.rec.held || (this.vt === 0 && this.wt === 0)) return; const b = this.rec, l = b.lv; if (!b.body || Math.abs(l.y) > 0.5) return; const a = this.yaw(), fx = Math.sin(a), fz = Math.cos(a), along = l.x * fx + l.z * fz, side = l.x * fz - l.z * fx, lim = GRIP * h;
    const J = clamp(b.mass * (this.vt + Math.sign(this.vt) * 0.035 - along), -lim, lim), K = clamp(-b.mass * 0.8 * side, -lim, lim); this.sys.physics.impulse(this.bot, _i.set(fx * J + fz * K, 0, fz * J - fx * K)); const w = b.body.angvel?.(); if (w) { w.y += (this.wt * 1.06 - w.y) * 0.5; b.body.setAngvel?.(w, true); }
  },
  /** Ten times a second: bumper, distance ahead, to the right and half right, the edge of a step. Tables and people count like walls. */
  feel(dt) {
    const v = this.rec.lv, a = this.yaw(), along = v.x * Math.sin(a) + v.z * Math.cos(a); this.slow = Math.abs(this.vt) > 0.08 && along * Math.sign(this.vt) < Math.abs(this.vt) * 0.3 ? this.slow + dt : 0; if (this.slow > 0.22) { this.bump = true; this.slow = 0; }
    if ((this.sense -= dt) > 0) return; this.sense = 0.1; const P = this.sys.physics, p = this.rec.p1, ray = (turn, max, y = 0.055) => { const b = a + turn; _p.set(p.x, p.y + y, p.z); return P.raycast(_p, _d.set(Math.sin(b), 0, Math.cos(b)), max, this.eyes ??= { exclude: this.bot })?.distance ?? max; };
    this.front = ray(0, 0.6) - R; this.right = ray(-Math.PI / 2, 0.7) - R; this.side = ray(-Math.PI / 4, 0.7) - R; const k = this.vt < 0 ? -1 : 1; _p.set(p.x + Math.sin(a) * 0.19 * k, p.y + 0.06, p.z + Math.cos(a) * 0.19 * k); const f = P.raycast(_p, DOWN, 0.3, this.eyes); this.cliff = !f || f.distance > 0.06 + 0.04; if (this.cliff) this.bump = true;
  },
  drive(v, w) { this.vt = v; this.wt = w; },
  to(state) { this.state = state; this.t = 0; },
  leave() {
    if (!this.ready()) return false; const p = this.rec.p1; this.homing = false; this.time = 0; this.set = 0; this.bump = false; this.cliff = false; if (this.resume) { this.resume = false; this.run = 0; this.lay(); this.on = this.rug(p.x, p.z); this.goHome(); return this.state === 'home'; } this.n = 0; this.mark(true); this.hits = 0; this.caught = 0; this.run = between(this.r, 95, 190); this.mode = 'wall'; this.lay(); this.on = this.rug(p.x, p.z); this.to('leave'); this.away = this.r() < 0.5 ? -1 : 1; this.swing = 2.6 + between(this.r, 1.5, 2); say(this.sys, 'beep_ok', this.bot, 0.3, 1.1); return true;
  },
  halt(why) { this.drive(0, 0); if (this.state !== 'dock' && this.state !== 'lost') this.state = this.atHome() ? 'dock' : 'lost'; if (this.state === 'lost') { if (why === 'user' && !this.rec?.held) say(this.sys, 'beep', this.bot, 0.2, 0.7); } },
  atHome() { return !!this.rec && Math.hypot(this.rec.p1.x - this.home.x, this.rec.p1.z - this.home.z) < 0.07; },
  /** Remembers where it was. */
  mark(first = false) { const p = this.rec.p1, n = this.n; if (!first && n > 0 && Math.hypot(p.x - this.crumbs[n * 2 - 2], p.z - this.crumbs[n * 2 - 1]) < TRACK) return; if (n >= CRUMBS) return; this.crumbs[n * 2] = p.x; this.crumbs[n * 2 + 1] = p.z; this.n++; },

  /** The whole journey. true = it is over. */
  think(dt) {
    if (!this.ready()) { this.drive(0, 0); if (this.rec?.held) { if (this.state !== 'held') { this.to('held'); this.beeps = 0; } this.t += dt; if (this.t > 0.9 + this.beeps * 2.2 && this.beeps < 4) { this.beeps++; this.error(); } return false; } return true; }
    this.t += dt; this.time += dt; const a = this.yaw(), p = this.rec.p1; _u.set(0, 1, 0).applyQuaternion(this.rec.q1); if (_u.y < 0.75) { this.drive(0, 0); if (this.state !== 'over') { this.to('over'); this.error(); } return this.t > 12; }                              // somebody left it on its back
    if (this.state === 'held' || this.state === 'over') { this.drive(0, 0); if ((this.set = (this.set ?? 2.5) - dt) > 0) return false; if (p.y > 0.06 || p.y < -0.03) { this.error(); return true; } if (this.atHome()) { this.state = 'dock'; return true; } this.goHome(); return this.state === 'lost'; }      // on a table it does not move
    this.feel(dt); if (this.state !== 'dock') this.mark(); this.floor(p); if ((this.wiping -= dt) <= 0) { this.wiping = 0.35; _p.set(p.x, p.y + 0.004, p.z); try { this.sys.fx?.wipe?.(_p, 0.15); } catch { /* nothing to clean */ } }
    const bump = this.bump; this.bump = false; if (bump && this.state !== 'leave' && this.state !== 'caught' && this.state !== 'enter') { this.hits++; if (!this.cliff) say(this.sys, 'button_big', this.bot, 0.28, 0.75 + 0.2 * this.r()); }
    if (this.time > this.run && !this.homing && this.state !== 'caught' && this.state !== 'leave') this.goHome();
    switch (this.state) {
      case 'leave': this.drive(this.t < 2.6 ? -0.17 : 0, this.t < 2.6 ? 0 : this.away * 1.5); if (this.t > this.swing || (bump && this.t > 0.6)) this.to(this.mode); return false;
      case 'wall':                                            // the wall stays on the right hand
        if (bump) { this.backOff(0.35, 0.5); return false; } if (this.front < 0.07) this.drive(0.03, 1.7); else if (this.side < 0.035) this.drive(0.15, 1.3); else if (this.right > 0.30) this.drive(this.t > 3.2 ? 0.25 : 0.18, this.t > 3.2 ? -0.22 : this.t > 1.2 ? -1.05 : 0); else { this.t = 0; this.drive(this.front < 0.2 ? 0.16 : RUN, clamp((WALL - this.right) * 9, -0.8, 0.9)); }
        if (this.time > this.run * 0.42 || this.t > 9) { this.mode = 'cross'; this.backOff(0.1, 1.2); } return false;
      case 'cross': if (bump || this.front < 0.02) { this.backOff(0.4, between(this.r, 0.9, 2.1)); return false; } this.drive(this.front < 0.16 ? 0.14 : RUN, 0.03 * Math.sin(this.time * 0.7)); return false;
      case 'back': this.drive(-0.14, 0); if (this.t > this.len) { this.to('turn'); } return false;
      case 'turn': this.drive(0, this.away * 1.6); if (this.t > this.arc / 1.6) this.to(this.after ?? this.mode); return false;
      case 'caught': return this.tug(a, p);
      case 'home': return this.follow(dt, a, p, bump);
      case 'enter': return this.enter(a, p);
      default: this.drive(0, 0); return true;
    }
  },
  backOff(len, arc, after = null) { this.len = len; this.arc = arc; this.after = after; this.away = this.mode === 'wall' ? 1 : this.r() < 0.5 ? -1 : 1; this.to('back'); },
  error() { for (let i = 0; i < 2; i++) tone(this.sys, { at: this.bot, freq: i ? 392 : 523, type: 'square', db: 58, gain: 0.35, attack: 0.004, hold: 0.16, decay: 0.04, delay: i * 0.24, cut: 3500 }); },

  // ---------------------------------------------------------------- rugs
  /** Rectangles of the rugs on the floor, with their frames: a fringe is at the short ends. */
  lay() {
    this.rugs.length = 0; for (const e of things(this.sys, 'rugs', (o) => /(^|\/)rug|\brug\b/i.test(`${o.asset ?? ''} ${o.id ?? ''}`) && !o.hs?.prop)) { const b = new THREE.Box3(), n = e.node, s = new THREE.Vector3(); n.updateWorldMatrix(true, true); const inv = n.matrixWorld.clone().invert(), t = new THREE.Box3(); n.traverse((m) => { if (m.isMesh && !/^col_/.test(m.name)) { m.geometry.boundingBox ?? m.geometry.computeBoundingBox(); b.union(t.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld).applyMatrix4(inv)); } }); if (b.isEmpty()) continue; b.getSize(s); this.rugs.push({ inv, x: s.x / 2, z: s.z / 2, cx: (b.min.x + b.max.x) / 2, cz: (b.min.z + b.max.z) / 2, long: s.x > s.z ? 'x' : 'z' }); }
  },
  rug(x, z) { for (let i = 0; i < this.rugs.length; i++) { const r = this.rugs[i]; _p.set(x, 0, z).applyMatrix4(r.inv); if (Math.abs(_p.x - r.cx) < r.x && Math.abs(_p.z - r.cz) < r.z) return i; } return -1; },
  /** Rolls onto a rug or off it. At the fringe the side brush winds up a few cords: more often than one likes, and once in nearly every tour. */
  floor(p) {
    const now = this.rug(p.x, p.z); if (now === this.on) return; const r = this.rugs[now < 0 ? this.on : now]; this.on = now; if (!r || this.state === 'caught' || this.state === 'leave' || this.state === 'enter') return; _p.set(p.x, 0, p.z).applyMatrix4(r.inv); const end = r.long === 'z' ? Math.abs(Math.abs(_p.z - r.cz) - r.z) : Math.abs(Math.abs(_p.x - r.cx) - r.x); if (end > 0.08) return;                        // over the long side: no fringe there
    if (this.r() < (this.caught === 0 ? 0.55 : 0.12)) { this.caught++; this.cx = p.x; this.cz = p.z; this.tries = 5 + Math.floor(this.r() * 5); this.give = this.r() < 0.7; this.calls = 0; this.was = this.state === 'home' ? 'home' : null; this.to('caught'); say(this.sys, 'cloth', this.bot, 0.5, 0.8); }
  },
  /** It rocks and turns on the spot, held by the cords. Then it is free, or it calls for help until somebody pushes or lifts it, or a last tug tears it loose. */
  tug(a, p) {
    const pulled = Math.hypot(p.x - this.cx, p.z - this.cz); if (this.t < this.tries * 0.7) { const k = Math.floor(this.t / 0.7) & 1 ? 1 : -1, hold = pulled > 0.022 ? 0.15 : 1; this.drive(0.13 * k * hold, 0.75 * k * (this.t * 3 % 2 < 1 ? 1 : -1)); return false; }
    if (pulled > 0.075 || this.give || this.t > this.tries * 0.7 + 34) { this.give = false; this.mode = 'cross'; if (this.was === 'home') this.goHome(); else this.backOff(1.4, between(this.r, 1.7, 2.6)); say(this.sys, 'cloth', this.bot, 0.35, 1.1); return false; }
    this.drive(0, 0); if (this.t > this.tries * 0.7 + this.calls * 9) { this.calls++; this.error(); } return false;
  },

  // ---------------------------------------------------------------- the way home
  /** Shortest way over the places where it has been: two of them are connected when they are closer than 34 cm. Worked out once, not in every picture. */
  goHome() {
    this.homing = true; this.mark(); let reach = 0.34; { const c = this.crumbs, k = this.n - 1; let best = Infinity; for (let j = 0; j < k; j++) best = Math.min(best, Math.hypot(c[j * 2] - c[k * 2], c[j * 2 + 1] - c[k * 2 + 1])); if (best > reach && best < 3) reach = best + 0.05; }            // carried to another place: it goes straight to the nearest point it knows
    const n = this.n, C = this.crumbs, from = new Int16Array(n).fill(-1), queue = [n - 1]; this.path.length = 0; this.leg = 0; this.hits = 0; if (n > 1) { from[n - 1] = n - 1; for (let q = 0; q < queue.length && from[0] < 0; q++) { const i = queue[q]; for (let j = 0; j < n; j++) { if (from[j] >= 0) continue; const dx = C[i * 2] - C[j * 2], dz = C[i * 2 + 1] - C[j * 2 + 1]; if (dx * dx + dz * dz < (q === 0 ? reach * reach : 0.1156)) { from[j] = i; queue.push(j); } } } if (from[0] < 0) { this.to('lost'); this.drive(0, 0); this.error(); return; }
      for (let i = 0; ; i = from[i]) { this.path.unshift(i); if (i === n - 1) break; } } this.after = null; this.to('home'); say(this.sys, 'beep_done', this.bot, 0.22, 1.2);
  },
  follow(dt, a, p, bump) {
    const C = this.crumbs, H = this.home, gate = 0.55, gx = H.x + H.nx * (gate - 0.17), gz = H.z + H.nz * (gate - 0.17); if (bump) { if (this.hits > 9) { this.to('lost'); this.error(); return true; } this.backOff(0.5, between(this.r, 0.4, 0.9), 'home'); this.leg = Math.min(this.leg + 2, this.path.length); return false; }
    while (this.leg < this.path.length) { const i = this.path[this.leg], d = Math.hypot(C[i * 2] - p.x, C[i * 2 + 1] - p.z); if (d > 0.26 && !(Math.hypot(C[i * 2] - H.x, C[i * 2 + 1] - H.z) < gate)) break; this.leg++; }
    const last = this.leg >= this.path.length, i = last ? 0 : this.path[this.leg], x = last ? gx : C[i * 2], z = last ? gz : C[i * 2 + 1], d = Math.hypot(x - p.x, z - p.z); if (last && d < 0.05) { this.to('enter'); this.drive(0, 0); return false; }
    this.steer(a, x - p.x, z - p.z, last ? Math.min(0.2, 0.06 + d * 0.5) : RUN); return this.t > 170 ? (this.to('lost'), this.error(), true) : false;
  },
  steer(a, dx, dz, v) { const e = wrap(Math.atan2(dx, dz) - a); this.drive(Math.abs(e) > 0.9 ? 0 : v * Math.max(0.15, Math.cos(e)), clamp(e * 3.2, -1.7, 1.7)); },
  /** Turns its nose to the dock, creeps in, and the contacts click. When the dock is gone or something stands in front of it, it stays there and beeps. */
  enter(a, p) {
    const H = this.home, left = (p.x - H.x) * H.nx + (p.z - H.z) * H.nz, off = (p.x - H.x) * H.nz - (p.z - H.z) * H.nx, want = Math.atan2(-H.nx, -H.nz), e = wrap(want + clamp(off * 3, -0.35, 0.35) - a); if (this.t > 22) { this.to('lost'); this.error(); return true; }
    if (left > 0.012) { this.drive(Math.abs(e) > 0.12 ? 0 : clamp(left * 0.6, 0.045, 0.11), clamp(e * 3, -1, 1)); if (this.slow === 0 || this.t < 1.5) return false; if (left > 0.03) return false; }
    this.drive(0, 0); this.state = 'dock'; say(this.sys, 'relay', this.bot, 0.4, 1.2); say(this.sys, 'beep_ok', this.bot, 0.3, 0.9); return true;
  },

  // ---------------------------------------------------------------- its button
  interact(kind, ev) {
    const m = this.main; if (!m || kind !== 'use' || ev?.held) return false; say(this.sys, 'button_down', this.node, 0.5); const L = this.life; if (L.is('robot')) { if (m.state === 'home' || m.state === 'enter') L.stop('robot', 'user'); else m.goHome(); return true; }
    if (m.state === 'lost' && m.ready() && m.n > 1) { m.state = 'dock'; m.resume = true; if (!L.play('robot')) { m.resume = false; m.state = 'lost'; m.error(); } return true; } if (!L.play('robot')) m.error(); return true;
  },
  prompt(ev) { const m = this.main; if (!m || ev?.held) return null; const s = m.state; return !this.life.is('robot') ? (s === 'lost' ? 'Send robot home' : 'Start robot vacuum') : s === 'home' || s === 'enter' ? 'Stop robot vacuum' : 'Send robot home'; },
};
