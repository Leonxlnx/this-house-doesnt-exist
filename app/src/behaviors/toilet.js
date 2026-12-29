// Toilet, as it really works: the lever lifts the valve in the tank, the tank empties into the bowl, the bowl rises until the trap primes and pulls
// everything down with a gulp, then the fill valve hisses until the float is up again (tank_water, tank_float and tank_flapper move, take the tank lid
// off to see it). Too little water in the tank only makes the bowl swirl. Paper goes down, a toy does not: then the water rises, and the second flush
// runs over. Lid and seat lie on each other. In the powder room (or hs.sticks) the lever hangs and the tank never gets full until it is jiggled.
import { Hum, THREE, Wires, clamp, hsOf, isFood, lerp, partsOf, play, smooth } from './kitchen_util.js';

const TANK = 4.8, REST = 0.260, DRAIN = [0.198, 0.432];                       // litres; height of the water when nothing happens; the hole: height and distance from the wall
/** Inside of the china, from blender/assets/bath/toilet.py: height, front edge, back edge, half width. */
const BOWL = [[0.1720, 0.4740, 0.4025, 0.0278], [0.1815, 0.5000, 0.4035, 0.0335], [0.1900, 0.5370, 0.4040, 0.0445], [0.2060, 0.5760, 0.4040, 0.0585], [0.2300, 0.6130, 0.4030, 0.0745], [0.2600, 0.6480, 0.4000, 0.0920], [0.2950, 0.6870, 0.3640, 0.1130], [0.3300, 0.7120, 0.3440, 0.1290], [0.3700, 0.7240, 0.3340, 0.1390], [0.3840, 0.7260, 0.3330, 0.1400]];
const Z0 = BOWL[0][0], TOP = BOWL.at(-1)[0], STEPS = 64, UPTO = new Float32Array(STEPS + 1);
/** [front, back, half width] at a height. */
export function china(z) { let i = 1; while (i < BOWL.length - 1 && BOWL[i][0] < z) i++; const a = BOWL[i - 1], b = BOWL[i], t = clamp((z - a[0]) / (b[0] - a[0])); return [lerp(a[1], b[1], t), lerp(a[2], b[2], t), lerp(a[3], b[3], t)]; }
for (let i = 1; i <= STEPS; i++) { const [f, b, w] = china(Z0 + ((i - 0.5) / STEPS) * (TOP - Z0)); UPTO[i] = UPTO[i - 1] + ((Math.PI * w * (f - b)) / 2) * ((TOP - Z0) / STEPS) * 1000; }
/** Litres in the bowl for a height of the water, and the other way round. */
export const litresAt = (z) => { const x = clamp((z - Z0) / (TOP - Z0)) * STEPS, i = Math.min(STEPS - 1, Math.floor(x)); return lerp(UPTO[i], UPTO[i + 1], x - i); };
export const heightAt = (l) => { let i = 1; while (i < STEPS && UPTO[i] < l) i++; return Z0 + ((i - 1 + clamp((l - UPTO[i - 1]) / (UPTO[i] - UPTO[i - 1]))) / STEPS) * (TOP - Z0); };
const CALM = litresAt(REST), PRIME = CALM * 1.35, FULL = UPTO[STEPS];

const FILL = 0.13, SIP = 0.055, LEAK = 0.05, GIVE_UP = 240, HANGS = 6;          // litres per second of the fill valve, into the bowl beside it, past a valve that hangs; seconds until it falls shut by itself; degrees
const STUCK_TEXT = 'Jiggle the handle', a = new THREE.Vector3(), b = new THREE.Vector3(), half = new THREE.Vector3(0.16, 0.13, 0.22), DOWN = new THREE.Vector3(0, -1, 0);

export default {
  name: 'toilet',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (k) => this.parts.get(k) ?? null; this.lever = g('lever'); this.seat = g('seat'); this.lid = g('lid'); this.still = g('bowl_water');
    this.valve = g('tank_flapper'); this.float = g('tank_float'); this.top = g('tank_water'); this.lift = this.valve ? hsOf(sys, this.valve).lift ?? 0.028 : 0; this.drop = this.float ? hsOf(sys, this.float).drop ?? 0.115 : 0; this.low = this.top ? hsOf(sys, this.top).low ?? 0.5 : 0; this.y0 = [this.valve, this.float, this.top].map((n) => n?.position.y ?? 0);
    this.sticks = !!hs.sticks || /powder/.test(`${hs.id ?? ''} ${node.userData?.id ?? ''} ${node.name}`); this.stuck = this.sticks; this.hung = 0;
    this.tank = TANK; this.bowl = CALM; this.open = false; this.lifted = 0; this.siphon = false; this.s = 0; this.wash = 0; this.fx = null; this.wrote = 0; this.clogged = null; this.over = 0; this.look = 0; this.count = 0; this.going = []; this.shown = -1;
    this.voice = new Hum(sys, 'toilet_refill', this.float ?? node); node.updateWorldMatrix(true, false); this.mid = node.localToWorld(new THREE.Vector3(0, 0.28, 0.524)); this.hole = node.localToWorld(new THREE.Vector3(0, ...DRAIN)); this.inv = node.matrixWorld.clone().invert(); this.floor = node.matrixWorld.elements[13]; this.yaw = Math.atan2(node.matrixWorld.elements[8], node.matrixWorld.elements[10]);
    this.wires.also(sys.physics?.addWater?.({ contains: (x, z) => this.holds(x, z), level: () => this.floor + heightAt(this.bowl), bottom: this.floor + 0.19, density: 1000 }));
    if (this.stuck) { this.tank = TANK - 0.1; this.bowl = CALM + 0.02; }
  },
  /** Is this place over the water? */
  holds(x, z) { a.set(x, this.mid.y, z).applyMatrix4(this.inv); const [f, k, w] = china(heightAt(this.bowl)); return a.z < f && a.z > k && Math.abs(a.x) < w; },
  get busy() { return this.open || this.siphon || this.tank < TANK - 0.02; },

  // ---------------------------------------------------------------- the water one sees
  /** The modelled water stands still. From the first movement on the water of the effects takes its place, in the shape of the real bowl. */
  make() {
    const fx = this.sys.fx; if (this.fx || !fx?.toilet) return; const t = (this.fx = fx.toilet(this.node, { shape: { type: 'bowl', size: [0.221, 0.298], depth: TOP - Z0, floor: Z0, center: [0, -0.524] }, rest: 0.4, sound: false })), w = t?.basin; if (!w) return; if (this.still) this.still.visible = false; if (w.drainAt) w.drainAt[0] = 0;
    if (w.setHeight && w.mesh?.matrix) { const set = w.setHeight.bind(w), R = w.w / 2; w.scaleAt = (h) => china(Z0 + h)[2] / R; w.setHeight = () => { set(); const [f, k, hw] = china(Z0 + w.h), e = w.mesh.matrix.elements, q = ((f - k) / 2 / hw) * (w.w / w.d); e[8] *= q; e[9] *= q; e[10] *= q; }; }          // the edge follows the china at every height, not the round bowl of the effects
    const pos = t.geometry?.attributes?.position, nor = t.geometry?.attributes?.normal; if (pos && pos.count === 13 * 73) {
      const at = (i, j, out) => { const z = lerp(0.377, 0.196, i / 12), [f, k, hw] = china(z), c = f - 0.45 * (f - k), u = (j / 72) * Math.PI * 2, s = Math.sin(u); return out.set(Math.cos(u) * hw * 0.992, z - Z0, c - 0.524 + s * (s > 0 ? f - c : c - k) * 0.992); }, p = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();          // a hair inside the china
      for (let i = 0; i <= 12; i++) for (let j = 0; j <= 72; j++) { at(i, j, p); pos.setXYZ(i * 73 + j, p.x, p.y, p.z); at(i, j + 0.5, e1).sub(at(i, j - 0.5, a)); at(i + 0.5, j, e2).sub(at(i - 0.5, j, a)); e1.cross(e2).normalize(); if (e1.x * p.x + e1.z * p.z > 0) e1.negate(); nor.setXYZ(i * 73 + j, e1.x, e1.y, e1.z); }
      pos.needsUpdate = nor.needsUpdate = true; t.mesh.matrix.copy(this.node.matrixWorld).multiply(new THREE.Matrix4().makeTranslation(0, Z0, 0.524)); t.mesh.matrixWorldNeedsUpdate = true; t.wash.uWash.value.y = 0.377 - Z0;
    }
    this.show();
  },
  show() {
    const t = this.fx, w = t?.basin; if (!w) return; const z = heightAt(this.bowl), [f, k] = china(z), h = z - Z0;
    w.center.z = (f + k) / 2; if (w.drainAt) w.drainAt[1] = DRAIN[1] - w.center.z; const T = w.table, x = clamp(h / w.depth) * 32, i = Math.min(31, Math.floor(x)); w.litres = T ? lerp(T[i], T[i + 1], x - i) * 1000 : this.bowl; w.dirty = true; this.wrote = w.litres;
    const k1 = clamp(this.wash); w.swirl = k1 > 0.12 ? 0.9 * k1 : 0; if (this.siphon) { w.vortex = Math.max(w.vortex ?? 0, smooth(0.25, 1.1, this.s)); w.turb = Math.max(w.turb ?? 0, 0.7); }
    if (t.wash) { t.wash.uWash.value.x = k1; t.wash.uWash.value.z = h; t.mesh.visible = k1 > 0.03 && (this.sys.fx.near?.(this.mid, 10) ?? true); }
  },
  /** What is in the tank follows the water in it. */
  works(dt) {
    this.lifted = this.open ? Math.min(1, this.lifted + dt / 0.12) : Math.max(this.stuck ? 0.12 : 0, this.lifted - dt / 0.16); if (this.valve) this.valve.position.y = this.y0[0] + this.lift * this.lifted;
    const l = this.tank / TANK; if (Math.abs(l - this.shown) < 1e-4) return; this.shown = l; if (this.float) this.float.position.y = this.y0[1] - Math.min(this.drop, (this.y0[2] - this.low) * (1 - l)); if (this.top) { const z = lerp(this.low, this.y0[2], l), wide = (y) => 0.3296 + 0.072 * ((y - 0.436) / 0.299), deep = (y) => 0.1376 + 0.034 * ((y - 0.436) / 0.299); this.top.position.y = z; this.top.scale.set(wide(z) / wide(this.y0[2]), 1, deep(z) / deep(this.y0[2])); }
  },

  // ---------------------------------------------------------------- what happens
  /** The valve is up: the tank runs into the bowl. True when it was not up before. */
  flush() { if (this.open) return false; this.make(); this.open = true; this.count++; const l = this.tank / TANK; if (this.stuck) this.hang(false); if (l > 0.06) play(this.sys, 'toilet_flush', this.mid, 0.35 + 0.65 * smooth(0.1, 0.8, l), 1.12 - 0.12 * l); return true; },
  /** The handle hangs a little low and the valve does not sit: it trickles on. */
  hang(on) { this.stuck = on; this.hung = 0; const j = this.wires.joint(this.lever); if (j) { j.home = (on ? HANGS : 0) * (j.unit ?? 1); j.wake?.(); } },
  fixed() { this.lie(); },
  update(dt) {
    this.wires.link(); const j = this.wires.joint(this.lever); if (j && !this.told) { this.told = true; if (j.feel?.spring === true) j.feel.spring = 9;          // the asset says only that there is a spring; `true` would count as 1 N, too weak to lift the arm
      if (this.stuck) { this.hang(true); j.set?.(HANGS); } }
    if (j) { const x = j.value / (j.max || 26), down = x > 0.55; if (down && !this.down) this.flush(); this.down = down; if (this.stuck && x > 0.32) this.hang(false); }
    const w = this.fx?.basin; if (w) { const got = w.litres - this.wrote; if (Math.abs(got) > 1e-4) { this.bowl = Math.max(0, this.bowl + got); this.poured = true; } }
    if (!this.awakeNow()) return; let t = Math.min(dt, 0.5); while (t > 1e-6) { const h = Math.min(t, 1 / 45); this.run(h); t -= h; }
    this.works(dt); this.show(); if ((this.look -= dt) <= 0) { this.look = this.open || this.siphon || this.wash > 0.3 ? 0.08 : 0.5; this.things(); if (this.over > 0.03) this.spill(); }
    const fill = this.tank < TANK - 0.004 ? clamp((TANK - this.tank) / 0.12, 0.12, 1) : 0; this.voice.set((fill > 0 && !this.open ? 0.20 + 0.65 * fill : fill * 0.5) * (this.stuck ? 0.55 : 1), 1 + 0.22 * (1 - fill));                  // the float shuts the valve slowly: thinner and higher at the end
  },
  awakeNow() { if (this.open || this.siphon || this.stuck || this.lifted > 0 || this.wash > 0.001 || this.tank < TANK - 0.004 || Math.abs(this.bowl - CALM) > 0.004 || this.going.length || this.voice.gain > 0 || this.poured) { this.poured = false; return true; } if (this.shown < 0) return true; return false; },
  run(h) {
    let q = 0; if (this.open) { q = Math.min(this.tank, (2.3 * Math.sqrt(this.tank / TANK) + 0.12) * h); if (this.tank < 0.16 && !this.down) { this.open = false; play(this.sys, 'metal_tick', this.valve ?? this.node, 0.10, 0.6); if (this.sticks) this.hang(true); } }
    else if (this.stuck) { q = Math.min(this.tank, LEAK * h); if ((this.hung += h) > GIVE_UP) this.hang(false); }
    this.tank -= q; let trickle = 0; if (this.tank < TANK) { const v = clamp((TANK - this.tank) / 0.12, 0.12, 1); this.tank = Math.min(TANK, this.tank + FILL * v * h); if (this.tank > TANK - 0.004) this.tank = TANK; if (!this.open && this.bowl < CALM + 0.03) trickle = SIP * v * h; }
    this.bowl += q + trickle; const in1 = q / h / 2.1, want = this.open ? clamp(in1) : this.stuck || trickle > 0 ? 0.10 : 0; this.wash = this.wash + (want - this.wash) * (1 - Math.exp(-h / (want > this.wash ? 0.12 : 0.35))); if (want === 0 && this.wash < 0.004) this.wash = 0;
    if (!this.siphon && this.bowl > PRIME && !this.clogged) { this.siphon = true; this.s = 0; this.look = 0; }
    if (this.siphon) { this.s += h; this.bowl -= 3.9 * smooth(0, 0.35, this.s) * h; if (this.bowl < 0.11 || this.clogged) { this.siphon = false; this.bowl = Math.max(this.bowl, 0.08); } }                        // air gets into the trap: the gulp
    const more = this.bowl - CALM; if (more > 0) { this.bowl -= Math.min(more, (more * 1.8 + 0.004) * (this.clogged ? 0.002 : 1) * h); }                                                                    // the trap is a weir: what is too much runs off
    if (this.bowl > FULL) { this.over += this.bowl - FULL; this.bowl = FULL; }
  },
  /** Over the rim, down the outside, onto the floor beside the foot. */
  spill() { const s = this.count % 2 ? 1 : -1; a.set(s * (0.20 + 0.05 * Math.random()), 0.3, 0.5 + 0.12 * (Math.random() - 0.3)); this.node.localToWorld(a); const h = this.sys.physics?.raycast?.(a, DOWN, 1.2); this.sys.fx?.spill?.({ at: h?.point ?? [a.x, this.floor, a.z], litres: this.over, liquid: 'water' }); play(this.sys, 'water_spill', a.clone(), 0.4); this.over = 0; },

  /** Things in the bowl: they swirl with the water, paper and scraps go down with the gulp, what is too big stays in front of the hole and stops it. */
  things() {
    const ph = this.sys.physics; if (!ph?.inside) return; let stop = null; const l = this.going; l.length = 0; b.copy(this.mid); ph.inside(b, half, (r) => { if (!r.held && r.p1.y < this.floor + 0.40 && this.within(r.p1)) l.push(r); });
    for (const r of l) {
      a.subVectors(this.hole, r.p1); const d = Math.hypot(a.x, a.z), low = r.p1.y - this.floor < 0.25, thin = /paper|tissue|cloth_thin/.test(r.mat ?? '') || !!r.hs?.thin, goes = r.mass < 0.05 && (thin || (isFood(r.mat, r.hs) && r.radius < 0.045)) && r.radius < (thin ? 0.16 : 0.045);
      if (!goes && low && d < r.radius + 0.035 && r.radius > 0.024 && !floats(r)) stop = r.node;
      if ((this.siphon || this.wash > 0.3) && r.body) { const k = this.siphon ? 0.10 : 0.03, m = r.mass; r.body.wakeUp?.(); b.set((a.x / (d + 0.03)) * k + (-a.z / (d + 0.03)) * k * 0.9, this.siphon && goes ? -0.05 : 0, (a.z / (d + 0.03)) * k + (a.x / (d + 0.03)) * k * 0.9).multiplyScalar(m); ph.impulse?.(r.node, b); }
      if (goes && this.siphon && this.s > 0.35 && (d < 0.06 || this.s > 1.0)) ph.remove(r.node);
    }
    this.clogged = stop;
  },
  within(p) { a.copy(p).applyMatrix4(this.inv); const [f, k, w] = china(clamp(a.y, Z0, TOP)); return a.z < f + 0.03 && a.z > k - 0.03 && Math.abs(a.x) < w + 0.03; },
  /** The lid lies on the seat: closing the lid takes the seat along, lifting the seat takes the lid along. */
  lie() {
    const s = this.wires.joint(this.seat), l = this.wires.joint(this.lid), h = this.sys.fixedDt ?? 1 / 60; if (!s || !l) return; const up = Math.max(0, s.velocity) * h * 1.1, down = Math.min(0, l.velocity) * h * 1.1; if (!(s.value + up > l.value + down + 0.05)) return;          // where both will be at the end of this step: one step late the seat went 23 mm into the lid
    if ((s.hand || (s.motor && s.motor.to / (s.unit || 1) > l.value)) && !l.hand) { l.set(Math.min(l.max, s.value + up)); } else { s.motor = null; s.set(Math.max(s.min, l.value + down)); }
  },

  // ---------------------------------------------------------------- hands
  /** With the tank lid off one points into the tank: at its floor or its walls from inside. The valve has no collider of its own, so this is the valve. */
  inTank(ev) { if (ev.part || ev.held || !ev.point || !this.valve) return false; a.copy(ev.point).applyMatrix4(this.inv); return Math.abs(a.x) < 0.196 && a.y > 0.442 && a.y < 0.728 && a.z > 0.033 && a.z < 0.206; },
  interact(kind, ev) { if (kind === 'use' && (ev.part === 'tank_flapper' || this.inTank(ev))) { this.flush(); return true; } return false; },
  prompt(ev) { if (ev.part === 'lever') return this.stuck ? STUCK_TEXT : 'Flush'; if (ev.part === 'tank_flapper' || this.inTank(ev)) return 'Lift the valve'; return null; },
  dispose() { this.wires.dispose(); this.voice.stop(); this.fx?.dispose?.(); if (this.still) this.still.visible = true; },
};
/** Lighter than water: it swims above the hole and never stops it. */
const floats = (r) => r.mass / Math.max((r.vol ?? 0) * 1000, 1e-6) < 0.95;
