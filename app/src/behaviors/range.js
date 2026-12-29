// Gas range: six burners with electronic ignition, pans that get hot, a gas oven with an infrared broiler, a clock.
// Knobs turn anticlockwise from Off: at 90 degrees the igniter clicks until the gas burns (High), further round the flame gets smaller (Low at 270).
// A click on a knob goes high, medium, low, off. The wheel and dragging turn it by hand.
import { Beeper, COOK_SPEED, C, F, Hum, Led, ApplianceLamp, THREE, Wires, clamp, hsOf, lerp, partsOf, play, propsIn, smooth, thermalOf } from './kitchen_util.js';
import { Oven } from './kitchen_oven.js';

const IDS = ['fl', 'fc', 'fr', 'rl', 'rc', 'rr'], WORDS = { fl: 'front left', fc: 'front centre', fr: 'front right', rl: 'back left', rc: 'back centre', rr: 'back right' };
/** The valve opens here, degrees. Clicks go through these positions. */
const OPENS = 24, HIGH = 90, MEDIUM = 180, LOW = 270, STOPS = [0, HIGH, MEDIUM, LOW];
/** Share of a gas flame's heat that ends up in the pan. */
const INTO_PAN = 0.42;
const TURN = { speed: 330 }, BROIL = ['Broil'], BAKE = ['Bake'], PREHEAT = { broil: ['Broil', 'Preheating'], bake: ['Bake', 'Preheating'] };
const p = new THREE.Vector3(), q = new THREE.Vector3(), half = new THREE.Vector3(), box = new THREE.Box3(), hit = new THREE.Box3();

/** The lowest thing over a burner, and the food in a pan: filled by the two functions below, so that a look at the grate makes no garbage. */
const found = { rec: null, low: 0, wide: 0 }, meal = { th: null, from: null, pan: null, dt: 0, n: 0 };
const lowest = (rec) => { if (!rec.bc) return; box.min.copy(rec.bc).sub(rec.bh); box.max.copy(rec.bc).add(rec.bh); rec.node.updateWorldMatrix(true, false); box.applyMatrix4(rec.node.matrixWorld); if (!found.rec || box.min.y < found.low - 0.002) { found.rec = rec; found.low = box.min.y; found.wide = Math.max(rec.bh.x, rec.bh.z); } };
const eachFood = (rec) => { if (rec === meal.pan || !meal.th.of(rec).food) return; meal.n++; meal.th.touch(meal.from, rec, meal.dt); };
/** Gas flow 0..1 for the angle of the knob. */
export const gasAt = (deg) => (deg < OPENS ? 0 : deg <= HIGH + 6 ? 1 : lerp(1, 0.16, smooth(HIGH + 6, LOW, deg) ** 0.8));

export default {
  name: 'range',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.beeper = new Beeper(sys, node); const g = (n) => this.parts.get(n) ?? null;
    this.burners = IDS.map((id, i) => {
      const at = g(`burner_${id}`), h = at ? hsOf(sys, at) : {};
      return { id, at, knob: g(`knob_${id}`), ring: h.ring ?? 0.045, kw: h.kw ?? 4, ports: h.ports ?? 40, part: `knob_${id}`, say: { light: `Light ${WORDS[id]} burner`, down: `Turn down ${WORDS[id]} burner`, off: `Turn off ${WORDS[id]} burner` }, flame: null, lit: false, gas: 0, wait: 0, spark: 0, look: i * 0.04, pan: null, food: 0, sizzle: null };
    }).filter((b) => b.at);
    this.oven = new Oven(sys, node, this.parts, this.wires, { top: [g('oven_element')], glow: 1120, watts: 70, help: 0, burner: 'gas_fire' }); this.oven.onReady = () => this.beeper.row(this.oven.mode === 'broil' ? 1 : 3, 0.55, 0.5);
    this.knob = g('knob_oven'); this.scale = this.knob ? hsOf(sys, this.knob).scale : null; this.led = new Led(sys, g('display'), 512, 154); this.setShown = 0; this.lastSet = -1;
    const l = g('oven_light'); this.lamp = new ApplianceLamp(sys, (l && hsOf(sys, l).light?.group) || (l ? 'range_oven' : null), l, 0.66, [0, -0.23, -0.12]); this.lampOn = false; this.faceT = 0;
    this.wires.on(g('btn_light'), 'press', () => { this.lampOn = !this.lampOn; });
    this.wires.on(g('oven_door'), 'open', () => this.oven.opened());
  },

  // ---------------------------------------------------------------- frame
  fixed() { this.oven.fixed(); },
  update(dt) {
    this.wires.link(); thermalOf(this.sys).update();
    for (const b of this.burners) this.burn(b, dt);
    this.bake(dt); this.oven.update(dt); this.beeper.update(dt);
    this.lamp.set(this.lampOn || this.oven.open, 0.15); this.lamp.update(); if ((this.faceT -= dt) <= 0) { this.faceT = 0.08; this.face(); }
  },
  burn(b, dt) {
    const j = this.wires.joint(b.knob), fx = this.sys.fx; if (j && !b.stops) { b.stops = true; if ((j.detents?.length ?? 0) < 4 && j.unit) j.detents = STOPS.map((d) => d * j.unit); }           // the wheel finds medium and low, too
    b.gas = j ? gasAt(j.value) : b.gas;
    if (b.gas > 0 && !b.lit) {
      // the igniter clicks four times a second, the gas needs a moment to reach the spark
      if (b.wait <= 0) { b.wait = 0.45 + 0.45 * Math.random(); b.spark = 0; }
      b.flame ??= fx?.flame?.({ at: b.at, ring: b.ring, count: Math.round(b.ports), height: clamp(0.009 + (0.115 * b.kw) / b.ports, 0.012, 0.03), igniter: Math.PI * 0.5, watts: 0.05 * b.kw }) ?? null;
      b.spark -= dt; if (b.spark <= 0) { b.spark = 0.25; if (b.flame?.spark) b.flame.spark(); else play(this.sys, 'igniter', b.at, 0.6); }
      b.wait -= dt; if (b.wait <= 0) { b.lit = true; b.wait = 0; play(this.sys, 'gas_whoosh', b.at, 0.35, 0.9 + 0.2 * Math.random()); }
    } else if (b.gas <= 0) { if (b.lit) play(this.sys, 'gas_off', b.at, 0.25); b.lit = false; b.wait = 0; }
    const level = b.lit ? b.gas : 0; if (b.flame && b.flame.level !== level) b.flame.level = level;
    b.look -= dt; if (b.look <= 0) { b.look += 0.25; if (b.look < 0) b.look = 0.25; if (level > 0 || b.pan) this.heatPan(b, level, 0.25); this.fry(b, 0.25); }
  },
  /** What stands on the grate over this burner, or is held over it. A hot pan stays known when the gas is off: what lies in it goes on frying. */
  heatPan(b, level, dt) {
    const s = this.sys, r = b.ring * 1.15; b.at.getWorldPosition(p); half.set(r, 0.055, r); q.copy(p); q.y += 0.07; found.rec = null;                             // the lowest thing: a lid on a pot is not heated by the flame
    s.physics?.inside?.(q, half, lowest); const low = found.low; b.pan = found.rec; found.rec = null; if (b.flame) b.flame.pan = b.pan && level > 0 ? clamp(low - p.y, 0.004, 0.08) : 0;
    if (b.pan && !(level > 0)) { if (thermalOf(s).temperature(b.pan.node) < 70) b.pan = null; } else if (b.pan) { const far = clamp((low - p.y - 0.03) / 0.09), size = clamp(found.wide / Math.max(b.ring * 1.3, 0.05), 0.15, 1); thermalOf(s).add(b.pan, b.kw * 1000 * level * INTO_PAN * size * (1 - 0.8 * far) * dt * COOK_SPEED, 330); }
  },
  /** Food in a hot pan takes its heat and sizzles. */
  fry(b, dt) {
    const th = thermalOf(this.sys), T = b.pan ? th.temperature(b.pan.node) : 0; b.food = 0;
    if (T > 70 && b.pan.bc && !(th.of(b.pan).liquid?.litres > 0.02)) {
      const r = b.pan, from = th.of(r); box.min.copy(r.bc).sub(r.bh); box.max.copy(r.bc).add(r.bh); hit.copy(box).applyMatrix4(r.node.matrixWorld); hit.max.y += 0.02;
      meal.th = th; meal.from = from; meal.pan = r; meal.dt = dt; meal.n = 0; propsIn(this.sys, hit, eachFood); b.food = meal.n; meal.from = meal.pan = null;
    }
    const loud = b.food ? smooth(105, 175, T) * clamp(0.4 + 0.2 * b.food) : 0; if (loud > 0.01) b.sizzle ??= new Hum(this.sys, 'sizzle', b.at); b.sizzle?.set(loud * 0.7, 0.95 + 0.1 * loud);
  },
  /** Oven knob to mode and temperature. The scale is on the asset: {200: 40, 500: 250, broil: 290} degrees of turn. */
  bake(dt) {
    const j = this.wires.joint(this.knob); if (!j) return; const s = this.scale ?? {}, a200 = s['200'] ?? 40, a500 = s['500'] ?? 250, broil = s.broil ?? 290, a = j.value; let set = 0;
    if (a > (a500 + broil) / 2) set = 999; else if (a > a200 * 0.62) set = clamp(Math.round((200 + ((a - a200) * 300) / (a500 - a200)) / 5) * 5, 170, 500);
    if (set !== this.lastSet) { if (this.lastSet >= 0) this.setShown = 2.5; this.lastSet = set; if (!set) this.oven.set('off'); else if (set === 999) this.oven.set('broil', C(550)); else this.oven.set('bake', C(set)); }
    this.setShown = Math.max(0, this.setShown - dt);
  },
  face() {
    const o = this.oven; if (!o.on) { this.led.clock(this.sys); return; } const left = !o.ready ? PREHEAT[o.mode] : o.mode === 'broil' ? BROIL : BAKE;
    if (o.mode === 'broil') { this.led.show('HI', '', left); return; }
    const now = Math.max(100, Math.round(F(o.T) / 5) * 5); this.led.show(String(o.ready || this.setShown > 0 || now >= this.lastSet ? this.lastSet : now), '°F', left);
  },

  // ---------------------------------------------------------------- hands
  burnerOf(ev) { if (ev.part) for (const b of this.burners) if (b.part === ev.part) return b; return null; },
  next(j) { const a = j.motor ? j.motor.to / j.unit : j.value; return a < OPENS ? HIGH : a < HIGH + 30 ? MEDIUM : a < MEDIUM + 30 ? LOW : 0; },
  interact(kind, ev) {
    if (kind !== 'use') return false; const b = this.burnerOf(ev);
    if (b) { const j = this.wires.joint(b.knob); if (!j) return false; j.target(this.next(j), TURN); return true; }
    if (ev.part === 'knob_oven') { const j = this.wires.joint(this.knob); if (!j) return false; j.target(j.value > 20 ? 0 : 145, TURN); return true; }
    if (ev.part === 'oven_door') return this.oven.useDoor();
    return false;
  },
  prompt(ev) {
    const b = this.burnerOf(ev); if (b) { const j = this.wires.joint(b.knob); if (!j) return null; const n = this.next(j); return n === 0 ? b.say.off : n === HIGH ? b.say.light : b.say.down; }
    if (ev.part === 'knob_oven') return (this.wires.joint(this.knob)?.value ?? 0) > 20 ? 'Turn off oven' : 'Heat oven to 350 °F';
    if (ev.part === 'btn_light') return this.lampOn ? 'Switch off oven light' : 'Switch on oven light';
    return null;
  },
  dispose() { this.lamp?.dispose(); this.wires.dispose(); for (const b of this.burners) { b.flame?.dispose?.(); b.sizzle?.stop(); } this.oven.dispose(); this.led.dispose(); },
};
