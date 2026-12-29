// Round the house: gusts that run through the trees and through everything that hangs outside, one bird that sings from one tree and flies on, a
// mourning dove in the cool hours, the barred owl at night, a mower three gardens on, the children on the Hendersons' trampoline, a plane that crosses the sky (at night with its
// lights), a freight train far off in the dark. The steady bed of birds, leaves and crickets is in audio/engine/ambience.js, this is what stands out of it.
import { B, THREE, Voice, between, clamp, ease, farDb, irregular, isDay, isNight, lifeOf, minutes, say, tone } from './life_common.js';

/** Big trees near the house, Blender metres, middle of the crown (ext_yard_parts/green.py, ext_street_parts/green.py): oak, maple, maple west, dogwood, crepe myrtle, two street maples. */
const TREES = [[20.4, 21.6, 6.0], [8.3, 22.7, 5.5], [-3.2, 21.0, 6.0], [-3.7, 9.7, 3.0], [15.95, 14.9, 3.2], [-1.9, -13.6, 4.0], [14.9, -13.6, 3.6]];
const WIND = { morning: 0.9, afternoon: 1.7, evening: 1.0, night: 0.6 };   // m/s at the height of a person: a light west wind that falls asleep with the sun
/** Where a dove sits: east end of the ridge (spec/HOUSE.md: y 5.9, z 11.2), ridge of the garage (z 4.15), top of the maple. */
const PERCH = [[12.6, 5.9, 11.3], [19.5, 4.8, 4.25], [8.3, 22.7, 8.5]];
const HENDERSON = [39.5, 17.5, 0.6];                         // the trampoline: next door to the east, behind their house
const _p = new THREE.Vector3(), _q = new THREE.Vector3();

export default {
  name: 'life_outside', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; const r = this.r, life = this.life, spot = (a) => { const n = new THREE.Object3D(); B(...a, n.position); node.add(n); return n; };
    this.was = minutes(sys); this.trees = TREES.map((t) => spot(t)); this.air = WIND[sys.timeOfDay] ?? 1.7; this.gust = 0; this.goal = 0; this.leaves = [new Voice(sys, 'leaves', this.trees[0]), new Voice(sys, 'leaves', this.trees[1])]; this.voices = [...this.leaves];
    const loop = (name, at, db) => { const v = new Voice(sys, name, at, db); this.voices.push(v); return v; };

    // ---------------------------------------------------------------- wind
    life.act({ id: 'gust', family: 'wind', loud: 0, every: [35, 120], first: [12, 40], max: 40, when: () => this.air > 0.5, start: () => { this.len = between(r, 7, 19); this.top = between(r, 0.7, 1.9) * (isDay(sys) ? 1 : 0.7); const i = Math.floor(r() * this.trees.length); this.leaves[0].stop(); this.leaves[1].stop(); this.leaves[0].at = this.trees[i]; this.leaves[1].at = this.trees[(i + 1 + Math.floor(r() * (this.trees.length - 1))) % this.trees.length]; },
      update: (dt, t) => { const x = t / this.len; this.goal = x < 1 ? this.top * Math.sin(Math.PI * Math.min(1, x * 1.25)) ** 2 * (0.8 + 0.2 * Math.sin(t * 2.3)) : 0; return x > 1.15; }, stop: () => { this.goal = 0; } });

    // ---------------------------------------------------------------- birds
    this.bird = spot([0, 0, 5]); this.song = loop('birds', this.bird, 62); this.perch = -1;
    life.act({ id: 'bird', family: 'bird', loud: 0, every: [45, 160], first: [8, 30], max: 50, when: () => !isNight(sys) && minutes(sys) < 21 * 60 + 5, start: () => { this.len = 0; this.turns = 1 + Math.floor(r() * 3); this.sing = 0; this.rest = 0; this.pitch = between(r, 0.94, 1.22); this.fly(); },
      update: (dt) => {                                       // it sings a phrase, listens, sings again, then sits in another tree
        if (this.sing > 0) { this.sing -= dt; this.song.set(this.sing > 0.4 ? 0.5 : 0.5 * Math.max(0, this.sing / 0.4), this.pitch); if (this.sing <= 0) { this.song.set(0); this.rest = irregular(r, 3, 1.4, 9); } return false; }
        if ((this.rest -= dt) > 0) return false; if (--this.turns < 0) return true; if (r() < 0.4) this.fly(); this.sing = between(r, 1.6, 4.5); return false; }, stop: () => this.song.stop(0.3) });
    life.act({ id: 'owl', family: 'bird', loud: 0, every: [240, 600], first: [40, 150], max: 30, when: () => isNight(sys), start: () => { this.owl = r() < 0.5 ? spotOf([-13, 28.5, 7]) : spotOf([27, 27, 7]); this.calls = 1 + Math.floor(r() * 2); this.rest = 0; }, update: (dt) => { if ((this.rest -= dt) > 0) return false; if (this.calls-- <= 0) return true; this.hoot(); this.rest = between(r, 7, 12); return false; } });
    life.act({ id: 'dove', family: 'bird', loud: 0, every: [110, 330], first: [14, 70], max: 70, when: () => { const m = minutes(sys); return !isNight(sys) && (m < 10 * 60 + 30 || m > 19 * 60) && m < 20 * 60 + 55; }, start: () => { this.coo = spotOf(PERCH[Math.floor(r() * PERCH.length)]); this.calls = 2 + Math.floor(r() * 4); this.rest = 0; this.voice = between(r, 0.95, 1.06); }, update: (dt) => { if ((this.rest -= dt) > 0) return false; if (this.calls-- <= 0) return true; this.mourn(); this.rest = irregular(r, 11, 7, 19); return false; } });
    const spotOf = (a) => B(...a, new THREE.Vector3());

    // ---------------------------------------------------------------- people far away
    this.lawn = spot([-31, 17, 0]); this.blades = loop('mower', this.lawn, farDb(43, 40));
    life.act({ id: 'mower', family: 'garden', loud: 0, every: [260, 620], first: [60, 220], max: 260, when: () => isDay(sys) && minutes(sys) >= 9 * 60 && minutes(sys) < 19 * 60, start: () => { this.len = between(r, 70, 190); this.row = 0; this.x = 0; this.way = 1; this.mow = 0; },
      update: (dt, t) => {                                    // rows of 18 m at a walk; at the end it turns, the grass is gone for a moment and the engine runs free
        const turn = this.x > 18; if (turn) { this.x += dt * 5; if (this.x > 32) { this.x = 0; this.way = -this.way; this.row = (this.row + 1) % 16; } } else this.x += dt * 1.15; this.mow = ease(this.mow, t > this.len ? 0 : 1, dt, t > this.len ? 0.7 : 1.6);
        this.lawn.position.x = -40 + (this.way > 0 ? Math.min(this.x, 18) : 18 - Math.min(this.x, 18)); this.lawn.position.z = -(14 + this.row * 0.5); this.lawn.updateWorldMatrix(true, false); this.blades.set(0.5 * this.mow, (turn ? 1.07 : 0.97 + 0.02 * Math.sin(t * 0.9)) * (0.6 + 0.4 * this.mow)); return t > this.len && this.mow < 0.02; }, stop: () => this.blades.stop(0.8) });
    this.play = B(...HENDERSON); this.kids = null;
    life.act({ id: 'children', family: 'people', loud: 0, every: [90, 260], first: [20, 80], max: 60, when: () => !isNight(sys) && minutes(sys) > 9 * 60 + 20 && minutes(sys) < 20 * 60 + 45, start: () => { this.jumps = 9 + Math.floor(r() * 22); this.beat = between(r, 0.82, 1.02); this.rest = 0; this.call = between(r, 2, 6); if (sys.audio?.known?.('children')) this.kids = new Voice(sys, 'children', this.play, farDb(44, 32)); },
      update: (dt) => {                                       // two of them on the springs, never in step for long
        this.kids?.set(0.5); if ((this.call -= dt) <= 0) { this.call = irregular(r, 6, 2.5, 16); this.shout(); } if ((this.rest -= dt) > 0) return false; this.rest = this.beat * (0.93 + 0.14 * r()) * (r() < 0.12 ? 0.5 : 1); const L = farDb(33 + 5 * r(), 32); say(sys, 'bed_creak', this.play, 0.5, 1.45 + 0.1 * r(), L); if (r() < 0.6) say(sys, 'cushion', this.play, 0.5, 0.7, L - 3); return --this.jumps <= 0; }, stop: () => { this.kids?.stop(1.2); this.kids = null; } });

    // ---------------------------------------------------------------- sky and distance
    this.jet = spot([0, 0, 60]); this.roar = null; this.lights = null;
    life.act({ id: 'plane', family: 'sky', loud: 0, every: [240, 640], first: [50, 260], max: 130, when: () => true, start: () => { this.from = r() * Math.PI * 2; this.side = between(r, -0.7, 0.7); this.len = between(r, 62, 95); try { this.roar = sys.audio?.noise?.({ at: this.jet, color: 'brown', gain: 0.01, db: farDb(isDay(sys) ? 44 : 40, 60), cut: 420 }) ?? null; } catch { this.roar = null; } if (!isDay(sys)) this.lamps(true); },
      update: (dt, t) => this.cross(t), stop: () => { this.roar?.stop?.(2); this.roar = null; this.lamps(false); } });
    this.rail = B(-70, 95, 2); this.wheels = null;
    life.act({ id: 'train', family: 'sky', loud: 0, every: [500, 1100], first: [90, 320], max: 120, when: () => isNight(sys), start: () => { this.len = between(r, 60, 95); this.horn = between(r, 8, 16); this.blast = 0; try { this.wheels = sys.audio?.noise?.({ at: this.rail, color: 'brown', gain: 0.01, db: farDb(34, 110), cut: 260 }) ?? null; } catch { this.wheels = null; } },
      update: (dt, t) => { if (this.wheels) this.wheels.gain = 0.5 * Math.sin(Math.PI * clamp(t / this.len)) ** 1.5 * (0.88 + 0.12 * Math.sin(t * 5.1)); this.blow(t); return t > this.len; }, stop: () => { this.wheels?.stop?.(2); this.wheels = null; } });
  },
  dispose() { for (const id of ['gust', 'bird', 'owl', 'dove', 'mower', 'children', 'plane', 'train']) this.life.drop(id); for (const v of this.voices) v.stop(); this.lights?.geometry.dispose(); this.lights?.material.dispose(); this.lights?.removeFromParent(); if (this.sys.fx?.wind) this.sys.fx.wind.speed = 1.6; },

  /** The wind of the effects module is the wind of the house: grass, flames, curtains of rain, loose leaves. */
  update(dt) {
    const m = minutes(this.sys); if (m !== this.was) { if (m === 9 * 60 && this.was === m - 1) this.life.play('mower'); this.was = m; }          // Mr. Lindqvist mows at nine sharp (cook/FAMILY.md part 2)
    const base = WIND[this.sys.timeOfDay] ?? 1.7; this.air = ease(this.air, base, dt, 12); this.gust = ease(this.gust, this.goal, dt, this.goal > this.gust ? 1.1 : 2.6); if (this.goal === 0 && this.gust < 0.01) this.gust = 0; const w = this.sys.fx?.wind; if (w) w.speed = this.air * (1 + this.gust);
    this.leaves[0].set(this.gust > 0 ? 0.42 * this.gust : 0, 0.95 + 0.08 * this.gust); this.leaves[1].set(this.gust > 0.15 ? 0.3 * (this.gust - 0.15) : 0, 0.88);
  },
  fly() { let i = Math.floor(this.r() * this.trees.length); if (i === this.perch) i = (i + 1) % this.trees.length; this.perch = i; this.song.stop(0.1); this.bird.position.copy(this.trees[i].position); this.bird.position.y += between(this.r, -0.5, 2); this.bird.updateWorldMatrix(true, false); },
  /** "Who cooks for you": eight notes, the last one falls. */
  hoot() { const T = [0, 0.42, 0.72, 1.12, 2.0, 2.42, 2.72, 3.1], L = [0.16, 0.1, 0.2, 0.34, 0.16, 0.1, 0.2, 0.62], k = between(this.r, 0.96, 1.05); for (let i = 0; i < 8; i++) tone(this.sys, { at: this.owl, freq: (i === 7 ? 390 : i % 4 === 1 ? 345 : 372) * k, partials: [1, 0.12, 0.05], db: farDb(i % 4 === 1 ? 27 : 31, 34), gain: 0.5, attack: 0.05, hold: L[i], decay: 0.12, glide: i === 7 ? -110 : -8, delay: T[i] }); },
  /** One low coo that jumps up and falls back, then three long ones, slower and softer to the end: four seconds, a hollow whistle with hardly any overtones. */
  mourn() { const k = this.voice, N = [[0, 395, 0.22, 60, 0], [0.42, 455, 0.34, 120, 3], [0.94, 560, 0.24, -130, 2], [1.62, 455, 0.46, -14, 1], [2.36, 450, 0.46, -16, 0], [3.14, 445, 0.52, -24, -2]]; for (const [t, f, hold, glide, up] of N) tone(this.sys, { at: this.coo, freq: f * k, partials: [1, 0.05, 0.03], db: farDb(28 + up, 24), gain: 0.5, attack: 0.07, hold: hold * between(this.r, 0.92, 1.1), decay: 0.14, glide: glide * k, cut: 1400, delay: t }); },
  /** A child calls two syllables, three gardens on: a voice through leaves, nothing one could understand. */
  shout() { if (this.kids) return; const f = between(this.r, 430, 620), P = [1, 0.7, 0.45, 0.22, 0.12], L = farDb(29 + 5 * this.r(), 32); tone(this.sys, { at: this.play, freq: f, partials: P, db: L, gain: 0.5, attack: 0.05, hold: between(this.r, 0.1, 0.22), decay: 0.08, glide: f * 0.16, cut: 1300 }); tone(this.sys, { at: this.play, freq: f * 1.22, partials: P, db: L, gain: 0.5, attack: 0.04, hold: between(this.r, 0.18, 0.5), decay: 0.14, glide: -f * 0.24, cut: 1300, delay: 0.27 }); },

  /** Straight over the town at 2500 m. The sound comes from where the plane was seven seconds ago, and it is deeper after it has passed. */
  cross(t) {
    const place = (time, out, far) => { const s = (time / this.len - 0.5) * 2, a = this.from, h = 1, u = s * 2.4, q = this.side; out.set(Math.cos(a) * u - Math.sin(a) * q, h, Math.sin(a) * u + Math.cos(a) * q).setLength(far); return Math.hypot(u, h, q); };
    const d = place(Math.max(0, t - 7), this.jet.position, 60), g = clamp(t / 9) * clamp((this.len + 7 - t) / 12); this.jet.updateWorldMatrix(true, false); if (this.roar) { this.roar.gain = 0.5 * g * (1 / d) ** 1.3; this.roar.rate = 1.04 - 0.09 * clamp((t - 7) / this.len); }
    const L = this.lights; if (L?.visible) { const e = this.sys.camera?.position; place(t, _p, 700); if (e) _p.add(_q.set(e.x, 0, e.z)); L.position.copy(_p); L.rotation.y = -this.from; L.updateMatrixWorld(true); const c = L.geometry.attributes.color, u = this.sys.fx?.unit?.value ?? 0.0004, f = t % 1.15, flash = f < 0.05 || (f > 0.13 && f < 0.18) ? 1 : 0; c.setXYZ(0, 260 * u * flash, 260 * u * flash, 270 * u * flash); c.setXYZ(1, 34 * u, 1.5 * u, 1 * u); c.setXYZ(2, 1 * u, 26 * u, 8 * u); c.needsUpdate = true; }
    return t > this.len + 7;
  },
  /** Three points of light: strobe, red on the left wing, green on the right one. 700 m away on the same line of sight, 8 m apart: a span of 30 m at 2600 m. */
  lamps(on) {
    if (!on) { if (this.lights) this.lights.visible = false; return; }
    if (!this.lights) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0, 0, -4, 0, 0, 4], 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(9), 3)); const m = new THREE.PointsMaterial({ size: 2.4, sizeAttenuation: false, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }); m.name = 'life_plane'; this.lights = new THREE.Points(g, m); this.lights.frustumCulled = false; this.lights.userData = { fx: true }; this.lights.name = 'life_plane'; this.node.add(this.lights); }
    this.lights.visible = true;
  },
  /** Long, long, short, long before the crossing: five horns that are never quite in tune. */
  blow(t) {
    const AT = [0, 3.1, 6.0, 7.3], LONG = [2.3, 2.2, 0.8, 3.6]; if (this.blast >= 4 || t < this.horn + AT[this.blast]) return; const i = this.blast++; for (const f of [311, 370, 415, 494]) tone(this.sys, { at: this.rail, freq: f * (0.996 + 0.008 * this.r()), partials: [1, 0.6, 0.5, 0.3, 0.2, 0.1], db: farDb(24, 110), gain: 0.5, attack: 0.18, hold: LONG[i], decay: 0.5, cut: 900 });
  },
};
