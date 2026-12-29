// Showers. kind 'tub': one lever that first opens and then gets warmer, a spout, and the pin on it that sends the water up to the head and falls back
// when the water is off. kind 'thermostat': one handle for the temperature with a stop at 100 F, one for the flow: off, rain head, hand shower. The
// hand shower comes off its slide bar with its hose. Hot water needs some seconds, then it steams and the room gets damp; heads drip after they are shut.
// The valve of the hall bath drips every few seconds until somebody turns it hard shut (cook/FAMILY.md).
import { Hum, THREE, Wires, clamp, ease, hsOf, lerp, partsOf, play, smooth, thermalOf } from './kitchen_util.js';
import { Drips, HOSES, HandShower, Rinse, airOf, offSight, warm, washed } from './bath_util.js';

const COLD = 14, HOT = 50, PIPE = 0.8, SPOUT = 0.30, HEAD = 0.115, HAND = 0.105;                 // °C; litres of cold water in the pipe; litres per second
const STOP = 78, COMFORT = 72, RAIN_AT = 82, HAND_AT = 168, LEAKS = /hall/;
const HOLD = { hold: true, speed: 0.12 }, FALL = { speed: 0.09 };
/** Degrees Celsius for a turn of the thermostat: 75 degrees of the handle are the engraved 100 F. */
export const degreesAt = (v) => (v < 75 ? lerp(15, 38, clamp((v + 45) / 120)) : lerp(38, 49, clamp((v - 75) / 150)));
/** The lever of the tub valve: flow 0..1 and mixture 0..1. */
export const leverAt = (v) => ({ flow: smooth(6, 34, v), mix: clamp((v - 32) / 128) });
/** The flow handle of the thermostat: share of the rain head and of the hand shower. */
export const sharesAt = (v) => ({ rain: v < 92 ? smooth(8, 74, v) : 1 - smooth(92, 100, v), hand: smooth(102, 160, v) });

export default {
  name: 'shower',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (k) => this.parts.get(k) ?? null; this.kind = hs.kind ?? (g('handle_flow') ? 'thermostat' : 'tub'); this.g = g; this.lever = g('lever'); this.pin = g('diverter'); this.temp = g('handle_temp'); this.turn = g('handle_flow'); this.outlet = g('outlet'); this.nose = g('shower_outlet');
    this.flow = this.rain = this.hand = 0; this.mix = 0; this.C = this.warmth = COLD; this.drawn = 0; this.tap = this.rose = null; this.up = false; this.past = false; this.idle = 9; this.told = false; this.hard = 0; this.look = this.nose ? hsOf(sys, this.nose) : {}; const id = `${hs.id ?? ''} ${node.userData?.id ?? ''} ${node.name}`;
    this.drip = new Drips(sys, this.nose, { radius: (this.look.radius ?? 0.05) * 0.8, drops: this.look.rain ? 26 : 17 }); this.tail = new Drips(sys, this.outlet, { radius: 0.006, drops: 9 }); if (this.kind === 'tub' && (hs.drips ?? LEAKS.test(id))) this.tail.every = [4, 7];
    const head = g('hand_shower'); this.shower = null; if (head) { const s = Math.sign(this.g('slider')?.position.x ?? 1) || 1, rim = hs.rim ?? 0.03; this.shower = new HandShower(sys, node, { head, outlet: g('hand_outlet'), hose: g('hose'), path: HOSES.thermostat(rim, s), max: HAND, jets: 56, tell: (e) => this.wash(e) }); }
    this.rinse = new Rinse(sys, node, (e) => this.wash(e)); this.stop = g('safety_stop'); this.gully = undefined; this.runs = 0;
    this.air = airOf(sys, this.room?.id ?? this.room);
  },
  get running() { return this.flow + this.rain + this.hand > 0; },
  /** What the handles say. */
  valves(dt) {
    const J = (n) => this.wires.joint(n);
    if (this.kind === 'thermostat') {
      const t = J(this.temp), v = J(this.turn); if (t) { if (!this.told) { this.told = true; t.set(COMFORT); } const full = 225 * t.unit, stop = STOP * t.unit; if (t.value < STOP - 2 && !(t.motor?.to > stop)) this.past = false; const at = t.value > STOP - 1.5; if (this.held && !t.hand && at) this.past = true; this.held = !!t.hand; t.hi = this.past ? full : stop; }                  // the stop gives way for a hand that lets go once and turns on
      const s = sharesAt(v?.value ?? 0); this.rain = s.rain * HEAD * 1.25; this.hand = s.hand * HAND; this.flow = 0; const C = degreesAt(t?.value ?? COMFORT); this.want = C; this.mix = clamp((C - COLD) / (HOT - COLD)); return;
    }
    const l = J(this.lever), p = J(this.pin), x = leverAt(l?.value ?? 0), on = x.flow > 0; this.mix = x.mix; this.want = lerp(COLD, HOT, x.mix);
    if (p) { const down = p.motor && p.motor.to < 0.4 * p.hi; if (on && p.value > 0.6 * p.max && !down) this.up = true; if (!on || down || (p.hand && p.value < 0.4 * p.max)) this.up = false; if (this.up && !p.hand && !(p.motor?.hold)) p.target(p.max, HOLD); if (!this.up && !p.hand && p.value > 0.0004 && !(p.motor && (p.motor.to < 1e-4 || (on && !p.motor.hold)))) p.target(0, FALL); }                                                                                    // the pressure holds the pin up
    this.rain = this.up ? x.flow * HEAD : 0; this.flow = this.up ? x.flow * 0.006 : x.flow * SPOUT; this.hand = 0;
    if (this.tail.every && l?.hand && !on && l.hand.q < l.lo - 0.01) { this.hard += dt; if (this.hard > 0.35) { this.tail.every = null; play(this.sys, 'valve_click', this.lever, 0.4, 0.7); } } else this.hard = 0;
  },
  update(dt) {
    this.wires.link(); const was = this.running; this.valves(dt); const all = this.flow + this.rain + this.hand, on = all > 0, fx = this.sys.fx; thermalOf(this.sys).update();
    if (on) this.drawn = Math.min(this.drawn + all * (0.25 + 0.75 * this.mix) * dt, PIPE * 1.3); else this.drawn = Math.max(0, this.drawn - (PIPE * dt) / 260); this.C = lerp(COLD, this.want ?? COLD, smooth(PIPE * 0.35, PIPE, this.drawn)); this.warmth = ease(this.warmth, on ? this.C : COLD + 8, dt, on ? 0.9 : 40);
    const steam = smooth(36, 47, this.warmth) * 0.75; if (on) this.air.add(all * dt, warm(this.warmth));
    if (fx) {
      if (this.flow > 0 && this.outlet) this.tap ??= fx.water?.({ from: this.outlet, dir: '-z', radius: hsOf(this.sys, this.outlet).radius ?? 0.0105, flow: 0, air: 0.35, rough: 0.4, onHit: (e) => this.wash(e) }) ?? null; if (this.tap) { this.tap.flow = this.flow; this.tap.hot = this.flow > 0.02 ? steam : 0; }
      if (this.rain > 0 && this.nose) this.rose ??= fx.shower?.({ from: this.nose, dir: '-z', radius: this.look.radius ?? 0.045, jets: this.look.jets ?? 68, spread: this.look.rain ? 0.035 : 0.15, speed: this.look.rain ? 2.3 : 4.1, drop: this.look.rain ? 0.00125 : 0.0010, max: this.look.rain ? HEAD * 1.25 : HEAD, level: 0 }) ?? null; if (this.rose) { this.rose.level = this.rain / this.rose.max || 0; this.rose.hot = steam; }
    }
    if (this.kind === 'thermostat') this.away(dt, on); this.rinse.update(dt, this.rose, this.nose, this.rain); this.shower?.update(dt, this.hand / HAND, steam);
    if (was && !on) { play(this.sys, 'valve_click', this.lever ?? this.turn, 0.25); this.drip.start(this.wet === 'head' ? 1 : 0); this.tail.start(1); } if (on) { this.wet = this.rain > 0 ? 'head' : this.wet === 'head' && this.idle < 1 ? 'head' : 'spout'; this.idle = 0; this.drip.stop(); if (this.flow > 0.02) this.tail.stop(); } else this.idle += dt;
    if (!on) { this.drip.update(dt); this.tail.update(dt); }
  },
  /** A shower one walks into has a drain in its floor (shower_walkin): the water runs off there, and a little longer than the shower. */
  away(dt, on) {
    if (this.gully === undefined) { if (!on) return; this.gully = null; const at = this.node.getWorldPosition(new THREE.Vector3()), p = new THREE.Vector3(); let best = 2.5; this.sys.scene?.traverse((n) => { const s = n.userData?.hs; if (!(typeof s === 'string' ? s.includes('floor_drain') : s?.fx === 'floor_drain')) return; const d = n.getWorldPosition(p).distanceTo(at); if (d < best) { best = d; this.gully = new Hum(this.sys, 'drain', n); } }); }
    const h = this.gully; if (!h || (!on && !(h.gain > 0))) return; this.runs = clamp(this.runs + (on ? dt / 2.5 : -dt / 5)); h.set(this.runs > 0 ? 0.03 + 0.17 * this.runs : 0, 1.3);
  },
  wash(e) { washed(this.sys, e, this.warmth); },

  // ---------------------------------------------------------------- hands
  /** The button in the neck of the handle: far too small for a collider, the line of sight decides. */
  onStop(ev) { return ev.part === 'safety_stop' || ((ev.part === 'handle_temp' || !ev.part) && !!this.stop && offSight(this.sys, ev.point, this.stop) < 0.007); },
  interact(kind, ev) {
    if (this.shower?.interact(kind, ev)) return true; if (kind !== 'use') return false;
    if (this.onStop(ev)) { const j = this.wires.joint(this.temp); this.past = true; if (j) { j.hi = 225 * j.unit; if (j.value < STOP + 2) j.target(135, { speed: 130 }); } play(this.sys, 'button_down', this.stop ?? this.node, 0.3); return true; }          // the thumb on the button, and the handle goes past the mark
    if (ev.part === 'handle_flow') { const j = this.wires.joint(this.turn); if (!j) return false; const v = j.motor ? j.motor.to / j.unit : j.value; j.target(v < 20 ? RAIN_AT : v < 100 && this.shower ? HAND_AT : 0, { speed: 200 }); return true; }
    if (ev.part === 'handle_temp') { const j = this.wires.joint(this.temp); if (!j) return false; const v = j.motor ? j.motor.to / j.unit : j.value, to = v < COMFORT - 8 ? COMFORT : v < STOP + 2 ? 135 : 12; if (to > STOP) { this.past = true; j.hi = 225 * j.unit; } j.target(to, { speed: 130 }); return true; }
    return false;
  },
  prompt(ev) {
    const s = this.shower?.prompt(ev); if (s) return s; const n = ev.part, j = ev.joint; if (this.onStop(ev)) return 'Press to go hotter than 100 °F';
    if (n === 'lever') return (j?.value ?? 0) > 6 ? (this.up ? 'Turn off the shower' : 'Turn off water') : 'Turn on water'; if (n === 'diverter') return this.up ? 'Send the water to the tub' : 'Send the water to the shower';
    if (n === 'handle_flow') { const v = j?.value ?? 0; return v < 20 ? 'Turn on the rain shower' : v < 100 && this.shower ? 'Switch to the hand shower' : 'Turn off the shower'; } if (n === 'handle_temp') return 'Hotter or colder'; return null;
  },
  dispose() { this.wires.dispose(); this.tap?.dispose?.(); this.rose?.dispose?.(); this.shower?.dispose(); this.gully?.stop(); },
};
