// Shared by all use_*.js: sounds with a fallback, the hand that moves a tool along a path, parts cut out of a merged mesh, things made at runtime,
// things that stick to other things. No default export: this file is not a behaviour.
import * as THREE from 'three';
import { G as BIT, GROUPS, groups } from '../physics/groups.js';
import { propParts } from '../physics/shapes.js';

export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (x) => { const t = clamp(x); return t * t * (3 - 2 * t); };
/** x goes towards `to` by at most `step`. */
export const toward = (x, to, step) => (x < to ? Math.min(to, x + step) : Math.max(to, x - step));
export const UP = Object.freeze(new THREE.Vector3(0, 1, 0));
export const RAD = Math.PI / 180;
export const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const _a = v3(), _b = v3(), _c = v3(), _d = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4();

export function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
/** The same thing is always worn, turned and coloured the same way. */
export function seedOf(node) { const s = String(node?.userData?.id ?? node?.name ?? ''); let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }

// ================================================================ things
export function hsOf(sys, node) { if (!node) return {}; if (sys?.hs) return sys.hs(node) ?? {}; const h = node.userData?.hs; try { return h ? (typeof h === 'string' ? JSON.parse(h) : h) : {}; } catch { return {}; } }
export const labelOf = (sys, node) => String(hsOf(sys, node).name ?? '').toLowerCase();
export const recOf = (sys, node) => (node ? sys.physics?.recOf?.(node) ?? null : null);
/** The loose thing a node belongs to, or null. */
export const propOf = (sys, node) => { const r = recOf(sys, node); return r?.kind === 'prop' ? r : null; };
export const isHeld = (sys, node) => !!node && sys.grab?.held === node;
/** First behaviour on a thing that has this method. */
export function having(sys, node, method) { for (const b of node ? sys.interact?.registry?.chain?.(node) ?? [] : []) if (typeof b[method] === 'function') { sys.interact.registry.touch?.(b); return b; } return null; }
export const isPaper = (r) => !!r && (r.mat === 'paper' || r.mat === 'cardboard');
/** Was it a short press? The right button with a tool in the hand gives only the time (interact/index.js toolDuring), the left one a click. */
export const tapped = (ev) => ev.click === true || (ev.tool === true && ev.time > 0 && ev.time < 0.24);
/** Gravity of a thing off and on again. While a hand holds it the hand keeps the old value and gives it back on release (hand.js), so the value has to change there. */
export function weigh(sys, r, on) { const b = r?.body; if (!b?.isValid?.()) return; const h = sys.interact?.hand; if (r.held && h?.rec === r) h.gravity = on ? 1 : 0; else b.setGravityScale(on ? 1 : 0, true); }
/** Runs fn after a while in physics time; without the interaction (tests of single parts) at once. */
export function later(sys, seconds, fn) { if (sys.interact?.after) sys.interact.after(seconds, fn); else fn(); }
export const note = (sys, text, seconds = 3) => { try { sys.ui?.note?.(text, seconds); } catch { /* a hint is never worth an error */ } };
/** Everything that follows a runtime change of a drawing: light of the house on new meshes, a moved part. */
export const adopt = (sys, node) => { try { sys.world?.adopt?.(node); } catch { /* optional */ } return node; };
export const touch = (sys, node) => { try { sys.world?.touch?.(node); } catch { /* optional */ } };
export const release = (sys, node) => { try { sys.world?.release?.(node); } catch { /* optional */ } };

// ================================================================ sound
// n: names in order of preference. The last one exists in audio/catalog.js today, the ones before it are wishes (cook/lanes/D/beh_small.md);
// r is the pitch that makes the last one fit. g is the gain.
export const SOUND = {
  match: { n: ['match'], g: 0.35 }, flint: { n: ['lighter_flint', 'spark'], g: 0.4, r: 1.35 }, blow: { n: ['candle_out'], g: 0.25 },
  uncap: { n: ['pen_uncap', 'button_up'], g: 0.35, r: 1.25 }, cap: { n: ['pen_cap', 'button_down'], g: 0.4, r: 1.2 }, pen_click: { n: ['pen_click', 'button_down'], g: 0.35, r: 1.5 }, pen_tap: { n: ['pen_tap', 'metal_tick'], g: 0.05, r: 0.8 },
  snip: { n: ['scissors_snip', 'slice'], g: 0.35, r: 1.5 }, tear: { n: ['paper_tear', 'zip'], g: 0.3, r: 1.7 }, tear_short: { n: ['tape_tear', 'page_turn'], g: 0.55, r: 1.6 }, crumple: { n: ['paper_crumple', 'page_turn'], g: 0.6, r: 1.25 }, paper: { n: ['page_turn'], g: 0.45 }, paper_soft: { n: ['paper_slide', 'page_turn'], g: 0.2, r: 1.2 },
  staple: { n: ['stapler', 'latch_appliance'], g: 0.3, r: 1.7 }, stick: { n: ['tape_press', 'cloth'], g: 0.3, r: 1.5 }, peel: { n: ['tape_peel', 'page_turn'], g: 0.35, r: 1.8 },
  shuffle: { n: ['cards_shuffle', 'page_turn'], g: 0.5, r: 1.7 }, card: { n: ['card_flick', 'page_turn'], g: 0.3, r: 2.0 }, dice: { n: ['dice_shake', 'ball_click'], g: 0.18, r: 1.7 },
  brick_on: { n: ['brick_click', 'button_down'], g: 0.6, r: 1.35 }, brick_off: { n: ['brick_off', 'button_up'], g: 0.6, r: 1.2 },
  umbrella_open: { n: ['umbrella_open', 'cloth'], g: 0.9, r: 0.8 }, umbrella_close: { n: ['umbrella_close', 'cloth'], g: 0.6, r: 1.0 }, catch: { n: ['button_big'], g: 0.35, r: 1.3 },
  zip: { n: ['zip'], g: 0.5 }, bag: { n: ['cloth'], g: 0.6, r: 0.85 }, buckle: { n: ['buckle', 'button_big'], g: 0.35, r: 1.4 },
  cap_turn: { n: ['cap_turn', 'knob_tick'], g: 0.4, r: 0.9 }, cap_seal: { n: ['bottle_cap'], g: 0.35, r: 1.15 }, lid_metal: { n: ['jar_open', 'can_open'], g: 0.3, r: 0.9 }, pills: { n: ['pill_rattle', 'lid_rattle'], g: 0.16, r: 2.2 }, glug: { n: ['glug'], g: 0.4 },
  spray: { n: ['spray_bottle', 'candle_out'], g: 0.45, r: 1.4 }, wipe: { n: ['cloth'], g: 0.3, r: 1.1 }, tissue: { n: ['tissue_pull', 'cloth'], g: 0.35, r: 1.5 }, roll: { n: ['paper_roll', 'knob_tick'], g: 0.3, r: 0.7 },
  coin: { n: ['coin_flip', 'metal_tick'], g: 0.4, r: 1.6 }, coin_land: { n: ['coin_slot'], g: 0.3, r: 1.2 }, keys: { n: ['keys_jingle'], g: 0.5 }, key_one: { n: ['keys_jingle'], g: 0.25, r: 1.2 },
  fold: { n: ['glasses_fold', 'button_up'], g: 0.35, r: 1.4 }, band: { n: ['headband', 'wood_creak'], g: 0.15, r: 1.8 },
  tap_glass: { n: ['key_press'], g: 0.12, r: 1.4 }, buzz: { n: ['phone_buzz', 'relay'], g: 0.3, r: 0.6 }, cover_off: { n: ['battery_door', 'button_down'], g: 0.5, r: 1.1 }, battery_in: { n: ['battery_in', 'button_big'], g: 0.3, r: 1.2 },
  bulb_turn: { n: ['bulb_turn', 'metal_tick'], g: 0.25, r: 0.8 }, bulb_on: { n: ['relay'], g: 0.15, r: 1.6 }, screw_turn: { n: ['screw_turn', 'knob_tick'], g: 0.4, r: 0.7 }, wood_squeak: { n: ['wood_creak'], g: 0.25, r: 1.7 }, slip: { n: ['metal_tick'], g: 0.5 },
  hammer: { n: ['hammer_nail', 'drawer_knock'], g: 0.7, r: 1.5 }, hammer_dull: { n: ['drawer_knock'], g: 0.6, r: 0.9 }, nail_bent: { n: ['metal_tick'], g: 0.6, r: 0.7 },
  tape_out: { n: ['measure_pull', 'knob_tick'], g: 0.2, r: 1.8 }, tape_snap: { n: ['measure_snap', 'spring_stop'], g: 0.35, r: 1.5 }, lock: { n: ['measure_lock', 'button_down'], g: 0.5, r: 0.9 },
  plug_in: { n: ['plug_pop'], g: 0.5, r: 0.9 }, plug_out: { n: ['plug_pop'], g: 0.5, r: 1.1 }, hook_on: { n: ['metal_tick'], g: 0.25 }, frame_off: { n: ['wood_creak'], g: 0.2, r: 1.5 }, water_hit: { n: ['drip'], g: 0.25, r: 0.9 },
  band_pull: { n: ['band_stretch', 'headband'], g: 0.25, r: 1.4 }, band_snap: { n: ['band_snap', 'measure_snap'], g: 0.3, r: 1.7 }, pin_in: { n: ['pin_in', 'pen_cap'], g: 0.35, r: 1.3 }, clip: { n: ['clip_on', 'pen_click'], g: 0.4, r: 0.8 }, sharpen: { n: ['pencil_sharpen', 'screw_turn'], g: 0.35, r: 1.4 }, pop: { n: ['bubble_pop', 'cork_pop'], g: 0.2, r: 2.2 },
  wind: { n: ['wind_up', 'knob_tick'], g: 0.35, r: 1.5 }, blade_slide: { n: ['blade_slide', 'measure_lock'], g: 0.35, r: 1.4 }, rattle_dry: { n: ['cereal_rattle'], g: 0.4 }, rattle_grain: { n: ['grain_rattle', 'cereal_rattle'], g: 0.35, r: 1.35 }, rattle_metal: { n: ['screws_rattle', 'coin_drop'], g: 0.3, r: 0.9 }, rattle_wood: { n: ['wood_rattle', 'dice_shake'], g: 0.35, r: 0.75 }, rattle_seeds: { n: ['seeds_rattle', 'pill_rattle'], g: 0.1, r: 1.5 },
  envelope: { n: ['envelope_tear', 'page_turn'], g: 0.6, r: 0.75 }, book_open: { n: ['page_turn'], g: 0.45, r: 0.9 }, book_shut: { n: ['book_close'], g: 0.3 }, news: { n: ['newspaper', 'page_turn'], g: 0.8, r: 0.7 },
};
/** Plays a sound of the table once. */
export function sound(sys, key, at, gain = 1, rate = 1) {
  const s = SOUND[key], a = sys.audio; if (!s || !a?.play) return null; let i = s.n.length - 1; if (a.known) for (let k = 0; k < i; k++) if (a.known(s.n[k])) { i = k; break; }
  try { return a.play(s.n[i], { at, gain: s.g * gain, rate: (i === s.n.length - 1 ? s.r ?? 1 : 1) * rate * (0.96 + 0.08 * Math.random()) }); } catch { return null; }
}
/** Steady friction: felt on paper, tape leaving the roll, a cloth on a table. Made of filtered noise, silent while nothing moves. */
export const RUB = {
  pen: { color: 'white', cut: 5200, db: 38 }, pencil: { color: 'pink', cut: 4200, db: 42 }, marker: { color: 'pink', cut: 2600, db: 42 }, crayon: { color: 'pink', cut: 1600, db: 41 }, eraser: { color: 'brown', cut: 1500, db: 45 }, cloth: { color: 'pink', cut: 1700, db: 42 },
  tape: { color: 'white', cut: 6500, db: 56 }, scissors: { color: 'white', cut: 5200, db: 44 }, wind: { color: 'brown', cut: 500, db: 46 }, tear: { color: 'white', cut: 6000, db: 52 }, water: { color: 'pink', cut: 3200, db: 48 }, blade: { color: 'white', cut: 7500, db: 46 }, breath: { color: 'pink', cut: 1100, db: 46 }, wheels: { color: 'brown', cut: 1300, db: 47 },
};
export class Rub {
  constructor(sys, kind) { this.sys = sys; this.kind = RUB[kind] ?? RUB.cloth; this.at = v3(); this.h = null; this.g = 0; this.quiet = 0; }
  /** level 0..1, every frame while it may sound. */
  to(level, at = null, dt = 1 / 60) {
    if (at) this.at.copy(at); this.g += (clamp(level) - this.g) * (1 - Math.exp(-dt * 28)); if (this.g < 0.015) { this.g = 0; if (this.h && (this.quiet += dt) > 0.5) this.stop(); else if (this.h) this.h.gain = 0; return; } this.quiet = 0;
    if (!this.h) { try { this.h = this.sys.audio?.noise?.({ at: this.at, color: this.kind.color, cut: this.kind.cut, db: this.kind.db, gain: 0 }) ?? null; } catch { this.h = null; } } if (this.h) this.h.gain = 0.5 * this.g;
  }
  stop() { try { this.h?.stop?.(0.05); } catch { /* gone */ } this.h = null; this.g = 0; this.quiet = 0; }
}
/** A short breath of filtered noise. */
export function burst(sys, kind, at, seconds = 0.08, gain = 0.5) { const k = RUB[kind] ?? RUB.cloth; try { const h = sys.audio?.noise?.({ at, color: k.color, cut: k.cut, db: k.db + 4, gain }); if (h) later(sys, seconds, () => { try { h.stop?.(0.04); } catch { /* gone */ } }); } catch { /* no sound */ } }

// ================================================================ drawing: boxes, parts of a merged mesh, new meshes
/** The meshes of a thing that are its real surface: no colliders, no overlays of ours, nothing hidden. */
export function meshesOf(node, all = false) { const l = []; const visit = (n) => { if (/^col_/.test(n.userData?.name ?? n.name) || n.userData?.overlay || (!all && !n.visible)) return; if (n.isMesh && n.geometry?.attributes?.position) l.push(n); for (const c of n.children) visit(c); }; visit(node); return l; }
export const matName = (m) => { const x = Array.isArray(m?.material) ? m.material[0] : m?.material; return x?.userData?.hs?.name ?? x?.name ?? ''; };
/** Matrix from a child to the thing. */
export function toNode(node, child, out = new THREE.Matrix4()) { node.updateWorldMatrix(true, false); child.updateWorldMatrix(true, false); return out.copy(node.matrixWorld).invert().multiply(child.matrixWorld); }
/** Box of the drawn thing in its own axes. */
export function boxOf(node, list = meshesOf(node)) {
  const b = new THREE.Box3(); for (const m of list) { const M = toNode(node, m), P = m.geometry.attributes.position, step = P.count > 9000 ? 3 : 1; for (let i = 0; i < P.count; i += step) b.expandByPoint(_a.fromBufferAttribute(P, i).applyMatrix4(M)); }
  if (b.isEmpty()) b.set(v3(-0.02, 0, -0.02), v3(0.02, 0.02, 0.02)); return b;
}
/** Connected pieces of the drawn thing: parts were joined into one mesh but not welded, so a pen cap is still an island.
 *  [{mesh, tris: [corner indices], xyz: positions in the frame of the thing, box}] */
export function islands(node, list = meshesOf(node)) {
  const out = []; for (const mesh of list) {
    const g = mesh.geometry, P = g.attributes.position, n = P.count, M = toNode(node, mesh), xyz = new Float32Array(n * 3), up = new Int32Array(n), key = new Map(); const find = (i) => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; };
    for (let i = 0; i < n; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(M); xyz[i * 3] = _a.x; xyz[i * 3 + 1] = _a.y; xyz[i * 3 + 2] = _a.z; const k = `${Math.round(_a.x * 4e4)},${Math.round(_a.y * 4e4)},${Math.round(_a.z * 4e4)}`, f = key.get(k); if (f === undefined) { key.set(k, i); up[i] = i; } else up[i] = f; }
    const ix = g.index, count = ix ? ix.count : n, at = (i) => (ix ? ix.getX(i) : i); for (let t = 0; t + 2 < count; t += 3) { const a = find(at(t)), b = find(at(t + 1)); if (a !== b) up[b] = a; const c = find(at(t + 2)), r = find(a); if (c !== r) up[c] = r; }
    const by = new Map(); for (let t = 0; t + 2 < count; t += 3) { const r = find(at(t)); let e = by.get(r); if (!e) by.set(r, (e = { mesh, tris: [], xyz, box: new THREE.Box3() })); for (let k = 0; k < 3; k++) { const i = at(t + k); e.tris.push(i); e.box.expandByPoint(_a.set(xyz[i * 3], xyz[i * 3 + 1], xyz[i * 3 + 2])); } }
    out.push(...by.values());
  }
  return out;
}
const _n3 = new THREE.Matrix3();
/** One mesh from some islands of one source mesh, in the frame of the thing. */
export function meshFrom(node, mesh, list) {
  const g = mesh.geometry, N = g.attributes.normal, T = g.attributes.uv, C = g.attributes.color, map = new Map(), p = [], nn = [], t = [], c = [], ix = []; _n3.getNormalMatrix(toNode(node, mesh));
  for (const e of list) for (const i of e.tris) { let k = map.get(i); if (k === undefined) { map.set(i, (k = map.size)); p.push(e.xyz[i * 3], e.xyz[i * 3 + 1], e.xyz[i * 3 + 2]); if (N) { _a.fromBufferAttribute(N, i).applyMatrix3(_n3).normalize(); nn.push(_a.x, _a.y, _a.z); } if (T) t.push(T.getX(i), T.getY(i)); if (C) c.push(C.getX(i), C.getY(i), C.getZ(i)); } ix.push(k); }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); if (N) o.setAttribute('normal', new THREE.Float32BufferAttribute(nn, 3)); else o.computeVertexNormals(); if (T) o.setAttribute('uv', new THREE.Float32BufferAttribute(t, 2)); if (C) o.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); o.setIndex(ix);
  const m = new THREE.Mesh(o, mesh.material); m.name = `${mesh.name}_part`; m.castShadow = mesh.castShadow; m.receiveShadow = true; return m;
}
/** Splits the drawing of a thing into named groups. sort(island) gives the name, or nothing for the group 'body'. The old meshes are hidden.
 *  {body, <name>..., undo()}; every value is a THREE.Group below the thing with its pivot at the origin of the thing, see pivot(). */
export function split(sys, node, sort, list = islands(node)) {
  const by = new Map(), old = new Set(), out = {}; for (const e of list) { const name = sort(e) || 'body'; old.add(e.mesh); let m = by.get(name); if (!m) by.set(name, (m = new Map())); const l = m.get(e.mesh); if (l) l.push(e); else m.set(e.mesh, [e]); }
  for (const [name, m] of by) { const g = (out[name] = new THREE.Group()); g.name = name; for (const [mesh, l] of m) g.add(meshFrom(node, mesh, l)); node.add(g); adopt(sys, g); }
  for (const m of old) { m.visible = false; touch(sys, m); }
  Object.defineProperty(out, 'undo', { enumerable: false, value: () => { for (const g of Object.values(out)) { release(sys, g); g.removeFromParent(); g.traverse((n) => n.geometry?.dispose()); } for (const m of old) { m.visible = true; touch(sys, m); } } }); return out;
}
/** Puts the pivot of a group at p (frame of its parent). */
export function pivot(group, p) { for (const m of group.children) if (m.isMesh) m.geometry.translate(-p.x, -p.y, -p.z); else m.position.sub(p); group.position.copy(p); return group; }
/** One material per look for everything made at runtime. */
const plains = new Map();
export function plain(name, color, roughness = 0.6, more = {}) { let m = plains.get(name); if (!m) { m = new THREE.MeshStandardMaterial({ color, roughness, ...more }); m.name = `use_${name}`; plains.set(name, m); } return m; }
export function mesh(geometry, material, at = null, name = 'part') { const m = new THREE.Mesh(geometry, material); m.name = name; m.castShadow = true; m.receiveShadow = true; if (at) m.position.copy(at); return m; }

let made = 0;
/** A new loose thing. cols: [{size: [x, y, z], at: [x, y, z], rot: Euler}] in its own (three) axes. Gives the record of the physics, or null. */
export function loose(sys, { name, mass, mat = 'paper', meshes = [], cols = [], pos, quat = null, hs = {}, id = null }) {
  const root = new THREE.Group(); root.name = String(name).replace(/\W+/g, '_'); root.userData = { id: id ?? `use_${++made}`, hs: JSON.stringify({ prop: true, mass, mat, collider: 'compound', name, ...hs }) }; for (const m of meshes) root.add(m);
  cols.forEach((c, i) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...c.size)); m.name = `col_${i}`; m.position.set(...(c.at ?? [0, 0, 0])); if (c.rot) m.rotation.set(...c.rot); m.visible = false; root.add(m); });
  root.position.copy(pos); if (quat) root.quaternion.copy(quat); sys.scene.add(root); root.updateMatrixWorld(true); const r = sys.physics.adopt(root); if (!r) { root.removeFromParent(); return null; } r.home = null; r.home = { p: r.p1.clone(), q: r.q1.clone() }; return r;
}
/** Runtime things that may pile up (tissues, cut-offs, staples): the oldest one nobody holds goes when there are more than max. */
const piles = new Map();
export function pile(sys, kind, node, max) { let l = piles.get(kind); if (!l) piles.set(kind, (l = [])); l.push(node); for (let i = 0; l.length > max && i < l.length - 1; ) { const n = l[i]; if (!n.parent) l.splice(i, 1); else if (isHeld(sys, n)) i++; else { l.splice(i, 1); sys.physics.remove(n); } } }

/** The other hand is free: the new thing goes into it. Otherwise it stays where it is, with a small push. */
export function give(sys, rec, push = null) { if (!rec?.body) return false; if (!sys.grab?.held && sys.grab?.take?.(rec.node)) { const h = sys.interact?.hand; if (h) h.open = 0; return true; }          // hand.js keeps an open hand from the click, it would catch the thing again when it is dropped
  if (push) rec.body.applyImpulse({ x: push.x * rec.mass, y: push.y * rec.mass, z: push.z * rec.mass }, true); return false; }

// ================================================================ a tool that is led along a path
const LED = groups(BIT.HELD, BIT.ASK);
/** Leads the thing in the hand: a point of it (tip of a pen, mouth of a stapler) goes to a point of the world with a direction. The hand stays attached,
 *  so letting go in the middle just lets go. Call fixed(h) from the behaviour's fixed and stop() at the end. While it is led it does not push other things. */
export class Steer {
  constructor(sys) { this.sys = sys; this.on = false; this.node = null; this.local = v3(); this.point = v3(); this.quat = new THREE.Quaternion(); this.speed = 1.8; this.keep = v3(); this.err = 1; this.exact = false; this.was = v3(); this.fresh = true; }
  start(node, local, { speed = 1.8, ghost = true } = {}) {
    const r = propOf(this.sys, node); if (!r?.body || !isHeld(this.sys, node)) return false; if (this.on) this.stop(); this.on = true; this.node = node; this.rec = r; this.local.copy(local); this.speed = speed; this.err = 1; const h = this.sys.interact.hand; this.keep.copy(h.offsetTo); this.mid = h.auto; h.auto = false; this.ghost = ghost;
    if (ghost) for (const c of r.colliders ?? []) c.setCollisionGroups(LED); this.at(this.point); this.quat.copy(r.q1); this.fresh = true; return true;
  }
  aim(point, quat) { this.point.copy(point); if (quat) this.quat.copy(quat); }
  /** Where that point of the thing really is. exact = true: it stays on a goal that moves (a pen on its line) instead of running 0.03 s behind it. */
  at(out) { const b = this.rec.body, t = b.translation(), q = b.rotation(); return out.copy(this.local).applyQuaternion(_q2.set(q.x, q.y, q.z, q.w)).add(t); }
  fixed(h) {
    if (!this.on) return; const r = this.rec, b = r.body, hand = this.sys.interact.hand; if (!b?.isValid?.() || hand.node !== this.node || hand.mode !== 'hold') { this.stop(false); return; }
    const t = b.translation(), q = b.rotation(); _a.copy(this.point).sub(_b.copy(this.local).applyQuaternion(this.quat)); _a.sub(t); this.err = this.at(_c).distanceTo(this.point); const tau = Math.max(3.5 * h, 0.022); _a.divideScalar(tau); if (this.exact) { _b.subVectors(this.point, this.was); this.was.copy(this.point); if (!this.fresh && _b.length() < this.speed * h) _a.addScaledVector(_b, 1 / h); this.fresh = false; } if (_a.length() > this.speed) _a.setLength(this.speed); b.setLinvel({ x: _a.x, y: _a.y, z: _a.z }, true);
    _q.set(q.x, q.y, q.z, q.w).invert().premultiply(this.quat); if (_q.w < 0) _q.set(-_q.x, -_q.y, -_q.z, -_q.w); const s = Math.hypot(_q.x, _q.y, _q.z), k = s > 1e-6 ? (2 * Math.atan2(s, _q.w)) / s / tau : 0; _b.set(_q.x, _q.y, _q.z).multiplyScalar(k); if (_b.length() > 14) _b.setLength(14); b.setAngvel({ x: _b.x, y: _b.y, z: _b.z }, true);
    // the hand is where the thing is, otherwise it would slip out of the fingers
    hand.where(_c); hand.pos.copy(_c); hand.vel.set(0, 0, 0); hand.slip = hand.lost = 0; _d.copy(_c).sub(hand.eye ?? this.sys.camera.position); hand.offsetTo.set(_d.dot(hand.right), _d.dot(hand.up), _d.dot(hand.front)); hand.offset.copy(hand.offsetTo); hand.offsetV.set(0, 0, 0);
  }
  stop(back = true) {
    if (!this.on) return; this.on = false; const hand = this.sys.interact?.hand, held = hand?.node === this.node; if (held) { hand.auto = this.mid !== false; if (back) hand.offsetTo.copy(this.keep); }
    if (this.ghost) for (const c of this.rec.colliders ?? []) if (c.isValid?.()) c.setCollisionGroups(held ? GROUPS.held : GROUPS.prop); this.node = null; this.rec = null;
  }
}
/** Turns the thing so that its axis `from` (own frame) points along `to` (world) and its `side` stays as near as possible to `toSide`. */
export function orient(from, to, side = null, toSide = null, out = new THREE.Quaternion()) {
  out.setFromUnitVectors(_a.copy(from).normalize(), _b.copy(to).normalize()); if (!side) return out; _c.copy(side).applyQuaternion(out); _d.copy(toSide); _c.addScaledVector(_b, -_c.dot(_b)); _d.addScaledVector(_b, -_d.dot(_b)); if (_c.lengthSq() < 1e-8 || _d.lengthSq() < 1e-8) return out;
  _c.normalize(); _d.normalize(); const s = _a.crossVectors(_c, _d).dot(_b), k = _c.dot(_d); return out.premultiply(_q.setFromAxisAngle(_b, Math.atan2(s, k)));
}
/** The point on a plane the person points at when the hand is at `hand` (ev.hand): along the line of sight, null when it misses. */
export function onPlane(sys, hand, point, normal, out = v3()) {
  const eye = sys.camera.position; _a.copy(hand).sub(eye); const d = _a.dot(normal); if (Math.abs(d) < 1e-5) return null; const t = _b.copy(point).sub(eye).dot(normal) / d; if (!(t > 0.02) || t > 30) return null; return out.copy(eye).addScaledVector(_a, t);
}
/** Right and up of the person, level to a surface: how the hand comes from the lower right. */
export function handFrame(sys, normal, right = v3(), away = v3()) { const e = sys.camera.matrixWorld.elements; right.set(e[0], e[1], e[2]); right.addScaledVector(normal, -right.dot(normal)); if (right.lengthSq() < 1e-6) right.set(1, 0, 0); right.normalize(); away.crossVectors(normal, right).normalize(); return { right, away }; }

// ================================================================ sticking
const STUCK = groups(BIT.PROP, BIT.ASK), stuck = new Map();
/** Fastens a light thing to another one (paper on a door, tape on a box). It moves with what it sticks to, comes off when a hand takes it, and falls when its host is gone. */
export function stickTo(sys, node, host, { quiet = false } = {}) {
  const r = propOf(sys, node), R = sys.RAPIER; if (!r?.body) return false; unstick(sys, node, false); const h = recOf(sys, host), moves = !!h && (h.kind === 'prop' || h.kind === 'joint' || h.kind === 'shard'), hn = h?.node ?? host ?? null; const s = { sys, rec: r, host: hn, hostRec: moves ? h : null, m: null, last: new THREE.Matrix4() };
  if (isHeld(sys, node)) sys.grab.drop(); r.body.setBodyType(R.RigidBodyType.Fixed, false); for (const c of r.colliders ?? []) c.setCollisionGroups(STUCK); if (moves) { poseOf(h, _m); s.last.copy(_m); s.m = _m.clone().invert().multiply(new THREE.Matrix4().compose(r.p1, r.q1, new THREE.Vector3(1, 1, 1))); }
  stuck.set(node, s); watch(sys); if (!quiet) sound(sys, 'stick', r.p1); return true;
}
function poseOf(rec, out) { const b = rec.body ?? rec.joint?.body; if (b && rec.kind !== 'joint') { const t = b.translation(), q = b.rotation(); return out.compose(_a.set(t.x, t.y, t.z), _q.set(q.x, q.y, q.z, q.w), _b.set(1, 1, 1)); } rec.node.updateWorldMatrix(true, false); rec.node.matrixWorld.decompose(_a, _q, _c); return out.compose(_a, _q, _b.set(1, 1, 1)); }
export const hostOf = (node) => stuck.get(node)?.host ?? null;
export function unstick(sys, node, wake = true) { const s = stuck.get(node); if (!s) return false; stuck.delete(node); const b = s.rec.body; if (b?.isValid?.()) { b.setBodyType(sys.RAPIER.RigidBodyType.Dynamic, wake); for (const c of s.rec.colliders ?? []) c.setCollisionGroups(s.rec.held ? GROUPS.held : GROUPS.prop); } return true; }
/** All things on a host come off. */
export function shed(sys, host) { for (const [n, s] of [...stuck]) if (s.host === host) unstick(sys, n); }
const watched = new WeakSet();
function watch(sys) { if (watched.has(sys)) return; watched.add(sys); sys.events?.on?.('grab', (e) => { if (e?.node) unstick(sys, e.node); }); sys.events?.on?.('break', (e) => { if (e?.node) shed(sys, e.node); }); }
/** Moves everything that sticks to something that moved. Any behaviour may call it, once per step is enough. */
let stepped = -1;
export function carryStuck(sys) {
  const k = sys.physics?.stepCount ?? 0; if (!stuck.size || k === stepped) return; stepped = k;
  for (const [n, s] of stuck) { if (s.sys !== sys) continue; if (!s.rec.body) { stuck.delete(n); continue; } const h = s.hostRec; if (!h) { if (s.host && !s.host.parent) unstick(sys, n); continue; } if (h.kind !== 'joint' && !h.body) { unstick(sys, n); continue; } poseOf(h, _m); let d = 0; for (let i = 0; i < 16; i++) d += Math.abs(_m.elements[i] - s.last.elements[i]); if (d < 1e-5) continue; s.last.copy(_m); _m.multiply(s.m); _m.decompose(_c, _q2, _d); sys.physics.place(n, _c.clone(), _q2.clone()); s.rec.moved = true; }
}
export const stuckCount = () => stuck.size;

// ================================================================ colours of the pack atlas (blender/assets/small/_gen_desk_art.mjs, list SW): lets a pen know its ink
const SW = [[0.40576, 0.88647, '#2b2b2d'], [0.30688, 0.90552, '#b83227'], [0.33643, 0.90552, '#2a4f94'], [0.82056, 0.90991, '#2f7a4c'], [0.00146, 0.91577, '#efd03a'], [0.03101, 0.91577, '#dd6a2b'], [0.06055, 0.91577, '#e58aa5'], [0.09009, 0.91577, '#2d8285'], [0.17871, 0.91577, '#6d4596'], [0.54468, 0.9209, '#3b3b3f']];
export function swatch(u, v) { for (const [x, y, c] of SW) if (u >= x && u <= x + 0.0267 && v >= y && v <= y + 0.0267) return c; return null; }

// ================================================================ another shape for the physics
/** New colliders for a thing that changed its form: crumpled paper, an open umbrella. shapes: {ball: r} | {box: [x, y, z]} (full sizes) | {hull: [x, y, z, ...]}, each with at: [x, y, z] and quat. */
export function reshape(sys, rec, shapes, { mass = rec.mass, hs = rec.hs } = {}) {
  const p = sys.physics, R = sys.RAPIER, b = rec.body; if (!b?.isValid?.() || !p?.desc) return false; const parts = [], box = new THREE.Box3();
  if (shapes.parts) { parts.push(...shapes.parts); const { bc, bh } = shapes; box.set(bc.clone().sub(bh), bc.clone().add(bh)); } else for (const s of shapes) {
    const at = v3(...(s.at ?? [0, 0, 0])), rot = s.quat ?? { x: 0, y: 0, z: 0, w: 1 }; let shape, h, vol; if (s.ball) { shape = new R.Ball(s.ball); h = v3(s.ball, s.ball, s.ball); vol = 4.19 * s.ball ** 3; } else if (s.box) { h = v3(...s.box).multiplyScalar(0.5); shape = new R.Cuboid(h.x, h.y, h.z); vol = 8 * h.x * h.y * h.z; } else { shape = new R.ConvexPolyhedron(Float32Array.from(s.hull), null); const q = new THREE.Box3().setFromArray(s.hull); q.getCenter(_a); h = q.getSize(v3()).multiplyScalar(0.5); vol = 4 * h.x * h.y * h.z; box.union(q.translate(at)); }
    if (!s.hull) { _q.set(rot.x, rot.y, rot.z, rot.w); const e = v3(); for (const [k, x] of [[_a.set(h.x, 0, 0), 0], [_b.set(0, h.y, 0), 1], [_c.set(0, 0, h.z), 2]]) { k.applyQuaternion(_q); e.x += Math.abs(k.x); e.y += Math.abs(k.y); e.z += Math.abs(k.z); void x; } box.expandByPoint(at.clone().add(e)); box.expandByPoint(at.clone().sub(e)); } parts.push({ shape, pos: at, rot, vol });
  }
  const old = rec.colliders.splice(0), group = rec.held ? GROUPS.held : GROUPS.prop, c = p.world.createCollider(p.desc(parts, rec.mat, hs, group, Math.max(0.25, 2.2 * mass * 9.81)).setMass(mass), b); p.rec(c, rec); for (const o of old) { p.recs.delete(o.handle); if (o.isValid()) p.world.removeCollider(o, false); } b.recomputeMassPropertiesFromColliders?.();
  rec.mass = mass; rec.vol = parts.reduce((s, x) => s + x.vol, 0); box.getCenter(rec.bc); box.getSize(rec.bh).multiplyScalar(0.5); rec.radius = rec.bh.length(); const hand = sys.interact?.hand; if (rec.held && hand?.rec === rec) { hand.anchor.copy(rec.bc); const f = b.principalInertiaLocalFrame(); hand.inertia.copy(b.principalInertia()); hand.frame.set(f.x, f.y, f.z, f.w); } b.wakeUp(); return true;
}
/** The shape a thing came with, to give it back later: const was = shapeOf(sys, rec); ... reshape(sys, rec, was). */
export function shapeOf(sys, rec) { rec.node.updateWorldMatrix(true, true); const p = v3(), q = new THREE.Quaternion(), inv = new THREE.Matrix4(); rec.node.matrixWorld.decompose(p, q, _a); inv.compose(p, q, _a.set(1, 1, 1)).invert(); return { parts: propParts(sys.RAPIER, rec.node, rec.hs, inv), bc: rec.bc.clone(), bh: rec.bh.clone() }; }
/** Another way of holding the thing that is in the hand: rel = orientation relative to where the person faces, at = [right, up, front] metres of the eye, anchor = point of the thing (own frame) that sits in the hand. Without `at` it stays in the middle, just below the cross (hand.js); mid = true brings it back there. */
export function holdAs(sys, node, { rel = null, at = null, anchor = null, mid = false } = {}) { const h = sys.interact?.hand; if (!h || h.node !== node) return false; if (rel) h.rel.copy(rel); if (anchor) h.anchor.copy(anchor); if (at) { h.offsetTo.set(...at); h.auto = mid; } else if (mid) h.auto = true; return true; }
/** For meshes whose geometry changes while they are drawn: batches (world/batches.js, crowd.js) copy geometry and leave out everything with morph weights. Without morph attributes the weights do nothing else. */
export const alive = (m) => { m.morphTargetInfluences ??= [0]; return m; };
/** A thing the person aims at that has a flame: {node, b, wick}. Works for every behaviour with light(on) and lit (candle, fireplace, stove). */
export function wickOf(sys, ev) { const node = ev?.node; if (!node || ev.distance > 2.1) return null; const b = having(sys, node, 'light'); return b && 'lit' in b && b.wick ? { node: b.node, b, wick: b.wick } : null; }
/** Unlit wicks within r of a point. */
export function wicksNear(sys, p, r) { let best = null, d = r; for (const b of sys.byBehavior?.('candle') ?? []) { if (b.lit || !b.wick) continue; const e = b.wick.matrixWorld.elements, l = Math.hypot(e[12] - p.x, e[13] - p.y, e[14] - p.z); if (l < d) { d = l; best = b; } } return best; }
