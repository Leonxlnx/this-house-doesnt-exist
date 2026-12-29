// What lives in the garden besides the lawn mower. By day bumblebees work through the lavender and the salvia, a cabbage white wanders over the beds, a
// cicada winds itself up in a tree. In the last light swifts hunt over the roof, and when it is nearly dark the fireflies rise out of the grass. The tap
// at the back wall that nobody closes firmly drips past the coupling of the hose, until somebody turns it open and shut again.
// Plants, trees and lawns are places of the layout (blender/layout/ext_yard_parts/green.py); without the garden there is nothing to sit on, but nothing breaks.
import { B, HUM, THREE, Voice, between, clamp, ease, eye, farDb, fuse, hide, irregular, isDay, isNight, lifeOf, matte, minutes, outside, say, show, tone } from './life_common.js';

/** Soil of the lot (site_common.py lot()): -0.45 at the house front falling to -0.75 at the sidewalk, rising to -0.30 behind. */
const soil = (y) => { if (y < 0) return -0.45 - 0.30 * clamp((-y - 3) / 8); const t = clamp((y - 5) / 8); return -0.45 + 0.15 * t * t * (3 - 2 * t); };
/** Lavender and salvia: [x, y, height of the plant]. In groups as they were planted. */
const SPIKES = [[-0.02, -1.30, 0.46], [0.40, -1.46, 0.52], [0.80, -1.33, 0.41], [2.36, -1.36, 0.50], [4.12, -1.50, 0.48], [7.50, -3.70, 0.46], [7.94, -3.80, 0.53], [8.34, -3.68, 0.41], [9.68, -3.62, 0.50], [10.12, -3.66, 0.52], [11.48, -3.72, 0.44], [15.92, -3.64, 0.48], [15.55, 15.75, 0.55], [15.55, 16.45, 0.48], [15.5, 14.2, 0.46], [3.25, 13.6, 0.55], [2.1, 13.45, 0.48], [1.2, 13.2, 0.46]];
/** Hydrangeas and daisies, where the butterfly rests. */
const BLOOMS = [[3.82, -0.82, 1.06], [3.04, -1.24, 0.66], [7.75, -3.00, 1.08], [8.66, -3.26, 0.78], [13.05, -3.18, 1.24], [14.05, -2.98, 0.76], [14.36, -3.58, 0.50], [14.78, -3.66, 0.57], [16.3, 12.55, 1.0], [15.62, 13.35, 0.85], [0.5, 12.65, 0.95], [2.85, 12.65, 1.0], [0.2, 13.1, 0.52], [-4.25, 7.2, 1.0], [-3.4, 7.9, 0.88], [-4.4, 8.6, 1.05]];
const TREES = [[20.4, 21.6, 6.0], [8.3, 22.7, 5.5], [-3.2, 21.0, 6.0], [-1.9, -13.6, 4.0], [14.9, -13.6, 3.6]];           // as in life_outside.js
const BEES = 3, SWIFTS = 7, GLOW = 38;
/** Lawns with fireflies: x0, x1, y0, y1 and how many of them live there. Most fly over the damp grass at the back and by the hedge, few at the street. */
const LAWNS = [[-4.6, 27, 17.2, 25, 22], [-4.8, 4, 13.5, 24, 5], [-5, 15.5, -10.6, -4.6, 7], [23.4, 28.5, -8, 20, 4]];
const FLASH = 0.72, PERIOD = [5.4, 7.2], CANDELA = 0.022;    // Photinus: a flash of three quarters of a second while it climbs, one every six seconds, about a fortieth of a candle
const SPREAD = 8.5e-6;                                       // sr: the soft point below is worth 4 pixels of a picture 1080 high with 76 degrees
/** Half a swift as four triangles: metres ahead, to the side, share of the lift of the wing tip. Body 13 cm, from tip to tip 33. */
const BLADE = [0.065, 0, 0, -0.065, 0, 0, 0, 0.016, 0, 0.040, 0.010, 0, -0.012, 0.010, 0, 0.012, 0.080, 0.5, -0.012, 0.010, 0, -0.030, 0.082, 0.5, 0.012, 0.080, 0.5, 0.012, 0.080, 0.5, -0.030, 0.082, 0.5, -0.085, 0.165, 1], POINTS = BLADE.length * 2;
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0);

export default {
  name: 'life_meadow', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; const r = this.r, life = this.life; this.look = 0; this.bees = null; this.bed = -1; this.hum = new Voice(sys, 'transformer', null, 47); this.first = null; this.k = 0; this.lights = null; this.birds = null; this.white = null; this.song = null;
    life.act({ id: 'cicada', family: 'cicada', loud: 0, every: [45, 170], first: [8, 40], max: 40, when: () => !isNight(sys) && minutes(sys) > 9 * 60 + 40 && minutes(sys) < 20 * 60 + 55, start: () => { const i = Math.floor(r() * TREES.length), [x, y, z] = TREES[i]; this.len = between(r, 7, 15); this.beat = between(r, 5.2, 7.4); B(x + r() - 0.5, y + r() - 0.5, z - 1, _a); this.pitch = between(r, 0.96, 1.05); this.song = new Voice(sys, 'cicada', _a.clone(), farDb(isDay(sys) ? 37 : 33, 20)); },
      // it winds itself up, buzzes in pulses that grow faster, and runs down in pitch and strength
      update: (dt, t) => { if (!this.song) return true; const up = clamp(t / 3.2), down = clamp((this.len + 2.6 - t) / 2.6), p = 0.72 + 0.28 * Math.sin(t * this.beat * (4 + 3 * up)); this.song.set(Math.max(0.005, 0.5 * up * up * down * down * p), this.pitch * (0.93 + 0.07 * Math.min(up, down))); return t > this.len + 2.6; }, stop: () => { this.song?.stop?.(0.3); this.song = null; } });
    life.act({ id: 'butterfly', family: 'insect', loud: 0, every: [40, 140], first: [10, 45], max: 70, when: () => isDay(sys) && this.spot(BLOOMS, 13) >= 0, start: () => this.flutterBy(), update: (dt, t) => this.wander(dt, t), stop: () => { if (this.white) this.white.root.visible = false; } });
    life.act({ id: 'swifts', family: 'bird', loud: 0, every: [30, 100], first: [6, 25], max: 50, when: () => sys.timeOfDay === 'evening' && minutes(sys) < 21 * 60 + 12, start: () => this.gather(), update: (dt, t) => this.hunt(dt, t), stop: () => { if (this.birds) this.birds.mesh.visible = false; } });
    // the tap on the back wall
    this.hose = { tap: null, out: null, wait: 1, open: false, tight: false, at: new THREE.Vector3(), fall: 0 };
  },
  dispose() { for (const id of ['cicada', 'butterfly', 'swifts']) this.life.drop(id); this.hum.stop(0.1); for (const b of this.bees ?? []) hide(this.sys, b.root); this.bees = null; if (this.white) hide(this.sys, this.white.root); this.white = null; for (const o of [this.lights, this.birds?.mesh]) { o?.geometry.dispose(); o?.material.dispose(); o?.removeFromParent(); } this.lights = this.birds = null; },
  /** The plant of a list that is nearest to the person, -1 beyond `far` metres or with nobody in the garden. */
  spot(list, far) { if (!outside(this.sys)) return -1; const e = eye(this.sys); let best = -1, d = far * far; for (let i = 0; i < list.length; i++) { const x = list[i][0] - e.x, z = -list[i][1] - e.z, q = x * x + z * z; if (q < d) { d = q; best = i; } } return best; },
  update(dt) { this.work(dt); this.glow(dt); this.drip(dt); },

  // ---------------------------------------------------------------- bumblebees
  bee() {
    const ball = (rx, ry, rz, z, y = 0) => { const g = new THREE.SphereGeometry(1, 9, 7); g.scale(rx, ry, rz); g.translate(0, y, z); return g; }, root = new THREE.Group(), wings = new THREE.Group(), mesh = (g, m, to = root) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = false; to.add(o); return o; };           // 15 mm long, fur black with two yellow bands and a pale tail
    mesh(fuse([ball(0.0040, 0.0038, 0.0040, 0.0005), ball(0.0045, 0.0043, 0.0046, -0.0058, -0.0005), ball(0.0026, 0.0025, 0.0022, 0.0056, -0.0006)]), matte('plastic_black', 0x15130f, 0.9)); mesh(fuse([ball(0.0042, 0.0040, 0.0016, 0.0026), ball(0.0047, 0.0045, 0.0014, -0.0040, -0.0005)]), matte('fridge_mag_yellow', 0xd2a01c, 0.9)); mesh(ball(0.0030, 0.0029, 0.0018, -0.0094, -0.0006), matte('paper_white', 0xe8e2d2, 0.9));
    const w = []; for (const s of [-1, 1]) { const g = new THREE.CircleGeometry(0.0022, 8); g.scale(2.6, 1, 1); g.rotateX(-Math.PI / 2); g.translate(s * 0.0062, 0, 0); const u = g.clone(); u.index.array.reverse(); w.push(g, u); } mesh(fuse(w), matte('plastic_grey', 0x8b8f92, 0.4), wings); wings.position.set(0, 0.0036, 0.0012); root.add(wings); root.name = 'life_bee'; root.rotation.order = 'YXZ'; root.userData = { fx: true }; root.visible = false; show(this.sys, root);
    return { root, wings, p: new THREE.Vector3(), goal: new THREE.Vector3(), yaw: 0, sit: 0, plant: 0, phase: this.r() * 6 };
  },
  /** Three of them, each at its own spike of the group of plants near the person. They crawl on a flower for some seconds, back out, hang in the air, choose the next. */
  work(dt) {
    if ((this.look -= dt) <= 0) { this.look = 0.6; const s = isDay(this.sys) ? this.spot(SPIKES, 6.5) : -1; if (s !== this.bed) { const was = this.bed; this.bed = s; if (s >= 0) { this.bees ??= Array.from({ length: BEES }, () => this.bee()); if (was < 0) for (const b of this.bees) { b.root.visible = true; this.next(b); b.p.copy(b.goal); b.p.y += 0.5; b.sit = 0; } } else { for (const b of this.bees ?? []) b.root.visible = false; this.hum.stop(0.5); this.hum.at = null; } } }
    if (this.bed < 0 || !this.bees) return; const e = eye(this.sys), time = this.sys.time; let near = null, d = 1e9;
    for (let i = 0; i < this.bees.length; i++) {
      const b = this.bees[i]; if (b.sit > 0) { b.sit -= dt; b.yaw += Math.sin(time * 1.3 + b.phase) * 0.5 * dt; b.p.y = b.goal.y + 0.004 * Math.sin(time * 0.9 + b.phase); if (b.sit <= 0) this.next(b); }
      else { _a.subVectors(b.goal, b.p); const l = _a.length(), s = Math.min(0.75, 0.12 + l * 1.6); if (l < 0.006) { b.sit = irregular(this.r, 3.5, 1.2, 9); b.p.copy(b.goal); } else { b.p.addScaledVector(_a, Math.min(1, (s * dt) / l)); const h = Math.min(1, l * 4); b.p.x += Math.sin(time * 6.1 + b.phase) * 0.10 * h * dt; b.p.y += Math.sin(time * 4.3 + b.phase * 2) * 0.16 * h * dt; const want = Math.atan2(_a.x, _a.z), turn = Math.atan2(Math.sin(want - b.yaw), Math.cos(want - b.yaw)); b.yaw += turn * Math.min(1, dt * 7); } const q = b.p.distanceToSquared(e); if (q < d) { d = q; near = b; } }
      b.root.position.copy(b.p); b.root.rotation.set(b.sit > 0 ? -0.5 : 0.12, b.yaw, 0); b.wings.rotation.z = b.sit > 0 ? 0 : 0.7 * Math.sin(time * 210 + b.phase); b.wings.scale.x = b.sit > 0 ? 0.55 : 1;
    }
    if (near) { if (!this.hum.at) this.hum.at = new THREE.Vector3(); this.hum.at.copy(near.p); this.hum.set(0.5, (148 + 10 * Math.sin(time * 2.1)) / HUM); } else if (this.hum.gain > 0) this.hum.set(0);
  },
  /** One of the five plants around the bed the person looks at, a spike on its upper side. */
  next(b) {
    const r = this.r, [x0, y0] = SPIKES[this.bed]; let n = 0, pick = this.bed; for (let i = 0; i < SPIKES.length; i++) if (Math.abs(SPIKES[i][0] - x0) + Math.abs(SPIKES[i][1] - y0) < 2.6 && i !== b.plant) { n++; if (r() < 1 / n) pick = i; }
    b.plant = pick; const [x, y, h] = SPIKES[pick], a = r() * 6.28, w = h * (0.08 + 0.28 * r()); B(x + Math.cos(a) * w, y + Math.sin(a) * w, soil(y) + 0.03 + h * (0.98 - 0.35 * (w / h)), b.goal);           // the bush is a dome: its outer spikes stand lower
  },

  // ---------------------------------------------------------------- the white butterfly
  flutterBy() {
    if (!this.white) {
      const root = new THREE.Group(), wing = (s) => { const g = new THREE.Shape([[0, 0.006], [0.010, 0.017], [0.023, 0.019], [0.022, 0.008], [0.014, 0.001], [0.018, -0.009], [0.010, -0.016], [0, -0.008]].map(([x, z]) => new THREE.Vector2(x * s, z))), t = new THREE.ShapeGeometry(g), u = t.clone(); u.index.array.reverse(); const o = new THREE.Mesh(fuse([t, u]), matte('paper_white', 0xf1efe2, 0.85)); o.geometry.rotateX(Math.PI / 2); o.castShadow = o.receiveShadow = false; const hinge = new THREE.Object3D(); hinge.add(o); root.add(hinge); return hinge; };           // a cabbage white: 46 mm from tip to tip
      const body = new THREE.CylinderGeometry(0.0011, 0.0007, 0.017, 6); body.rotateX(Math.PI / 2); const m = new THREE.Mesh(body, matte('plastic_black', 0x1c1a17, 0.8)); m.castShadow = m.receiveShadow = false; root.add(m); root.name = 'life_butterfly'; root.userData = { fx: true }; this.white = { root, l: wing(-1), r: wing(1), p: new THREE.Vector3(), v: new THREE.Vector3(), goal: new THREE.Vector3(), rest: 0, at: 0, yaw: 0 }; show(this.sys, root);
    }
    const w = this.white, i = this.spot(BLOOMS, 13); if (i < 0) return false; w.at = i; this.over(w, i); w.p.copy(w.goal); w.p.x += this.r() < 0.5 ? -7 : 7; w.p.y += 1.2; w.rest = 0; w.root.visible = true; this.stops = 2 + Math.floor(this.r() * 4); return true;
  },
  over(w, i) { const [x, y, h] = BLOOMS[i], r = this.r; B(x + (r() - 0.5) * 0.4 * h, y + (r() - 0.5) * 0.4 * h, soil(y) + 0.03 + h * 0.93, w.goal); },
  /** Up and down with every beat, sideways when one expects it least. On a flower it folds its wings and opens them slowly. */
  wander(dt, t) {
    const w = this.white, r = this.r, time = this.sys.time; let open;
    if (w.rest > 0) { w.rest -= dt; open = 1.25 - 0.9 * Math.max(0, Math.sin(time * 1.1)) ** 2; if (w.rest <= 0 && --this.stops > 0) { let n = 0; const [x, y] = BLOOMS[w.at]; let pick = w.at; for (let i = 0; i < BLOOMS.length; i++) if (i !== w.at && Math.abs(BLOOMS[i][0] - x) + Math.abs(BLOOMS[i][1] - y) < 7) { n++; if (r() < 1 / n) pick = i; } w.at = pick; this.over(w, pick); } else if (w.rest <= 0) { w.goal.y += 3.5; w.goal.x += r() < 0.5 ? -14 : 14; } }
    else {
      _a.subVectors(w.goal, w.p); const l = _a.length(); if (this.stops <= 0 && (l < 1 || !outside(this.sys))) return true; if (this.stops > 0 && l < 0.02) { w.p.copy(w.goal); w.rest = irregular(r, 4, 1.8, 10); open = 1; }
      else { const s = Math.min(1.25, 0.25 + l), h = Math.min(1, l * 1.6); w.p.addScaledVector(_a, Math.min(1, (s * dt) / l)); w.p.y += (0.9 * Math.sin(time * 14) + 0.55 * Math.sin(time * 3.7)) * h * dt; w.p.x += 0.7 * Math.sin(time * 2.9 + 1) * h * dt; w.p.z += 0.7 * Math.sin(time * 2.3) * h * dt; const want = Math.atan2(_a.x, _a.z) + 0.6 * Math.sin(time * 1.9) * h; w.yaw += Math.atan2(Math.sin(want - w.yaw), Math.cos(want - w.yaw)) * Math.min(1, dt * 5); open = 0.25 + 0.95 * Math.sin(time * 14 * 4.5) ** 2; }
    }
    w.root.position.copy(w.p); w.root.rotation.set(0, w.yaw, 0); w.r.rotation.z = open; w.l.rotation.z = -open; return false;
  },

  // ---------------------------------------------------------------- swifts
  /** Seven black sickles, 25 to 45 m up, that turn over the roof one behind the other and are gone again. One mesh, its points are written anew. */
  gather() {
    if (!this.birds) { const g = new THREE.BufferGeometry(), P = new Float32Array(SWIFTS * POINTS); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4); const m = new THREE.MeshBasicMaterial({ name: 'life_swifts', color: 0x000000, side: THREE.DoubleSide }), mesh = new THREE.Mesh(g, m); mesh.name = 'life_swifts'; mesh.userData = { fx: true }; mesh.castShadow = mesh.receiveShadow = false; mesh.frustumCulled = false; this.node.add(mesh); this.birds = { mesh, P, a: new Float32Array(SWIFTS), h: new Float32Array(SWIFTS), w: new Float32Array(SWIFTS), voice: new THREE.Vector3() }; }
    const s = this.birds, r = this.r, u = this.sys.fx?.unit?.value ?? 0.0004; s.mesh.material.color.setScalar(9 * u); this.from = r() * 6.28; this.len = between(r, 18, 34); this.turn = r() < 0.5 ? 1 : -1; this.cx = between(r, 2, 14); this.cz = -between(r, 2, 16); this.call = between(r, 1, 4); for (let i = 0; i < SWIFTS; i++) { s.a[i] = -0.16 * i - 0.22 * r(); s.h[i] = 24 + 5 * i * r() + 6 * r(); s.w[i] = r() * 9; } s.mesh.visible = true; return true;                       // 9 cd/m2: a dark bird against a sky of some hundred
  },
  hunt(dt, t) {
    const s = this.birds, P = s.P, k = t / this.len; if (k >= 1) return true; for (let i = 0; i < SWIFTS; i++) {
      // a wide bow over the house that comes in from far away and leaves again; 13 m/s
      const R = 24 + 7 * Math.sin(t * 0.31 + i) + 260 * (2 * Math.abs(k - 0.5)) ** 6, a = this.from + this.turn * (t * 0.46 + s.a[i]), x = this.cx + Math.cos(a) * R, z = this.cz + Math.sin(a) * R, y = s.h[i] + 3.5 * Math.sin(t * 0.7 + i * 1.7), hx = -Math.sin(a) * this.turn, hz = Math.cos(a) * this.turn, bank = 0.55 * this.turn, sx = hz, sz = -hx;           // h = ahead, s = its left side
      const beat = Math.sin(t * 2.1 + s.w[i]) > 0.1 ? 0.55 * Math.sin(t * 58 + i * 2) : 0.10; let j = i * POINTS; for (let side = -1; side < 2; side += 2) { const tip = side * bank * 0.16 + beat * 0.10; for (let q = 0; q < BLADE.length; q += 3) { const f = BLADE[q], c = BLADE[q + 1] * side; P[j++] = x + hx * f + sx * c; P[j++] = y + tip * BLADE[q + 2]; P[j++] = z + hz * f + sz * c; } }
    }
    s.mesh.geometry.attributes.position.needsUpdate = true; if ((this.call -= dt) <= 0) { this.call = irregular(this.r, 3.2, 1.2, 9); const i = Math.floor(this.r() * SWIFTS) * POINTS; s.voice.set(P[i], P[i + 1], P[i + 2]); this.chatter(s.voice); } return false;
  },
  chatter(at) { const n = 5 + Math.floor(this.r() * 8), f = between(this.r, 4700, 6100); for (let i = 0; i < n; i++) tone(this.sys, { at, freq: f * (0.94 + 0.12 * this.r()), db: farDb(26, 34), gain: 0.5, attack: 0.004, hold: 0.012, decay: 0.02, glide: -f * 0.12, delay: i * 0.052 + 0.01 * this.r() }); },

  // ---------------------------------------------------------------- fireflies
  /** From half past eight, when the sun has left the grass, until deep in the night. Dark is dark: only those that flash right now are drawn, as a soft point whose light is that of a real one at its distance. */
  glow(dt) {
    const m = minutes(this.sys), want = isDay(this.sys) ? 0 : isNight(this.sys) ? 0.55 : clamp((m - 20 * 60 - 25) / 24); this.k = ease(this.k, want, dt, 6); const on = this.k > 0.03; if (this.lights) this.lights.visible = on; if (!on) return; if (!this.lights) this.rise();
    const { P, C, F } = this, r = this.r, e = eye(this.sys), unit = this.sys.fx?.unit?.value ?? 0.0004, many = Math.ceil(GLOW * this.k); let any = false;
    for (let i = 0; i < GLOW; i++) {
      const j = i * 3, q = i * 6; F[q] += dt; if (F[q] > F[q + 1]) { F[q] = 0; F[q + 1] = between(r, PERIOD[0], PERIOD[1]); if (i < many) this.move(i); }
      const t = F[q]; if (t > FLASH || i >= many) { if (C[j + 1] !== 0) { C[j] = C[j + 1] = C[j + 2] = 0; any = true; } continue; }
      // the J: it sinks a little, then climbs while the lamp burns
      const x = t / FLASH; P[j] += F[q + 2] * dt; P[j + 1] += (x < 0.25 ? -0.12 : 0.62) * dt; P[j + 2] += F[q + 3] * dt; const dx = P[j] - e.x, dy = P[j + 1] - e.y, dz = P[j + 2] - e.z, d2 = Math.max(0.5, dx * dx + dy * dy + dz * dz), g = Math.min(1, x * 5) * Math.min(1, (1 - x) * 2.2), L = ((CANDELA * g) / (d2 * SPREAD)) * unit; C[j] = 0.66 * L; C[j + 1] = 1.2 * L; C[j + 2] = 0.05 * L; any = true;
    }
    if (any) { const a = this.lights.geometry.attributes; a.position.needsUpdate = true; a.color.needsUpdate = true; }
  },
  rise() {
    const g = new THREE.BufferGeometry(), r = this.r; this.P = new Float32Array(GLOW * 3); this.C = new Float32Array(GLOW * 3); this.F = new Float32Array(GLOW * 6); this.area = new Uint8Array(GLOW); let i = 0; for (let a = 0; a < LAWNS.length; a++) for (let n = 0; n < LAWNS[a][4]; n++) this.area[i++] = a; for (let k = GLOW - 1; k > 0; k--) { const s = Math.floor(r() * (k + 1)), t = this.area[k]; this.area[k] = this.area[s]; this.area[s] = t; } for (let k = 0; k < GLOW; k++) { this.move(k, true); this.F[k * 6 + 1] = between(r, PERIOD[0], PERIOD[1]); this.F[k * 6] = FLASH + r() * 5; }
    g.setAttribute('position', new THREE.BufferAttribute(this.P, 3)); g.setAttribute('color', new THREE.BufferAttribute(this.C, 3)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(12, 0, -8), 60);
    const m = new THREE.PointsMaterial({ name: 'life_fireflies', size: 6, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }); m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', '#include <opaque_fragment>\n{ float e = length( gl_PointCoord - 0.5 ) * 2.0; gl_FragColor.rgb *= exp( - 7.0 * e * e ); if ( e > 1.0 ) discard; }'); };
    this.lights = new THREE.Points(g, m); this.lights.name = 'life_fireflies'; this.lights.userData = { fx: true }; this.lights.frustumCulled = false; this.node.add(this.lights); this.lights.updateMatrixWorld(true);
  },
  /** Between two flashes it flies on in the dark, a metre or two, and stays over its lawn, between the tips of the grass and the chest of a man. */
  move(i, first = false) {
    const [x0, x1, y0, y1] = LAWNS[this.area[i]], r = this.r, P = this.P, j = i * 3, q = i * 6; if (first) { P[j] = between(r, x0, x1); P[j + 2] = -between(r, y0, y1); } else { P[j] = Math.min(x1, Math.max(x0, P[j] + (r() - 0.5) * 3.4)); P[j + 2] = Math.min(-y0, Math.max(-y1, P[j + 2] + (r() - 0.5) * 3.4)); }
    P[j + 1] = soil(-P[j + 2]) + 0.25 + 1.25 * r() * r(); this.F[q + 2] = (r() - 0.5) * 0.7; this.F[q + 3] = (r() - 0.5) * 0.7;
  },

  // ---------------------------------------------------------------- the tap on the back wall
  /** One drop in two or three seconds. Opened and shut again by hand it is tight. */
  drip(dt) {
    const h = this.hose; if (h.fall > 0 && (h.fall -= dt) <= 0) { say(this.sys, 'drip', h.at, 0.3 + 0.1 * this.r(), 0.8 + 0.2 * this.r()); try { this.sys.fx?.splash?.({ at: h.at, normal: UP, speed: 0.9, strength: 0.2, count: 3, liquid: 'water', spread: 0.8 }); } catch { /* only a picture */ } } if (h.tight || (h.wait -= dt) > 0) return; h.wait = between(this.r, 1.9, 3.3) * (this.r() < 0.1 ? 1.8 : 1);
    if (!h.out?.parent) { const f = this.sys.find?.('hose_bib_back_outlet'), t = this.sys.find?.('hose_bib_back'); h.out = f?.node ?? f ?? null; h.tap = t?.node ?? t ?? null; if (!h.out) { h.wait = 6; return; } } const open = this.sys.joints?.of?.(h.tap)?.open01 ?? 0; if (open > 0.012) { h.open = true; return; } if (h.open) { h.tight = true; return; }
    h.out.getWorldPosition(_b); const e = eye(this.sys); if (e.distanceToSquared(_b) > 144) return; let deep = 0.5; _b.y -= 0.10; try { const hit = this.sys.physics?.raycast?.(_b, DOWN, 1.4); if (hit) deep = hit.distance; } catch { /* guess */ } h.at.set(_b.x, _b.y - deep, _b.z); h.fall = Math.sqrt((2 * deep) / 9.81);
  },
};
