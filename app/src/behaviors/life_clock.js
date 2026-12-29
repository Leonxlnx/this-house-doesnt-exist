// Wall clock: it ticks and it is right. Used for things that name the behaviour `clock` while nobody has written that file, and for every dial
// whose hands are parts: hs.part "hour", "minute", optional "second" and "pendulum". Hands turn about the axis that looks out of the dial and at 0
// they point to twelve. Two kinds exist and the shape of the hand tells which: a dial that stands or hangs (hands long in y, turned about z) and
// one that lies, like the watches of small/watch.py (hands long in z, twelve at -z, turned about y). The length of the hand also tells how loud
// it is: a wrist watch is heard at the ear, a wall clock through the room.
// A clock with a gong (hs.strike, or the one on the mantel) strikes one at the half hour and the hours at the full hour, by its own dial, also when that
// is wrong. Five minutes before, its gong train is released with a click, as in every old clock.
//   hs of the clock: fast (minutes it is ahead, default 0; the one of Carol's mother on the mantel runs eight minutes late, cook/FAMILY.md), sweep (true: the second hand glides and nothing ticks)
import { Voice, eye, houseSeconds, say, tone } from './life_common.js';
import { partsOf } from './kitchen_util.js';

const GONG = [[1, 0, 2.6], [2.76, -9, 1.1], [5.40, -17, 0.45]], ROD = 415, STROKE = 1.55;           // a bent steel rod: [times its lowest tone, dB, seconds], hertz, seconds between two strokes
const TAU = Math.PI * 2, HALF = 43200;                      // a dial shows twelve hours
/** Length of the longest hand up to which it counts, metres one hears it, gain. Wrist watch, bedside clock, wall clock (a quartz movement has 28 dB at one metre, beyond seven the fridge covers it). */
const KINDS = [[0.02, 0.5, 0.10], [0.05, 2.5, 0.28], [Infinity, 7, 0.5]];

export default {
  name: 'life_clock',
  setup(node, hs, sys) {
    this.sys = sys; const p = partsOf(sys, node); this.hour = p.get('hour') ?? null; this.minute = p.get('minute') ?? null; this.second = p.get('second') ?? null; this.swing = p.get('pendulum') ?? null; this.sweep = hs.sweep === true;
    const old = /mother|mantel/i.test(`${node.userData?.id} ${hs.name}`); this.ahead = (hs.fast ?? (old ? -8 : 0)) * 60; this.gong = hs.strike ?? old; this.strokes = 0; this.rest = 0; this.t = null; this.shown = -1; this.voice = new Voice(sys, 'clock_tick', node); this.look = 0; this.at = new sys.THREE.Vector3(); const [flat, long] = this.shape(sys); this.flat = flat; [, this.hear, this.loud] = KINDS.find((k) => long <= k[0]);
  },
  dispose() { this.voice.stop(0.1); },
  /** [does the dial lie on its back, length of the longest hand in metres]. A hand without a shape counts as one of a wall clock. */
  shape(sys) {
    const box = new sys.THREE.Box3(), size = new sys.THREE.Vector3(), s = new sys.THREE.Vector3(); let y = 0, z = 0; for (const h of [this.hour, this.minute]) h?.traverse?.((n) => { const g = n.geometry; if (!g?.attributes?.position) return; if (!g.boundingBox) g.computeBoundingBox(); box.copy(g.boundingBox).getSize(size); n.getWorldScale(s); y = Math.max(y, size.y * s.y); z = Math.max(z, size.z * s.z); });
    return [z > y * 1.5, Math.max(y, z) || 0.15];
  },
  /** All three numbers are written: a node from a glTF file has a quaternion, and an angle beyond a quarter turn about y reads as (PI, y, PI). */
  turn(hand, a) { if (this.flat) hand.rotation.set(0, a, 0); else hand.rotation.set(0, 0, a); },
  /** Every second of its own time. Only when the second hand walks: hands that run to another time of day pass the hours silently. */
  train(s) { if (s % 1800 === 0) { this.strokes = s % 3600 ? 1 : s === 0 ? 12 : s / 3600; this.rest = 0.4; } else if (s % 1800 === 1500) say(this.sys, 'metal_tick', this.node, 0.25, 0.8); },
  /** Seconds the dial shows, 0..43200. */
  get time() { return this.t ?? 0; },
  update(dt) {
    const want = (houseSeconds(this.sys) + this.ahead) % HALF;
    if (this.t === null) this.t = want; else {                 // another time of day: the hands run there, always forward, as when somebody sets the clock
      const gap = (((want - this.t) % HALF) + HALF) % HALF; this.t = gap < 2 || gap > HALF - 2 ? want : (this.t + Math.min(gap, Math.max(dt * 60, gap * (1 - Math.exp(-dt * 2.4))))) % HALF;
    }
    const t = this.t, whole = Math.floor(t), x = t - whole;
    // the hand jumps, goes a little too far and rests: 45/s and 110 rad/s are what one sees in slow motion of a 30 cm quartz clock
    if (this.second && (this.sweep || x < 0.2 || whole !== this.shown)) this.turn(this.second, (-TAU * (this.sweep ? t : whole - Math.exp(-x * 45) * Math.cos(x * 110))) / 60);
    if (whole !== this.shown) { if (this.gong && whole === (this.shown + 1) % HALF) this.train(whole); this.shown = whole; if (this.minute) this.turn(this.minute, (-TAU * whole) / 3600); if (this.hour) this.turn(this.hour, (-TAU * whole) / HALF); }
    if (this.strokes > 0 && (this.rest -= dt) <= 0) { this.strokes--; this.rest = STROKE; for (let i = 0; i < GONG.length; i++) tone(this.sys, { at: this.node, freq: ROD * GONG[i][0], db: 58 + GONG[i][1], gain: 0.5, attack: 0.003, hold: 0.02, decay: GONG[i][2] }); }
    if (this.swing) this.swing.rotation.z = 0.07 * Math.sin(Math.PI * t);
    if (!this.sweep && (this.look -= dt) <= 0) { this.look = 0.5; this.node.getWorldPosition(this.at); this.voice.set(this.at.distanceTo(eye(this.sys)) < this.hear ? this.loud : 0); }
  },
};
