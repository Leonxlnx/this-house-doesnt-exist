// Shared by the kitchen behaviours (range, ovens, microwave, fridge, dishwasher, sink, hood). No default export: the registry skips this file.
import * as THREE from 'three';

export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
/** Moves a towards b with time constant tau (seconds), the same at every frame rate. */
export const ease = (a, b, dt, tau) => b + (a - b) * Math.exp(-dt / Math.max(tau, 1e-4));
export const F = (c) => c * 1.8 + 32;
export const C = (f) => (f - 32) / 1.8;
/** Heating and cooling run this much faster than life: a litre of water boils in half a minute, an oven is hot in one. */
export const COOK_SPEED = 6;
export const ROOM_C = 22;
const NONE = [], v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), b1 = new THREE.Box3(), b2 = new THREE.Box3(), m1 = new THREE.Matrix4();

// ------------------------------------------------------------------ parts and joints

export function hsOf(sys, node) {
  const h = sys.hs?.(node); if (h) return h;
  const x = node?.userData?.hs; if (!x) return {};
  if (typeof x === 'object') return x;
  try { return JSON.parse(x); } catch { return {}; }
}
/** Map part name -> node of everything below an appliance. Other instances with their own behaviour are left out. */
export function partsOf(sys, root) {
  const out = new Map();
  const walk = (n) => { for (const c of n.children) { const h = hsOf(sys, c); if (h.prop) continue; if (h.part && !out.has(h.part)) out.set(h.part, c); walk(c); } };
  walk(root); return out;
}
/** Joint events, connected as soon as the joints exist: behaviours are set up a moment before the physics has them in tests, after it in the app. */
export class Wires {
  constructor(sys) { this.sys = sys; this.open = []; this.off = []; this.tries = 0; }
  on(node, event, fn) { if (node) { this.open.push([node, event, fn]); this.tries = 0; } return this; }
  /** Call it in update. True when everything is connected. */
  link() {
    const l = this.open; if (!l.length) return true; if (this.tries > 600 || (this.tries++ > 20 && this.tries % 15)) return false;
    for (let i = l.length - 1; i >= 0; i--) { const [node, event, fn] = l[i], j = this.sys.joints?.of?.(node); if (!j) continue; const off = j.on(event, fn); if (typeof off === 'function') this.off.push(off); l.splice(i, 1); }
    return !l.length;
  }
  joint(node) { return node ? this.sys.joints?.of?.(node) ?? null : null; }
  /** Call this when something else has to be undone with the behaviour. */
  also(fn) { if (typeof fn === 'function') this.off.push(fn); }
  dispose() { for (const f of this.off) { try { f(); } catch { /* already gone */ } } this.off.length = 0; this.open.length = 0; }
}
/** Turns a part back or forth with a target, but only when that changes something. Hand over a constant as `options`, it is called every frame. */
export function drive(joint, value, options) {
  if (!joint || Math.abs(joint.value - value) < (joint.angular ? 0.6 : 0.003)) return; const m = joint.motor; if (m && Math.abs(m.to / (joint.unit || 1) - value) < 1e-5) return;
  joint.target(value, options);
}
/**
 * A door that turns about its lower edge and the racks that are pulled out behind it: jointed parts never touch each other in the physics, so this does it, once a step. A door that is closing sends the racks in and
 * waits for them, a rack that is pulled out pushes a half open door down. racks: [{node, box}], joint: node -> its joint, gap: metres between a rack and the door when both are shut.
 */
export function doorWaits(door, racks, joint, gap = 0.026) {
  if (!door?.node) return; let stop = 0; const v = door.value, home = door.motor?.to === 0, fast = door.velocity;
  for (let i = 0; i < racks.length; i++) {
    const r = racks[i], j = joint(r.node); if (!j || j.value <= gap) continue; if (r.high === undefined) { const e = door.node.matrixWorld.elements; door.node.updateWorldMatrix(true, false); r.high = Math.max(0.02, worldBox(r.node, r.box).min.y - e[13]); }
    const at = Math.atan2(j.value - gap, r.high) * 57.29578 + 0.5; if (at > stop) stop = at; if ((fast < -2 || door.waits) && v < at + 25 && !j.hand) { if (j.locked) j.unlock(); drive(j, 0, RACK_IN); }
  }
  if (stop > v) { const on = home || door.waits; door.set(Math.min(stop, door.max)); door.waits = on; } else if (door.waits && (!stop || v > stop + 1)) { door.waits = false; if (!door.hand && !door.motor) door.target(0, { speed: 95 }); }
}
const RACK_IN = { speed: 1.1 };
export function lockIf(joint, wrong, reason) { if (!joint) return; if (wrong && !joint.locked) joint.lock(reason); else if (!wrong && joint.locked) joint.unlock(); }

/** A finger tap on a button, for E and for calls from code. */
export function tap(sys, joint) { if (!joint?.finger) return false; joint.finger(true, 0.6); if (sys.interact?.after) sys.interact.after(0.12, () => joint.finger(false)); else joint.finger(false); return true; }

// ------------------------------------------------------------------ sound

export const play = (sys, name, at, gain = 1, rate = 1) => { try { sys.audio?.play?.(name, { at, gain, rate }); } catch { /* sound is never worth a stop */ } };
/** A running noise that starts when its gain rises and ends when it is silent. */
export class Hum {
  constructor(sys, name, at) { this.sys = sys; this.name = name; this.at = at; this.h = null; this.gain = 0; }
  set(gain, rate = 1) {
    this.gain = gain; if (gain > 0.004) { this.h ??= this.sys.audio?.loop?.(this.name, { at: this.at, gain, rate }) ?? null; if (this.h) { this.h.gain = gain; this.h.rate = rate; } } else if (this.h) { this.h.stop?.(); this.h = null; }
  }
  stop() { this.gain = 0; this.h?.stop?.(); this.h = null; }
}
/** Piezo beeps of an appliance: play([[0, 0.6], [0.3, 0.6]]) = times and gains. */
export class Beeper {
  constructor(sys, node) { this.sys = sys; this.node = node; this.queue = []; this.t = 0; this.count = 0; }
  beep(gain = 0.5, rate = 1) { this.count++; play(this.sys, 'beep', this.node, gain, rate); }
  /** n beeps, `gap` seconds apart. */
  row(n, gap = 0.6, gain = 0.6, rate = 1) { this.queue = Array.from({ length: n }, (_, i) => [i * gap, gain, rate]); this.t = 0; }
  update(dt) { if (!this.queue.length) return; this.t += dt; while (this.queue.length && this.queue[0][0] <= this.t) { const [, g, r] = this.queue.shift(); this.beep(g, r); } }
  stop() { this.queue.length = 0; }
}

// ------------------------------------------------------------------ light

/** The lamp inside an appliance. Its group is off unless `on` says otherwise, also when the house switches its lamps on in the evening. */
export class ApplianceLamp {
  /**
   * node, reach, [x, y, z]: a small light casts no shadow, so the lamp of an oven shone through its back wall onto the tiles and the counter. With a reach (metres) it stops at the walls;
   * the third moves it from its glass into the room it lights (Blender axes): further in front it reaches the open door and still not the wall behind. watts: another strength than in the build.
   */
  constructor(sys, id, node = null, reach = 0, shift = null, watts = 0) {
    this.g = id ? sys.lights?.group?.(id) ?? null : null; this.want = false; this.t = 0; this.level = 1; this.own = null; const l = node && reach ? hsOf(sys, node).light : null; if (!l || !sys.lights?.small) return;
    let at = node; if (shift && node.parent) { sys.lights.small(node, l)?.remove?.(); at = this.at = new THREE.Object3D(); at.name = 'lamp_inside'; at.position.set(node.position.x + shift[0], node.position.y + shift[2], node.position.z - shift[1]); node.parent.add(at); }
    this.own = sys.lights.small(at, { ...l, watts: watts || l.watts, range: reach });
  }
  dispose() { this.own?.remove?.(); this.own = null; this.at?.removeFromParent(); this.at = null; }
  set(on, fade = 0.12, level = 1) { const l = on ? level : 0; if (on !== this.want || (on && level !== this.level)) { this.want = on; this.level = level; this.g?.set(l, fade, 'appliance'); } }
  /** Off for somebody on the other side of the wall behind the appliance. */
  hide(away) { if (this.own && (this.own.level > 0) === away) this.own.level = away ? 0 : 1; }
  update() { if (!this.g) return; const on = (this.g.goal ?? this.g.level) > 0.001; if (on !== this.want) this.g.set(this.want ? this.level : 0, 0, 'appliance'); }
}

// ------------------------------------------------------------------ clock and digits

const HOUR = { morning: 8 * 60 + 24, afternoon: 16 * 60 + 7, evening: 20 * 60 + 24, night: 22 * 60 + 38 };
/** Minutes since midnight in the house. Every clock of the kitchen shows this one. */
export const minutes = (sys) => (Math.floor((HOUR[sys.timeOfDay] ?? HOUR.afternoon) + (sys.time ?? 0) / 60)) % 1440;
export const clockText = (sys) => { const m = minutes(sys), h = Math.floor(m / 60) % 12 || 12; return `${h}:${String(m % 60).padStart(2, '0')}`; };
export const mmss = (s) => { s = Math.max(0, Math.ceil(s - 1e-6)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };

const SEG = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg', '-': 'g', E: 'afged', n: 'egc', d: 'bcdeg', o: 'cdeg', r: 'eg', H: 'fbgec', h: 'fgec', I: 'ef', L: 'fed', O: 'abcdef', P: 'abfge', A: 'abcefg', b: 'cdefg', C: 'afed', F: 'afge', t: 'fged', U: 'bcdef', S: 'afgcd', y: 'bcdfg', u: 'cde', ' ': '' };
function segment(k, x, y, w, h, t) {
  const g = h * 0.012, i = t * 0.6, o = t * 1.3, m = y + h / 2;
  switch (k) {
    case 'a': return [x + i, y, x + w - i, y, x + w - o, y + t, x + o, y + t];
    case 'd': return [x + o, y + h - t, x + w - o, y + h - t, x + w - i, y + h, x + i, y + h];
    case 'g': return [x + t * 1.1, m - t / 2, x + w - t * 1.1, m - t / 2, x + w - t * 0.5, m, x + w - t * 1.1, m + t / 2, x + t * 1.1, m + t / 2, x + t * 0.5, m];
    case 'f': return [x, y + t * 0.7, x + t, y + t * 1.4, x + t, m - t * 0.7, x, m - g];
    case 'b': return [x + w, y + t * 0.7, x + w - t, y + t * 1.4, x + w - t, m - t * 0.7, x + w, m - g];
    case 'e': return [x, m + g, x + t, m + t * 0.7, x + t, y + h - t * 1.4, x, y + h - t * 0.7];
    default: return [x + w, m + g, x + w - t, m + t * 0.7, x + w - t, y + h - t * 1.4, x + w, y + h - t * 0.7];
  }
}
/** Width of a text in seven-segment digits of height h. */
export function digitsWidth(text, h) { let w = 0; for (const c of text) w += c === ':' || c === '.' ? h * 0.2 : h * 0.645; return w - h * 0.125; }
/** Seven-segment text, left edge x, top y. Slightly slanted, as real displays are. */
export function digits(ctx, text, x, y, h, colour) {
  const w = h * 0.52, t = w * 0.17; ctx.save(); ctx.transform(1, 0, -0.07, 1, 0.07 * (y + h / 2), 0); ctx.fillStyle = colour;
  for (const c of text) {
    if (c === ':') { for (const s of [-0.18, 0.18]) { ctx.beginPath(); ctx.arc(x + h * 0.045, y + h / 2 + s * h, w * 0.1, 0, 7); ctx.fill(); } x += h * 0.2; continue; }
    if (c === '.') { ctx.beginPath(); ctx.arc(x + h * 0.03, y + h - w * 0.09, w * 0.09, 0, 7); ctx.fill(); x += h * 0.2; continue; }
    for (const k of SEG[c] ?? SEG[c.toLowerCase()] ?? '') { const p = segment(k, x, y, w, h, t); ctx.beginPath(); ctx.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) ctx.lineTo(p[i], p[i + 1]); ctx.closePath(); ctx.fill(); }
    x += h * 0.645;
  }
  ctx.restore();
}
/**
 * A small LED display: big digits, small words around them. `face` is plain data, so a test can read what the display says:
 * {main: '4:07', unit: '°F', left: ['Bake'], right: ['Convection'], dim: 0..1}
 */
export class Led {
  constructor(sys, node, w, h, { colour = '#dfeaff', strength } = {}) {
    this.w = w; this.h = h; this.colour = colour; this.face = { main: '', unit: '', left: NONE, right: NONE }; this.key = ''; this.stamp = -1; this.mark = null; this.screen = null;
    try { this.screen = node ? sys.screen?.(node, w, h, (ctx) => this.draw(ctx), { hz: 0, ...(strength ? { strength } : {}) }) ?? null : null; } catch (e) { sys.report?.('kitchen display', e); }
  }
  /** The time of day: nothing is built until the minute changes. right: one constant list per meaning. */
  clock(sys, right = NONE) { const m = minutes(sys); if (this.stamp === m && this.mark === right) return; this.show(clockText(sys), '', NONE, right); this.stamp = m; this.mark = right; }
  show(main, unit = '', left = NONE, right = NONE) {
    this.stamp = -1; const key = `${main}|${unit}|${left}|${right}`; if (key === this.key) return; this.key = key; this.face = { main, unit, left, right }; this.screen?.redraw?.();
  }
  level(v) { if (this.screen) this.screen.level = v; }
  draw(ctx) {
    const { w, h, colour } = this, f = this.face, dh = h * 0.5, dw = digitsWidth(f.main, dh), x = w / 2 - dw / 2, y = h * 0.27;
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h); if (f.main) digits(ctx, f.main, x, y, dh, colour);
    ctx.fillStyle = colour; ctx.textBaseline = 'alphabetic'; ctx.font = `500 ${Math.round(h * 0.17)}px "Helvetica Neue", Arial, sans-serif`;
    if (f.unit) { ctx.textAlign = 'left'; ctx.fillText(f.unit, x + dw + h * 0.08, y + h * 0.17); }
    ctx.font = `500 ${Math.round(h * 0.135)}px "Helvetica Neue", Arial, sans-serif`;
    ctx.textAlign = 'left'; f.left.forEach((s, i) => ctx.fillText(s, w * 0.035, h * (0.36 + i * 0.2)));
    ctx.textAlign = 'right'; f.right.forEach((s, i) => ctx.fillText(s, w * 0.965, h * (0.36 + (i + (f.unit ? 1 : 0)) * 0.2)));       // under the unit, never beside it
  }
  dispose() { this.screen?.stop?.(); this.screen = null; }
}

// ------------------------------------------------------------------ boxes and things in them

/** Bounds of a node's own meshes in its own frame, without effects. Box3, may be empty. */
export function ownBox(node, out = new THREE.Box3()) {
  out.makeEmpty(); node.updateWorldMatrix(true, true); m1.copy(node.matrixWorld).invert();
  const walk = (n) => { if (n.userData?.fx) return; if (n.isMesh && n.geometry) { n.geometry.boundingBox ?? n.geometry.computeBoundingBox(); b2.copy(n.geometry.boundingBox).applyMatrix4(n.matrixWorld).applyMatrix4(m1); out.union(b2); } for (const c of n.children) walk(c); };
  walk(node); return out;
}
/** Calls fn(record) for every loose thing whose middle is in the world box. */
export function propsIn(sys, box, fn) {
  if (box.isEmpty() || !sys.physics?.inside) return; box.getCenter(v1); box.getSize(v2).multiplyScalar(0.5);
  const box0 = seek.box, fn0 = seek.fn; seek.box = box; seek.fn = fn; try { sys.physics.inside(v1, v2, sift); } finally { seek.box = box0; seek.fn = fn0; }
}
const v3 = new THREE.Vector3(), seek = { box: null, fn: null };
function sift(rec) { if (seek.box.containsPoint(rec.node.getWorldPosition(v3)) || seek.box.containsPoint(centreOf(rec, v3))) seek.fn(rec); }
/** Middle of a loose thing in the world. */
export function centreOf(rec, out = new THREE.Vector3()) { if (rec.bc) { out.copy(rec.bc); return rec.node.localToWorld(out); } return rec.node.getWorldPosition(out); }
export const worldBox = (node, local, out = new THREE.Box3()) => { node.updateWorldMatrix(true, false); return out.copy(local).applyMatrix4(node.matrixWorld); };

// ------------------------------------------------------------------ heat in loose things

/** J/(kg K) for the `mat` names of CONTRACT section 3. */
const HEAT = { ceramic: 850, glass: 800, stone: 850, metal: 480, metal_thin: 700, wood: 1700, plastic: 1500, rubber: 1700, fabric: 1300, paper: 1400, cardboard: 1400, leather: 1500, foam: 1400, food: 3300, food_soft: 3500, food_hard: 3000, liquid_full: 3900 };
/** Food by its material (food_soft, food_hard), or because the prop says "food": true. */
export const isFood = (mat, hs) => (typeof mat === 'string' && mat.startsWith('food')) || !!hs?.food;
/** Cans, foil, pans, cutlery. */
export const isMetal = (mat) => mat === 'metal' || mat === 'metal_thin';
/** J/K of a litre of water, J to turn a litre into steam. */
const LITRE = 4186, BOIL = 2.26e6;
/** W/m2 that a wet surface at T loses by evaporation: a coffee at 80 °C about 3 kW, boiling water 7 kW. */
const wetLoss = (T) => 7000 * ((T / 100) ** 4 - 0.0023);
/** Liquids somebody could see are made one a picture and only within 8 m of the eye: forty at once were nine tenths of the setup of the kitchen (28 Dec). first: asked in setup(), where only stills and tests without pictures get theirs. */
let turn = -1; const _here = new THREE.Vector3();
export function myTurn(sys, node, first = false) {
  const n = sys.shot ? undefined : sys.loop?.frames; if (n === undefined) return true; if (first || n === turn) return false;
  if (sys.camera && node.getWorldPosition(_here).distanceToSquared(sys.camera.position) > 64) return false; turn = n; return true;
}
/** The liquid effect that sits in a container prop, or null. */
export function liquidIn(sys, node) {
  const all = sys.fx?.receivers; if (!all) return null;
  for (const r of all) if (r.kind === 'liquid' && r.node) for (let o = r.node; o; o = o.parent) if (o === node) return r;
  return null;
}
/**
 * Temperatures of loose things: pans on a burner, a mug in the microwave. One per house. Heat goes in from the appliances and out to the
 * room (air, radiation, evaporation), both COOK_SPEED times faster than life, so the temperature where the two meet is the real one:
 * an open pot on the smallest flame stays just below the boil, with a lid it bubbles.
 */
class Thermal {
  constructor(sys) { this.sys = sys; this.hot = new Map(); this.last = -1; }
  of(rec) {
    let h = this.hot.get(rec.node); if (h) return h;
    const hs = rec.hs ?? hsOf(this.sys, rec.node), mass = Math.max(rec.mass ?? hs.mass ?? 0.4, 0.02), kind = rec.mat ?? hs.mat ?? 'ceramic', c = HEAT[kind] ?? 900, r = clamp(rec.radius ?? 0.06, 0.02, 0.2);
    const size = rec.bh ? rec.bh : v1.set(r, r, r); h = { rec, node: rec.node, T: ROOM_C, base: mass * c, food: isFood(kind, hs), area: 6.4 * (size.x * size.y + size.y * size.z + size.x * size.z), open: 3 * size.x * size.z, top: rec.bc ? [rec.bc.x, rec.bc.y + size.y * 0.7, rec.bc.z] : [0, r, 0], size: clamp(Math.min(size.x, size.z) * 1.5, 0.02, 0.2), liquid: null, litres: 0, inflow: ROOM_C, vapour: 0, seek: 0, inside: 0, boiling: 0, hiss: 0, lid: false, steam: null, boil: null, gone: 0 };
    this.hot.set(rec.node, h); return h;
  }
  /** Joules per kelvin of the thing and what is in it. */
  capacity(h) { return h.base + (h.liquid?.litres ?? 0) * LITRE; }
  /** joules arrive; nothing gets hotter than `max` that way. */
  add(rec, joules, max = 300) { const h = this.of(rec); this.look(h); if (h.T < max) this.warm(h, Math.min(joules, (max - h.T) * this.capacity(h))); return h; }
  /** Hot air or hot water around it: closes the gap to `T` with the time constant that mass and surface give. k = W/(m2 K). Meanwhile it loses nothing to the room. */
  soak(rec, T, dt, k = 45) { const h = this.of(rec); this.look(h); h.inside = 0.7; const c = this.capacity(h), q = (T - h.T) * c * (1 - Math.exp((-k * h.area * dt * COOK_SPEED) / c)); this.warm(h, q); return h; }
  /** Heat flows from a hot thing into another one that lies on it, over the footprint of the upper one. */
  touch(from, rec, dt, max = 160) { const h = this.of(rec); this.look(h); const c = this.capacity(h); if (!(from.T > h.T) || h.T >= max) return h; const q = Math.min((from.T - h.T) * 250 * h.open * dt * COOK_SPEED, (max - h.T) * c); this.warm(h, q); this.warm(from, -q); return h; }
  /** Water of a tap runs over it or into it. Cold water takes the heat of a pan within seconds, with a hiss. */
  wetted(rec, T, litres, into = false) {
    let h = this.hot.get(rec.node); if (!h && T < 32) return null; h ??= this.of(rec); h.inflow = T; if (into) return h;
    const c = this.capacity(h); if (h.T > 115) { if (!(h.hiss > 0.3)) play(this.sys, 'sizzle', h.node, 0.5); h.hiss = 1; } this.warm(h, (T - h.T) * c * (1 - Math.exp((-0.5 * litres * LITRE) / c))); return h;
  }
  warm(h, joules) {
    h.gone = 0; const c = this.capacity(h), l = h.liquid?.litres ?? 0; h.T += joules / c;
    if (l > 0 && h.T > 100) { const extra = (h.T - 100) * c, used = Math.min(extra, l * BOIL); h.liquid.add(-used / BOIL); h.litres = h.liquid.litres; h.boiling = Math.min(1.2, h.boiling + used / 2500); h.T = 100 + (extra - used) / h.base; }       // the rest leaves as steam, a dry pot gets hotter
  }
  /** Water that came in since the last look brings its own temperature. What is poured out takes its heat along. */
  mix(h) { const l = h.liquid?.litres ?? 0, more = l - h.litres; h.litres = l; if (more < 1e-6) return; const old = h.base + (l - more) * LITRE; h.T = (h.T * old + h.inflow * more * LITRE) / (old + more * LITRE); if (h.T > 100) this.warm(h, 0); }
  look(h) { if (h.seek-- <= 0) { h.seek = 30; const l = liquidIn(this.sys, h.node); if (l !== h.liquid) { h.liquid = l; h.litres = 0; } } if (h.liquid && !this.sys.fx?.receivers?.has(h.liquid)) { h.liquid = null; h.litres = 0; } this.mix(h); }
  temperature(node) { return this.hot.get(node)?.T ?? ROOM_C; }
  /** Every appliance calls it, the first one of a frame does the work. */
  update() {
    const now = this.sys.time ?? 0; if (now === this.last) return; const dt = this.last < 0 ? 0 : Math.min(now - this.last, 0.5); this.last = now; if (!(dt > 0)) return;
    for (const h of this.hot.values()) {
      if (!h.node.parent) { this.drop(h); continue; } this.look(h);
      const wet = (h.liquid?.litres ?? 0) > 1e-4, c = this.capacity(h), over = h.T - ROOM_C, damp = wet || h.food;
      // air and radiation take more from a hotter thing, wet surfaces lose most by evaporation, unless there is a lid
      const dry = h.inside > 0 ? 0 : h.area * (9 + 0.045 * Math.abs(over)) * over, vapour = damp && h.T > 30 ? h.open * wetLoss(h.T) * (h.lid ? 0.12 : 1) : 0, lost = ((dry + vapour) * dt * COOK_SPEED) / c;
      h.T -= over > 0 ? Math.min(lost, over) : Math.max(lost, over); h.inside = Math.max(0, h.inside - dt); h.boiling = Math.max(0, h.boiling - dt * 1.6); h.hiss = Math.max(0, h.hiss - dt * 1.2);
      if (wet && (h.vapour += (vapour * dt * COOK_SPEED) / BOIL) > 0.002) { h.liquid.add(-Math.min(h.vapour, h.liquid.litres)); h.litres = h.liquid.litres; h.vapour = 0; }                 // in small steps: a liquid that changes has to be drawn anew
      const bubble = wet ? Math.max(smooth(82, 97, h.T) * 0.35, Math.min(1, h.boiling)) * smooth(80, 88, h.T) : 0; if (bubble > 0.02 && h.liquid) { h.liquid.bubbles = Math.max(h.liquid.bubbles ?? 0, bubble); h.liquid.stir = Math.max(h.liquid.stir ?? 0, bubble * 0.8); }
      const rate = Math.max(damp ? smooth(48, 98, h.T) * (h.food && !wet ? 0.4 : 0.55 + 0.75 * h.boiling) * (h.lid ? 0.22 : 1) : 0, h.hiss);
      if (rate > 0.01) { h.steam ??= this.sys.fx?.steam?.({ at: this.surface(h), size: h.size, rate: 0, height: 0.2 + 2 * h.size }) ?? null; if (h.steam) h.steam.rate = rate; } else if (h.steam) { h.steam.rate = 0; if (h.T < 40) { h.steam.dispose?.(); h.steam = null; } }
      if (bubble > 0.05) h.boil ??= new Hum(this.sys, 'water_boil', h.node); h.boil?.set(bubble * 0.6, 0.9 + 0.2 * bubble);
      if (this.sys.interact?.registry) for (const i of this.sys.interact.registry.byNode?.get?.(h.node) ?? NONE) i.heated?.(h.T, dt);
      h.gone = Math.abs(h.T - ROOM_C) < 1.5 ? h.gone + dt : 0; if (h.gone > 4) this.drop(h);
    }
  }
  /** Steam rises from the surface of the liquid, not from the rim. */
  surface(h) { const sys = this.sys; return (out) => { h.node.updateWorldMatrix(true, false); out.set(h.top[0], h.top[1], h.top[2]); h.node.localToWorld(out); const l = h.liquid; if (l && sys.fx?.receivers?.has(l)) { const y = l.surfaceY; if (Number.isFinite(y)) out.y = y + 0.004; } return out; }; }
  drop(h) { h.steam?.dispose?.(); h.steam = null; h.boil?.stop(); this.hot.delete(h.node); }
}
const services = new WeakMap();
export function thermalOf(sys) { let t = services.get(sys); if (!t) services.set(sys, (t = new Thermal(sys))); return t; }

/** Joint value 0..1 of a door for the tests "is it shut": closed doors keep heat and light in. */
export const isOpen = (joint, limit) => !!joint && joint.value - joint.min > limit;
/** World direction of a node's local three axis. */
export const worldDir = (node, x, y, z, out = new THREE.Vector3()) => { node.updateWorldMatrix(true, false); return out.set(x, y, z).transformDirection(node.matrixWorld); };
export { THREE };

const UP = new THREE.Vector3(0, 1, 0);
/** The hand sets the held thing down at a point. Also right when it is called from update(): the hand learns its new goal before the next physics step. */
export function setDown(sys, point, normal = UP) { if (!sys.grab?.putDown || sys.grab.putDown(point.clone(), normal.clone()) === false) return false; sys.interact?.hand?.update?.(1e-3); return true; }
