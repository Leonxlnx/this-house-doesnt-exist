// The garden: the sprinkler that starts at six (and the second line at half past eight), the insects round the porch lantern in the dark, the
// wasp that has found the glasses on the patio table.
import { B, HUM, THREE, Voice, all, between, clamp, ease, isDay, isNight, lifeOf, minutes, outside, say, things } from './life_common.js';

/** Programme of the box in the garage: minutes since midnight, which line, how long (seconds, in life 20 minutes). */
const WATER = [[18 * 60, 'front', 170], [20 * 60 + 31, 'back', 170]];
/** Where water rises when no sprinkler is loaded: heads sunk into the lawn, Blender metres. The lawns fall from -0.41 at the house to -0.73 at the sidewalk, -0.30 behind it. */
const HEADS = { front: [[-2.6, -6.4, -0.578, 3.4], [11.6, -7.2, -0.605, 3.6]], back: [[2.6, 19.4, -0.27, 4.2], [12.4, 20.2, -0.27, 4.2]] };
const LANTERN = [5.80, -1.25, 2.40], GROUP = 'ext_house_main';          // the porch lantern (blender/shell/porch.py): glass 29 cm wide, from 2.22 to 2.65 m
const N = 26, MOTHS = 3;                                     // midges and three moths
const _p = new THREE.Vector3();

export default {
  name: 'life_garden', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.done = new Set(); this.sprays = []; this.jobs = []; const life = this.life, r = this.r;
    life.act({ id: 'sprinkler', family: 'garden', loud: 1, every: [2, 4], first: [2, 4], solo: true, max: 260, when: () => this.due() !== null, start: () => this.water(this.due()), update: (dt, t) => this.watering(dt, t), stop: () => this.dry() });
    // midges: position, speed and a mood each, in flat arrays; nothing is made while they fly
    this.at = B(...LANTERN); this.group = null; this.near = 0; this.k = 0; this.P = new Float32Array(N * 3); this.V = new Float32Array(N * 3); this.C = new Float32Array(N * 3); this.swarm = null; this.taps = 0;
    this.wasp = null; life.act({ id: 'wasp', family: 'insect', loud: 0, every: [60, 170], first: [15, 60], max: 24, when: () => !isNight(sys) && outside(sys) && this.glass() !== null, start: () => { this.glass().node.getWorldPosition(_p); this.sip = new THREE.Vector3(_p.x, _p.y + 0.10, _p.z); this.len = between(r, 5, 14); this.wasp = new Voice(sys, 'transformer', this.sip, 42); this.rest = 0; this.hum = 0; }, update: (dt, t) => this.buzz(dt, t), stop: () => { this.wasp?.stop?.(0.2); this.wasp = null; } });
  },
  dispose() { for (const id of ['sprinkler', 'wasp']) this.life.drop(id); this.swarm?.geometry.dispose(); this.swarm?.material.dispose(); this.swarm?.removeFromParent(); this.swarm = null; },

  // ---------------------------------------------------------------- sprinkler
  /** The line whose time has come: from its minute on, for a quarter of an hour, once. */
  due() { const m = minutes(this.sys); for (let i = 0; i < WATER.length; i++) if (m >= WATER[i][0] && m < WATER[i][0] + 15 && !this.done.has(WATER[i][1])) return WATER[i]; return null; },
  /** The sprinkler of the yard if there is one (behaviour `sprinkler`: set(true), start() or level), else water out of the lawn. */
  water(job) {
    if (!job) return false; const [, line, seconds] = job; this.done.add(line); this.len = seconds; this.line = line; say(this.sys, 'relay', B(17.0, 7.9, 1.4, new THREE.Vector3()), 0.4); const own = all(this.sys, 'sprinkler').filter((s) => (s.node.getWorldPosition(_p), (_p.z > -5) === (line === 'front')));
    this.jobs = own.filter((s) => (typeof s.set === 'function' ? (s.set(true), true) : typeof s.start === 'function' ? (s.start(), true) : 'level' in s ? ((s.level = 1), true) : false)); this.sprays = [];
    if (!this.jobs.length) for (const [x, y, z, reach] of HEADS[line]) { const n = new THREE.Object3D(); B(x, y, z + 0.09, n.position); this.node.add(n); n.updateMatrixWorld(true); const s = this.sys.fx?.sprinkler?.({ at: n, kind: line === 'front' ? 'spin' : 'swing', reach, level: 0 }); this.sprays.push({ n, s, wait: 0.7 * this.sprays.length + 0.5 }); }           // the valve opens, the far head gets its water later
    return this.jobs.length + this.sprays.length > 0;
  },
  watering(dt, t) { for (let i = 0; i < this.sprays.length; i++) { const s = this.sprays[i]; if (s.wait > 0 && (s.wait -= dt) <= 0 && s.s) { s.s.level = 0.9; say(this.sys, 'fizz', s.n, 0.3); } } return t > this.len; },
  dry() { for (const s of this.jobs) { try { if (typeof s.set === 'function') s.set(false); else if (typeof s.stop === 'function') s.stop(); else s.level = 0; } catch { /* it was switched off by hand */ } } for (const s of this.sprays) { if (s.s) s.s.level = 0; const after = () => { s.s?.dispose?.(); s.n.removeFromParent(); }; if (this.sys.interact?.after) this.sys.interact.after(4, after); else after(); } this.jobs = []; this.sprays = []; },

  // ---------------------------------------------------------------- insects
  /** A glass on the patio table, but only one that still stands there. */
  glass() { const l = things(this.sys, 'glasses', (e) => /glass|lemonade/i.test(`${e.hs?.name ?? ''} ${e.asset ?? ''}`) && !!e.hs?.prop); for (let i = 0; i < l.length; i++) { const e = l[i]; if (!e.node.parent) continue; e.node.getWorldPosition(_p); if (_p.z < -11.9 && _p.z > -16.8 && _p.x > 4 && _p.x < 16) return e; } return null; },
  buzz(dt, t) { if (!this.wasp) return t > 1; if ((this.rest -= dt) <= 0) { this.rest = between(this.r, 0.3, 2.2); this.hum = this.r() < 0.35 ? 0.02 : 0.5; } this.wasp.set(this.hum * (0.8 + 0.2 * Math.sin(t * 9)), (232 + 16 * Math.sin(t * 3.1) + 9 * Math.sin(t * 7.7)) / HUM); this.sip.x += Math.sin(t * 2.3) * 0.12 * dt; this.sip.z += Math.cos(t * 1.7) * 0.12 * dt; return t > this.len; },

  /** They come when it gets dark and the lantern is on, one after the other, circle, hit the glass, and scatter when the light goes out. */
  update(dt) {
    if ((this.near -= dt) <= 0) { this.near = 0.5; const e = this.sys.camera?.position; this.close = !!e && e.distanceToSquared(this.at) < 14 * 14; this.group ??= this.sys.lights?.group?.(GROUP) ?? null; } const lit = this.group ? this.group.level : 0;
    this.k = ease(this.k, !isDay(this.sys) && lit > 0.05 ? (isNight(this.sys) ? 1 : 0.45) : 0, dt, lit > 0.05 ? 22 : 3); const show = this.close && this.k > 0.02; if (this.swarm) this.swarm.visible = show; if (!show) return; if (!this.swarm) this.hatch(); this.fly(Math.min(dt, 0.05), lit * lit);
  },
  hatch() {
    const g = new THREE.BufferGeometry(), r = this.r; this.noise = Float32Array.from({ length: 1024 }, () => r() - 0.5);              // chance for the wings, drawn once: 78 numbers a picture would be garbage
    for (let i = 0; i < N; i++) { const a = r() * 6.28, d = 0.35 + 0.5 * r(); this.P[i * 3] = Math.cos(a) * d; this.P[i * 3 + 1] = (r() - 0.5) * 0.7; this.P[i * 3 + 2] = Math.sin(a) * d; } g.setAttribute('position', new THREE.BufferAttribute(this.P, 3)); g.setAttribute('color', new THREE.BufferAttribute(this.C, 3)); const s = new Float32Array(N); for (let i = 0; i < N; i++) s[i] = i < MOTHS ? 0.019 + 0.005 * r() : 0.0028 + 0.0022 * r(); g.setAttribute('aSize', new THREE.BufferAttribute(s, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2.5);
    const m = new THREE.PointsMaterial({ name: 'life_insects', size: 1, sizeAttenuation: true, vertexColors: true, transparent: true, depthWrite: false }); m.onBeforeCompile = (sh) => { sh.vertexShader = `attribute float aSize;\n${sh.vertexShader.replace('gl_PointSize = size;', 'gl_PointSize = aSize;')}`; sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', '#include <opaque_fragment>\n{ float e = length( gl_PointCoord - 0.5 ); if ( e > 0.5 ) discard; gl_FragColor.a *= 0.75; }'); };
    this.swarm = new THREE.Points(g, m); this.swarm.name = 'life_insects'; this.swarm.userData = { fx: true }; this.swarm.position.copy(this.at); this.node.add(this.swarm); this.swarm.updateMatrixWorld(true);
  },
  /** Drawn to the light and never able to fly straight: a pull to the lantern, a turn round it, jerks. Colour = light of the lantern on a pale wing at that distance. */
  fly(dt, light) {
    const { P, V, C, r, noise } = this, unit = this.sys.fx?.unit?.value ?? 0.0004, here = Math.ceil(N * this.k); let q = Math.floor(r() * 1024) & 1023; if ((this.taps -= dt) < -1) this.taps = -1;
    for (let i = 0; i < N; i++) {
      const j = i * 3, big = i < MOTHS, x = P[j], y = P[j + 1], z = P[j + 2], d = Math.sqrt(x * x + y * y + z * z) || 1e-3, want = i < here ? (big ? 0.24 : 0.30 + 0.25 * ((i * 7) % 10) / 10) : 1.9, pull = Math.max(-6, Math.min(6, (d - want) * (big ? 7 : 10))), turn = (i & 1 ? 1 : -1) * (big ? 1.6 : 2.4), jerk = big ? 26 : 34;
      V[j] += (-x / d * pull - z / d * turn + noise[(q = (q + 1) & 1023)] * jerk) * dt; V[j + 1] += (-y / d * pull * 1.3 + noise[(q = (q + 1) & 1023)] * jerk * 0.8) * dt; V[j + 2] += (-z / d * pull + x / d * turn + noise[(q = (q + 1) & 1023)] * jerk) * dt; const f = Math.exp(-dt * (big ? 1.8 : 2.6)); V[j] *= f; V[j + 1] *= f; V[j + 2] *= f;
      P[j] = Math.max(-2.2, Math.min(2.2, x + V[j] * dt)); P[j + 1] = Math.max(-1.3, Math.min(0.42, y + V[j + 1] * dt)); P[j + 2] = Math.max(-2.2, Math.min(2.2, z + V[j + 2] * dt));                        // 0.42: the ceiling of the porch
      // the glass of the lantern: they bounce, a moth is heard
      if (Math.abs(P[j]) < 0.155 && Math.abs(P[j + 2]) < 0.155 && P[j + 1] > -0.19 && P[j + 1] < 0.26) { const side = Math.abs(P[j]) > Math.abs(P[j + 2]) ? 0 : 2; P[j + side] = Math.sign(P[j + side] || 1) * 0.156; V[j + side] *= -0.6; if (big && this.taps <= 0) { this.taps = 0.35 + 1.5 * r(); _p.set(this.at.x + P[j], this.at.y + P[j + 1], this.at.z + P[j + 2]); say(this.sys, 'button_up', _p, 0.10 + 0.1 * r(), 2.1); } }
      const L = (0.5 * 120 * light * unit) / (Math.PI * Math.max(0.03, d * d)), wing = big ? 0.6 + 0.4 * Math.abs(Math.sin(this.sys.time * 95 + i)) : 0.9; C[j] = L * wing; C[j + 1] = L * wing * 0.80; C[j + 2] = L * wing * 0.52;                                  // 1500 lm = 120 cd; 2700 K
    }
    const a = this.swarm.geometry.attributes; a.position.needsUpdate = true; a.color.needsUpdate = true;
  },
};
