// Heating and cooling: a thermostat with a dead band, a furnace in the garage, an air conditioner outside, and what one notices of them in the rooms.
// It is July (cook/FAMILY.md): the thermostat stands at 74 and cools. The room warms up by itself, the thermostat clicks, the compressor outside
// starts, the blower of the furnace pushes air through the ducts, and it comes out of the registers near the person: a soft rush, a draft (sys.fx.windAt feels it: flames, steam, falling paper), the curtain in front of the window
// moves, a sheet of paper that lies in the stream lifts off. The ducts tick while they get warm and again while they cool down.
// The rings of both thermostats are read: one click (10 degrees, clockwise is warmer) is one degree F. Turn it down and the relay clicks and the machine
// starts, turn it up and it stops. In code: sys.life.climate.set = 72, .mode = 'cool' | 'heat' | 'off'. With 'heat' the furnace draws, lights and burns.
import { B, THREE, Voice, between, ease, eye, irregular, isDay, isNight, lifeOf, say, clamp, hsOf, outside, things } from './life_common.js';

/** Registers of the shell (blender/shell/interior.py REGISTERS and loft), Blender metres, and where they blow: up from the floors downstairs, down from the ceilings upstairs, in the loft level out of the knee walls (0 and the Blender y of the direction). */
const VENTS = [
  [2.30, 0.36, 0, 1], [0.36, 2.40, 0, 1], [5.98, 11.42, 0, 1], [11.90, 11.42, 0, 1], [14.00, 11.42, 0, 1], [15.62, 10.60, 0, 1], [14.60, 2.92, 0, 1], [10.50, 0.36, 0, 1], [13.80, 0.40, 0, 1], [4.98, 1.35, 0, 1],
  [3.05, 2.06, 6.79, 0, 1], [5.40, 9.74, 6.79, 0, -1], [10.60, 9.74, 6.79, 0, -1],
  [2.80, 11.28, 6.14, -1], [0.52, 9.10, 6.14, -1], [0.50, 3.75, 6.14, -1], [2.30, 0.50, 6.14, -1], [7.00, 11.28, 6.14, -1], [10.30, 11.28, 6.14, -1], [14.10, 11.28, 6.14, -1], [11.20, 0.52, 6.14, -1], [14.20, 0.52, 6.14, -1],
];
const FURNACE = [17.2, 7.7, 0.2], CONDENSER = [23.76, 7.20, 0.3], THERMOSTAT = [9.02, 4.86, 1.50], RETURNS = [[4.66, 4.10, 0.33], [15.05, 4.86, 3.76]], SET = 74;            // the return air grilles: foyer and upstairs hall
const SPIN = 2 * Math.PI * 6.3;                              // rad/s of the condenser fan. A real one makes 14 turns a second; with three blades and 60 pictures a second that would seem to stand or run backwards
const SLOTS = 3;                                             // so many registers are heard and felt at once
const BAND = 0.6, DRIFT = [0.0030, 0.0055], PUSH = 0.014;    // degrees F to each side; per second alone: four to seven minutes between two runs on a hot afternoon, at night three times as long; with the machine: two minutes
const OUT = 1.7;                                             // m/s in front of a register, a 6 inch duct with 100 cubic feet per minute through 0.043 m2 of louvres
const _p = new THREE.Vector3(), _i = new THREE.Vector3(), HALF = { x: 0.75, y: 0.5, z: 0.75 };

export default {
  name: 'life_air', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.state = 'off'; this.t = 0; this.blow = 0; this.goal = 0; this.look = 0; this.lift = 1; this.ticks = 0; this.tick = 0; this.drift = between(this.r, ...DRIFT);
    const set = SET; this.climate = this.life.climate = { mode: 'cool', set, T: set + BAND * 0.7 };                     // so the first run begins within a minute after somebody came in
    this.vents = VENTS.map(([x, y, z, up, side = 0]) => ({ at: B(x, y + side * 0.08, z + up * 0.06), up, side: -side, slot: null })); this.rings = new Map(); this.cold = 0; const spot = (a) => { const n = new sys.THREE.Object3D(); B(...a, n.position); node.add(n); return n; };
    this.slots = Array.from({ length: SLOTS }, (_, i) => { const n = spot([0, 0, -50]); return { n, vent: null, next: null, k: 0, said: 0, air: null, voice: new Voice(sys, 'hvac', n), ev: { id: `life_vent_${i}`, kind: 'window', node: n, open01: 0 } }; });
    this.fire = spot(FURNACE); this.unit = spot(CONDENSER); this.wall = spot(THERMOSTAT); this.backs = RETURNS.map((p) => new Voice(sys, 'hvac', spot(p))); this.draw = new Voice(sys, 'hood_fan', this.fire, 46); this.flame = new Voice(sys, 'gas_flame', this.fire, 48); this.comp = new Voice(sys, 'transformer', this.unit, 57); this.fan = new Voice(sys, 'hood_fan', this.unit, 58);
    this.push = (rec) => { if (rec.held || rec.mass > 0.03 || this.lifted >= 4) return; const far = rec.p1 ? rec.p1.distanceTo(this.from) : 0.4, k = this.blow * Math.exp(-far * far * 2.4); if (k < 0.25) return; this.lifted++; const m = rec.mass; _i.set((this.r() - 0.5) * 0.34 * m, (0.22 + 0.4 * this.r()) * k * this.up * m, (this.r() - 0.5) * 0.34 * m); if (this.up <= 0) _i.y = 0.12 * m; if (this.up === 0) _i.z += 0.3 * k * this.side * m; sys.physics.impulse(rec.node, _i); };       // 0.15 m/s is what a sheet needs before the air of the fx module carries it on
  },
  dispose() { for (const s of this.slots) { this.tell(s, 0); s.air?.dispose?.(); s.voice.stop(); } for (const v of [...this.backs, this.draw, this.flame, this.comp, this.fan]) v.stop(); },
  get running() { return this.state !== 'off'; },
  /** What somebody turned the rings to. A ring counts from the moment it is seen to move, the last one that was turned wins. */
  dials() {
    const l = things(this.sys, 'thermostats', (e) => !!e.hs?.joint && /thermostat/i.test(`${e.hs.name ?? ''} ${e.id ?? ''}`)); if (l.length === 0 || !this.sys.joints?.of) return;
    for (let i = 0; i < l.length; i++) { const j = this.sys.joints.of(l[i].node); if (!j) continue; const v = Math.round(j.value / 10); if (!this.rings.has(l[i].node)) this.rings.set(l[i].node, 0); if (v === this.rings.get(l[i].node)) continue; this.rings.set(l[i].node, v); this.climate.set = clamp(SET + v, 60, 88); l[i].node.getWorldPosition(this.wall.position); }
    const f = things(this.sys, 'furnace', /furnace|air.?handler/i)[0]; if (f && f !== this.made) { this.made = f; if (f.node.parent) f.node.getWorldPosition(this.fire.position); }
  },

  // ---------------------------------------------------------------- thermostat and machine
  update(dt) {
    const c = this.climate, heat = c.mode === 'heat', out = isDay(this.sys) ? 1 : isNight(this.sys) ? 0.35 : 0.65, warm = this.state === 'burn' || this.state === 'blow'; this.t += dt;
    c.T += (heat ? -1 : 1) * this.drift * out * dt + (warm && this.t > 6 ? (this.heat ? 1 : -1) * PUSH * dt : 0);
    if (this.state === 'off') { if (c.mode !== 'off' && (heat ? c.T < c.set - BAND : c.T > c.set + BAND)) this.begin(heat); }
    else if (warm && (c.mode === 'off' || heat !== this.heat || (this.heat ? c.T > c.set + BAND : c.T < c.set - BAND))) this.stop();
    else if (this.state === 'draw' && this.t > 7) { this.state = 'burn'; this.t = 0; say(this.sys, 'gas_ignite', this.fire, 0.4); say(this.sys, 'gas_whoosh', this.fire, 0.6); this.ticks = 9; this.tick = 6; }
    else if (this.state === 'burn' && this.t > 16) { this.state = 'blow'; this.t = 0; this.goal = 1; }                                                       // the blower waits until the heat exchanger is warm: nobody wants cold air first
    else if (this.state === 'after' && this.t > (this.heat ? 32 : 9)) { this.state = 'off'; this.goal = 0; this.drift = between(this.r, ...DRIFT); say(this.sys, 'relay', this.wall, 0.14); if (this.heat) { this.ticks = 12; this.tick = 3; } }
    if (this.ticks > 0 && (this.tick -= dt) <= 0) { this.ticks--; this.tick = irregular(this.r, 5, 0.6, 16); this.duct(); }
    if ((this.read = (this.read ?? 0) - dt) <= 0) { this.read = 0.6; this.dials(); }
    this.machine(dt); this.rooms(dt);
  },
  begin(heat) { this.heat = heat; this.t = 0; say(this.sys, 'relay', this.wall, 0.2); if (heat) this.state = 'draw'; else { this.state = 'blow'; this.goal = 1; say(this.sys, 'relay', this.unit, 0.9, 0.7); } },
  stop() { if (this.state === 'off') return; if (this.heat) say(this.sys, 'gas_off', this.fire, 0.4); this.state = 'after'; this.t = 0; say(this.sys, 'relay', this.wall, 0.16); },
  machine(dt) {
    const run = this.state !== 'off', hot = this.heat && (this.state === 'burn' || this.state === 'blow'), cool = !this.heat && this.state === 'blow'; this.blow = ease(this.blow, this.goal, dt, this.goal > this.blow ? 2.4 : 3.6); if (this.goal === 0 && this.blow < 0.01) this.blow = 0;
    this.draw.set(run && this.heat && this.state !== 'after' ? 0.4 : 0, 0.8); this.flame.set(hot ? 0.45 : 0, 0.85); this.cold = ease(this.cold, cool ? 1 : 0, dt, 1.4); this.comp.set(this.cold > 0.02 ? 0.5 * this.cold : 0, 1); this.fan.set(this.cold > 0.02 ? 0.5 * this.cold : 0, 0.55 + 0.3 * this.cold);
    const e = eye(this.sys); for (let i = 0; i < this.backs.length; i++) { const b = this.backs[i]; b.set(this.blow > 0.05 && b.at.position.distanceToSquared(e) < 64 ? 0.4 * this.blow : 0, 0.8 + 0.12 * this.blow); }
    // the fan under the grille of the condenser; only for somebody who stands outside near it, because a thing that turns has its shadow drawn again in every picture
    if (this.cold > 0.02 && this.unit.position.distanceToSquared(e) < 400 && outside(this.sys)) { if (!this.rotor?.parent) this.rotor = this.sys.find?.('ac_fan') ?? null; const n = this.rotor?.node ?? this.rotor; if (n?.rotation) n.rotation.set(0, (n.rotation.y - SPIN * this.cold * dt) % (2 * Math.PI), 0); }
  },
  /** Sheet metal that grows or shrinks lets go with a tick, somewhere in the walls near the person. */
  duct() { const v = this.nearest(null, 9); if (!v) return; _p.copy(v.at); _p.y += v.up > 0 ? -0.35 : 0.3 + 0.2 * v.up; _p.x += (this.r() - 0.5) * 2.4; say(this.sys, 'metal_tick', _p, 0.12 + 0.3 * this.r(), 0.65 + 0.4 * this.r()); },

  // ---------------------------------------------------------------- registers near the person
  nearest(but, limit = 14) { const e = eye(this.sys); let best = null, d = limit * limit; for (let i = 0; i < this.vents.length; i++) { const v = this.vents[i]; if (v.slot && v.slot !== but) continue; const q = v.at.distanceToSquared(e) * (v.slot === but && but ? 0.6 : 1); if (q < d && this.serves(v, e)) { d = q; best = v; } } return best; },
  /** Is the register on the floor of the person? One in the floor lies below the eye, one in the ceiling above it, one in a knee wall about a metre and a half below. */
  serves(v, e) { const h = e.y - v.at.y; return v.up < 0 ? h < 0.4 && h > -3 : h > -0.4 && h < 3; },
  rooms(dt) {
    if ((this.look -= dt) <= 0) { this.look = 0.5; for (let i = 0; i < SLOTS; i++) { const s = this.slots[i], v = this.blow > 0 ? this.nearest(s) : null; if (v !== s.vent) { if (s.next) s.next.slot = null; s.next = v; if (v) v.slot = s; } else if (s.next) { s.next.slot = null; s.next = null; if (v) v.slot = s; } } }
    for (let i = 0; i < SLOTS; i++) {
      const s = this.slots[i], leave = s.next !== null || this.blow === 0; s.k = ease(s.k, leave ? 0 : 1, dt, 0.35);
      if (leave && s.k < 0.03 && (s.vent || s.next)) { if (s.said !== 0) this.tell(s, 0); s.k = 0; if (s.vent && s.vent.slot === s) s.vent.slot = null; s.vent = s.next; s.next = null; if (s.vent) { s.vent.slot = s; s.n.position.copy(s.vent.at); s.n.updateWorldMatrix(true, false); s.air ??= this.sys.fx?.draft?.({ at: s.n, dir: [0, 1, 0], speed: OUT, radius: 0.75, level: 0 }) ?? null; s.air?.dir?.set?.(0, s.vent.up, s.vent.side); } }
      const l = s.vent ? this.blow * s.k : 0; if (s.air) s.air.level = l; s.voice.set(0.5 * l, 0.9 + 0.12 * l); if (Math.abs(l - s.said) > 0.06 || (l === 0 && s.said !== 0)) this.tell(s, l);
    }
    if (this.blow > 0.4 && (this.lift -= dt) <= 0) { this.lift = irregular(this.r, 1.4, 0.4, 4); this.flutter(); }
  },
  /** curtain.js listens to windows: a register under it is a window that is open a hand wide. */
  tell(s, l) { s.said = l; s.ev.open01 = clamp(l * 0.42); this.sys.events?.emit?.('opening', s.ev); },
  /** Light sheets in the stream of one of the registers. */
  flutter() {
    const P = this.sys.physics, s = this.slots[Math.floor(this.r() * SLOTS)]; if (!P?.inside || !s.vent || s.k < 0.6) return; if (s.vent.up <= 0 && s.vent.at.distanceToSquared(eye(this.sys)) > 30) return;
    this.from = s.vent.at; this.up = s.vent.up; this.side = s.vent.side; this.lifted = 0; _p.copy(s.vent.at); _p.y += s.vent.up > 0 ? 0.35 : s.vent.up < 0 ? -0.5 : 0; _p.z += s.vent.side * 0.6; P.inside(_p, HALF, this.push);
  },
};
