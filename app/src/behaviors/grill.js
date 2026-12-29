// Gas grill on the patio: three knobs, a push button igniter, a lid with a thermometer, the valve on the cylinder. blender/assets/outside/yard_grill.py names the parts.
//   {"behavior": "grill"} on the root. knob_l/c/r (rotary, gas as on the range: 24 to 96 degrees high, 270 low), igniter (press), valve (rotary, open at its end), lid (hinge, 0 = shut), needle,
//   burner_l/c/r (Empty, {"ring", "half"}: tube along its z), hot (Empty at the height of the grates, {"box": [x, y, z]}).
// With the gas on, press the button: a burner that already burns lights its neighbour by itself. Under the shut lid the needle climbs, what lies on the grates gets hot, sizzles and smokes.
import { Hum, THREE, Wires, clamp, ease, hsOf, lerp, partsOf, play, propsIn, smooth, thermalOf } from './kitchen_util.js';
import { gasAt } from './range.js';

const IDS = ['l', 'c', 'r'], WORDS = { l: 'left', c: 'middle', r: 'right' }, OPENS = 24, HIGH = 90, MEDIUM = 180, LOW = 270, STOPS = [0, HIGH, MEDIUM, LOW], TURN = { speed: 330 };
/** Air inside with all burners high, °C over the evening air: lid shut 330, open 90. The grates over a burner reach more. */
const AIR = 27, SHUT = 330, OPEN = 90, GRATE = 300;
/** Seconds (short, as everywhere in this house: an egg does not take four minutes either). */
const WARM = 32, COOL = 60, VENT = 5, IRON = 14, CATCH = 0.7, LEAK = 2.5;
/** Dial of the thermometer: 100 °F at the left stop, 700 °F after 270 degrees. */
const DIAL = [100, 700, 270];
const box = new THREE.Box3(), p = new THREE.Vector3(), half = new THREE.Vector3();

export default {
  name: 'grill',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (n) => this.parts.get(n) ?? null;
    this.burners = IDS.map((id) => { const at = g(`burner_${id}`), h = at ? hsOf(sys, at) : {}; return { id, at, knob: g(`knob_${id}`), part: `knob_${id}`, ring: h.ring ?? 0.0145, half: h.half ?? 0.15, gas: 0, lit: false, free: 0, next: 0, iron: AIR, flames: null, stops: false, x: at ? at.position.x : 0, food: 0, say: { on: `Turn on ${WORDS[id]} burner`, down: `Turn down ${WORDS[id]} burner`, off: `Turn off ${WORDS[id]} burner` } }; }).filter((b) => b.at);
    this.knobs = this.burners.map((b) => b.knob); this.lid = g('lid'); this.valve = g('valve'); this.button = g('igniter'); this.hot = g('hot'); this.needle = g('needle'); const s = (this.hot && hsOf(sys, this.hot).box) ?? [0.56, 0.42, 0.24]; this.local = new THREE.Box3(new THREE.Vector3(-s[0] / 2, -0.015, -s[1] / 2), new THREE.Vector3(s[0] / 2, s[2] * 0.6, s[1] / 2));
    this.air = AIR; this.dial = AIR; this.soot = 1; this.look = 0; this.count = 0; this.fat = 0; this.scorch = 0; this.smoke = null; this.smokeAt = null; this.sizzle = this.hot ? new Hum(sys, 'sizzle', this.hot) : null; this.zone = -1; this.dt = 0; this.gas = 1; this.shown = NaN;
    this.wires.on(this.button, 'press', () => this.spark()); this.each = (rec) => this.heat(rec);
  },
  dispose() { this.wires.dispose(); this.sizzle?.stop(); this.smoke?.dispose?.(); for (const b of this.burners) { for (const f of b.flames ?? []) { f.fx?.dispose?.(); f.at.removeFromParent(); } b.flames = null; } },

  // ---------------------------------------------------------------- for lighters and matches
  /** The first burner that lets gas out and does not burn. */
  get waiting() { for (const b of this.burners) if (b.gas > 0 && !b.lit) return b; return null; },
  get wick() { return this.waiting?.at ?? this.burners[0]?.at ?? null; },
  get lit() { let any = false; for (const b of this.burners) any ||= b.lit; return any && !this.waiting; },
  light(on) { if (on) { const b = this.waiting; if (b) this.catch(b); return; } for (const b of this.burners) this.wires.joint(b.knob)?.target(0, TURN); },

  // ---------------------------------------------------------------- gas and fire
  spark() { play(this.sys, 'spark', this.button, 0.6, 0.95 + 0.1 * Math.random()); for (const b of this.burners) if (b.gas > 0 && !b.lit) { this.catch(b); break; } },
  catch(b) {
    if (!b.flames) { b.flames = []; const n = 3; for (let i = 0; i < n; i++) { const at = new THREE.Object3D(); at.name = 'grill_flame'; at.position.set(0, 0.0145, (i - 1) * b.half * 0.66); b.at.add(at); b.flames.push({ at, fx: this.sys.fx?.flame?.({ at, ring: b.ring, count: 12, height: 0.017, watts: 0.12, light: i === 1, sound: i === 1 }) ?? null }); } }
    const big = clamp((b.free - LEAK) / 6); play(this.sys, 'gas_whoosh', b.at, 0.45 + 0.5 * big, 1.05 - 0.3 * big); if (big > 0.15) { b.at.getWorldPosition(p); this.sys.fx?.sparks?.({ at: p.clone(), count: Math.round(6 * big), speed: 1.4 }); }           // gas that ran for a while goes up at once
    b.lit = true; b.free = 0; b.next = 0;
  },
  update(dt) {
    this.wires.link(); const th = thermalOf(this.sys); th.update(); const v = this.wires.joint(this.valve), lid = this.wires.joint(this.lid), shut = lid ? 1 - smooth(4, 40, lid.value) : 0; this.gas = v ? clamp(v.open01 * 4) : 1; let sum = 0;
    for (let i = 0; i < this.burners.length; i++) {
      const b = this.burners[i], j = this.wires.joint(b.knob); if (j && !b.stops) { b.stops = true; if ((j.detents?.length ?? 0) < 4 && j.unit) j.detents = STOPS.map((d) => d * j.unit); }
      b.gas = j ? gasAt(j.value) * this.gas : 0; if (b.gas < 0.05) b.gas = 0;
      if (b.gas > 0 && !b.lit) { b.free += dt; const a = this.burners[i - 1], c = this.burners[i + 1]; if (a?.lit || c?.lit) { b.next += dt; if (b.next > CATCH) this.catch(b); } } else if (b.gas <= 0) { if (b.lit) play(this.sys, 'gas_off', b.at, 0.3); b.lit = false; b.free = Math.max(0, b.free - dt * (0.4 + 2 * (1 - shut))); b.next = 0; }
      const level = b.lit ? b.gas : 0; sum += level; if (b.flames) for (const f of b.flames) if (f.fx && f.fx.level !== level) f.fx.level = level;
      b.iron = ease(b.iron, AIR + GRATE * level ** 0.7 * (0.8 + 0.2 * shut) + 0.45 * Math.max(0, this.air - AIR) * (level > 0 ? 0.2 : 1), dt, level > 0 ? IRON : COOL * 0.6);
    }
    const goal = AIR + (sum / 3) ** 0.75 * lerp(OPEN, SHUT, shut); this.air = ease(this.air, goal, dt, goal > this.air ? WARM : shut > 0.5 ? COOL : VENT);
    this.pointer(dt, shut); if ((this.look -= dt) <= 0) { this.dt = 0.25; this.look += 0.25; if (this.look < 0) this.look = 0.25; this.cook(sum, shut); }
  },
  /** The thermometer sits in the lid and is slow. Its needle turns about the axis that looks out of the dial. */
  pointer(dt, shut) {
    this.dial = ease(this.dial, lerp(AIR + 0.12 * (this.air - AIR), this.air, shut), dt, 4); if (!this.needle) return; const f = this.dial * 1.8 + 32, a = -clamp((f - DIAL[0]) / (DIAL[1] - DIAL[0])) * DIAL[2]; if (Math.abs(a - this.shown) < 0.3) return; this.shown = a; this.needle.rotation.y = (a * Math.PI) / 180;
  },

  // ---------------------------------------------------------------- food
  cook(sum, shut) {
    if (!this.hot) return; if (sum <= 0 && this.air < AIR + 12) { this.sizzle?.set(0); this.vapour(0); return; }
    this.shut = shut; this.count = this.fat = this.scorch = 0; this.hot.updateWorldMatrix(true, false); box.copy(this.local).applyMatrix4(this.hot.matrixWorld); propsIn(this.sys, box, this.each);
    this.sizzle?.set(clamp(this.fat) * 0.75, 0.92 + 0.12 * clamp(this.fat));
    // the crust of last week burns off first, then only fat on the flame shield smokes
    const burn = this.soot * smooth(120, 230, this.air) * clamp(sum); this.soot = Math.max(0, this.soot - burn * this.dt * 0.03); this.vapour(clamp(0.55 * burn + 0.45 * this.fat + 0.7 * this.scorch) * (0.55 + 0.45 * shut));
  },
  heat(rec) {
    if (rec.held || /grate/.test(rec.hs?.name ?? '')) return; const th = thermalOf(this.sys); this.hot.worldToLocal(rec.node.getWorldPosition(p)); let iron = AIR, w = 0; for (const b of this.burners) { const k = Math.max(0, 1 - Math.abs(p.x - b.x) / 0.19); iron += (b.iron - AIR) * k; w += k; } iron = AIR + (iron - AIR) / Math.max(1, w);
    // hot iron below, hot air around: with the lid shut both sides are done at once. The water in the food holds its heat back. W/(m2 K): flat iron on food is quick, a wire brush that somebody forgot is not
    const food = /food/.test(String(rec.mat)) || !!rec.hs?.food, T0 = lerp(iron, this.air, this.shut > 0.5 ? 0.35 : 0.15), T = food && T0 > 120 ? 120 + 0.3 * (T0 - 120) : T0, h = th.soak(rec, T, this.dt, (food ? 120 : 45) + 30 * this.shut); this.count++; if (food) { if (iron > 110) this.fat += 0.30 * smooth(105, 190, iron); if (h.T > 160) this.scorch += 0.4; } else if (h.T > 130 && !/metal|stone|ceramic|glass/.test(String(rec.mat))) this.scorch += 0.8;
  },
  vapour(rate) {
    if (rate < 0.02) { if (this.smoke) this.smoke.rate = 0; return; } if (!this.smoke) { this.smokeAt ??= (out) => { half.set(0, 0.16 + 0.05 * (this.shut ?? 0), this.shut > 0.5 ? -0.24 : 0); return out.copy(this.hot.localToWorld(half)); }; this.smoke = this.sys.fx?.smoke?.({ at: this.smokeAt, size: 0.13, rate: 0, height: 1.5, density: 0.55 }) ?? null; }           // shut: it comes out of the slot behind
    if (this.smoke) this.smoke.rate = rate;
  },

  // ---------------------------------------------------------------- hands
  burnerOf(ev) { if (ev?.part) for (const b of this.burners) if (b.part === ev.part) return b; return null; },
  next(j) { const a = j.motor ? j.motor.to / (j.unit || 1) : j.value; return a < OPENS ? HIGH : a < HIGH + 30 ? MEDIUM : a < MEDIUM + 30 ? LOW : 0; },
  interact(kind, ev) {
    if (kind !== 'use') return false; const b = this.burnerOf(ev); if (b) { const j = this.wires.joint(b.knob); if (!j) return false; j.target(this.next(j), TURN); return true; }
    if (ev.part === 'valve') { const j = this.wires.joint(this.valve); if (!j) return false; j.target(j.open01 > 0.5 ? j.min : j.max, { speed: 620 }); return true; } return false;
  },
  prompt(ev) {
    if (ev?.held) return null; const b = this.burnerOf(ev); if (b) { const j = this.wires.joint(b.knob); if (!j) return null; const n = this.next(j); return n === 0 ? b.say.off : n === HIGH ? b.say.on : b.say.down; }
    if (ev?.part === 'igniter') return this.waiting ? 'Light grill' : 'Press igniter'; if (ev?.part === 'valve') return this.gas > 0.5 ? 'Close gas valve' : 'Open gas valve'; return null;
  },
};
