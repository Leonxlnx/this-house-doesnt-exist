// Microwave: number keys, Start (30 seconds when nothing is set), Stop, power level, timer, clock, defrost, popcorn.
// Warms what stands inside, the plate turns, the lamp is on while it runs or the door is open. Opening the door pauses it.
import { ApplianceLamp, Beeper, COOK_SPEED, Hum, Led, THREE, Wires, clockText, hsOf, isMetal, mmss, ownBox, partsOf, play, propsIn, tap, thermalOf, worldBox } from './kitchen_util.js';

const NAMES = { start: 'start', stop: 'stop', power: 'power', timer: 'timer', clock: 'clock', plus30: 'plus30', defrost: 'defrost', popcorn: 'popcorn' };
const SAY = { stop: 'Clear', power: 'Power level', timer: 'Kitchen timer', clock: 'Show the time', plus30: 'Add 30 seconds', defrost: 'Defrost', popcorn: 'Popcorn' }, POWER = Array.from({ length: 10 }, (_, n) => `Power level ${n || 10}`), PRESS = POWER.map((_, n) => `Press ${n}`);
const RPM = 6, CATCH = { speed: 70 }, NONE = [], POWERS = [['Power']], TIMER = ['Timer'], COOK = ['Cook'], PAUSED = ['Paused'], box = new THREE.Box3(), inside = new THREE.Box3(), spot = new THREE.Vector3();
for (let i = 1; i < 10; i++) POWERS[i] = [`Power ${i}`];
/** Heating runs at half of COOK_SPEED: the time on the display is short enough already. EFFECT: share of the rated watts that arrive in a cup. */
const SPEED = COOK_SPEED / 2, EFFECT = 0.8;
const V = { x: 0, y: 0, z: 0 };
/** Water takes the microwaves, a dry dish hardly any. */
const DRY = 0.15;
/** A bag of popcorn: {"popcorn": true} on the prop, or its name says so. */
const DEFROST = ['Defrost'], POPCORN = ['Popcorn'], isPopcorn = (hs) => !!hs && (hs.popcorn === true || /popcorn/i.test(hs.name ?? ''));
/** 1:75 is a legal entry: 60 + 75 seconds. */
const seconds = (digits) => { const n = digits.padStart(4, '0'); return Number(n.slice(0, 2)) * 60 + Number(n.slice(2)); };
const entry = (d) => { const n = d.padStart(3, '0'); return `${Number(n.slice(0, -2))}:${n.slice(-2)}`; };

export default {
  name: 'microwave',
  always: true,                                                    // it goes on cooking while the person is upstairs, and what stands on the plate has to stay there
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.beeper = new Beeper(sys, node); const g = (n) => this.parts.get(n) ?? null; this.watts = hs.watts ?? 1100;
    this.door = g('door'); this.plate = g('turntable'); this.plateBox = this.plate ? ownBox(this.plate) : null; this.led = new Led(sys, g('display'), 512, 154);
    const l = g('light'); this.lamp = new ApplianceLamp(sys, l ? hsOf(sys, l).light?.group ?? 'microwave' : null, l, 0.5, [-0.17, 0, 0.04]); this.hum = new Hum(sys, 'microwave_hum', node); this.pops = 0;
    this.state = 'idle'; this.digits = ''; this.left = 0; this.power = 10; this.ask = null; this.word = null; this.wordT = 0; this.cook = 0; this.duty = 0; this.name = null; this.done = 0; this.t = 0; this.angle = 0; this.spinning = false; this.riders = []; this.places = new WeakMap(); this.ride = (rec) => { this.riders.push(rec); }; this.axle = new THREE.Vector3(); this.shift = 0; this.timerOnly = false; this.faceT = 0;
    for (let i = 0; i < 10; i++) this.wires.on(g(`key_${i}`), 'press', () => this.key(String(i))); for (const k in NAMES) this.wires.on(g(`key_${k}`), 'press', () => this.key(k));
    this.wires.on(g('door_btn'), 'press', () => this.openDoor()); this.wires.on(this.door, 'open', () => this.opened());
  },
  get doorOpen() { const j = this.wires.joint(this.door); return !!j && j.value > 1.5; },
  openDoor() { const j = this.wires.joint(this.door); if (!j) return; play(this.sys, 'microwave_door', this.door, 0.5); if (j.value < 45) j.target(88, { speed: 210 }); },
  /** The oven stops at once, the kitchen timer goes on. */
  opened() { this.done = 0; this.beeper.stop(); if (this.state === 'running' && !this.timerOnly) { this.state = 'paused'; play(this.sys, 'relay', this.node, 0.4); } },
  say(word, t = 2) { this.word = word; this.wordT = t; },

  // ---------------------------------------------------------------- keys
  key(k) {
    this.beeper.stop(); this.beeper.beep(0.3, 1.1); this.done = this.faceT = 0; this.word = null;
    if (/^\d$/.test(k)) { if (this.state === 'running') return; if (this.ask === 'power') { this.power = k === '0' ? 10 : Number(k); this.ask = null; this.say(`P ${this.power}`, 1.4); return; } if (this.state === 'paused') { this.state = 'idle'; this.left = 0; } this.digits = (this.digits + k).replace(/^0+/, '').slice(-4); return; }
    if (k === 'stop') { if (this.state === 'running') this.state = 'paused'; else this.clear(); return; }
    if (k === 'power') { if (this.state !== 'running') { this.ask = 'power'; this.digits = this.digits.slice(0, 4); this.say(`P ${this.power}`, 4); } return; }
    if (k === 'timer') { if (this.state === 'idle') { this.timerOnly = true; if (this.digits) this.start(); else this.say('0:00', 4); } return; }
    if (k === 'clock') { this.say(clockText(this.sys), 2.5); return; }
    if (k === 'defrost') { if (this.state === 'running') return; this.name = 'Defrost'; this.power = 3; this.left = this.digits ? seconds(this.digits) : 150; this.run(); return; }
    if (k === 'popcorn') { if (this.state === 'running') return; this.name = 'Popcorn'; this.power = 10; this.left = 135; this.run(); return; }
    if (k === 'plus30') { this.left = (this.state === 'idle' ? seconds(this.digits || '0') : this.left) + 30; this.left = Math.min(this.left, 5999); if (this.state !== 'running') this.run(); return; }
    if (k === 'start') this.start();
  },
  start() { if (this.state === 'running') { this.left = Math.min(this.left + 30, 5999); return; } if (this.state !== 'paused') this.left = this.digits ? seconds(this.digits) : 30; if (this.left > 0) this.run(); },
  run() { if (this.doorOpen && !this.timerOnly) { this.say('door', 2.2); this.beeper.row(2, 0.25, 0.4, 0.8); this.digits = ''; if (this.state !== 'paused') { this.state = 'paused'; this.cook = 0; } return; } if (this.state !== 'paused') this.cook = 0; this.state = 'running'; this.digits = ''; this.duty = 0; if (!this.timerOnly) play(this.sys, 'relay', this.node, 0.5); },
  clear() { this.state = 'idle'; this.digits = ''; this.left = 0; this.power = 10; this.ask = null; this.name = null; this.timerOnly = false; },
  finish() { if (!this.timerOnly) play(this.sys, 'relay', this.node, 0.4); this.clear(); this.done = 1; this.doneT = 0; this.beeper.row(3, 0.9, 0.7); },

  // ---------------------------------------------------------------- frame
  update(dt) {
    this.wires.link(); thermalOf(this.sys).update(); this.beeper.update(dt); const run = this.state === 'running', heats = run && !this.timerOnly;
    if (run) {
      if (heats && this.doorOpen) this.opened();
      else { this.left -= dt; if (heats) { this.cook += dt; this.duty = (this.duty + dt / 10) % 1; } if (this.left <= 0) this.finish(); }
    }
    // power levels work as in the real thing: full power for a part of every ten seconds
    const wave = heats && this.state === 'running' && this.duty < this.power / 10; this.hum.set(this.state === 'running' && heats ? (wave ? 0.42 : 0.2) : 0, wave ? 1 : 0.86);
    const d = this.wires.joint(this.door); if (d && d.value > 0.6 && d.value < 7 && !d.hand && !d.motor && Math.abs(d.velocity) < 30) d.target(0, CATCH);           // the two hooks pull the last bit
    this.turn(heats && this.state === 'running', dt); this.t += dt; if (this.t > 0.25) { this.load(); if (wave) this.warm(this.t); this.t = 0; }
    if (this.done) { this.doneT += dt; if (this.done < 4 && this.doneT > 45) { this.done++; this.doneT = 0; this.beeper.row(1, 1, 0.6); } }
    this.lamp.set((this.state === 'running' && heats) || this.doorOpen, 0.08); this.lamp.update(); if (this.wordT > 0) { this.wordT -= dt; if (this.wordT <= 0) { this.word = null; this.ask = null; if (this.state === 'idle' && !this.digits) this.timerOnly = false; } } if ((this.faceT -= dt) <= 0) { this.faceT = 0.08; this.face(); }
  },
  turn(on, dt) {
    const j = this.wires.joint(this.plate); if (!j) return;
    if (on && !this.spinning) { this.way = this.way === 1 ? -1 : 1; j.target(j.value + this.way * 36000, { speed: RPM * 6, hold: true }); this.spinning = true; }           // synchronous motors start either way round
    else if (!on && this.spinning) { this.spinning = false; j.target(j.value + this.way * 2, { speed: RPM * 4 }); }
  },
  /** What is in it now. */
  load() { this.riders.length = 0; if (!this.plate || (!this.spinning && this.state !== 'running')) return; worldBox(this.plate, this.plateBox, box); inside.copy(box); inside.max.y += 0.2; this.plate.getWorldPosition(this.axle); propsIn(this.sys, inside, this.ride); },
  /**
   * Things stand still on the plate: a cup at 6 turns a minute needs 0.004 g to stay on its circle. The contact solver lets it creep outwards by
   * 5 mm a second until it falls off, so every step puts it back on its place on the plate. What is really held back (by a wall, a hand) moves by
   * a whole step against the plate and gets a new place there.
   */
  fixed(h) {
    if (!this.spinning || !this.riders.length) return; const j = this.wires.joint(this.plate); if (!j?.A || Math.abs(j.v) < 0.01) return; const q = j.q * j.A.y, c = Math.cos(q), s = Math.sin(q);
    for (let i = 0; i < this.riders.length; i++) {
      const r = this.riders[i], b = r.body; if (r.held || !b?.isValid?.()) continue; let o = this.places.get(r); if (!o) this.places.set(r, (o = { x: 0, z: 0, new: true }));
      const t = b.translation(), x = t.x - this.axle.x, z = t.z - this.axle.z, X = o.x * c + o.z * s, Z = o.z * c - o.x * s, off = Math.hypot(X - x, Z - z);
      if (o.new || off > 0.5 * Math.abs(j.v) * h * Math.hypot(x, z) + 2e-5) { o.new = false; o.x = x * c - z * s; o.z = z * c + x * s; continue; } V.x = X + this.axle.x; V.y = t.y; V.z = Z + this.axle.z; b.setTranslation(V, true);
    }
  },
  warm(dt) {
    if (!this.plate) return; const th = thermalOf(this.sys); let all = 0, arc = false, corn = false;
    const list = this.riders; for (let i = 0; i < list.length; i++) { const rec = list[i]; all += this.take(th.add(rec, 0)); if (isPopcorn(rec.hs)) corn = true; if (isMetal(rec.mat)) { arc = true; rec.node.getWorldPosition(spot); spot.y += Math.min(rec.radius, 0.05); } } if (!all) return;
    // the things inside share the power by the water in them; with nothing wet inside most of it stays in the oven
    const joules = this.watts * EFFECT * dt * SPEED * Math.min(1, all) / all; for (let i = 0; i < list.length; i++) { const k = this.take(th.of(list[i])); th.add(list[i], joules * k, k === 1 ? 130 : 75); }
    if (arc && Math.random() < 0.6) { this.sys.fx?.sparks?.({ at: spot.clone(), count: 6, speed: 0.8, spread: 1.4, heat: 5200, life: 0.12 }); play(this.sys, 'electric_arc', this.node, 0.5 + 0.3 * Math.random(), 0.8 + 0.5 * Math.random()); }
    if (corn && this.cook > 40 && this.cook < 128 && Math.random() < dt * 9 * Math.sin((Math.PI * (this.cook - 40)) / 88)) { play(this.sys, 'popcorn_pop', this.node, 0.3 + 0.3 * Math.random(), 0.8 + 0.5 * Math.random()); this.pops++; }
  },
  /** Share of the microwaves: 1 for food and drinks. */
  take(h) { return (h.liquid?.litres ?? 0) > 0.005 || h.food ? 1 : DRY; },
  face() {
    const L = this.led, power = this.power < 10 ? POWERS[this.power] : NONE;
    if (this.word) L.show(this.word, '', this.ask === 'power' ? POWERS[0] : NONE); else if (this.state === 'running') L.show(mmss(this.left), '', this.timerOnly ? TIMER : this.name === 'Defrost' ? DEFROST : this.name ? POPCORN : COOK, power);
    else if (this.state === 'paused') { this.shift = (this.sys.time * 1.4) % 1 < 0.6; L.show(this.shift ? mmss(this.left) : '', '', PAUSED, power); } else if (this.digits) L.show(entry(this.digits), '', NONE, power); else if (this.done && this.done < 4) L.show('End'); else L.clock(this.sys, power);
  },

  // ---------------------------------------------------------------- hands
  interact(kind, ev) {
    if (kind !== 'use') return false; if (ev.joint && (ev.part === 'door_btn' || ev.part?.startsWith?.('key_'))) return tap(this.sys, ev.joint);           // E presses the key under the crosshair; with so many keys the hands would start to play on them
    if (ev.part === 'door') { const j = this.wires.joint(this.door); if (!j) return false; if (j.value < 20) { this.openDoor(); return true; } j.target(0, { speed: 190 }); return true; }
    return false;
  },
  prompt(ev) {
    const k = ev.part; if (k === 'door_btn' || (k === 'door' && !this.doorOpen)) return 'Open microwave'; if (k === 'door') return 'Close microwave'; if (!k?.startsWith?.('key_')) return null; const n = k.slice(4);
    if (n.length === 1) return (this.ask === 'power' ? POWER : PRESS)[n] ?? null; const run = this.state === 'running';
    if (n === 'start') return this.timerOnly && !run ? 'Start timer' : run ? 'Add 30 seconds' : 'Start microwave'; if (n === 'stop' && run) return this.timerOnly ? 'Stop timer' : 'Pause microwave'; return SAY[n] ?? null;
  },
  dispose() { this.lamp.dispose(); this.wires.dispose(); this.hum.stop(); this.led.dispose(); },
};
