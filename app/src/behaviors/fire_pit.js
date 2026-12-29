// Fire pit in the lawn. E, a match or a lighter lights the logs that lie in it. It needs a minute to grow, a log lasts some minutes, paper and cardboard flare up and are gone, marshmallows get brown.
//   {"behavior": "fire_pit", "bed": height of the ash, "rim"} on the root; parts: coals (mesh that glows), fire (Empty on the ash, {"r"}).
// A stick with parts mallow_white and mallow_done (yard_fire.py, stick mallow = "fresh") turns brown over the flames, and burns when it is held into them.
import { THREE, clamp, ease, hsOf, partsOf, play, propsIn, smooth, thermalOf } from './kitchen_util.js';

const GROW = 24, LAST = 170, PER_KG = 90, FLARE = 5;              // seconds: until the flames are full, a log at least, more for each kilogram, a sheet of paper
const TOAST = 9, BLACK = 24;                                      // seconds in good heat until a marshmallow is brown, and until it burns
/** Seconds that the charred ends of the last fire burn without new wood, once. */
const CHAR = 80;
const NO_WOOD = 'There is no wood in it';
const p = new THREE.Vector3(), q = new THREE.Vector3(), box = new THREE.Box3();
const isLog = (rec) => String(rec.mat) === 'wood' && rec.mass > 0.15, isPaper = (rec) => /paper|cardboard/.test(String(rec.mat)) && rec.mass < 0.6;

export default {
  name: 'fire_pit',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.at = this.parts.get('fire') ?? node; this.r = hsOf(sys, this.at).r ?? 0.25; this.lit = false; this.age = 0; this.power = 0; this.look = 0; this.logs = new Map(); this.paper = new Map(); this.sweets = new Map(); this.fire = null; this.smoke = null; this.rest = 0; this.seen = 0; this.old = CHAR;
    this.each = (rec) => this.meet(rec); this.warm = (rec) => this.reach(rec);
  },
  dispose() { this.fire?.dispose?.(); this.smoke?.dispose?.(); this.fire = this.smoke = null; for (const s of this.sweets.values()) s.flame?.dispose?.(); this.sweets.clear(); },
  /** Lighters and matches bring their flame here. */
  get wick() { return this.at; },

  // ---------------------------------------------------------------- what lies in it
  scan(fn, r, low, high) { this.at.getWorldPosition(p); box.min.set(p.x - r, p.y + low, p.z - r); box.max.set(p.x + r, p.y + high, p.z + r); propsIn(this.sys, box, fn); },
  meet(rec) { if (rec.held) return; if (isLog(rec)) { this.seen++; if (!this.logs.has(rec.node)) this.logs.set(rec.node, { rec, left: LAST + PER_KG * rec.mass, here: true }); this.logs.get(rec.node).here = true; } else if (this.lit && isPaper(rec) && !this.paper.has(rec.node)) { this.paper.set(rec.node, { rec, left: FLARE * (0.5 + rec.mass * 4) }); this.flash(rec, 6); } },
  gather() { this.seen = 0; for (const l of this.logs.values()) l.here = false; this.scan(this.each, this.r + 0.07, -0.06, 0.26); for (const [n, l] of this.logs) if (!l.here) this.logs.delete(n); return this.logs.size; },
  meshes() { const out = [], add = (n) => n?.traverse((m) => { if (m.isMesh && !m.isInstancedMesh && !m.name.startsWith('col_')) out.push(m); }); add(this.parts.get('coals')); for (const n of this.logs.keys()) add(n); return out; },
  flash(rec, count) { rec.node.getWorldPosition(q); this.sys.fx?.sparks?.({ at: q.clone(), count, speed: 0.9 }); play(this.sys, 'fire_crackle', rec.node, 0.5, 1.2); },

  // ---------------------------------------------------------------- lighting
  light(on) {
    if (on === this.lit) return; const { sys } = this;
    if (!on) { this.lit = false; if (this.fire) this.fire.level = 0; play(sys, 'fire_crackle', this.at, 0.4, 0.8); if (this.smoke) this.smoke.rate = 0.9; this.rest = 14; return; }
    if (!this.gather() && this.old < 5) { sys.ui?.note?.(NO_WOOD); return; }
    this.lit = true; this.age = 0; this.fire?.dispose?.(); this.fire = sys.fx?.fire?.({ at: this.at, width: this.r * 1.6, depth: this.r * 1.6, height: 0.52, kind: 'wood', coals: this.meshes(), watts: 3.4, level: 0.05, light: true, sound: true }) ?? null;
    this.smoke ??= sys.fx?.smoke?.({ at: this.at, offset: [0, 0.30, 0], size: 0.12, rate: 0, height: 2.4, density: 0.6 }) ?? null; play(sys, 'match', this.at, 0.4, 0.8);
  },
  update(dt) {
    if (!this.lit) { if (this.rest > 0) { this.rest -= dt; if (this.smoke) this.smoke.rate = 0.9 * clamp(this.rest / 14); this.power = Math.max(0, this.power - dt / 6); if (this.rest <= 0 && this.fire) { this.fire.dispose?.(); this.fire = null; } } return; }
    this.age += dt; this.old = Math.max(0, this.old - dt); let fuel = 0.6 * smooth(0, 30, this.old); for (const [n, l] of this.logs) { l.left -= dt * (0.4 + 0.6 * this.power); fuel += smooth(0, 45, l.left); if (l.left <= 0) { this.logs.delete(n); this.flash(l.rec, 16); this.sys.physics?.remove?.(n); } }
    for (const [n, s] of this.paper) { s.left -= dt; if (s.left <= 0) { this.paper.delete(n); if (n.parent) { this.flash(s.rec, 10); this.sys.physics?.remove?.(n); } } }
    const goal = fuel > 0 ? clamp(0.34 + 0.22 * fuel) * (0.25 + 0.75 * smooth(0, GROW, this.age)) + (this.paper.size ? 0.25 : 0) : 0; this.power = ease(this.power, clamp(goal), dt, 2.5); if (this.fire && Math.abs(this.fire.level - this.power) > 0.004) this.fire.level = this.power;
    if (this.smoke) this.smoke.rate = clamp(0.75 * (1 - smooth(4, GROW * 1.4, this.age)) + 0.10 + 0.25 * (1 - fuel) * (fuel < 1 ? 1 : 0));
    if ((this.look -= dt) <= 0) { this.look = 0.25; this.gather(); this.scan(this.warm, 0.75, -0.05, 0.95); if (!this.logs.size && fuel <= 0 && this.power < 0.03) this.light(false); }
    for (const s of this.sweets.values()) if (s.flame && (s.burn -= dt) <= 0) { s.flame.dispose?.(); s.flame = null; play(this.sys, 'candle_out', s.done, 0.3); }
  },
  /** Everything near the flames gets warm; a marshmallow shows it. */
  reach(rec) {
    this.at.getWorldPosition(p); const s = this.sweets.get(rec.node) ?? this.learn(rec); if (s?.box) q.copy(s.box).applyMatrix4(rec.node.matrixWorld); else rec.node.getWorldPosition(q);
    const up = q.y - p.y - 0.18, side = Math.hypot(q.x - p.x, q.z - p.z), heat = this.power * Math.exp(-((Math.max(0, up) / 0.42) ** 2)) * Math.exp(-((side / (this.r + 0.12)) ** 2)); if (heat < 0.05) return;
    if (!isLog(rec) && !isPaper(rec) && /food/.test(String(rec.mat))) thermalOf(this.sys).soak(rec, 27 + 260 * heat, 0.25, 60);
    if (!s?.white || s.end) return; s.t += 0.25 * clamp(heat * 1.5); if (!s.brown && s.t > TOAST) { s.brown = true; s.white.visible = false; play(this.sys, 'candle_out', s.done, 0.15, 1.2); this.sys.world?.touch?.(rec.node); }
    if (s.t > BLACK || (heat > 0.82 && s.t > TOAST * 0.6)) { s.end = true; s.white.visible = false; s.burn = 5; s.flame = this.sys.fx?.flame?.({ at: s.done, offset: [s.box.x, s.box.y + 0.012, s.box.z], height: 0.045, watts: 0.2, level: 1 }) ?? null; play(this.sys, 'match', s.done, 0.3, 1.3); }
  },
  learn(rec) {
    const parts = partsOf(this.sys, rec.node), white = parts.get('mallow_white') ?? null, done = parts.get('mallow_done') ?? null; let at = null;
    if (white && done) { rec.node.updateWorldMatrix(true, true); box.setFromObject(white); at = rec.node.worldToLocal(box.getCenter(new THREE.Vector3())); }
    const s = white && done ? { white, done, box: at, t: 0, brown: false, end: false, burn: 0, flame: null } : { white: null, done: null, box: null }; this.sweets.set(rec.node, s); return s;
  },

  interact(kind, ev) { if (kind !== 'use' || ev?.held) return false; this.light(!this.lit); return true; },
  prompt(ev) { return ev?.held ? null : this.lit ? 'Put out fire' : 'Light fire'; },
};
