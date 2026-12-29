// The inside of an oven, shared by the range and the wall oven: temperature, thermostat, racks, glowing elements. No default export.
import { COOK_SPEED, F, Hum, ROOM_C, THREE, clamp, doorWaits, drive, ownBox, play, propsIn, smooth, thermalOf, worldBox } from './kitchen_util.js';

/** °C per second at full power and seconds until a closed or an open oven has lost most of its heat. Alone it needs 8 minutes to 350 °F, here 80 seconds. */
const RISE = 22 * (COOK_SPEED / 60), SHUT = 1500 / COOK_SPEED, OPEN = 170 / COOK_SPEED;
const box = new THREE.Box3(), IN = { speed: 0.9 };

export class Oven {
  /** help: share of the upper elements while baking (electric ovens use them a little, the infrared burner of a gas range stays dark). burner: name of the sound of a gas flame. */
  constructor(sys, node, parts, wires, { top = [], bottom = [], glow = 960, watts = 60, help = 0.3, burner = null } = {}) {
    this.sys = sys; this.node = node; this.wires = wires; this.door = parts.get('oven_door') ?? null; this.racks = []; this.T = ROOM_C; this.goal = 0; this.mode = 'off'; this.heating = false; this.ready = false; this.onReady = null; this.t = 0; this.food = 0; this.tick = 3; this.peak = ROOM_C;
    for (let i = 1; i <= 6; i++) { const r = parts.get(`rack_${i}`); if (r) this.racks.push({ node: r, box: ownBox(r) }); }
    this.top = top.filter(Boolean); this.bottom = bottom.filter(Boolean); this.glow = glow; this.watts = watts; this.hotTop = this.hotBottom = null; this.help = help; this.air = burner ? new Hum(sys, burner, node) : null;
  }
  get doorJoint() { return this.wires.joint(this.door); }
  /** Every step: the door never goes through a rack. */
  fixed() { doorWaits(this.doorJoint, this.racks, (this.of ??= (n) => this.wires.joint(n))); }
  get open() { const d = this.doorJoint; return !!d && d.value > 3; }
  get on() { return this.mode !== 'off'; }
  get fahrenheit() { return F(this.T); }
  /** mode: off, bake, convection, broil. goal in °C. */
  set(mode, goal = this.goal) {
    if (mode === 'off') { this.mode = mode; this.goal = 0; this.heating = this.ready = false; return; } if (mode === this.mode && Math.abs(goal - this.goal) < 0.5) return;
    this.mode = mode; this.goal = goal; this.ready = this.T >= goal - 8;                               // hot enough already: nothing to preheat and nothing to beep about, also while the knob passes lower numbers
  }
  update(dt) {
    const open = this.open, wide = open ? smooth(3, 40, this.doorJoint.value) : 0;
    if (this.on) { const T = this.T; if (T < this.goal - 5) this.heating = true; else if (T > this.goal + 4) this.heating = false; if (this.mode === 'broil' && !open) this.heating = T < this.goal + 25; } else this.heating = false;
    if (this.heating) this.T += RISE * dt * (this.mode === 'convection' ? 1.15 : 1);
    this.T = ROOM_C + (this.T - ROOM_C) * Math.exp(-dt * (1 / SHUT + wide / OPEN));
    if (this.on && !this.ready && this.T >= this.goal - 3) { this.ready = true; this.onReady?.(); }
    this.elements(); this.air?.set(this.heating ? (this.mode === 'broil' ? 0.45 : 0.32) : 0, 0.9);
    // hot steel shrinks when it cools: a tick now and then
    this.peak = Math.max(this.peak * Math.exp(-dt / 400), this.T); if (!this.heating && this.T > 70 && this.T < this.peak - 8) { this.tick -= dt * clamp((this.T - 60) / 120, 0.2, 1); if (this.tick < 0) { this.tick = 1.2 + 5 * Math.random(); play(this.sys, 'metal_tick', this.node, 0.12 + 0.12 * Math.random(), 0.8 + 0.5 * Math.random()); } }
    this.t += dt; if (this.t > 0.25) { if (this.T > 32) this.cook(this.t); else this.food = 0; this.t = 0; }
  }
  elements() {
    const top = this.heating ? (this.mode === 'broil' ? 1 : this.help) : 0, bottom = this.heating && this.mode !== 'broil' ? 1 : 0, fx = this.sys.fx;
    if (top && this.top.length) this.hotTop ??= fx?.heat?.(this.top, { max: this.glow, rise: 5, watts: this.watts, uneven: 0.05 }) ?? null;
    if (bottom && this.bottom.length) this.hotBottom ??= fx?.heat?.(this.bottom, { max: this.glow, rise: 7, watts: this.watts * 0.7, uneven: 0.05 }) ?? null;
    if (this.hotTop) this.hotTop.level = top; if (this.hotBottom) this.hotBottom.level = bottom;
  }
  /** Everything that stands on a rack inside takes the heat of the air. */
  cook(dt) {
    const th = thermalOf(this.sys); this.food = 0;
    for (const r of this.racks) {
      const j = this.wires.joint(r.node); if (j && j.value > 0.18) continue;
      worldBox(r.node, r.box, box); box.max.y += 0.16; box.min.y += 0.004; propsIn(this.sys, box, (rec) => { const h = th.soak(rec, this.T, dt, this.mode === 'convection' ? 60 : this.mode === 'broil' ? 70 : 42); if (h.food || h.liquid) this.food++; });
    }
  }
  /** True when something had to be pushed in first. */
  pushIn() { let any = false; for (const r of this.racks) { const j = this.wires.joint(r.node); if (j && j.value > 0.02) { drive(j, 0, IN); any = true; } } return any; }
  /** A click on the open door: racks first, then the door, so that they never meet. */
  useDoor() {
    const j = this.doorJoint; if (!j || !(j.value > 25) || !this.pushIn()) return false;
    this.sys.interact?.after?.(0.45, () => j.target(0, { speed: 95 })); return true;
  }
  /** Warm damp air rolls out when the door is opened on something that cooks. */
  opened() { if (this.T > 90 && this.food) { const p = this.node.getWorldPosition(new THREE.Vector3()), d = this.door?.getWorldPosition(new THREE.Vector3()); if (d) { p.lerp(d, 0.8); p.y = d.y + 0.38; } this.sys.fx?.puff?.({ at: p, size: 0.22, density: 0.10 + 0.05 * Math.min(this.food, 3), seconds: 1.6, white: 1, count: 3, rise: 0.5 }); } }
  dispose() { this.hotTop?.dispose?.(); this.hotBottom?.dispose?.(); this.air?.stop(); }
}
