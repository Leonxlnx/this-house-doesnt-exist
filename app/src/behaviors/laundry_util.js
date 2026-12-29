// What washer and dryer have in common: programme ring, buttons, display, drum with clothes that really tumble in it, noise, shaking, end melody.
// No default export: the registry skips this file. A machine is made with machine({...}): the own parts over the shared ones, getters stay getters.
import { Beeper, Led, Wires, mmss, partsOf, thermalOf } from './kitchen_util.js';
import { THREE, Voice, clamp, ease, lifeOf, say } from './life_common.js';

const RAD = Math.PI / 180, R = 0.262, ZC = 0.4675, Y0 = -0.262, Y1 = 0.232, PIN = 11, FREE = 8.5;                    // drum of the asset: radius, height of its axis, front and back along Blender Y; rad/s above which clothes stick to the wall, and below which they come off
const HALF = { x: 0.33, y: 0.16, z: 0.36 }, BOX = { x: 0.30, y: 0.30, z: 0.30 }, _p = new THREE.Vector3(), _i = new THREE.Vector3(), _q = new THREE.Quaternion();
/** Angles of the printed ring, clockwise from the top. The words stand beside them. */
export const RING = [324, 297, 270, 243, 216, 36, 63, 90, 117, 144];
/** The way a click goes round: clockwise, Normal first. */
export const ROUND = [324, 36, 63, 90, 117, 144, 216, 243, 270, 297];
export const nearestStop = (angle, list = RING) => { const a = ((angle % 360) + 360) % 360; let b = list[0], d = 999; for (const x of list) { const e = Math.abs(((a - x + 540) % 360) - 180); if (e < d) { d = e; b = x; } } return b; };

/** Joins objects without calling their getters. */
export const machine = (own) => Object.defineProperties({}, { ...Object.getOwnPropertyDescriptors(shared), ...Object.getOwnPropertyDescriptors(own) });

const shared = {
  setup(node, hs, sys) {
    this.sys = sys; this.id = node.userData?.id ?? node.name; this.life = lifeOf(sys); this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (this.g = (n) => this.parts.get(n) ?? null); this.door = g('door'); this.drum = g('drum'); this.knob = g('knob_cycle'); this.beeper = new Beeper(sys, node);
    this.led = g('display') ? new Led(sys, g('display'), 256, 96) : null; this.state = 'idle'; this.phase = 0; this.left = 0; this.phases = []; this.program = null; this.power = true; this.w = 0; this.turn = 1; this.beat = 0; this.shakeT = 0; this.waiting = false; this.faceT = 0; this.named = 0; this.done = 0; this.again = 0; this.turned = 0; this.load = []; this.lookT = 0; this.angle = 0; this.pins = new Map(); this.stop = hs.program ?? 324; this.first = true; this.quitting = false;
    node.updateWorldMatrix(true, false); this.M = node.matrixWorld.clone(); this.inv = this.M.clone().invert(); this.Q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(this.M)); this.Qi = this.Q.clone().invert(); this.mid = new THREE.Vector3(0, ZC, -(Y0 + Y1) / 2).applyMatrix4(this.M); this.axis = new THREE.Vector3(0, 0, -1).transformDirection(this.M);                                  // Blender +Y: into the machine. Turning forward is clockwise for somebody in front of it
    this.wires.on(g('btn_start'), 'press', () => this.press()); this.wires.on(g('btn_power'), 'press', () => this.switch()); this.wires.on(this.door, 'open', () => { this.done = this.again = 0; this.opened?.(); }); this.ready?.();
  },
  get shut() { return (this.wires.joint(this.door)?.value ?? 0) < 1.5; },
  get what() { return this.state === 'running' ? this.phases[this.phase]?.[0] ?? null : null; },
  get remaining() { let s = this.left; for (let i = this.phase + 1; i < this.phases.length; i++) s += this.phases[i][1]; return s; },
  get chosen() { return this.PROGRAMS[this.stop] ?? this.PROGRAMS[324]; },

  // ---------------------------------------------------------------- programme
  switch() { this.power = !this.power; say(this.sys, this.power ? 'beep_ok' : 'beep', this.node, 0.28); if (!this.power) this.cancel(); else this.named = 4; },
  press() { if (this.quitting) say(this.sys, 'beep', this.node, 0.2, 0.7); else if (this.state === 'running') this.pause(); else this.start(); },
  pause() { if (this.state !== 'running' || this.quitting) return; this.state = 'paused'; this.life.release(this.id); say(this.sys, 'beep', this.node, 0.28, 0.8); },
  /** Starts what the knob says, or goes on after a pause. False when it cannot. */
  start() {
    if (this.quitting) return false; this.power = true; this.done = this.again = 0; if (!this.shut) { this.beeper.row(3, 0.18, 0.3, 0.8); this.note = 'Close door'; this.named = 0; this.noteT = 4; return false; } if (this.state === 'running') return true; say(this.sys, 'beep_ok', this.node, 0.32); if (this.state === 'paused') { this.state = 'running'; return true; }
    this.program = this.chosen; this.phases = this.plan(this.program); this.state = 'running'; this.phase = 0; this.left = this.phases[0][1]; say(this.sys, 'relay', this.node, 0.35); this.begin?.(); return true;
  },
  /** Stopped for good. A washer pumps out first (`quitting`): then no button starts anything, and it ends without a melody. */
  cancel() { if (this.state === 'idle' || this.quitting) return; const go = this.halt?.() ?? false; this.life.release(this.id); if (go) { this.quitting = true; return; } this.state = 'idle'; this.phase = 0; this.left = 0; },
  finish() { this.state = 'idle'; this.phase = 0; this.left = 0; this.life.release(this.id); say(this.sys, 'relay', this.node, 0.35); if (this.quitting) { this.quitting = false; return; } say(this.sys, this.tone, this.node, 0.5); this.done = 60; this.again = 2; this.turned++; this.ended?.(); },
  /** Clean or dry: everything in the drum hears about it. */
  tell(what) { this.gather(); const nodes = this.load.map((r) => r.node); for (const n of nodes) for (const b of this.sys.interact?.registry?.byNode?.get?.(n) ?? []) { try { b[what]?.(); } catch (e) { this.sys.report?.(this.name, e); } } this.sys.events?.emit?.(what, { nodes, by: this.name }); },

  update(dt) {
    this.wires.link(); this.beeper.update(dt); this.dial(); const run = this.state === 'running';
    if (run) {
      const row = this.phases[this.phase], loud = row[0] === 'spin'; this.waiting = loud && !this.life.claim(this.id);                                   // one loud thing in the house at a time: the drum spreads the load a little longer, also after a pause
      if (!this.waiting) this.left -= dt * (this.pace?.() ?? 1); if (this.left <= 0) { const was = row[0]; if (loud) this.life.release(this.id); if (++this.phase >= this.phases.length) this.finish(); else this.left = this.phases[this.phase][1]; this.passed?.(was, this.what); }
    }
    this.spin(dt); if ((this.lookT -= dt) <= 0) { this.lookT = run && this.w && this.load.length ? 2 : this.w || this.state !== 'idle' ? 0.2 : 1.1; if (this.w || this.state !== 'idle') this.gather(); else if (this.load.length) this.load.length = 0; } this.work(dt, this.what);
    if (this.again > 0 && (this.done -= dt) <= 0) { this.again--; this.done = 60; if (this.again > 0) say(this.sys, this.tone, this.node, 0.35); } if (this.led && (this.faceT -= dt) <= 0) { this.faceT = 0.2; this.face(); } if (this.named > 0) this.named -= dt; if (this.noteT > 0) this.noteT -= dt;
  },
  /** The words of the ring are printed at other angles than ten equal clicks: the knob gets its stops from here, and starts at Normal. */
  dial() {
    const j = this.wires.joint(this.knob); if (!j) return; if (this.first) { this.first = false; if (j.detents !== undefined) { j.detents = [-360, 0, 360].flatMap((t) => RING.map((a) => (a + t) * j.unit)); j.detentAt = -1; } j.set?.(this.stop); return; }
    const a = nearestStop(j.value); if (a !== this.stop) { this.stop = a; if (this.power) { this.named = 3; this.faceT = 0; if (this.state === 'idle') say(this.sys, 'beep', this.node, 0.10, 1.25); } } if (!j.hand && !j.motor && Math.abs(j.v ?? 0) < 0.05 && (j.value > 365 || j.value < -5)) j.set(((j.value % 360) + 360) % 360);
  },
  face() {
    const l = this.led, p = this.state === 'idle' ? this.chosen : this.program; if (!this.power) return l.show(''); if (this.noteT > 0) return l.show('', '', NONE, (this.noteRow ??= {})[this.note] ??= [this.note]); if (this.state === 'idle' && this.again > 0 && this.named <= 0) return l.show('End', '', NONE, this.lines?.() ?? NONE);
    p.row ??= [p.name]; if (this.state === 'idle') return l.show(this.named > 0 || this.nearby() ? mmss(this.length(p)) : '', '', p.row, NONE); if (this.state === 'paused') return l.show(this.faceBlink() ? mmss(this.remaining) : '', '', p.row, NONE); l.show(mmss(this.remaining), '', p.row, (this.words ??= {})[this.what] ??= [this.SAY[this.what] ?? '']);
  },
  faceBlink() { return Math.floor((this.sys.time ?? 0) * 1.5) % 2 === 0; },
  nearby() { const c = this.sys.camera?.position; return !!c && c.distanceToSquared(this.mid) < 6; },
  length(p) { p.long ??= this.plan(p).reduce((s, x) => s + x[1], 0); return p.long; },

  // ---------------------------------------------------------------- drum
  spin(dt) {
    const row = this.state === 'running' ? this.phases[this.phase] : null, rpm = !row ? 0 : this.waiting ? 48 : row[2], back = !!this.reverses; this.beat += dt; if (this.beat > 9) { this.beat = 0; this.turn = -this.turn; } const rest = back && rpm > 0 && rpm < 100 && this.beat > 7.2, goal = rest ? 0 : (rpm > 100 || !back ? 1 : this.turn) * rpm * (Math.PI / 30);
    this.w = ease(this.w, goal, dt, rpm > 100 ? 5 : Math.abs(this.w) > 12 ? 3.5 : 0.45); if (Math.abs(this.w) < 0.02 && goal === 0) this.w = 0; const fast = clamp(Math.abs(this.w) / 120); if (this.w) { this.angle = (this.angle + this.w * dt) % (Math.PI * 2); const j = this.wires.joint(this.drum); if (j?.set) { if (j.endless) j.set(j.value + (this.w * dt) / RAD); } else if (this.drum) this.drum.rotation.z = (this.drum.rotation.z - this.w * dt) % (Math.PI * 2); }
    this.fast = fast; if (fast > 0.25 && (this.shakeT -= dt) <= 0) { this.shakeT = 0.13; this.tremble(fast); }
  },
  /** Loose things in the drum. */
  gather() { const P = this.sys.physics, l = this.load; l.length = 0; if (!P?.inside) return l; this.pick ??= (r) => { if (r.held || !r.body) return; _p.copy(r.p1).applyMatrix4(this.inv); if (Math.hypot(_p.x, _p.y - ZC) < R && -_p.z > Y0 - 0.02 && -_p.z < Y1 + 0.02) l.push(r); }; P.inside(this.mid, BOX, this.pick); return l; },
  /**
   * A joint moves the drum, so nothing in it would be carried along. Clothes at the wall get the speed of the wall, ride up on it and fall when gravity pulls
   * them off (at 48 turns a minute about 40 degrees over the horizontal). When it spins they stay where they are on the wall and go round with it.
   */
  fixed(h) {
    const l = this.load, w = this.w; if (!l.length || !w) { if (this.pins.size) this.pins.clear(); return; } const pinned = Math.abs(w) > (this.pins.size ? FREE : PIN); if (!pinned && this.pins.size) this.pins.clear(); if (pinned) this.pinT = (this.pinT ?? 0) - w * h; const cs = Math.cos(this.pinT ?? 0), sn = Math.sin(this.pinT ?? 0);
    for (let i = 0; i < l.length; i++) {
      const r = l[i], b = r.body; if (r.held || !b?.isValid?.()) continue; _p.copy(b.translation(_i)).applyMatrix4(this.inv); const x = _p.x, y = _p.y - ZC, d = Math.hypot(x, y) || 1e-4, thick = Math.min(r.radius, 0.10) * 0.55;
      if (pinned) {
        let o = this.pins.get(r); if (!o) { const k = Math.min(R - 0.03 - thick, Math.max(d, 0.12)) / d, q = b.rotation(_q); this.pins.set(r, (o = { x: (x * cs + y * sn) * k, y: (y * cs - x * sn) * k, d0: d, k: 1 / k, z: _p.z, q: new THREE.Quaternion(q.x, q.y, q.z, q.w), a: this.pinT })); }
        o.k = o.k + (1 - o.k) * Math.min(1, h * 4); _i.set((o.x * cs - o.y * sn) * o.k, ZC + (o.y * cs + o.x * sn) * o.k, o.z).applyMatrix4(this.M); b.setTranslation(_i, true); _q.setFromAxisAngle(this.axis, -(this.pinT - o.a)).multiply(o.q); b.setRotation(_q, true); b.setLinvel(ZERO, true); b.setAngvel(ZERO, true); continue;
      }
      if (_p.z > 0.15) { _i.copy(this.axis).multiplyScalar(0.9 * h * r.mass * Math.min(1, (_p.z - 0.15) * 12) * 9.81); b.applyImpulse(_i, true); }          // the glass bowl of the door keeps them in
      if (d + thick < R - 0.075) continue; const nx = x / d, ny = y / d, hold = w * w * R - 9.81 * ny; if (hold < 0 && ny > 0) continue; b.wakeUp?.();                      // at the wall, and not yet at the place where it falls
      const m = _i.copy(b.linvel(_i)).applyQuaternion(this.Qi), tx = ny * w * d, ty = -nx * w * d, k = Math.min(1, h * 26); _i.set((tx - m.x) * k * r.mass, (ty - m.y) * k * r.mass + 9.81 * r.mass * h * 0.95, 0).applyQuaternion(this.Q); b.applyImpulse(_i, true);
    }
  },
  /** What stands on the machine walks a little while it spins: small pushes, less than its own weight. */
  tremble(k) { const P = this.sys.physics; if (!P?.inside) return; this.node.getWorldPosition(_p); _p.y += 1.08; const r = this.life.rand; this.force = k; this.push ??= (rec) => { if (rec.held || rec.mass > 4) return; const m = rec.mass * 0.08 * this.force; _i.set((r() - 0.5) * m, r() * m * 1.6, (r() - 0.5) * m); P.impulse(rec.node, _i); }; P.inside(_p, HALF, this.push); },
  /** Everything in the drum gets warmer or wetter. */
  soak(T, dt, litres = 0) { const th = thermalOf(this.sys); for (const r of this.load) { if (litres) th.wetted?.(r, T, litres * dt); else th.soak?.(r, T, dt); } },

  // ---------------------------------------------------------------- hands
  interact(kind, ev) {
    if (kind !== 'use' || ev.held) return false; if (ev.part === 'knob_cycle') { const j = this.wires.joint(this.knob); if (!j) return false; const now = j.motor ? j.motor.to / j.unit : j.value, at = nearestStop(now), next = ROUND[(ROUND.indexOf(at) + 1) % ROUND.length]; j.target(now + ((((next - now) % 360) + 360) % 360 || 360), { speed: 260 }); return true; } return this.hand?.(ev) ?? false;
  },
  prompt(ev) {
    const n = ev.part; if (ev.held && n !== 'door') return null; if (n === 'btn_start') return this.quitting ? 'Wait until the water is out' : this.state === 'running' ? `Pause the ${this.name}` : this.state === 'paused' ? 'Go on' : `Start the ${this.name}`; if (n === 'btn_power') return this.power ? 'Switch off' : 'Switch on'; if (n === 'knob_cycle') return this.chosen.name; return this.ask?.(ev) ?? null;
  },
  dispose() { this.life.release(this.id); this.gone?.(); this.led?.dispose(); this.wires.dispose(); this.pins.clear(); },
};
const NONE = [], ZERO = { x: 0, y: 0, z: 0 };
export { R, Voice, Y0, Y1, ZC, clamp, ease, say };
