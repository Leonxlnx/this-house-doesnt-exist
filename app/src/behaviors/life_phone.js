// The phone on the table: a message comes, it lights up, buzzes and creeps a few millimetres; a call does the same six times and turns it a little.
// The screen, the news and the two tones are in gadget_screen.js. Here is what the motor does: while it shakes, the phone presses on the table with
// a fraction of its weight, so a small sideways push moves it. It really can creep over the edge after enough calls, and then it falls.
import { THREE, all, between, lifeOf, say, tone, undo } from './life_common.js';

const MESSAGE = [0.24, 0.13, 0.24], CALL = [0.95, 0.75, 0.95, 1.55];          // seconds on, off, on, (off): the motor
const CREEP = 0.0010, TWIST = 0.05;                          // m/s and rad/s while the motor runs, on top of what the shaking lets go by itself: measured in the test, a call moves it about 3 cm and turns it 20 degrees
const FLOAT = 0.93, MU = 0.30;                               // share of the weight the shaking takes off the table; friction of glass on wood
const G = 9.81, DOWN = new THREE.Vector3(0, -1, 0), SOFT = /fabric|foam|leather|rubber/;
const _i = new THREE.Vector3(), _p = new THREE.Vector3();

export default {
  name: 'life_phone', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.next = new Map(); this.phone = null; this.on = false; this.off = []; this.t = 0; this.step = 0; this.row = MESSAGE; this.rounds = 0; this.dir = 0; this.spin = 0; const life = this.life;
    life.act({ id: 'message', family: 'phone', loud: 1, every: [160, 430], first: [30, 100], max: 6, when: () => !!this.pick(), start: () => { const p = this.pick(); p.message(); return this.phone !== null || this.buzz(p, MESSAGE, 1); }, update: () => this.phone === null, stop: () => this.quiet() });
    life.act({ id: 'call', family: 'phone', loud: 1, every: [600, 1400], first: [150, 420], max: 40, when: () => !!this.pick(), start: () => this.buzz(this.pick(), CALL, 6), update: () => this.phone === null, stop: () => this.quiet() });
    const u = sys.events?.on?.('grab', (e) => { if (this.phone && e?.node === this.phone.node) { life.stop('call', 'user'); life.stop('message', 'user'); this.quiet(); } }); if (typeof u === 'function') this.off.push(u);      // whoever takes it answers
  },
  dispose() { this.life.drop('message'); this.life.drop('call'); this.quiet(); undo(this.off); },
  /** A phone that lies somewhere. */
  pick() { const l = all(this.sys, 'gadget_screen'); for (let i = 0; i < l.length; i++) if (l[i].kind === 'phone' && l[i].message && !this.rec(l[i])?.held) return l[i]; return null; },
  rec(i) { return this.sys.physics?.byNode?.get?.(i.node) ?? null; },

  buzz(phone, row, rounds) {
    if (!phone) return false; this.phone = phone; this.row = row; this.rounds = rounds; this.step = -1; this.t = 0; this.on = false; this.dir = this.r() * Math.PI * 2; this.spin = (this.r() < 0.5 ? -1 : 1) * between(this.r, 0.5, 1); let mat = 'wood';
    try { phone.node.getWorldPosition(_p); _p.y += 0.004; mat = this.sys.physics?.raycast?.(_p, DOWN, 0.06, { exclude: phone.node })?.rec?.mat ?? 'wood'; } catch { /* a table */ } this.soft = SOFT.test(mat); return true;
  },
  quiet() { this.on = false; this.phone = null; this.sound?.stop?.(0.04); this.sound = null; },
  /** The motor weight at 163 turns per second; a table top is a sounding board, a pillow is not, a hand hardly. */
  hum(seconds) { const held = this.rec(this.phone)?.held; this.sound = tone(this.sys, { at: this.phone.node, freq: 163 + 4 * this.r(), partials: [1, 0.55, 0.42, 0.2, 0.16, 0.08], db: held || this.soft ? 36 : 47, gain: 0.5, attack: 0.014, hold: seconds, decay: 0.05 }); if (!held && !this.soft) say(this.sys, 'relay', this.phone.node, 0.05, 1.4); },

  update(dt) {
    // messages that gadget_screen.js sends by itself buzz as well: its waiting time jumps up
    const l = all(this.sys, 'gadget_screen'); for (let i = 0; i < l.length; i++) { const p = l[i]; if (p.kind !== 'phone') continue; const was = this.next.get(p); if (was !== p.next) this.next.set(p, p.next); if (was !== undefined && p.next > was + 60 && this.phone === null) this.buzz(p, MESSAGE, 1); }
    if (!this.phone) return; if ((this.t -= dt) > 0) return; this.step++; if (this.step >= this.row.length) { this.step = 0; if (--this.rounds <= 0) { this.quiet(); return; } this.dir += (this.r() - 0.5) * 0.9; }
    this.on = (this.step & 1) === 0; this.t += this.row[this.step]; if (this.t < 0) this.t = this.row[this.step]; if (this.on) { this.hum(this.row[this.step]); if (this.row === CALL && this.step === 0) this.phone.wake?.(4); }
  },
  /** Every physics step while the motor runs. */
  fixed(h) {
    if (!this.on || !this.phone) return; if (h > 0.01) h = 0.01;                       // in a resting house one call stands for four steps: lifted by all four at once it would hop
    const rec = this.rec(this.phone), P = this.sys.physics; if (!rec?.body || rec.held || rec.lv?.lengthSq?.() > 0.04) return; const m = rec.mass, drive = m * (CREEP + MU * (1 - FLOAT) * G * h);
    const w = rec.wv?.y ?? 0; P.impulse(this.phone.node, _i.set(Math.cos(this.dir) * drive - (rec.lv?.x ?? 0) * m, FLOAT * m * G * h, Math.sin(this.dir) * drive - (rec.lv?.z ?? 0) * m)); const a = rec.body.angvel?.(); if (a) { a.y = w + (this.spin * TWIST - w) * 0.8; rec.body.setAngvel?.(a, true); }
  },
};
