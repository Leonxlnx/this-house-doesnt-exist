// Ashby Falls beyond the hedge: the church that strikes the half hours, the ice cream van two streets on with its music box, a dog that answers
// another one, a ball on a driveway, doors and garages of the neighbours, and in the dark what is left of the fireworks of the Fourth: a flower of
// sparks behind the roofs, and the bang two seconds later. All of it is only heard, except the sparks. Everything stands at a place, so it comes
// through the window that is open and from the side where it is.
import { B, THREE, Voice, bark, between, clamp, farDb, irregular, isDay, isNight, lifeOf, minutes, say, tone } from './life_common.js';

const CHURCH = [-78, 62, 9], STROKE = 2.35;                  // to the north west; seconds between two strokes
/** A bell of 700 kg, prime 330 Hz: [times the prime, level under the loudest, seconds of its ring]. */
const BELL = [[0.5, -6, 3.2], [1, 0, 2.2], [1.2, -5, 1.6], [2, -3, 0.9]];
/** Pop Goes the Weasel (England, 1850s, public domain): [note, eighths], six eighths to the bar. */
const TUNE = [[60, 2], [60, 1], [62, 2], [62, 1], [64, 1], [67, 1], [64, 1], [60, 2], [55, 1], [60, 2], [60, 1], [62, 2], [62, 1], [64, 3], [60, 2], [55, 1], [60, 2], [60, 1], [62, 2], [62, 1], [64, 1], [67, 1], [64, 1], [60, 3], [69, 3], [62, 2], [65, 1], [64, 3], [60, 3]];
const EIGHTH = 0.172, VAN = 4.2;                             // seconds; m/s: it crawls, so that everybody can run after it
const DOGS = [[3, -56, 0.1, 1.05], [62, 24, 0.4, 0.62], [31, -55, 0.1, 0.8]];           // the Parks' retriever behind 415, a terrier behind the Hendersons, one behind 419: x, y, z, size
const HOOP = [22, -33.6, 0.4];                               // the driveway of 419 across the street (homes_lots.json)
const DRIVES = [[46.2, -4, 0.2], [-20, -7, 0.2], [-3, -35.8, 0.2], [22, -34.5, 0.2], [-26, -36.2, 0.2]];           // the driveways of 422, 414, 415, 419 and 409
const SHELL = 300, SPARKS = 64;                              // metres to the place where a firework is drawn, half of the 600 it has in truth, with half of its size
const SINE = [1], CHIME = [1, 0.06, 0.32, 0.03, 0.12, 0, 0.05], DELAY = 1.75;           // seconds of sound over 600 m
const HUES = [[1.5, 0.85, 0.28], [1.6, 0.30, 0.18], [0.45, 1.35, 0.42], [0.45, 0.75, 1.9], [1.3, 1.2, 1.0]];          // gold, red, green, blue, silver
const _p = new THREE.Vector3();

export default {
  name: 'life_town', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; const r = this.r, life = this.life; this.look = 0; this.struck = -1; this.strokes = 0; this.wait = 0; this.bell = B(...CHURCH);
    this.van = new THREE.Object3D(); node.add(this.van); this.motor = new Voice(sys, 'car_engine', this.van, farDb(24, 60)); this.ring = B(...HOOP); this.door = new Voice(sys, 'roll_door', new THREE.Vector3(), farDb(30, 34)); this.shot = null; this.sky = new THREE.Vector3(); this.rocket = 0;
    // a window that breaks is heard three gardens on: then, more often than not, a dog has something to say about it
    const u = sys.events?.on?.('pane', (e) => { if (e?.state !== 'broken' || e.silent) return; let o = e.node; while (o && !/^(win_|sky_|garage|door_(front|patio|back|garage))/i.test(o.userData?.id ?? o.name ?? '')) o = o.parent; if (o && r() < 0.6 && life.play('barks')) this.pause = between(r, 0.6, 2.2); }); this.off = typeof u === 'function' ? u : null;
    life.act({ id: 'icecream', family: 'town', loud: 0, every: [1500, 2800], first: [150, 600], max: 130, when: () => isDay(sys) && !sys.town?.group?.visible && minutes(sys) > 11 * 60 && minutes(sys) < 19 * 60 + 30, start: () => { this.x = -95; this.way = 1; if (r() < 0.5) { this.x = 105; this.way = -1; } this.i = 0; this.beat = 0; this.halt = between(r, -30, 40); this.stand = 0; this.rounds = 0; }, update: (dt, t) => this.crawl(dt), stop: () => this.motor.stop(1.5) });
    life.act({ id: 'barks', family: 'dog', loud: 0, every: [120, 420], first: [20, 100], max: 45, when: () => true, start: () => { this.a = Math.floor(r() * DOGS.length); this.b = r() < 0.4 ? (this.a + 1) % DOGS.length : this.a; this.n = 4 + Math.floor(r() * 10); this.pause = 0; }, update: (dt) => {
      if ((this.pause -= dt) > 0) return false; if (this.n-- <= 0) return true; const [x, y, z, size] = DOGS[r() < 0.6 ? this.a : this.b], far = Math.hypot(x - 8, y + 2); bark(sys, r, B(x, y, z, _p), farDb(isNight(sys) ? 31 : 35, far), size); this.pause = r() < 0.55 ? between(r, 0.28, 0.42) : irregular(r, 1.6, 0.7, 6); return false; } });
    life.act({ id: 'hoop', family: 'people', loud: 0, every: [260, 700], first: [60, 260], max: 100, when: () => !isNight(sys) && minutes(sys) > 9 * 60 && minutes(sys) < 20 * 60 + 55, start: () => { this.shots = 3 + Math.floor(r() * 8); this.phase = 'dribble'; this.left = 3 + Math.floor(r() * 6); this.pause = 0; }, update: (dt) => this.play(dt) });
    life.act({ id: 'neighbour', family: 'town', loud: 0, every: [140, 460], first: [30, 160], max: 24, when: () => !isNight(sys) || minutes(sys) < 23 * 60 + 40, start: () => { const [x, y, z] = DRIVES[Math.floor(r() * DRIVES.length)]; B(x, y, z, this.door.at); this.what = Math.floor(r() * (isNight(sys) ? 3 : 4)); this.step = 0; this.next = 0; }, update: (dt, t) => this.street(t), stop: () => this.door.stop(0.3) });
    life.act({ id: 'firework', family: 'sky', loud: 0, every: [200, 620], first: [30, 160], max: 40, when: () => !isDay(sys) && minutes(sys) > 21 * 60 + 15 && minutes(sys) < 23 * 60 + 50, start: () => { this.shots = 1 + Math.floor(r() * 4); this.pause = 0; this.t0 = -1; const a = between(r, 0.6, 2.4) * (r() < 0.5 ? 1 : -1); this.dir = [Math.sin(a), -Math.cos(a)]; }, update: (dt) => this.fire(dt), stop: () => { if (this.shot) this.shot.visible = false; } });
    life.act({ id: 'siren', family: 'sky', loud: 0, every: [1500, 3200], first: [260, 1100], max: 60, when: () => !isDay(sys), start: () => { this.len = between(r, 24, 42); this.pause = 0; this.up = true; this.from = r() < 0.5 ? -1 : 1; }, update: (dt, t) => {
      if ((this.pause -= dt) > 0) return false; if (t > this.len) return true; const k = Math.sin(Math.PI * clamp(t / this.len)), L = 1.7; this.pause = L; B(this.from * (150 - (300 * t) / this.len), 120, 2, _p); tone(sys, { at: _p, freq: this.up ? 610 : 1180, partials: [1, 0.3, 0.4, 0.1, 0.1], db: farDb(14 + 11 * k, 150), gain: 0.5, attack: 0.12, hold: L - 0.1, decay: 0.14, glide: this.up ? 570 : -570, cut: 1200 }); this.up = !this.up; return false; } });
  },
  dispose() { for (const id of ['icecream', 'barks', 'hoop', 'neighbour', 'firework', 'siren']) this.life.drop(id); this.off?.(); this.motor.stop(); this.door.stop(); this.shot?.geometry.dispose(); this.shot?.material.dispose(); this.shot?.removeFromParent(); this.shot = null; },

  // ---------------------------------------------------------------- the church
  /** One stroke at half past, the hours at the full hour, silent from ten at night till seven. By the clock of the house, so it agrees with the one on the wall. */
  update(dt) {
    if (this.strokes > 0 && (this.wait -= dt) <= 0) { this.strokes--; this.wait = STROKE; for (let i = 0; i < BELL.length; i++) tone(this.sys, { at: this.bell, freq: 330 * BELL[i][0], partials: SINE, db: farDb(isDay(this.sys) ? 34 : 31, 95) + BELL[i][1], gain: 0.5, attack: 0.004, hold: 0.03, decay: BELL[i][2], cut: 1500 }); }
    if ((this.look -= dt) > 0) return; this.look = 0.5; const m = Math.floor(minutes(this.sys)) % 1440; if (m === this.struck) return; const was = this.struck; this.struck = m; if (was < 0 || (m - was + 1440) % 1440 > 1) return;           // somebody changed the time of day: nothing to strike
    if (m % 30 === 0 && m >= 420 && m <= 22 * 60) { this.strokes = m % 60 ? 1 : ((m / 60 + 11) % 12) + 1; this.wait = 0; }
  },

  // ---------------------------------------------------------------- the ice cream van
  /** Two streets to the north. It stops once for the children there: the music goes off, the engine runs, then it goes on. */
  crawl(dt) {
    if (this.sys.town?.group?.visible) return true;                   // it is only heard: whoever stands on that street would look for it
    const at = this.van.position, waits = this.stand < 14 && (this.x - this.halt) * this.way > 0; if (waits) this.stand += dt; else this.x += this.way * VAN * dt; B(this.x, 74, 2.2, at); this.van.updateWorldMatrix(true, false); const end = clamp((100 - Math.abs(this.x - 5)) / 25, 0.05, 1); this.motor.set(0.4 * end, waits ? 0.6 : 0.85);
    if (!waits && (this.beat -= dt) <= 0) { const [n, l] = TUNE[this.i]; this.i++; this.beat += l * EIGHTH; if (this.beat < 0) this.beat = 0; tone(this.sys, { at, freq: 440 * 2 ** ((n + 24 - 69) / 12), partials: CHIME, db: farDb(23 + 9 * end, 74), gain: 0.5, attack: 0.003, hold: 0.02, decay: 0.42, cut: 2600 }); if (this.i >= TUNE.length) { this.i = 0; this.beat = 1.1; } }
    return (this.x - 5) * this.way > 105;
  },

  // ---------------------------------------------------------------- the ball
  /** Dribbling, a throw, silence, the board or the ring, and the ball that jumps away. */
  play(dt) {
    if ((this.pause -= dt) > 0) return false; const r = this.r, at = this.ring, L = farDb(37, 34); switch (this.phase) {
      case 'dribble': say(this.sys, 'ball_bounce', at, 0.5, 0.94 + 0.08 * r(), L - 2 - 4 * r()); this.pause = between(r, 0.42, 0.62); if (--this.left <= 0) { this.phase = 'throw'; this.pause = between(r, 0.9, 1.5); } return false;
      case 'throw': { const x = r(); if (x < 0.35) say(this.sys, 'garage_hit', at, 0.5, 1.7, L - 6); if (x > 0.2 && x < 0.75) for (let i = 0; i < 3; i++) tone(this.sys, { at, freq: 410 * (1 + 0.72 * i), db: L - 8 - 4 * i, gain: 0.5, attack: 0.002, hold: 0.01, decay: 0.28 }); this.phase = 'fall'; this.left = 4; this.pause = 0.62; return false; }
      case 'fall': say(this.sys, 'ball_bounce', at, 0.5, 0.9, L - 3 * (4 - this.left)); this.pause = 0.62 * 0.78 ** (5 - this.left); if (--this.left <= 0) { if (--this.shots <= 0) return true; this.phase = 'dribble'; this.left = 2 + Math.floor(r() * 7); this.pause = irregular(r, 2.5, 1.2, 8); } return false;
      default: return true;
    }
  },

  // ---------------------------------------------------------------- doors of others
  /** 0 somebody comes home: two doors, the lock. 1 the garage door. 2 a screen door that falls shut by its spring. 3 a trash bin on its wheels. */
  street(t) {
    const at = this.door.at, s = this.sys, L = farDb(34, 36); if (t < this.next) return false; switch (this.what) {
      case 0: if (this.step === 3) { say(s, 'car_lock', at, 0.5, 1, L - 9); return true; } say(s, 'car_door_close', at, 0.5, 0.9 + 0.15 * this.r(), L); this.next = t + (this.step === 1 && this.r() < 0.6 ? 0.9 : irregular(this.r, 2, 0.5, 5)); this.step++; if (this.step === 2 && this.r() < 0.4) this.step = 3; return false;
      case 1: { const len = 11; this.door.set(t < len ? 0.5 : 0, 0.8 + 0.04 * Math.sin(t * 3)); if (t < len) return false; say(s, 'garage_hit', at, 0.5, 0.75, L - 5); return true; }
      case 2: if (this.step === 0) { say(s, 'spring_stop', at, 0.5, 1.2, L - 9); this.step = 1; this.next = t + between(this.r, 1.1, 1.9); return false; } if (this.step < 4) { say(s, 'gate_latch', at, 0.5, 0.7 + 0.06 * this.step, L - 3 - 6 * (this.step - 1)); this.next = t + 0.24 - 0.05 * this.step; this.step++; return false; } return true;           // it claps, claps again, and once more
      default: { const len = 9; this.door.set(t < len ? 0.35 : 0, 0.42 + 0.03 * Math.sin(t * 5)); if (t < len) return false; say(s, 'garage_hit', at, 0.3, 1.3, L - 12); return true; }
    }
  },

  // ---------------------------------------------------------------- fireworks
  /** Light at once, the bang after 600 m of air. One mesh of points for all of them. */
  fire(dt) {
    if (this.t0 >= 0) {
      const was = this.t0; this.t0 += dt; if (was < DELAY && this.t0 >= DELAY) { const L = farDb(isNight(this.sys) ? 41 : 38, 120); B(this.dir[0] * 120, this.dir[1] * 120, 40, _p); say(this.sys, 'garage_hit', _p, 0.5, 0.32, L); this.sys.events?.emit?.('bang', { at: _p.clone() }); tone(this.sys, { at: _p, freq: 74, db: L, gain: 0.5, attack: 0.004, hold: 0.03, decay: 0.5, glide: -34 }); if (this.kind === 2) for (let i = 0; i < 9; i++) tone(this.sys, { at: _p, freq: 900 + 1500 * this.r(), type: 'square', db: L - 16, gain: 0.5, attack: 0.001, hold: 0.002, decay: 0.02, delay: 0.25 + 0.9 * this.r(), cut: 2500 }); }
      this.burst(this.t0); if (this.t0 < DELAY + 1.6) return false; this.t0 = -1; if (--this.shots <= 0) return true; this.pause = irregular(this.r, 2.5, 0.4, 9); return false;
    }
    if ((this.pause -= dt) > 0) return false; this.light(); this.t0 = 0; return false;
  },
  light() {
    const r = this.r, e = this.sys.camera?.position; if (!this.shot) { const g = new THREE.BufferGeometry(); this.S = new Float32Array(SPARKS * 3); this.D = new Float32Array(SPARKS * 3); this.K = new Float32Array(SPARKS * 3); g.setAttribute('position', new THREE.BufferAttribute(this.S, 3)); g.setAttribute('color', new THREE.BufferAttribute(this.K, 3)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4); const m = new THREE.PointsMaterial({ name: 'life_firework', size: 2.6, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }); this.shot = new THREE.Points(g, m); this.shot.name = 'life_firework'; this.shot.userData = { fx: true }; this.shot.frustumCulled = false; this.node.add(this.shot); }
    this.kind = Math.floor(r() * 3); this.size = between(r, 13, 24); this.hue = HUES[Math.floor(r() * HUES.length)]; for (let i = 0; i < SPARKS; i++) { const u = 2 * r() - 1, a = r() * 6.283, s = Math.sqrt(1 - u * u), k = this.kind === 1 ? 0.45 + 0.6 * r() : 0.88 + 0.2 * r(); this.D[i * 3] = s * Math.cos(a) * k; this.D[i * 3 + 1] = u * k; this.D[i * 3 + 2] = s * Math.sin(a) * k; }
    const h = between(r, 62, 95); this.sky.set((e?.x ?? 0) + this.dir[0] * SHELL + 30 * (r() - 0.5), h, (e?.z ?? 0) - this.dir[1] * SHELL + 30 * (r() - 0.5)); this.shot.position.copy(this.sky); this.shot.updateMatrixWorld(true); this.shot.visible = true;
  },
  /** Drag stops the sparks within half a second, then they sink and go out one by one. */
  burst(t) {
    if (!this.shot?.visible) return; if (t > 2.3) { this.shot.visible = false; return; } const u = this.sys.fx?.unit?.value ?? 0.0004, R = this.size * (1 - Math.exp(-3.4 * t)), drop = 2.4 * Math.max(0, t - 0.35) ** 2, [cr, cg, cb] = this.hue, flash = 1 + 7 * Math.exp(-t * 16);
    for (let i = 0; i < SPARKS; i++) { const j = i * 3, life = 1.1 + 0.9 * ((i * 37) % 64) / 64, k = clamp((life - t) / 0.7), tw = this.kind === 1 ? 0.55 + 0.45 * Math.sin(t * 40 + i * 2.4) : 1, L = 620 * u * k * k * tw * flash; this.S[j] = this.D[j] * R; this.S[j + 1] = this.D[j + 1] * R - drop; this.S[j + 2] = this.D[j + 2] * R; this.K[j] = L * cr; this.K[j + 1] = L * cg; this.K[j + 2] = L * cb; }
    const a = this.shot.geometry.attributes; a.position.needsUpdate = true; a.color.needsUpdate = true;
  },
};
