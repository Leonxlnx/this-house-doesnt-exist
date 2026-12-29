// Kitchen and laundry machines that run without anybody: the fridge clicks, shudders and lets ice fall (compressor, hum and temperatures are in
// fridge.js), the dishwasher and the washer somebody has loaded work through their programme and end with their own tone.
// Everything here talks to the behaviours of the machines; a machine that is not there is simply not asked.
import { all, isDay, lifeOf, say, Voice, irregular } from './life_common.js';

const REFILL = 7;                                            // seconds the valve is open after ice fell: 120 ml through a thin line

export default {
  name: 'life_kitchen', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.fridges = new Map(); this.fill = null; this.filling = 0; this.clinks = 0; this.wait = 0; this.box = null; const life = (this.life = lifeOf(sys)), r = life.rand;
    life.act({ id: 'ice', family: 'fridge', loud: 1, every: [170, 420], first: [35, 110], max: 20, when: () => !!this.iceBox(), start: () => { this.box = this.iceBox(); this.box.nextIce = 0; this.t = 0.9 + 1.4 * r(); this.more = r() < 0.45 ? 1 : 0; this.filling = 0; },
      update: (dt) => {                                       // the tray turns: most of the ice falls at once, sometimes one cube comes later. Then the valve lets water in
        if (this.more && (this.t -= dt) <= 0) { this.more = 0; say(sys, 'ice_drop', this.box.node, 0.1, 1.2); } if (this.more) return false; this.filling += dt; if (this.filling < 1.6) return false;
        this.fill ??= new Voice(sys, 'water_pipe', this.box.node); this.fill.set(this.filling < 1.6 + REFILL ? 0.16 : 0, 1.35); return this.filling > 2 + REFILL; },
      stop: () => { this.fill?.stop(); this.fill = null; } });
    life.act({ id: 'dishwasher', family: 'machine', loud: 1, every: [700, 1500], first: [70, 220], max: 700, when: () => !!this.idle('dishwasher'), start: () => this.run(this.idle('dishwasher')), update: () => this.ran(), stop: () => { this.machine = null; } });
    for (const name of ['washer', 'dryer']) life.act({ id: name, family: 'machine', loud: 1, every: [500, 1100], first: name === 'washer' ? [40, 160] : [240, 500], max: 900, when: () => !!this.idle(name), start: () => this.run(this.idle(name)), update: () => this.ran(), stop: () => { this.machine = null; } });
  },
  dispose() { for (const id of ['ice', 'dishwasher', 'washer', 'dryer']) this.life.drop(id); this.fill?.stop(); },

  // ---------------------------------------------------------------- fridge
  iceBox() { for (const f of all(this.sys, 'fridge')) if (f.iceOn === true && !(f.open > 0)) return f; return null; },
  /** The compressor starts and stops with a click and a short shudder; the bottles in the door answer. */
  update(dt) {
    if (this.clinks > 0 && (this.wait -= dt) <= 0) { this.clinks--; this.wait = 0.05 + irregular(this.life.rand, 0.09, 0.02, 0.3); say(this.sys, 'lid_rattle', this.which, 0.025 + 0.03 * this.life.rand(), 1.5 + 0.5 * this.life.rand()); }
    const l = all(this.sys, 'fridge'); for (let i = 0; i < l.length; i++) {
      const f = l[i], was = this.fridges.get(f); if (was === f.cooling) continue; this.fridges.set(f, f.cooling); if (was === undefined) continue;
      say(this.sys, 'relay', f.node, f.cooling ? 0.22 : 0.3, f.cooling ? 1 : 0.8); this.which = f.node; this.clinks = f.cooling ? 1 + Math.floor(this.life.rand() * 2) : 2 + Math.floor(this.life.rand() * 3); this.wait = f.cooling ? 0.5 : 0.12;           // it stops harder than it starts
    }
  },

  // ---------------------------------------------------------------- dishwasher, washer, dryer
  /** A machine of this kind that could be started now: shut, not running, and it can be told to. */
  idle(name) {
    for (const m of all(this.sys, name)) if (typeof m.start === 'function' && (m.state ?? 'idle') === 'idle' && m.shut !== false && (name !== 'dishwasher' || !isDay(this.sys) || this.life.t > 300)) return m;           // dishes are washed after dinner, or later on a long afternoon
    if (name !== 'dishwasher') for (const m of all(this.sys, 'life_laundry')) if (m.kind === name && m.state === 'idle' && m.shut) return m;
    return null;
  },
  run(m) { if (!m) return false; m.start(); this.machine = m; if ((m.state ?? 'idle') === 'idle') { this.machine = null; return false; } return true; },
  /** Over when the machine says so. Whoever opens or stops it has the last word. */
  ran() { return !this.machine || (this.machine.state ?? 'idle') === 'idle'; },
};
