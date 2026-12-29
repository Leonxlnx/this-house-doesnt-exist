// Record player (blender/assets/study/record_player.py) with the amplifier and the loudspeakers of the room (ids amplifier, speaker_left, speaker_right).
// The arm can be put on the record by hand anywhere, the place in the music is where the stylus stands. A click on the arm or on the record starts and stops everything.
// The knob runs the motor at 33 or 45, the small lever lifts and lowers the arm. A sleeve in the hand (hs.record = n) puts its record on the platter; the sleeve of the
// record that lies there takes it off again. Pieces come from study_music.js, one per record.
import { PIECES } from './study_music.js';

const RAD = Math.PI / 180, TAU = Math.PI * 2;
const D = Math.hypot(0.2, 0.0789), L = 0.23, PHI = Math.acos(0.0789 / D);       // spindle to pivot, effective length, their angle while the arm rests
const LEAD_IN = 30.3, RUN_OUT = 53.4, EDGE = 28;                                // degrees of the arm: first groove, last groove, from here on it is above the record
const TILT = 2.05 * RAD;                                                        // from level down to the groove
const RISE = 0.0141, UP = 3.05 * RAD, AWAY = 9;                                  // the arm on its way to the record: how much higher, how far its head tips up, over how many degrees from the rest
const W33 = (100 / 3 / 60) * TAU, W45 = 0.75 * TAU;                             // rad/s
const SWING = 26, LEAD_TIME = 1.4, TAIL = 2.2;                                  // degrees per second by itself; seconds of empty groove before and after the music
const FLIGHT = 0.95;
const radius = (deg) => Math.sqrt(Math.max(0, D * D + L * L - 2 * D * L * Math.cos(PHI - deg * RAD)));
const angle = (r) => (PHI - Math.acos((D * D + L * L - r * r) / (2 * D * L))) / RAD;
const R0 = radius(LEAD_IN), R1 = radius(RUN_OUT);
const ease = (x) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
const show = (n) => { if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } };
const nameOf = (m) => { const x = Array.isArray(m.material) ? m.material[0] : m.material; return x?.userData?.hs?.name ?? x?.name ?? ''; };

export default {
  name: 'record_player',
  setup(node, hs, sys) {
    const T = sys.THREE; this.node = node; this.sys = sys; this.parts = {}; this.off = []; this.bound = false; this.seek = 0; this.w = 0; this.a = 0; this.low = 0; this.high = 0; this.goal = null; this.moving = false; this.auto = false; this.quiet = false; this.held = false;
    this.playing = false; this.t = 0; this.i = 0; this.notes = []; this.pool = []; this.swap = null; this.hiss = [null, null]; this.tick = 0;
    node.traverse((n) => { const p = n === node ? null : sys.hs(n)?.part; if (p) this.parts[p] = n; });
    const { disc, platter, arm } = this.parts; this.X = new T.Vector3(1, 0, 0); this.Y = new T.Vector3(0, 1, 0); this.q = new T.Quaternion(); this.q2 = new T.Quaternion(); this.q3 = new T.Quaternion(); this.qp = new T.Quaternion(); this.v = new T.Vector3();
    this.path = [0, 1, 2, 3].map(() => new T.Vector3()); if (platter) this.pq = platter.quaternion.clone(); if (arm) this.aq = arm.quaternion.clone(); if (disc) { this.dp = disc.position.clone(); this.dq = disc.quaternion.clone(); }
    const h = disc ? sys.hs(disc) : null; this.first = h?.n ?? 0; this.n = disc && h.shown !== false ? this.first : null; if (disc) disc.visible = this.n !== null;
    this.off.push(sys.events.on('room:unload', () => { if (this.amp && !this.amp.node.parent) this.amp = null; }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.silence(); this.pipe?.removeFromParent(); this.pipe?.geometry.dispose(); this.label?.geometry?.dispose?.(); },

  bind() {
    const { sys, parts } = this, J = (n) => (n ? sys.joints.of(n) : null); if (!J(parts.tonearm)) return; this.bound = true;
    this.arm = J(parts.tonearm); this.knob = J(parts.knob); this.cue = J(parts.cue); this.cover = J(parts.cover);
  },
  /** Amplifier and loudspeakers stand in the same room, but may load later. */
  wire(dt) {
    if (this.amp || (this.seek -= dt) > 0) return; this.seek = 1; const { sys } = this, a = sys.find?.('amplifier'); this.left = sys.find?.('speaker_left') ?? this.node; this.right = sys.find?.('speaker_right') ?? this.node; if (!a) return;
    const amp = { node: a, volume: null, bass: null, treble: null, power: null, lamp: null }; a.traverse((n) => { const p = n === a ? null : sys.hs(n)?.part; if (p === 'lamp') amp.lamp = n; else if (p && p in amp) amp[p] = sys.joints.of(n); });
    if (!amp.power) return; this.amp = amp; const f = () => { if (amp.lamp) amp.lamp.visible = amp.power.open01 > 0.5; }; this.off.push(amp.power.on('open', f), amp.power.on('close', f)); f();
  },
  /** How loud, 0..1. The volume knob is felt as steps of the same size, like a real one. */
  get volume() { const a = this.amp; if (!a) return 0.5; return a.power.open01 > 0.5 ? a.volume?.open01 ?? 0.5 : 0; },
  get rate() { const k = this.knob ? this.knob.value : 0; return k > 67 ? W45 : k > 22 ? W33 : 0; },
  get above() { return this.n !== null && !this.swap && this.arm.value >= EDGE; },

  // ---------------------------------------------------------------- the machine
  start() {
    if (this.n === null || this.swap || !this.arm) return; if (!this.rate && this.knob) this.knob.target(45); if (this.amp && this.amp.power.open01 < 0.5) this.amp.power.target(this.amp.power.max);
    this.cue?.target(this.cue.min); this.goal = LEAD_IN; this.moving = false; this.auto = true; this.quiet = false;
  },
  stop() { if (!this.arm) return; this.cue?.target(this.cue.min); this.goal = 0; this.moving = false; this.auto = false; this.quiet = true; },
  /** Music keeps its time also when the person is in another room. */
  get always() { return this.playing === true; },
  get running() { return this.playing || this.auto || (this.low > 0 && this.above); },
  /** The hand opened: above the record the arm goes down, anywhere else it goes back to its rest. */
  letGo() {
    if (this.goal !== null) return;                                                // it was a click, the arm is on its way
    const v = this.arm.value; if (this.n === null || this.swap || v < EDGE) { this.cue?.target(this.cue.min); if (v > 0.5) { this.goal = 0; this.moving = false; } return; }
    if (v < LEAD_IN) this.arm.target(LEAD_IN, { speed: 12 }); else if (v > RUN_OUT) this.arm.target(RUN_OUT, { speed: 12 }); this.cue?.target(this.cue.max); if (this.amp && this.rate && this.amp.power.open01 < 0.5) this.amp.power.target(this.amp.power.max);
  },
  moveArm(dt) {
    const { arm } = this, hand = !!arm.hand; if (hand) { this.held = true; this.goal = null; this.auto = false; } else if (this.held) { this.held = false; this.letGo(); }
    if (this.goal !== null && !hand) {
      if (!this.moving && this.low === 0) { this.moving = true; arm.target(this.goal, { speed: SWING }); }
      else if (this.moving && Math.abs(arm.value - this.goal) < 0.35) {
        if (this.goal === 0) { this.goal = null; if (this.quiet) { this.quiet = false; this.knob?.target(0); } } else if (this.w > 0.94 * this.rate && this.rate) { this.goal = null; this.auto = false; if (this.cue) this.cue.target(this.cue.max); }
      } else if (this.moving && !arm.motor && 'motor' in arm) this.moving = false;
    }
    const down = !hand && this.goal === null && this.above && (this.cue ? this.cue.open01 > 0.5 : true), was = this.low; this.low = down ? Math.min(1, this.low + dt / 0.65) : Math.max(0, this.low - dt / 0.28);
    if (this.low === 1 && was < 1) this.touch(); else if (was === 1 && this.low < 1) this.silence();
    const node = this.parts.arm; if (node && (this.raise(arm.value) || this.low !== was || this.low === 1)) { const warp = this.low === 1 ? 0.0011 * Math.sin(this.a) + 0.0004 * Math.sin(2 * this.a + 1) : 0; node.quaternion.copy(this.aq).multiply(this.q.setFromAxisAngle(this.X, TILT * ease(this.low) - UP * this.high + warp)); show(node); }
  },

  /** The bearing was modelled too low for this platter: arm and cartridge stood 2 cm deep in the record. So on its way from the rest the arm rises on a thinner tube out of its column (many players
      have such a height adjustment), floats 8 mm above the record with its head tipped up, and lies level when the stylus stands in the groove. True when it has moved. */
  raise(v) {
    const h = ease(v / AWAY); if (h === this.high) return false; this.high = h; const { arm, tonearm } = this.parts;
    if (!this.rising) { this.rising = tonearm.children.filter((n) => n === arm || (n.isMesh && n.visible && !/^col_/.test(n.name))).map((n) => [n, n.position.y]); this.pipe = this.tube(tonearm); }
    for (const [n, y] of this.rising) { n.position.y = y + RISE * h; show(n); } return true;
  },
  /** The tube: the column itself again (without the dial beside it), narrower and longer. At rest it is inside the column and the bearing. */
  tube(yaw) {
    const T = this.sys.THREE, c = yaw.children.find((n) => n.isMesh && /alu/.test(nameOf(n))), at = c?.geometry.index; if (!at) return null; const g = c.geometry.clone(), p = g.attributes.position, near = (i) => Math.hypot(p.getX(i), p.getZ(i)) < 0.0115, keep = [];
    for (let i = 0; i < at.count; i += 3) { const t = [at.getX(i), at.getX(i + 1), at.getX(i + 2)]; if (t.every(near)) keep.push(...t); } g.setIndex(keep);
    const m = new T.Mesh(g, c.material); m.name = 'tonearm_tube'; m.scale.set(0.8, 1.8, 0.8); m.position.y = -0.0151; m.castShadow = m.receiveShadow = true; m.raycast = () => {}; yaw.add(m); return m;
  },

  // ---------------------------------------------------------------- the music
  /** The stylus stands in the groove. */
  touch() {
    const v = this.arm.value, P = PIECES[this.n % PIECES.length]; this.piece = P; this.sys.audio?.play?.('needle_drop', { at: this.left ?? this.node, gain: 0.25 + 0.5 * this.volume }); this.sys.audio?.piano?.prepare?.();
    this.t = v < LEAD_IN + 0.4 ? -LEAD_TIME : ((R0 - radius(Math.min(v, RUN_OUT))) / (R0 - R1)) * P.length; const n = P.notes; let a = 0, b = n.length / 4; while (a < b) { const m = (a + b) >> 1; if (n[m * 4] < this.t) a = m + 1; else b = m; } this.i = a * 4; this.playing = true;
    for (let k = 0; k < 2; k++) this.hiss[k] ??= this.sys.audio?.loop?.('vinyl', { at: (k ? this.right : this.left) ?? this.node, gain: 0 }) ?? null;
  },
  silence() { this.playing = false; for (const h of this.notes) { h.sound?.release?.(); h.sound = null; this.pool.push(h); } this.notes.length = 0; for (let k = 0; k < 2; k++) { this.hiss[k]?.stop?.(0.15); this.hiss[k] = null; } },
  play(dt) {
    const P = this.piece, n = P.notes, rate = this.w / W33, vol = this.volume; this.t += dt * rate; for (let k = 0; k < 2; k++) if (this.hiss[k]) { this.hiss[k].gain = 0.55 * vol * Math.min(1, rate); this.hiss[k].rate = Math.max(0.3, rate); }
    for (let i = this.notes.length - 1; i >= 0; i--) { const h = this.notes[i]; if (h.end <= this.t || rate < 0.3) { h.sound?.release?.(); h.sound = null; this.pool.push(h); this.notes[i] = this.notes[this.notes.length - 1]; this.notes.pop(); } }
    const shift = rate > 0.3 ? Math.round(12 * Math.log2(rate)) : 0;
    while (this.i < n.length && n[this.i] <= this.t) {
      const at = this.i; this.i += 4; if (vol < 0.02 || rate < 0.3) continue; const m = n[at + 2], tone = m < 52 ? this.amp?.bass : m > 72 ? this.amp?.treble : null;
      const force = n[at + 3] * (0.3 + 1.15 * vol) * (tone ? 0.7 + 0.6 * tone.open01 : 1), h = this.pool.pop() ?? { end: 0, sound: null }; h.end = this.t + Math.max(0.08, n[at + 1]); h.sound = this.sys.audio?.piano?.note?.(Math.max(21, Math.min(108, m + shift)), Math.min(1, force), { at: (m < 60 ? this.left : this.right) ?? this.node }) ?? null; this.notes.push(h);
    }
    // the groove carries the arm inwards
    this.tick -= dt; if (this.tick <= 0 && !this.arm.hand) { this.tick = 0.2; const s = Math.min(1, Math.max(0, this.t / P.length)); this.arm.set(angle(R0 - (R0 - R1) * s)); }
    if (this.t > P.length + TAIL) this.stop();
  },

  // ---------------------------------------------------------------- changing the record
  change(sleeve, n) { if (this.swap) return; this.swap = { sleeve, n: n === this.n ? null : n, step: 'wait', t: 0 }; this.stop(); this.knob?.target(0); if (this.cover && this.cover.open01 < 0.85) this.cover.target(this.cover.min + (this.cover.max - this.cover.min) * 0.98); },
  /** Points of the way from the middle of the sleeve out of its opening and over the platter, and the attitude of the disc inside. */
  route(sleeve) {
    const T = this.path, { platter } = this.parts, pose = this.sys.hs(sleeve)?.pose; sleeve.updateWorldMatrix(true, false); platter.updateWorldMatrix(true, false); sleeve.getWorldQuaternion(this.q3);
    const c = pose === 'flat' ? 0.0018 : 0.1575, out = this.v.set(pose === 'shelf' ? 0 : 1, 0, pose === 'shelf' ? -1 : 0); T[0].set(0, c, 0).applyMatrix4(sleeve.matrixWorld); T[1].copy(out).applyQuaternion(this.q3).multiplyScalar(0.33).add(T[0]);
    T[3].copy(this.dp).applyMatrix4(platter.matrixWorld); T[2].copy(T[3]); T[2].y += 0.14; if (pose === 'shelf') this.q3.multiply(this.q.setFromAxisAngle(out.set(0, 0, 1), -Math.PI / 2)); else if (pose !== 'flat') this.q3.multiply(this.q.setFromAxisAngle(this.X, Math.PI / 2));
  },
  /** s: 0 in the sleeve, 1 on the platter. */
  fly(s) {
    const { disc, platter } = this.parts, T = this.path, v = this.v, u = s * 3, k = Math.min(2, Math.floor(u)), f = u - k; v.copy(T[k]).lerp(T[k + 1], k === 1 ? ease(f) : f); if (k === 1) v.y += 0.05 * Math.sin(Math.PI * f);
    platter.getWorldQuaternion(this.q); this.q2.copy(this.q).multiply(this.dq); this.qp.copy(this.q3).slerp(this.q2, ease((s - 0.3) / 0.42)); disc.quaternion.copy(this.q.invert()).multiply(this.qp); platter.worldToLocal(disc.position.copy(v)); show(disc);
  },
  land() { const { disc } = this.parts; disc.position.copy(this.dp); disc.quaternion.copy(this.dq); show(disc); this.sys.world?.touch?.(disc); },
  /** The label lies in a 4 x 4 atlas: two rows for eight records. */
  print(n) {
    const { disc } = this.parts, { sys } = this; if (!this.label) { disc.traverse((m) => { if (m.isMesh && /sleeves_back/.test(nameOf(m))) this.label = m; }); if (!this.label) return; const a = this.label.geometry.attributes.uv, u = (this.uv = new Float32Array(a.count * 2)); for (let i = 0; i < a.count; i++) { u[2 * i] = a.getX(i); u[2 * i + 1] = a.getY(i); } this.fresh = false; }
    const m = this.label, du = ((n % 4) - (this.first % 4)) / 4, dv = (Math.floor(n / 4) - Math.floor(this.first / 4)) / 4;
    if (!this.fresh) { this.fresh = true; try { sys.world?.release?.(disc); } catch { /* optional */ } m.geometry = m.geometry.clone(); m.geometry.setAttribute('uv', new sys.THREE.BufferAttribute(new Float32Array(this.uv.length), 2)); try { sys.world?.adopt?.(disc); } catch { /* optional */ } }
    const a = m.geometry.attributes.uv; for (let i = 0; i < a.count; i++) { a.array[2 * i] = this.uv[2 * i] + du; a.array[2 * i + 1] = this.uv[2 * i + 1] + dv; } a.needsUpdate = true;
  },
  changing(dt) {
    const s = this.swap, { disc } = this.parts; if (!disc || !s.sleeve.parent) { this.swap = null; if (disc) { this.land(); disc.visible = this.n !== null; } return; } s.t += dt;
    if (s.step === 'wait') { if (this.goal !== null || this.low > 0 || this.w > 0 || (this.cover && this.cover.open01 < 0.8 && s.t < 3)) return; s.t = 0; s.step = this.n === null ? 'in' : 'out'; if (s.step === 'in') this.fetch(s.n); else this.sys.audio?.play?.('page_turn', { at: disc, gain: 0.3, rate: 0.75 }); }
    this.route(s.sleeve); const k = Math.min(1, s.t / FLIGHT);
    if (s.step === 'out') { this.fly(1 - ease(k)); if (k === 1) { this.n = null; if (s.n === null) { disc.visible = false; this.land(); this.swap = null; } else { s.step = 'in'; s.t = 0; this.fetch(s.n); } } return; }       // the new one starts where the old one has gone
    this.fly(ease(k)); if (k === 1) { this.n = s.n; this.swap = null; this.land(); this.sys.audio?.impact?.('paper', 'plastic', 0.02, disc.getWorldPosition(this.v)); }
  },
  fetch(n) { this.print(n); this.parts.disc.visible = true; this.sys.audio?.play?.('page_turn', { at: this.parts.disc, gain: 0.35, rate: 0.8 }); },

  update(dt) {
    if (!this.bound) { this.bind(); if (!this.bound) return; } this.wire(dt); const { platter } = this.parts;
    const to = this.rate, was = this.w; this.w = this.w < to ? Math.min(to, this.w + (W33 / 1.4) * dt) : Math.max(to, this.w - (W33 / (this.swap ? 0.8 : 2.6)) * dt);
    if (this.w > 0 && platter) { if (was === 0) this.sys.world?.touch?.(platter); this.a = (this.a + this.w * dt) % TAU; platter.quaternion.copy(this.pq).multiply(this.q.setFromAxisAngle(this.Y, -this.a)); show(platter); }
    this.moveArm(dt); if (this.playing) this.play(dt); if (this.swap) this.changing(dt);
  },

  interact(kind, ev) {
    if (kind !== 'use' || !this.bound) return false; const n = ev.held ? this.sys.hs(ev.held)?.record : undefined, p = ev.part;
    if (ev.held) { if (n === undefined || ev.tool) return false; this.change(ev.held, n); return true; }
    if (p === 'knob' || p === 'cue' || p === 'cover' || this.swap) return false; if (this.n === null && p !== 'tonearm' && p !== 'arm') return false;
    if (this.running || this.arm.value > 4) this.stop(); else this.start(); return true;
  },
  prompt(ev) {
    if (this.swap) return null; const n = ev?.held ? this.sys.hs(ev.held)?.record : undefined; if (ev?.held) return n === undefined ? null : n === this.n ? 'Put the record back in its sleeve' : 'Play this record';
    const p = ev?.part; if (p === 'cue') return this.cue?.open01 > 0.5 ? 'Lift the arm' : 'Lower the arm'; if (p === 'knob' || p === 'cover') return null; if (this.n === null) return 'Take a record from the shelf';
    return this.bound && (this.running || this.arm.value > 4) ? 'Stop the record' : `Play ${PIECES[this.n % PIECES.length].title}`;
  },
};
