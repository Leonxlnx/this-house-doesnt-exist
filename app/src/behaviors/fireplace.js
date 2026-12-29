// Gas fireplace: {"behavior":"fireplace","group":"<light group>"} on the root; a toggle with part "switch", empties {"fx":"fire", i} along the
// burner, parts "embers" and "logs". The wall switch, or a click on the glass, opens the valve: the igniter ticks, the gas catches, the flames
// grow and the embers start to glow over half a minute. The light on the walls flickers with the flames (light group, baked).
const TICKS = [0.25, 0.65, 1.05], CATCH = 1.3;   // seconds after the switch: sparks of the igniter, the moment the gas burns
const WARM = 1 / 28, COOL = 1 / 14;              // glow of the embers per second
const RATE = 1 / 20;                             // the light changes 20 times a second: enough for fire, cheap for the light probes
// By day the eye is shut down for the garden: the light of the flames on wall, bricks and table is hardly seen then, the flames themselves are. With all of it the room was orange in the afternoon.
const DAY = 0.5;                                 // share of the fader that is taken away in full daylight (a quarter of the light is left), nothing in the evening
const BODY = 3.8, BODY_DAY = 12;                  // how bright the flames may get in the picture (uKnee in fx/shading.js) after dark and by day: with 3.8 they were a faint breath before the bricks in the afternoon
const TAU = Math.PI * 2;

/** Slow wandering noise, -1..1. */
const wander = (t, k) => 0.6 * Math.sin(TAU * t * 0.9 + k) * Math.sin(TAU * t * 0.37 + k * 2.1) + 0.3 * Math.sin(TAU * t * 2.3 + 5 * k) + 0.1 * Math.sin(TAU * t * 6.1 + k);

export default {
  name: 'fireplace',
  setup(node, hs, sys) {
    this.sys = sys; this.id = hs.group ?? null; this.switch = null; this.joint = null; this.burners = []; this.coals = []; this.on = false; this.t = 0; this.tick = 0; this.warm = 0; this.power = 0; this.wait = 0; this.sent = -1; this.fire = null; this.off = [];
    node.traverse((n) => { const h = sys.hs(n); if (h.part === 'switch') this.switch = n; else if (h.fx === 'fire') this.burners.push([h.i ?? 0, n]); else if (h.part === 'logs') this.coals.push(n); });
    this.burners.sort((a, b) => a[0] - b[0]);
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.fire?.dispose?.(); this.fire = null; },
  get group() { return this.sys.lights.group(this.id); },

  link() {
    const j = this.switch ? this.sys.joints.of(this.switch) : null; if (!j) return; this.joint = j; this.set(j.open01 > 0.5);
    this.off.push(j.on('open', () => this.set(true)), j.on('close', () => this.set(false)));
  },
  /** The valve. */
  set(on) {
    if (on === this.on) return; this.on = on; this.t = 0; this.tick = 0;
    if (!on) { if (this.fire) this.fire.level = 0; if (this.power > 0) this.sys.audio.play('gas_off', { at: this.middle, gain: 0.4 }); }
  },
  get middle() { return this.burners[this.burners.length >> 1]?.[1] ?? this.node; },
  ignite() {
    const { sys } = this;
    this.fire ??= sys.fx.fire({ at: this.middle, width: 0.60, depth: 0.19, height: 0.33, kind: 'gas', light: false, sound: true, coals: this.coals.length ? this.coals : null, level: 0 });
    if (this.fire) this.fire.level = 1; sys.audio.play('gas_ignite', { at: this.middle, gain: 0.7 });
  },
  update(dt) {
    if (!this.joint) { this.link(); if (!this.joint && this.switch) return; }
    if (this.on) {
      this.t += dt; while (this.tick < TICKS.length && this.t >= TICKS[this.tick]) { this.tick++; this.sys.audio.play('spark', { at: this.middle, gain: 0.35, rate: 0.97 + 0.03 * this.tick }); }
      if (this.t >= CATCH && this.t - dt < CATCH) this.ignite();
    }
    const burning = this.on && this.t >= CATCH, goal = burning ? 1 : 0;
    this.power += (goal - this.power) * (1 - Math.exp(-dt * (burning ? 1.6 : 5))); if (!burning && this.power < 0.004) this.power = 0;
    this.warm = Math.min(1, Math.max(0, this.warm + (burning ? WARM : -COOL) * dt));
    if ((this.wait -= dt) > 0 || !this.id) return; this.wait = RATE;
    // the group is quadratic in its level, so half of the flicker is enough here; while the fire is out nothing else may switch it on
    const flicker = 1 + 0.09 * wander(this.sys.time, 1) + 0.04 * wander(this.sys.time * 2.7, 4), by = this.power > 0 ? this.power * flicker * (0.80 + 0.12 * this.warm) : 0.30 * this.warm * this.warm,
      day = Math.min(1, Math.max(0, ((this.sys.render?.sky?.daylight ?? 0) - 0.15) / 0.85)), level = by * (1 - DAY * day);
    if (this.fire?.u) this.fire.u.uKnee.value = BODY + (BODY_DAY - BODY) * day;
    const v = level < 0.01 ? 0 : level; if (v === 0 && this.sent === 0 && !this.group.on) return; this.sent = v; this.group.set(v, v > 0 && this.sent > 0 ? RATE : 0, 'fire');
  },
  interact(kind, ev) {
    if (kind !== 'use' || ev.held || ev.part === 'switch') return false;
    if (this.joint) this.joint.target(this.on ? this.joint.min : this.joint.max); else this.set(!this.on);
    return true;
  },
  prompt(ev) { return ev?.held ? null : this.on ? 'Turn off fireplace' : 'Turn on fireplace'; },
};
