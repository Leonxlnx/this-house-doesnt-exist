// A bicycle: {"behavior":"bike","stand":"down"|"up","wheel":R} on the root (a prop with one cylinder collider per wheel and a ball at the foot of its stand).
// Parts: fork, wheel_f, wheel_r, crank, pedal_l, pedal_r, brake_l (front), brake_r (rear), bell, kickstand. It rolls and steers, brakes hold, the chain drives the rear wheel (freewheel ticks),
// the pedals stay level, the bell rings twice, and without its stand it falls over like every bike.
import { BALL, Wheels, clamp, parts, play, shapes } from './garage_util.js';

const RATIO = 1.9;   // teeth of the chain ring over teeth of the sprocket
const DING = { freq: 2310, type: 'sine', partials: [1, 0.55, 0.32, 0.16], db: 66, gain: 0.45, attack: 0.001, hold: 0, decay: 0.85 };

export default {
  name: 'bike',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; const p = (this.p = parts(sys, node)), R = hs.wheel ?? 0.3; this.j = null; this.off = []; this.ding = 0; this.tick = 0; this.level = false;
    this.front = { node: p.get('wheel_f'), R }; this.rear = { node: p.get('wheel_r'), R }; this.wheels = new Wheels(sys, node, [this.front, this.rear].filter((w) => w.node)); this.foot = null; this.down = hs.stand !== 'up';
  },
  dispose() { for (const f of this.off) f?.(); this.off.length = 0; },
  link() {
    if (this.j) return true; const of = (n) => { const x = this.p.get(n); return x ? this.sys.joints?.of?.(x) ?? null : null; }, crank = of('crank'); if (!crank || !this.wheels.ready()) return false;
    const j = (this.j = { crank, bl: of('brake_l'), br: of('brake_r'), bell: of('bell'), stand: of('kickstand'), pl: of('pedal_l'), pr: of('pedal_r') }), keep = (q, ev, fn) => { const f = q?.on(ev, fn); if (f) this.off.push(f); };
    this.foot = shapes(this.wheels.rec, BALL)[0] ?? null; this.leg(j.stand ? j.stand.value > 60 : this.down, true);
    keep(crank, 'change', () => { this.level = true; }); keep(j.bell, 'press', () => { this.ring(1); this.ding = 0.13; }); keep(j.stand, 'change', (v) => this.leg(v > 60)); return true;
  },
  ring(k) { const { sys } = this, at = this.p.get('bell') ?? this.node; try { sys.audio?.tone?.({ ...DING, at, freq: DING.freq * k }); } catch { /* no sound */ } },
  /** The foot of the stand carries only while the stand is out. */
  leg(on, first = false) { if (this.down === on && !first) return; this.down = on; this.foot?.setEnabled?.(on); if (!first) { this.wheels.rec?.body?.wakeUp?.(); play(this.sys, 'metal_tick', this.p.get('kickstand') ?? this.node, 0.5, on ? 0.8 : 0.95); } },
  fixed(h) {
    if (!this.link()) return; const { j, wheels, front, rear } = this; front.brake = j.bl ? clamp(j.bl.value / 14) : 0; rear.brake = j.br ? clamp(j.br.value / 14) : 0; wheels.fixed(h);
    // somebody turns the pedals of a bike that stands on its wheels: it goes ahead
    const turn = j.crank.v ?? 0; if (rear.grounded && turn > 0.4 && j.crank.hand && !rear.brake) { const b = wheels.rec.body, e = rear.node.matrixWorld.elements, l = Math.hypot(e[0], e[2]) || 1, x = -e[2] / l, z = e[0] / l, push = clamp(turn * RATIO * rear.R - rear.w * rear.R, 0, 1) * 55 * h; this.J ??= { x: 0, y: 0, z: 0 }; this.J.x = x * push; this.J.z = z * push; b.applyImpulse(this.J, true); wheels.moving = true; }
  },
  update(dt) {
    if (!this.link()) return; const { j, wheels, rear } = this; wheels.update(dt); if (this.ding > 0 && (this.ding -= dt) <= 0) this.ring(0.985);
    const w = rear.joint, c = j.crank;
    if (w && !rear.grounded) { const want = c.v * RATIO; if (want > 0.05 && w.v < want && rear.brake < 0.3) { w.v = want; w.wake?.(); } else if (w.v < -0.05 && !w.hand) { c.v = w.v / RATIO; c.wake?.(); } }          // chain
    else if (rear.rolled < 0) c.set(c.value + rear.rolled / RATIO);                                         // backwards the chain takes the pedals along
    const free = w ? (rear.grounded ? rear.w : w.v) - Math.max(0, c.v) * RATIO : 0;                         // the freewheel ticks, faster with more speed
    if (free > 0.6 && (this.tick -= dt * free) <= 0) { this.tick = 0.42; play(this.sys, 'knob_tick', rear.node, clamp(free / 26, 0.03, 0.16), 1.5); }
    if (this.level) { this.level = false; for (let i = 0; i < 2; i++) { const q = i ? j.pr : j.pl; if (q && !q.hand) q.set(-c.value % 360); } }
  },
  prompt(ev) { const n = ev?.part; return n === 'bell' ? 'Ring the bell' : n === 'kickstand' ? (this.down ? 'Fold the kickstand' : 'Put the kickstand down') : null; },
};
