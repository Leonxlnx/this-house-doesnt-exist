// Electric wall oven with touch keys: Bake, Broil, Convection, up, down, Start, Cancel, Timer, Light. Rods glow, a fan runs, it beeps when it is hot.
// Choose a mode (350 °F by itself), change it with up and down, press Start. Start alone means Bake 350.
import { ApplianceLamp, Beeper, C, F, Hum, Led, Wires, clamp, ease, hsOf, mmss, partsOf, thermalOf } from './kitchen_util.js';
import { Oven } from './kitchen_oven.js';

const MODES = { bake: { name: 'Bake', choose: 'Choose bake', start: 'Start baking', set: 350, min: 170, max: 550, step: 5 }, convection: { name: 'Convection', choose: 'Choose convection', start: 'Start convection', set: 325, min: 170, max: 550, step: 5 }, broil: { name: 'Broil', choose: 'Choose broil', start: 'Start broiling', set: 2, min: 1, max: 2, step: 1 } };
const HOT = ['Hot'], NONE = [];
const KEYS = ['bake', 'broil', 'convection', 'light', 'timer', 'down', 'up', 'cancel', 'start'];

export default {
  name: 'wall_oven',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.beeper = new Beeper(sys, node); const g = (n) => this.parts.get(n) ?? null;
    this.oven = new Oven(sys, node, this.parts, this.wires, { top: [g('element_top')], bottom: [g('element_bottom')], glow: 980, watts: 45 }); this.oven.onReady = () => this.beeper.row(this.oven.mode === 'broil' ? 1 : 3, 0.55, 0.45);
    this.led = new Led(sys, g('display'), 640, 200); const l = g('oven_light'); this.lamp = new ApplianceLamp(sys, l ? hsOf(sys, l).light?.group ?? 'wall_oven' : null, l, 0.66, [0, -0.23, -0.12]); this.lampOn = false;
    this.edit = null; this.value = 0; this.idle = 0; this.set = 0; this.timer = 0; this.timing = false; this.hold = 0; this.rung = 0; this.wind = 0; this.faceT = 0; this.fan = new Hum(sys, 'oven_fan', node);
    for (const k of KEYS) this.wires.on(g(`btn_${k}`), 'press', () => this.key(k));
    this.up = g('btn_up'); this.down = g('btn_down'); this.wires.on(g('oven_door'), 'open', () => this.oven.opened());
  },
  key(k) {
    this.beeper.stop(); this.beeper.beep(0.22, 1.15); this.idle = this.faceT = 0; this.rung = 0; const o = this.oven;
    if (k === 'light') this.lampOn = !this.lampOn;
    else if (MODES[k]) { this.edit = k; this.value = MODES[k].set; }
    else if (k === 'timer') { if (this.edit === 'timer') this.start(); else { this.edit = 'timer'; this.value = Math.ceil(this.timer / 60); } }
    else if (k === 'up' || k === 'down') { this.hold = -0.45; this.step(k === 'up' ? 1 : -1); }
    else if (k === 'start') this.start();
    else if (k === 'cancel') { if (this.edit) this.edit = null; else if (o.on) o.set('off'); else if (this.timing) { this.timing = false; this.timer = 0; } }          // the oven first: heat is what somebody wants to stop
  },
  step(s) {
    if (!this.edit) { if (this.oven.on) { this.edit = this.oven.mode; this.value = this.set; } else { this.edit = 'bake'; this.value = 350; return; } }
    if (this.edit === 'timer') { this.value = clamp(this.value + s, 0, 99); return; } const m = MODES[this.edit]; this.value = clamp(this.value + s * m.step, m.min, m.max);
  },
  start() {
    if (this.edit === 'timer') { this.timer = this.value * 60; this.timing = this.timer > 0; this.edit = null; return; }
    if (!this.edit) { if (this.oven.on) return; this.edit = 'bake'; this.value = 350; } this.set = this.value; this.oven.set(this.edit, this.edit === 'broil' ? C(this.value === 2 ? 550 : 450) : C(this.value)); this.edit = null;
  },
  fixed() { this.oven.fixed(); },
  update(dt) {
    this.wires.link(); thermalOf(this.sys).update(); this.oven.update(dt); this.beeper.update(dt);
    const up = this.wires.joint(this.up)?.isPressed, down = this.wires.joint(this.down)?.isPressed; if (up || down) { this.idle = 0; this.hold += dt; while (this.hold > 0.11) { this.hold -= 0.11; this.step(up ? 1 : -1); } } else this.hold = -0.45;
    if (this.edit && (this.idle += dt) > 12) this.edit = null;
    if (this.timing && (this.timer -= dt) <= 0) { this.timing = false; this.timer = 0; this.rung = 6; this.beeper.row(5, 0.5, 0.6); } this.rung = Math.max(0, this.rung - dt);
    // convection fan while cooking, and the quiet cooling fan until the oven is no longer hot
    const o = this.oven, speed = o.on && o.mode === 'convection' && !o.open ? 1 : o.on || o.T > 95 ? 0.45 : 0; this.wind = ease(this.wind, speed, dt, 0.8); this.fan.set(this.wind > 0.02 ? 0.5 * this.wind : 0, 0.6 + 0.4 * this.wind);
    this.lamp.set(this.lampOn || o.open, 0.15); this.lamp.update(); if ((this.faceT -= dt) <= 0) { this.faceT = 0.08; this.face(); }
  },
  face() {
    const o = this.oven, left = [], right = []; if (this.timing && this.edit !== 'timer') right.push(`Timer ${mmss(this.timer)}`);
    if (this.edit) {
      const off = Math.floor(this.idle * 2.5) % 2 === 1; if (this.edit === 'timer') { this.led.show(off ? '' : `${this.value}:00`, '', ['Timer'], ['Press start']); return; }
      this.led.show(off ? '' : this.edit === 'broil' ? (this.value === 2 ? 'HI' : 'LO') : String(this.value), this.edit === 'broil' || off ? '' : '°F', [MODES[this.edit].name], ['Press start']); return;
    }
    if (this.rung > 0) { this.led.show('End', '', ['Timer'], right); return; }
    if (!o.on) { if (this.timing) this.led.show(mmss(this.timer), '', ['Timer']); else this.led.clock(this.sys, o.T > 65 ? HOT : NONE); return; }
    left.push(MODES[o.mode].name); if (!o.ready) left.push('Preheating'); if (o.mode === 'broil') { this.led.show(this.set === 2 ? 'HI' : 'LO', '', left, right); return; }
    const now = Math.max(100, Math.round(F(o.T) / 5) * 5); this.led.show(String(o.ready || now >= this.set ? this.set : now), '°F', left, right);
  },
  interact(kind, ev) { return kind === 'use' && ev.part === 'oven_door' ? this.oven.useDoor() : false; },
  prompt(ev) {
    const k = ev.part?.startsWith?.('btn_') ? ev.part.slice(4) : null; if (!k) return null;
    if (k === 'light') return this.lampOn ? 'Switch off oven light' : 'Switch on oven light'; if (k === 'start') return this.edit === 'timer' ? 'Start timer' : this.edit ? MODES[this.edit].start : this.oven.on ? null : 'Start baking at 350 °F';
    if (k === 'cancel') return this.edit ? 'Cancel' : this.oven.on ? 'Turn off oven' : this.timing ? 'Stop timer' : null; if (k === 'up') return this.edit === 'timer' ? 'One minute more' : 'Hotter'; if (k === 'down') return this.edit === 'timer' ? 'One minute less' : 'Cooler';
    return MODES[k] ? MODES[k].choose : k === 'timer' ? 'Set timer' : null;
  },
  dispose() { this.lamp.dispose(); this.wires.dispose(); this.oven.dispose(); this.fan.stop(); this.led.dispose(); },
};
